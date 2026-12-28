"""Exercise Strata in Chromium. Run with no site for an empty local test store."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
from threading import Thread
import json, logging, shutil, time, sys, requests
from web import Memory, app_for, repeating

def trial(folder, site, exe):
    folder.mkdir(exist_ok=True,parents=True)
    local = not site
    if local:
        box = Memory()
        host = make_server("127.0.0.1",0,app_for(box),threaded=True)
        Thread(target=host.serve_forever,daemon=True).start()
        site = "http://127.0.0.1:"+str(host.server_port)
    def save(name,d):
        (folder/(name+".json")).write_text(json.dumps(d,indent=2),encoding="utf8")
    def get(route):
        r=requests.get(site+route,timeout=45)
        r.raise_for_status()
        return r.json()
    save("health",get("/health"))
    assert get("/report")["totals"]["notes"]==0
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=exe)
        ctx=browser.new_context(viewport={"width":1440,"height":900},record_video_dir=str(folder),
                                record_video_size={"width":1440,"height":900})
        page=ctx.new_page()
        errors=[]
        page.on("pageerror",lambda exc:errors.append(str(exc)))
        def shot(name):
            page.wait_for_timeout(760)
            page.screenshot(path=str(folder/(name+".png")))
        def notes(files):
            page.set_input_files("#notes",[dict(name=k,buffer=v,mimeType="text/plain") for k,v in files])
        def read(name):
            with page.expect_response(lambda r:r.url.endswith("/read")) as reply:
                page.click("#read")
            out=reply.value.json()
            save(name,out)
            page.locator("#detail .panel").first.wait_for()
            return out
        page.goto(site)
        if local: stop=repeating(box,30)
        shot("home")
        page.click("#sample")
        page.locator("#names").filter(has_text="Chalk").wait_for()
        shot("selection")
        first=read("first")
        assert first["matrix"][0]==["rain",[1,1,1]]
        shot("matrix")
        page.locator("#tabs").scroll_into_view_if_needed()
        page.evaluate("window.scrollTo(0,document.body.scrollHeight)")
        shot("basalt")
        for n,name in [(1,"slate"),(2,"chalk")]:
            page.locator("#tabs button").nth(n).click()
            shot(name)
        page.goto(site+"/survey")
        page.locator("#totals b").first.wait_for()
        shot("before")
        page.click("#publish")
        page.locator("#notice").filter(has_text="Survey refreshed").wait_for()
        m=get("/report")
        print(m["totals"],flush=True)
        assert m["totals"]==dict(mean=3.88,notes=3,words=31,sentences=8)
        save("manual",m)
        shot("manual")
        page.goto(site)
        raw=get("/examples")[0]["contents"].encode()
        notes([("Ridge.txt",raw)])
        page.uncheck("input[value=terms]")
        page.uncheck("input[value=lengths]")
        shot("only")
        copy=read("single")["items"][0]
        assert copy["status"]=="Stored" and list(copy["result"])==["starts"]
        shot("repeat")
        page.goto(site)
        notes([("Void.txt",b"..."),("Ridge.txt",raw)])
        assert "error" in read("mixed")["items"][0]
        shot("fault")
        page.goto(site)
        extra=b"Wind lifts red dust. Wind clears."
        notes([("Dust.txt",extra),("Drift.txt",extra),("Ridge.txt",raw)])
        shot("batch")
        assert [i["status"] for i in read("batch")["items"]]==["New","Twin","Stored"]
        shot("duplicates")
        ctx.close()
        shutil.copyfile(page.video.path(),folder/"record.webm")
        for _ in range(75):
            d=get("/report")
            if d["totals"]["notes"]==4 and d["history"][0]["mode"].endswith("timer"):
                break
            time.sleep(3)
        else:raise RuntimeError("Timer did not publish")
        save("scheduled",d)
        assert d["totals"]==dict(notes=4,words=37,sentences=10,mean=3.7)
        print(d["history"][:2])
        page=browser.new_page(viewport=dict(width=1440,height=900))
        page.goto(site+"/survey")
        page.locator("#totals b").first.wait_for()
        shot("scheduled")
        page.evaluate("window.scrollTo(0,document.body.scrollHeight)")
        shot("lists")
        page.set_viewport_size({"width":390,"height":844})
        page.goto(site)
        shot("mobile")
        page.click("#sample")
        page.locator("#names").filter(has_text="Chalk").wait_for()
        page.click("#read")
        page.locator("#tabs button").first.wait_for()
        shot("mobile-read")
        assert page.evaluate("document.documentElement.scrollWidth")==390
        page.goto(site+"/survey")
        page.locator("#totals b").first.wait_for()
        shot("mobile-survey")
        assert page.evaluate("document.documentElement.scrollWidth")==390
        assert not errors,errors
        browser.close()
    if local:
        stop.set()
        host.shutdown()

if __name__=="__main__":
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    trial(Path(sys.argv[1]) if len(sys.argv)>1 else Path("runs"),sys.argv[2] if len(sys.argv)>2 else None,
          sys.argv[3] if len(sys.argv)>3 else None)
