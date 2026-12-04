"""Create or update a Fabric notebook from a local .py file (one code cell) using the Fabric CLI.

Usage: python deploy_notebook.py <notebook .py path> <tmp dir>   (target workspace: FABRIC_WORKSPACE)
Prints the notebook item id.
"""
import base64, json, os, subprocess, sys

import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import fabric_ws
ws = fabric_ws.ID
src, tmp = sys.argv[1], sys.argv[2]
name = os.path.splitext(os.path.basename(src))[0]
code = open(src, encoding="utf-8").read()

def fab_api(args):
    out = subprocess.run(["fab", "api"] + args, capture_output=True, text=True, encoding="utf-8")
    return json.loads(out.stdout)

# Workspace and lakehouse ids differ per workspace and change when 00 Restart recreates the lakehouses;
# fill the {workspace_id} and {lh_*} placeholders with the current ids.
code = code.replace("{workspace_id}", ws)
# Lakehouse ids change when 00 Restart recreates them; fill the {lh_*} placeholders with the current ids.
# (OneLake paths must be all-GUID or all-name; mixing the workspace id with a lakehouse name fails.)
for lh in fab_api([f"workspaces/{ws}/items?type=Lakehouse"])["text"]["value"]:
    code = code.replace("{" + lh["displayName"] + "}", lh["id"])
nb = {
    "nbformat": 4, "nbformat_minor": 5,
    "metadata": {"language_info": {"name": "python"},
                 "kernel_info": {"name": "synapse_pyspark"},
                 "kernelspec": {"name": "synapse_pyspark", "display_name": "Synapse PySpark"}},
    "cells": [{"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
               "source": code.splitlines(keepends=True)}],
}
definition = {"format": "ipynb", "parts": [{"path": "notebook-content.ipynb",
              "payload": base64.b64encode(json.dumps(nb).encode()).decode(), "payloadType": "InlineBase64"}]}

items = fab_api([f"workspaces/{ws}/items?type=Notebook"])["text"].get("value", [])
existing = next((i["id"] for i in items if i["displayName"] == name), None)
body_path = os.path.join(tmp, f"{name}.json")
if existing:
    json.dump({"definition": definition}, open(body_path, "w"))
    r = fab_api(["-X", "post", f"workspaces/{ws}/notebooks/{existing}/updateDefinition", "-i", body_path])
    print(existing, r["status_code"])
else:
    json.dump({"displayName": name, "definition": definition}, open(body_path, "w"))
    r = fab_api(["-X", "post", f"workspaces/{ws}/notebooks", "-i", body_path])
    if r["status_code"] == 202:  # long-running create: look the id up
        import time; time.sleep(15)
        items = fab_api([f"workspaces/{ws}/items?type=Notebook"])["text"].get("value", [])
        print(next(i["id"] for i in items if i["displayName"] == name), 202)
    else:
        print(r["text"].get("id"), r["status_code"])
