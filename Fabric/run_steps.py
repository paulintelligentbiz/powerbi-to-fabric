"""Run demo steps 00-08 against one workspace, timing each task.

Usage (Git Bash, repo root):
    export MSYS_NO_PATHCONV=1
    FABRIC_WORKSPACE="PBI 2 Fabric START" python -I Fabric/run_steps.py 01 02 03     # run steps in order
    FABRIC_WORKSPACE="PBI 2 Fabric FINISH" python -I Fabric/run_steps.py all          # 01-08
    python -I Fabric/run_steps.py 00 --yes                                           # 00 Restart (deletes items!)

Timings are appended to Fabric/timings/<workspace>.jsonl (one JSON object per task) for the run sheet.
"""
import json, os, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fabric_ws

WS, W, NAME = fabric_ws.ID, fabric_ws.PATH, fabric_ws.NAME
TMP = os.path.join(tempfile.gettempdir(), "fabric-demo"); os.makedirs(TMP, exist_ok=True)
SOURCE = "/Power BI Workshop.Workspace/lh_AirlinePerformance.Lakehouse/Files"
SHORTCUTS = ["AirlinePerformance_Archive", "Dimensions", "Aircraft", "Birdstrike"]
PBIP_DIR = os.path.join(os.path.dirname(HERE), "PowerBI-Files", "PowerBI-Project")   # local-files PBIP, made in step 01
PBIP_FILE = os.path.join(PBIP_DIR, "Airline Performance-local files.pbip")
LOG = os.path.join(HERE, "timings", f"{NAME}.jsonl"); os.makedirs(os.path.dirname(LOG), exist_ok=True)
ENV = dict(os.environ, MSYS_NO_PATHCONV="1", FABRIC_WORKSPACE=NAME)


def sh(*args, check=True):
    r = subprocess.run(list(args), capture_output=True, text=True, encoding="utf-8", env=ENV)
    if check and r.returncode:
        raise SystemExit(f"FAILED: {' '.join(args)}\n{r.stdout}\n{r.stderr}")
    return r.stdout.strip()


def api(path, method="get"):
    return json.loads(sh("fab", "api", path, "-X", method))


def py(script, *args):
    return sh(sys.executable, "-I", os.path.join(HERE, script), *args)


def timed(step, task, fn):
    t = time.time(); print(f"[{step}] {task} ...", flush=True)
    out = fn()
    secs = round(time.time() - t)
    print(f"[{step}] {task}: {secs}s {('- ' + out) if out else ''}", flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps({"workspace": NAME, "step": step, "task": task, "seconds": secs,
                            "at": time.strftime("%Y-%m-%d %H:%M:%S")}) + "\n")
    return out


def item_id(name, kind):
    return next(i["id"] for i in api(f"workspaces/{WS}/items?type={kind}")["text"]["value"] if i["displayName"] == name)


def run_job(name, kind, job_type):
    """Start an item job (dataflow Refresh / copy job) through the jobs API and wait for it."""
    iid = item_id(name, kind)
    api(f"workspaces/{WS}/items/{iid}/jobs/instances?jobType={job_type}", "post")
    time.sleep(10)
    for _ in range(120):
        j = api(f"workspaces/{WS}/items/{iid}/jobs/instances")["text"]["value"][0]
        if j["status"] not in ("InProgress", "NotStarted"):
            break
        time.sleep(15)
    if j["status"] != "Completed":
        raise SystemExit(f"{name}: {j['status']} {(j.get('failureReason') or {}).get('message', '')}")
    return j["status"]


def run_notebook(name):
    out = sh("fab", "job", "run", f"{W}/{name}.Notebook", "--timeout", "1800")
    if "completed" not in out.lower() or "failed" in out.lower():
        raise SystemExit(f"{name} did not complete:\n{out}")
    return "Completed"


def checks(lakehouse, notebook):
    p = os.path.join(TMP, f"{notebook}.json")
    if os.path.exists(p): os.remove(p)
    sh("fab", "cp", f"{W}/{lakehouse}.Lakehouse/Files/_checks/{notebook}.json", TMP + "/", "-f")
    return open(p, encoding="utf-8").read()


