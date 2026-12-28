"""Build a reviewed package, run a remote Linux build and verify both routes."""
import json
from hashlib import sha256
from pathlib import Path
import os
import shutil
from subprocess import run
from tempfile import TemporaryDirectory
from time import sleep
from urllib.request import urlopen
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]


def assemble(files, footprint, dest):
    running = sha256()
    with ZipFile(dest, "w") as package:
        for name in files:
            source = (ROOT / name).resolve()
            if ROOT not in source.parents or source.suffix not in {
                    ".js",".svg",".css",".txt",".sql",".py",".html",".json"}:
                raise ValueError("Check the deployment manifest")
            data = source.read_bytes()
            running.update(sha256(data).hexdigest().encode())
            meta = ZipInfo(name)
            meta.create_system = 3
            meta.external_attr = 0o100644 << 16
            package.writestr(meta, data, compress_type=ZIP_DEFLATED)
    if running.hexdigest()!=footprint:
        raise ValueError("Manifest differs from the reviewed release")


def empty_setting(account, value):
    if not value:
        return True
    parts = value.strip(";").split(";")
    return len(parts)==4 and set(parts)=={"DefaultEndpointsProtocol=https",
        "AccountName="+account,"AccountKey=","EndpointSuffix=core.windows.net"}


def deploy(cfg):
    def az(*args, quiet=False):
        result = run([shutil.which("az"), *args, "--only-show-errors",
                     "--subscription",cfg["subscription"],"-o","none" if quiet else "json"],
                     capture_output=True)
        if result.returncode:
            raise RuntimeError("Check Azure CLI logs for " + " ".join(args[:3]))
        if result.stdout.strip():
            return json.loads(result.stdout)

    account=az("account","show")
    if (account["id"],account["tenantId"])!=(cfg["subscription"],cfg["tenant"]):
        raise RuntimeError("Unexpected target")
    target=("-g",cfg["group"],"-n",cfg["name"])
    settings=("functionapp","config","appsettings")
    placeholders=[]
    for setting in az(*settings,"list",*target):
        if setting["name"] in ("AzureWebJobsStorage","DEPLOYMENT_STORAGE_CONNECTION_STRING"):
            if not empty_setting(cfg["store"],setting.get("value")):
                raise RuntimeError("Unexpected host storage credentials")
            placeholders.append(setting["name"])
    if placeholders:
        az(*settings,"delete",*target,"--setting-names",*placeholders,quiet=True)

    with TemporaryDirectory() as tmp:
        package=Path(tmp)/"strata.zip"
        assemble(cfg["manifest"],cfg["build"],package)
        az("functionapp","deployment","source","config-zip",*target,"--src",str(package),
           "--build-remote","true","--timeout","600",quiet=True)

    base="https://"+cfg["name"]+".azurewebsites.net"
    for _ in range(32):
        try:
            with urlopen(base+"/health", timeout=25) as r:
                status=json.load(r)
            if status==dict(backend="FieldStore",build=cfg["build"],schedule=cfg["schedule"]):
                with urlopen(base+"/report", timeout=25) as r:
                    if "totals" in json.load(r):
                        print("Confirmed reporting, schedule and package",cfg["build"])
                        return
        except (ValueError,OSError):
            pass
        sleep(5)
    raise RuntimeError("Release verification failed")


if __name__=="__main__":
    deploy(json.loads(os.environ["STRATA_TARGET"]))
