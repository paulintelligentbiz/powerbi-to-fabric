"""07 Create model - build the Direct Lake TMDL for 'Airline Performance-enterprise' from the local-files model.

Copies PowerBI-Files/PowerBI-Project/Airline Performance-local files.SemanticModel to
PowerBI-Files/Airline Performance-enterprise/Airline Performance-enterprise.SemanticModel and changes only what
Direct Lake requires:
  * import (M) partitions -> Direct Lake entity partitions on lh_Gold (via its SQL analytics endpoint)
  * Power Query parameters / helper queries removed; one DatabaseQuery expression added
  * DAX calculated columns Time of Day, Time of Day Order, Month short -> physical Gold columns
  * Flight Date Time column removed (it only served the removed incremental refresh policy)
"""
import json, os, re, shutil, subprocess, uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "PowerBI-Files", "PowerBI-Project", "Airline Performance-local files.SemanticModel")
DST = os.path.join(ROOT, "PowerBI-Files", "Airline Performance-enterprise", "Airline Performance-enterprise.SemanticModel")
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import fabric_ws
WS = fabric_ws.ID   # target workspace (FABRIC_WORKSPACE)

def fab_api(path):
    return json.loads(subprocess.run(["fab", "api", path], capture_output=True, text=True, encoding="utf-8").stdout)["text"]

# lh_Gold SQL analytics endpoint (looked up, because 00 Restart recreates the lakehouse)
gold = next(i for i in fab_api(f"workspaces/{WS}/items?type=Lakehouse")["value"] if i["displayName"] == "lh_Gold")
sql = fab_api(f"workspaces/{WS}/lakehouses/{gold['id']}")["properties"]["sqlEndpointProperties"]
SQL_SERVER, SQL_ENDPOINT_ID = sql["connectionString"], sql["id"]
ENTITY = {"Airline Performance": "Airline_Performance", "Flight Date": "Flight_Date", "Airline Carriers": "Airline_Carriers",
          "Cancellation Reason": "Cancellation_Reason", "Origin Airport": "Origin_Airport",
          "Destination Airport": "Destination_Airport", "Aircraft": "Aircraft", "Delay Cause": "Delay_Cause",
          "_Measures": "_Measures"}

old_platform = os.path.join(DST, ".platform")
LOGICAL_ID = (re.search(r'"logicalId": "([^"]*)"', open(old_platform, encoding="utf-8").read()).group(1)
              if os.path.exists(old_platform) else str(uuid.uuid4()))   # stable across rebuilds
if os.path.exists(DST):
    shutil.rmtree(DST)
shutil.copytree(SRC, DST, ignore=shutil.ignore_patterns(".pbi", "TMDLScripts", "diagramLayout.json"))
d = os.path.join(DST, "definition")

def rd(p): return open(p, encoding="utf-8").read()
def wr(p, s): open(p, "w", encoding="utf-8", newline="\n").write(s)

# .platform
p = os.path.join(DST, ".platform")
wr(p, re.sub(r'"displayName": "[^"]*"', '"displayName": "Airline Performance-enterprise"', rd(p))
      .replace(re.search(r'"logicalId": "([^"]*)"', rd(p)).group(1), LOGICAL_ID))

# expressions: only the Direct Lake source
wr(os.path.join(d, "expressions.tmdl"), f'''expression DatabaseQuery =
		let
		    database = Sql.Database("{SQL_SERVER}", "{SQL_ENDPOINT_ID}")
		in
		    database
	lineageTag: {uuid.uuid4()}

	annotation PBI_IncludeFutureArtifacts = False

''')

# model.tmdl: drop query groups and Power Query annotations
p = os.path.join(d, "model.tmdl")
s = rd(p).replace("\r\n", "\n")
s = re.sub(r"queryGroup [^\n]*\n\n\tannotation PBI_QueryGroupOrder = \d+\n\n", "", s)
s = re.sub(r"annotation PBI_QueryOrder = [^\n]*\n\n", "", s)
wr(p, s)

