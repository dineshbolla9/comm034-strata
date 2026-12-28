"""Read-only completed rows, recoverable work tickets, and a sparse term matrix."""
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from hashlib import sha256
from threading import RLock
from time import monotonic, time, sleep
import json
import zlib

import reading


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Memory:
    """A process-scoped store for the offline editor and tests."""
    def __init__(self):
        self.rows = {}
        self.lock = RLock()

    def load(self, key):
        with self.lock:
            return self.rows.get(key, (None, None))

    def replace(self, key, rev, entry):
        with self.lock:
            current, _ = self.load(key)
            if rev != current:
                return None
            version = (rev or 0) + 1
            self.rows[key] = version, entry
            return version

    def completed(self):
        with self.lock:
            return [(k, v) for k, (_, v) in self.rows.items()
                    if k != "survey" and v["Phase"] == "ready"]


def inflate(row):
    return json.loads(zlib.decompress(row["Details"]))


def register(store, digest, name, data):
    deadline = monotonic() + 12
    while monotonic() < deadline:
        rev, row = store.load(digest)
        if row and row["Phase"] == "ready":
            return inflate(row), "Stored"
        if row and row["Until"] > time():
            sleep(.09)
            continue
        ticket = store.replace(digest, rev, {"Phase": "busy", "Until": time()+75})
        if not ticket:
            continue
        try:
            profile = reading.read_bytes(data)
            detail = zlib.compress(json.dumps(profile, ensure_ascii=False).encode())
            if len(detail) > 58000:
                raise ValueError("Vocabulary too large to store. Split this note.")
        except Exception:
            store.replace(digest, ticket, {"Phase": "retry", "Until": 0.0})
            raise
        record = {"Phase": "ready", "Label": name, "Captured": stamp(),
                  "ByteCount": len(data), "Details": detail}
        if store.replace(digest, ticket, record):
            return profile, "New"
    raise TimeoutError("Another request holds this note. Try again shortly.")


def process(store, files, views):
    start = monotonic()
    by_key = defaultdict(list)
    for i, (_, raw) in enumerate(files):
        by_key[sha256(raw).hexdigest()].append(i)
    rows = [None] * len(files)
    matrix = defaultdict(lambda: [0] * len(files))
    with ThreadPoolExecutor(max_workers=5) as pool:
        tasks = {pool.submit(register, store, k, *files[ix[0]]): k
                 for k, ix in by_key.items()}
        for task in as_completed(tasks):
            key = tasks[task]
            indices = by_key[key]
            try:
                profile, label = task.result()
            except (ValueError, TimeoutError) as exc:
                for i in indices:
                    rows[i] = {"name": files[i][0], "error": str(exc)}
                continue
            selected = {}
            for view, n in (("terms",50),("starts",30)):
                if view in views:
                    selected[view] = reading.rank(profile[view], n)
            seq = profile["lengths"]["sequence"]
            if "lengths" in views:
                selected["lengths"] = profile["lengths"]
            for pos, i in enumerate(indices):
                rows[i] = dict(name=files[i][0], digest=key, words=sum(seq), sentences=len(seq),
                               status=label if not pos else "Twin", result=selected)
                if "terms" in views:
                    for term, freq in profile["terms"].items():
                        matrix[term][i] = freq
    reply = dict(items=rows, unique=len(by_key))
    if matrix:
        # Repeated files get visible columns but one vote per digest.
        heads = [ix[0] for ix in by_key.values()]
        def order(word):
            counts = [matrix[word][i] for i in heads]
            return (-sum(v > 0 for v in counts), -sum(counts), word)
        reply["matrix"] = [[term, matrix[term]] for term in sorted(matrix,key=order)[:12]]
    reply["ms"] = round((monotonic()-start)*1000,2)
    return reply
