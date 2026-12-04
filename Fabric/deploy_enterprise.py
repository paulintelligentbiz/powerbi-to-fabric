"""06 Create model + 07 Create report - deploy 'Airline Performance-enterprise' and 'Airline Performance Trip Planner'.

Run after build_enterprise_model.py. Imports the Direct Lake model from the PBIP, syncs the lh_Gold SQL endpoint,
refreshes (frames) the model, runs DAX checks, then imports the report bound to the deployed model (the PBIP's
byPath reference is swapped for byConnection in a temp copy; the repo copy is unchanged).

Usage: python deploy_enterprise.py <tmp dir> [model|report|both]   (default both; target workspace: FABRIC_WORKSPACE)
"""
import json, os, shutil, subprocess, sys, time

import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import fabric_ws
WS, W = fabric_ws.ID, fabric_ws.PATH   # target workspace (FABRIC_WORKSPACE)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PBIP = os.path.join(ROOT, "PowerBI-Files", "Airline Performance-enterprise")
MODEL, REPORT = "Airline Performance-enterprise", "Airline Performance Trip Planner"
tmp = sys.argv[1]
what = sys.argv[2] if len(sys.argv) > 2 else "both"

def fab(*args):
    r = subprocess.run(["fab", *args], capture_output=True, text=True, encoding="utf-8")
    return r.stdout.strip()
def api(path, method="get", body=None, audience=None):
    args = ["api", path, "-X", method] + (["-A", audience] if audience else [])
    if body is not None:
        p = os.path.join(tmp, "body.json"); json.dump(body, open(p, "w")); args += ["-i", p]
    return json.loads(fab(*args))

# 06: model
if what in ("model", "both"):
  print(fab("import", f"{W}/{MODEL}.SemanticModel", "-i", os.path.join(PBIP, f"{MODEL}.SemanticModel"), "-f").splitlines()[-1])
  sm = fab("get", f"{W}/{MODEL}.SemanticModel", "-q", "id").strip('"')
  gold = next(i for i in api(f"workspaces/{WS}/items?type=Lakehouse")["text"]["value"] if i["displayName"] == "lh_Gold")
  sql_id = api(f"workspaces/{WS}/lakehouses/{gold['id']}")["text"]["properties"]["sqlEndpointProperties"]["id"]
  api(f"workspaces/{WS}/sqlEndpoints/{sql_id}/refreshMetadata", "post", {})   # Direct Lake reads tables the endpoint knows
  api(f"groups/{WS}/datasets/{sm}/refreshes", "post", {"type": "full"}, "powerbi")
  for _ in range(30):
      time.sleep(10)
      r = api(f"groups/{WS}/datasets/{sm}/refreshes?$top=1", audience="powerbi")["text"]["value"][0]
      if r["status"] != "Unknown": break
  print("refresh", r["status"], r.get("serviceExceptionJson", ""))
  dax = ('EVALUATE ROW("Flights",[Flights],"Carriers",[Carriers],"Airports",[Origin Airports],"Days",[Flight Days],'
         '"OnTimeArr",[On-Time Arrival %],"Range",[Flight Date Range],"tables",COUNTROWS(INFO.VIEW.TABLES()),'
         '"relationships",COUNTROWS(INFO.VIEW.RELATIONSHIPS()),"measures",COUNTROWS(INFO.VIEW.MEASURES()))')
  q = api(f"groups/{WS}/datasets/{sm}/executeQueries", "post", {"queries": [{"query": dax}]}, "powerbi")["text"]
  print("checks", json.dumps(q["results"][0]["tables"][0]["rows"][0] if "results" in q else q))

# 07: report bound to the deployed model
if what in ("report", "both"):
  sm = fab("get", f"{W}/{MODEL}.SemanticModel", "-q", "id").strip('"')
  src = os.path.join(PBIP, f"{REPORT}.Report"); dst = os.path.join(tmp, "report", f"{REPORT}.Report")
  shutil.rmtree(os.path.dirname(dst), ignore_errors=True)
  shutil.copytree(src, dst, ignore=shutil.ignore_patterns(".pbi"))
  pbir = json.load(open(os.path.join(dst, "definition.pbir")))
  pbir["datasetReference"] = {"byConnection": {"connectionString": f"semanticmodelid={sm}"}}
  json.dump(pbir, open(os.path.join(dst, "definition.pbir"), "w"), indent=2)
  print(fab("import", f"{W}/{REPORT}.Report", "-i", dst, "-f").splitlines()[-1])
  rp = fab("get", f"{W}/{REPORT}.Report", "-q", "id").strip('"')
  ex = api(f"groups/{WS}/reports/{rp}/ExportTo", "post", {"format": "PDF"}, "powerbi")["text"]["id"]
  for _ in range(40):
      time.sleep(10)
      e = api(f"groups/{WS}/reports/{rp}/exports/{ex}", audience="powerbi")["text"]
      if e["status"] not in ("Running", "NotStarted"): break
  print("report render (PDF export of all pages):", e["status"], e.get("error", ""))
  print(f"https://app.powerbi.com/groups/{WS}/reports/{rp}")