# ---------------- steps ----------------
def step00():
    local = sorted(os.listdir(PBIP_DIR)) if os.path.isdir(PBIP_DIR) else []
    if "--yes" not in sys.argv:
        print(sh("fab", "ls", W)); print(f"Local PBIP folder {PBIP_DIR}: {local or 'empty'}")
        raise SystemExit("00 Restart deletes every item above and the local PBIP folder's content. Re-run with --yes to confirm.")
    def clear_pbip():
        for name in local:
            p = os.path.join(PBIP_DIR, name)
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
        os.makedirs(PBIP_DIR, exist_ok=True)
        return f"removed {local or 'nothing'}"
    timed("00", "Clear local PBIP folder", clear_pbip)
    order = ["Report", "SemanticModel", "Notebook", "Dataflow", "CopyJob", "DataPipeline", "Lakehouse", "Warehouse"]
    def delete_all():
        items = api(f"workspaces/{WS}/items")["text"]["value"]
        n = 0
        for kind in order:
            for i in items:
                if i["type"] == kind:
                    api(f"workspaces/{WS}/items/{i['id']}", "delete"); n += 1
        left = [f"{i['displayName']} ({i['type']})" for i in api(f"workspaces/{WS}/items")["text"]["value"]]
        return f"deleted {n}; left: {left or 'none'}"
    timed("00", "Delete all workspace items", delete_all)


def step01():
    """01 Create Power BI project: a Power BI Desktop action (File > Save as > .pbip); this only checks the result."""
    if not os.path.isfile(PBIP_FILE):
        raise SystemExit("01: the Power BI project isn't there yet. Open PowerBI-Files/Airline Performance-local files.pbix "
                         "in Power BI Desktop, choose File > Save as > Power BI project (.pbip), and save it as:\n"
                         f"  {PBIP_FILE}\n"
                         "Then run step 01 again.")
    print(f"[01] Power BI project: {sorted(os.listdir(PBIP_DIR))}")


def step02():
    def make():
        have = {i["displayName"] for i in api(f"workspaces/{WS}/items?type=Lakehouse")["text"]["value"]}
        for lh in ("lh_Bronze", "lh_Silver", "lh_Gold"):
            if lh not in have:
                sh("fab", "mkdir", f"{W}/{lh}.Lakehouse")
        return "lh_Bronze, lh_Silver, lh_Gold"
    timed("02", "Create 3 lakehouses", make)


def step03():
    def link():
        for f in SHORTCUTS:
            sh("fab", "ln", f"{W}/lh_Bronze.Lakehouse/Files/{f}.Shortcut", "--type", "oneLake",
               "--target", f"{SOURCE}/{f}", "-f")
        return ", ".join(SHORTCUTS)
    timed("03", "Create 4 OneLake shortcuts", link)


def step04():
    timed("04", "Deploy + run copy job", lambda: py("deploy_copyjob.py", TMP).splitlines()[-1])
    timed("04", "Deploy aircraft dataflow", lambda: py("deploy_dataflows.py", TMP, "aircraft"))
    timed("04", "Run aircraft dataflow", lambda: run_job("df_Aircraft_CSV_to_Table", "Dataflow", "Refresh"))


def step05():
    timed("05", "Deploy dimensions dataflow", lambda: py("deploy_dataflows.py", TMP, "silver"))
    timed("05", "Run dimensions dataflow", lambda: run_job("df_Silver_Dimensions", "Dataflow", "Refresh"))
    timed("05", "Deploy Silver notebook", lambda: py("deploy_notebook.py", os.path.join(HERE, "notebooks", "nb_Silver_AirlinePerformance.py"), TMP))
    timed("05", "Run Silver notebook", lambda: run_notebook("nb_Silver_AirlinePerformance"))
    print(checks("lh_Silver", "nb_Silver_AirlinePerformance"))


def step06():
    timed("06", "Deploy Gold notebook", lambda: py("deploy_notebook.py", os.path.join(HERE, "notebooks", "nb_Gold_Dimensional_Model.py"), TMP))
    timed("06", "Run Gold notebook", lambda: run_notebook("nb_Gold_Dimensional_Model"))
    print(checks("lh_Gold", "nb_Gold_Dimensional_Model"))


def step07():
    timed("07", "Build Direct Lake TMDL", lambda: py("build_enterprise_model.py").splitlines()[-1][:80])
    print(timed("07", "Deploy model, sync endpoint, refresh, DAX checks", lambda: py("deploy_enterprise.py", TMP, "model")))


def step08():
    print(timed("08", "Deploy report + render all pages", lambda: py("deploy_enterprise.py", TMP, "report")))


STEPS = {"00": step00, "01": step01, "02": step02, "03": step03, "04": step04, "05": step05, "06": step06, "07": step07, "08": step08}
if __name__ == "__main__":
    want = [a for a in sys.argv[1:] if not a.startswith("--")]
    if want == ["all"]:
        want = ["01", "02", "03", "04", "05", "06", "07", "08"]
    print(f"Workspace: {NAME} ({WS})")
    for s in want:
        STEPS[s]()
