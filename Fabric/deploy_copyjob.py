"""03 Load Bronze - create or update CopyJob_AirlinePerformance_CSVs_to_Lakehouse, then run it and wait.

The definition is Fabric/copyjobs/CopyJob_AirlinePerformance_CSVs_to_Lakehouse.template.json; {WS} and {BRONZE} are
filled in at deploy time (lh_Bronze is looked up by name, because 00 Restart recreates it).
Reads lh_Bronze/Files (the step 02 shortcuts) and overwrites lh_Bronze tables airline_performance, airports,
carriers and cancellation_codes.

Usage: python deploy_copyjob.py <tmp dir> [--no-run]
"""
import base64, json, os, subprocess, sys, time

import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import fabric_ws
WS = fabric_ws.ID   # target workspace (FABRIC_WORKSPACE)
NAME = "CopyJob_AirlinePerformance_CSVs_to_Lakehouse"
here = os.path.dirname(os.path.abspath(__file__))
tmp = sys.argv[1]

def api(path, method="get", body=None):
    args = ["fab", "api", path, "-X", method]
    if body is not None:
        p = os.path.join(tmp, f"{NAME}.json"); json.dump(body, open(p, "w")); args += ["-i", p]
    return json.loads(subprocess.run(args, capture_output=True, text=True, encoding="utf-8").stdout)

bronze = next(i["id"] for i in api(f"workspaces/{WS}/items?type=Lakehouse")["text"]["value"] if i["displayName"] == "lh_Bronze")
content = open(os.path.join(here, "copyjobs", f"{NAME}.template.json"), encoding="utf-8").read()
content = content.replace("{WS}", WS).replace("{BRONZE}", bronze)
definition = {"parts": [{"path": "copyjob-content.json", "payload": base64.b64encode(content.encode()).decode(),
                         "payloadType": "InlineBase64"}]}
existing = {i["displayName"]: i["id"] for i in api(f"workspaces/{WS}/items?type=CopyJob")["text"].get("value", [])}
if NAME in existing:
    cj = existing[NAME]
    print(NAME, cj, "updated", api(f"workspaces/{WS}/copyJobs/{cj}/updateDefinition", "post", {"definition": definition})["status_code"])
else:
    r = api(f"workspaces/{WS}/copyJobs", "post", {"displayName": NAME, "definition": definition})
    time.sleep(5)
    cj = next(i["id"] for i in api(f"workspaces/{WS}/items?type=CopyJob")["text"]["value"] if i["displayName"] == NAME)
    print(NAME, cj, "created", r["status_code"])

if "--no-run" not in sys.argv:
    api(f"workspaces/{WS}/items/{cj}/jobs/instances?jobType=CopyJob", "post")
    for _ in range(90):
        time.sleep(20)
        j = api(f"workspaces/{WS}/items/{cj}/jobs/instances")["text"]["value"][0]
        if j["status"] not in ("InProgress", "NotStarted"): break
    print("run", j["status"], (j.get("failureReason") or {}).get("message", ""))
