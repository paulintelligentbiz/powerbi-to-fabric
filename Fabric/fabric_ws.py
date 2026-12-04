"""Target workspace for every deploy script.

Set FABRIC_WORKSPACE to the workspace display name; the default is the presentation workspace.
    PBI 2 Fabric START   - the demo workspace, reset to step 00 before each presentation
    PBI 2 Fabric FINISH  - the completed solution, kept as the reference / fallback
The workspace id is looked up by name, so the scripts follow a rename.
"""
import json, os, subprocess

NAME = os.environ.get("FABRIC_WORKSPACE", "PBI 2 Fabric START")
PATH = f"{NAME}.Workspace"          # fab CLI path, e.g. "PBI 2 Fabric START.Workspace"


def _api(path):
    out = subprocess.run(["fab", "api", path], capture_output=True, text=True, encoding="utf-8")
    return json.loads(out.stdout)["text"]


ID = next((w["id"] for w in _api("workspaces")["value"] if w["displayName"] == NAME), None)
if ID is None:
    raise SystemExit(f"Workspace '{NAME}' not found (set FABRIC_WORKSPACE). Is the Fabric CLI signed in to the right account?")
