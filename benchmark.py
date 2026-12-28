"""Use only disposable fictional notes. Run trial.py first on a clean site."""
from pathlib import Path
from itertools import combinations
from statistics import median
from time import perf_counter
import sys, csv, json, requests
from indexer import stamp


def measure(base,folder,tag):
    folder.mkdir(exist_ok=True,parents=True)
    session = requests.Session()
    views = ["terms","starts","lengths"]
    log = []
    def post(group,files,selected=views,expected=200):
        parts=[("note",(name+".txt",raw,"text/plain")) for name,raw in files]
        then=perf_counter()
        res=session.post(base+"/read",files=parts,data={"view":selected},timeout=70)
        ms=round(1000*(perf_counter()-then),2)
        assert res.status_code==expected,(group,res.status_code)
        data=res.json()
        items=data.get("items",[])
        if expected==200:
            assert len(items)==len(files)
            assert all(set(r["result"])==set(selected) for r in items)
        log.append((stamp(),group,len(files),sum(len(x) for _,x in files),
                    res.status_code,ms,data.get("ms"),",".join(r.get("status","skipped") for r in items)))
        return ms,items
    def fixture(s):
        return (tag+s+". "+"A band of quartz crosses the ridge. Thin red veins split a grey bed. "*720).encode()
    small=Path(__file__).with_name("notes").joinpath("Basalt.txt").read_bytes()
    choices=[]
    for n in range(1,4):
        for subset in combinations(views,n):
            _,item=post("options",[("sample",small)],list(subset))
            choices.append(sorted(item[0]["result"]))
    for v,data,status in [([],small,400),(["unknown"],small,400),(views,b"\xff",422),(views,b"r"*131073,413)]:
        post("invalid",[("check",data)],v,status)
    payload=fixture("Only")
    first,original=post("original",[("test",payload)])
    assert original[0]["status"]=="New", "Use a new run label"
    times=[]
    for n in range(5):
        ms,copy=post("repeat",[(f"copy{n}",payload)])
        assert copy[0]["status"]=="Stored"
        assert copy[0]["digest"]==original[0]["digest"]
        assert original[0]["result"]==copy[0]["result"]
        times.append(ms)
    trials=[]
    for turn in range(5):
        pair={}
        for key in (["S","B"] if turn%2==0 else ["B","S"]):
            tagkey=key+str(turn)
            notes=[(str(i),fixture(tagkey+str(i))) for i in range(3)]
            t=perf_counter()
            for part in ([notes] if key=="B" else [[x] for x in notes]):
                _,items=post(tagkey,part)
                assert all(x["status"]=="New" for x in items)
            pair[key]=round(1000*(perf_counter()-t),2)
        trials.append([pair["S"],pair["B"]])
    data=dict(label=tag,choices=choices,size=len(payload),first=first,hits=times,repeat=median(times),
              trials=trials,serial=median(a for a,b in trials),batch=median(b for a,b in trials))
    print(data)
    with (folder/"requests.csv").open("w",newline="") as f:
        csv.writer(f).writerows([["utc","group","notes","bytes","http","client_ms","server_ms","labels"]]+log)
    (folder/"benchmark.json").write_text(json.dumps(data,indent=2))

if __name__=="__main__":
    if len(sys.argv)==1:
        import logging
        from threading import Thread
        from web import Memory, app_for
        from werkzeug.serving import make_server
        logging.getLogger("werkzeug").setLevel(logging.ERROR)
        http=make_server("127.0.0.1",0,app_for(Memory()),threaded=True)
        Thread(target=http.serve_forever,daemon=True).start()
        try:
            measure(f"http://127.0.0.1:{http.server_port}",Path("runs"),"Local")
        finally:
            http.shutdown()
    else:
        measure(sys.argv[1],Path(sys.argv[2]),sys.argv[3])