def entity_partition(table, entity):
    return (f"\tpartition '{table}' = entity\n\t\tmode: directLake\n\t\tsource\n"
            f"\t\t\tentityName: {entity}\n\t\t\tschemaName: dbo\n\t\t\texpressionSource: DatabaseQuery\n")

def physical(name, dtype, extra=""):
    return (f"\tcolumn '{name}'\n\t\tdataType: {dtype}\n{extra}\t\tlineageTag: {uuid.uuid4()}\n"
            f"\t\tsummarizeBy: none\n\t\tsourceColumn: {name}\n")

for f in os.listdir(os.path.join(d, "tables")):
    p = os.path.join(d, "tables", f)
    table = f[:-5]
    s = rd(p).replace("\r\n", "\n")
    if table in ENTITY:
        # replace the M or calculated-table partition block (up to the next blank line followed by a level-1 line or EOF)
        s = re.sub(r"\tpartition [^\n]* = (?:m|calculated)\n(?:\t\t[^\n]*\n|\n(?=\t\t))*", entity_partition(table, ENTITY[table]), s)
        s = re.sub(r"sourceColumn: \[([^\]]+)\]", r"sourceColumn: \1", s)   # calculated-table columns -> physical Gold columns
        s = re.sub(r"\tannotation PBI_ResultType = Table\n\n?", "", s)
        s = re.sub(r"\tannotation PBI_NavigationStepName = [^\n]*\n\n?", "", s)
    if table == "Airline Performance":
        s = re.sub(r"\tcolumn 'Time of Day' =\n(?:\t\t\t[^\n]*\n|\t\t\t\t[^\n]*\n)*(?:\t\t[^\n]*\n)*",
                   physical("Time of Day", "string", "") + "\t\tsortByColumn: 'Time of Day Order'\n", s)
        s = re.sub(r"(\t/// [^\n]*\n)?\tcolumn 'Time of Day Order' = [^\n]*\n(?:\t\t[^\n]*\n)*",
                   lambda m: (m.group(1) or "") + physical("Time of Day Order", "int64", "\t\tisHidden\n"), s)
        s = re.sub(r"\tcolumn 'Flight Date Time'\n(?:\t\t[^\n]*\n|\n(?=\t\t))*\n?", "", s)
    if table == "Flight Date":
        s = re.sub(r"\tcolumn 'Month short' = [^\n]*\n(?:\t\t[^\n]*\n|\n(?=\t\t))*",
                   physical("Month short", "string") + "\t\tsortByColumn: Month\n", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    wr(p, s)

# culture file carries linguistic metadata tied to the old schema; keep it minimal
wr(os.path.join(d, "cultures", "en-US.tmdl"), "cultureInfo en-US\n\n")

# Report: the local-files report, unchanged except its name (.platform) and model reference (definition.pbir)
RSRC = os.path.join(ROOT, "PowerBI-Files", "PowerBI-Project", "Airline Performance-local files.Report")
RDST = os.path.join(os.path.dirname(DST), "Airline Performance Trip Planner.Report")
for sub in ("definition", "StaticResources"):
    shutil.rmtree(os.path.join(RDST, sub), ignore_errors=True)
    shutil.copytree(os.path.join(RSRC, sub), os.path.join(RDST, sub))

# First build (folder not there yet): write the report's .platform and definition.pbir and the project's .pbip
def wr_json(p, obj):
    if not os.path.exists(p):
        wr(p, json.dumps(obj, indent=2) + "\n")
wr_json(os.path.join(RDST, ".platform"), {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
    "metadata": {"type": "Report", "displayName": "Airline Performance Trip Planner"},
    "config": {"version": "2.0", "logicalId": str(uuid.uuid4())}})
wr_json(os.path.join(RDST, "definition.pbir"), {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
    "version": "4.0",
    "datasetReference": {"byPath": {"path": "../Airline Performance-enterprise.SemanticModel"}}})
wr_json(os.path.join(os.path.dirname(DST), "Airline Performance-enterprise.pbip"), {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
    "version": "1.0",
    "artifacts": [{"report": {"path": "Airline Performance Trip Planner.Report"}}],
    "settings": {"enableAutoRecovery": True}})
print("built", DST, "and", RDST)
