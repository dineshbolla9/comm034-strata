"""Rebuild the analytical tables together, then publish one immutable version."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import Counter
import sys
from types import ModuleType
import zlib

from indexer import stamp, inflate

ROOT = Path(__file__).resolve().parent
MODEL = (ROOT / "model.sql").read_text()
VIEWS = dict(q.strip().split("\n",1) for q in
             (ROOT / "views.sql").read_text().split("-- ") if q.strip())


@contextmanager
def warehouse(snapshot=None):
    # The Functions worker can remove __main__ during dependency isolation.
    # DuckDB imports it during initialisation. Preserve real entry modules.
    sys.modules.setdefault("__main__", ModuleType("__main__"))
    import duckdb
    with TemporaryDirectory() as folder:
        file = Path(folder)/"report.duckdb"
        if snapshot:
            file.write_bytes(zlib.decompress(snapshot))
        db = duckdb.connect(str(file), read_only=bool(snapshot),
                            config={"threads":1, "memory_limit":"256MB","enable_external_access":False})
        try:
            if not snapshot:
                db.execute(MODEL)
            yield db, file
        finally:
            db.close()


def read_survey(store):
    _, blob = store.load("survey")
    with warehouse(blob) as (db, _):
        out = {}
        for key, sql in VIEWS.items():
            stmt = db.execute(sql)
            columns = [f[0] for f in stmt.description]
            out[key] = [dict(zip(columns,r)) for r in stmt.fetchall()]
        out["totals"] = out["totals"][0]
        return out


def materialize(records, previous, history, mode):
    sites, vocab, sizes = [], [], []
    for digest, row in records:
        profile = inflate(row)
        lengths = profile["lengths"]
        seq = lengths["sequence"]
        sites.append((digest,row["Label"],row["Captured"],row["ByteCount"],
                      sum(seq),len(seq),lengths["mean"],lengths["median"],lengths["sd"]))
        sizes.extend((digest,n,f) for n,f in Counter(seq).items())
        for field in ("terms","starts"):
            vocab.extend((digest,field,t,c) for t,c in profile[field].items())
    ids = {record[0] for record in sites}
    if previous - ids:
        raise RuntimeError("Incomplete scan. Existing survey retained.")
    delta = len(ids-previous)
    epoch = history[-1][0]+1 if history else 1
    with warehouse() as (db, file):
        db.execute("BEGIN")
        for name, group in (("observations",sites),("vocabulary",vocab),("sizes",sizes)):
            if group:
                # Bind columns in bulk. No note text becomes executable SQL.
                cols = [list(col) for col in zip(*group)]
                select = ",".join("unnest(?)" for _ in cols)
                db.execute(f"INSERT INTO {name} SELECT {select}",cols)
        db.executemany("INSERT INTO refreshes VALUES (?,?,?,?,?)",
                       history[-31:]+[(epoch,mode,stamp(),delta,len(sites))])
        db.execute("COMMIT")
        db.execute("CHECKPOINT")
        db.close()
        packed = zlib.compress(file.read_bytes(), 2)
    return delta, packed


def publish(store, mode):
    for _ in range(3):
        version, old = store.load("survey")
        previous, history = set(), []
        if old:
            with warehouse(old) as (db,_):
                previous = {r[0] for r in db.execute("SELECT id FROM observations").fetchall()}
                history = db.execute("SELECT * FROM refreshes ORDER BY ordinal").fetchall()
        delta, packed = materialize(store.completed(),previous,history,mode)
        if store.replace("survey",version,packed):
            return delta
    raise TimeoutError("Concurrent refresh in progress. Retry.")
