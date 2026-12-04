"""Create or update both Dataflow Gen2 items with the Fabric CLI:
  * df_Aircraft_CSV_to_Table (03 Load Bronze) - from Fabric/dataflows/df_Aircraft_CSV_to_Table.template.pq
  * df_Silver_Dimensions (04 Transform Silver) - one query per dimension table; each reads lh_Bronze, applies the
    local model's Power Query typing/renaming with snake_case names, and replaces the matching lh_Silver table.
    (Airline Performance is done by nb_Silver_AirlinePerformance.)

Lakehouse ids are looked up by name, so this works after 00 Restart recreates the lakehouses.
Both dataflows are bound to the shareable cloud Lakehouse connection CONNECTION_ID (OAuth, organizational account).
That connection lives at tenant level, not in the workspace, so it survives 00 Restart and no editor visit is needed.

Usage: python deploy_dataflows.py <tmp dir> [aircraft|silver]   (default: both)
Writes the Silver dataflow's M to Fabric/dataflows/df_Silver_Dimensions.pq.
"""
import base64, json, os, subprocess, sys, uuid

import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import fabric_ws
WS = fabric_ws.ID                                   # target workspace (FABRIC_WORKSPACE)
CONNECTION_ID = "89e97687-3054-4167-9274-6cb8f96c0dbe"  # shareable cloud connection, type Lakehouse
CLUSTER_ID = "cef13e5c-5197-45fa-8434-592b6fe85f8e"
tmp = sys.argv[1]
which = sys.argv[2] if len(sys.argv) > 2 else "both"
here = os.path.dirname(os.path.abspath(__file__))
connections = [{"path": "Lakehouse", "kind": "Lakehouse",
                "connectionId": json.dumps({"ClusterId": CLUSTER_ID, "DatasourceId": CONNECTION_ID}, separators=(",", ":"))}]

def fab_api(args):
    out = subprocess.run(["fab", "api"] + args, capture_output=True, text=True, encoding="utf-8")
    return json.loads(out.stdout)

lakehouses = {i["displayName"]: i["id"] for i in fab_api([f"workspaces/{WS}/items?type=Lakehouse"])["text"]["value"]}
BRONZE, SILVER = lakehouses["lh_Bronze"], lakehouses["lh_Silver"]

# silver table (= query name): (bronze table, [(bronze column, silver column, M type)], extra M steps)
QUERIES = {
    "airports": ("Dimensions/Airports.csv", [
        ("Airport Code", "airport_code", "type text"), ("Airport", "airport_name", "type text"),
        ("City", "city", "type text"), ("State", "state", "type text"),
        ("Latitude", "latitude", "type number"), ("Longitude", "longitude", "type number"),
        ("Hub Size", "hub_size", "type text"), ("Metro Area", "metro_area", "type text")], ""),
    "carriers": ("Dimensions/Carriers.csv", [
        ("Carrier Code", "carrier_code", "type text"), ("Carrier Name", "carrier_name", "type text")], ""),
    "cancellation_reasons": ("Dimensions/CancellationCodes.csv", [
        ("Cancellation Code", "cancellation_code", "type text"),
        ("Cancellation Reason", "cancellation_reason", "type text")], ""),
    "aircraft": ("aircraft", [
        ("As of Year", "as_of_year", "Int64.Type"), ("Carrier Code", "carrier_code", "type text"),
        ("Carrier Name", "carrier_name", "type text"), ("Manufacture Year", "manufacture_year", "Int64.Type"),
        ("Unique Carrier Name", "unique_carrier_name", "type text"), ("Serial Number", "serial_number", "type text"),
        ("Tail Number", "tail_number", "type text"), ("Aircraft Status", "aircraft_status", "type text"),
        ("Operation Status", "operation_status", "type text"), ("Number of Seats", "number_of_seats", "Int64.Type"),
        ("Manufacturer", "manufacturer", "type text"), ("Aircraft Type", "aircraft_type", "Int64.Type"),
        ("Model", "model", "type text"), ("Capacity in Pounds", "capacity_lbs", "Int64.Type"),
        ("Acquisition Date", "acquisition_date", "type date"), ("AirlineID", "airline_id", "Int64.Type"),
        ("Unique Carrier Code", "unique_carrier_code", "type text")],
        # one row per tail number: keep the latest 'As of Year'
        '  #"Sorted latest first" = Table.Buffer(Table.Sort(#"Set Types", {{"as_of_year", Order.Descending}, {"acquisition_date", Order.Descending}})),\n'
        '  #"Unique tail numbers" = Table.Distinct(Table.SelectRows(#"Sorted latest first", each [tail_number] <> null and [tail_number] <> ""), {"tail_number"}),\n'),
}

def bronze_source(src):
    """A Bronze table (looked up by Name), or a CSV under lh_Bronze/Files ('Dimensions/Airports.csv').
    The dimension CSVs are read from Files because the copy job writes its tables with Delta column mapping
    (names with spaces), which the Dataflow Lakehouse connector does not list."""
    if src.endswith(".csv"):
        folder, file = src.split("/")
        return (f'  BronzeFiles = Bronze{{[Id = "Files", ItemKind = "Folder"]}}[Data],\n'
                f'  CsvFile = BronzeFiles{{[Name = "{folder}"]}}[Content]{{[Name = "{file}"]}}[Content],\n'
                f'  BronzeTable = Table.PromoteHeaders(Csv.Document(CsvFile, [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]), [PromoteAllScalars = true]),\n')
    return f'  BronzeTable = Bronze{{[Name = "{src}", ItemKind = "Table"]}}[Data],\n'

def query_block(q, bronze_table, cols, extra):
    keep = ", ".join(f'"{b}"' for b, _, _ in cols)
    ren = ", ".join(f'{{"{b}", "{s}"}}' for b, s, _ in cols)
    typ = ", ".join(f'{{"{s}", {t}}}' for _, s, t in cols)
    maps = ", ".join(f'[SourceColumnName = "{s}", DestinationColumnName = "{s}"]' for _, s, _ in cols)
    last = '#"Unique tail numbers"' if extra else '#"Set Types"'
    return f'''[DataDestinations = {{[Definition = [Kind = "Reference", QueryName = "{q}_DataDestination", IsNewTarget = true], Settings = [Kind = "Manual", AllowCreation = true, ColumnSettings = [Mappings = {{{maps}}}], DynamicSchema = false, UpdateMethod = [Kind = "Replace"], TypeSettings = [Kind = "Table"]]]}}]
shared {q} = let
  Source = Lakehouse.Contents(null),
  Workspace = Source{{[workspaceId = "{WS}"]}}[Data],
  Bronze = Workspace{{[lakehouseId = "{BRONZE}"]}}[Data],
{bronze_source(bronze_table)}  #"Kept Columns" = Table.SelectColumns(BronzeTable, {{{keep}}}),
  #"Renamed to Standard" = Table.RenameColumns(#"Kept Columns", {{{ren}}}),
  #"Set Types" = Table.TransformColumnTypes(#"Renamed to Standard", {{{typ}}}),
{extra}  Result = {last}
in
  Result;
shared {q}_DataDestination = let
  Pattern = Lakehouse.Contents([CreateNavigationProperties = false, EnableFolding = false]),
  Navigation_1 = Pattern{{[workspaceId = "{WS}"]}}[Data],
  Navigation_2 = Navigation_1{{[lakehouseId = "{SILVER}"]}}[Data],
  TableNavigation = Navigation_2{{[Id = "{q}", ItemKind = "Table"]}}?[Data]?
in
  TableNavigation;
'''

silver_mashup = (f'''[DefaultOutputDestinationSettings = [DestinationDefinition = [Kind = "Reference", QueryName = "DefaultDestination", IsNewTarget = true], UpdateMethod = [Kind = "Replace"], DestinationTypeSettings = [Kind = "Table"]], StagingDefinition = [Kind = "FastCopy"]]
section Section1;
shared DefaultDestination = Lakehouse.Contents([EnableFolding = false]){{[workspaceId = "{WS}"]}}[Data]{{[lakehouseId = "{SILVER}"]}}[Data];
''' + "".join(query_block(q, bt, cols, extra) for q, (bt, cols, extra) in QUERIES.items()))

b64 = lambda s: base64.b64encode(s.encode()).decode()

def deploy(name, mashup, queries):
    """queries: the visible query names; each has a hidden <name>_DataDestination query."""
    qmeta = {"DefaultDestination": {"queryId": str(uuid.uuid4()), "queryName": "DefaultDestination", "isHidden": True, "loadEnabled": False}}
    for q in queries:
        qmeta[q] = {"queryId": str(uuid.uuid4()), "queryName": q, "loadEnabled": False}
        qmeta[f"{q}_DataDestination"] = {"queryId": str(uuid.uuid4()), "queryName": f"{q}_DataDestination", "isHidden": True, "loadEnabled": False}
    meta = {"formatVersion": "202502", "computeEngineSettings": {"allowModernEvaluationEngine": True}, "name": name,
            "queryGroups": [], "documentLocale": "en-US", "queriesMetadata": qmeta, "connections": connections}
    definition = {"parts": [{"path": "queryMetadata.json", "payload": b64(json.dumps(meta, indent=2)), "payloadType": "InlineBase64"},
                            {"path": "mashup.pq", "payload": b64(mashup), "payloadType": "InlineBase64"}]}
    existing = {i["displayName"]: i["id"] for i in fab_api([f"workspaces/{WS}/items?type=Dataflow"])["text"].get("value", [])}
    p = os.path.join(tmp, f"{name}.json")
    if name in existing:
        json.dump({"definition": definition}, open(p, "w"))
        r = fab_api(["-X", "post", f"workspaces/{WS}/dataflows/{existing[name]}/updateDefinition", "-i", p])
        print(name, existing[name], "updated", r["status_code"])
    else:
        json.dump({"displayName": name, "definition": definition}, open(p, "w"))
        r = fab_api(["-X", "post", f"workspaces/{WS}/dataflows", "-i", p])
        print(name, r["text"].get("id") if isinstance(r["text"], dict) else r["text"], "created", r["status_code"])

if which in ("both", "aircraft"):
    t = open(os.path.join(here, "dataflows", "df_Aircraft_CSV_to_Table.template.pq"), encoding="utf-8").read()
    deploy("df_Aircraft_CSV_to_Table", t.replace("{WS}", WS).replace("{BRONZE}", BRONZE), ["T_F41SCHEDULE_B43 csv"])
if which in ("both", "silver"):
    os.makedirs(os.path.join(here, "dataflows"), exist_ok=True)
    open(os.path.join(here, "dataflows", "df_Silver_Dimensions.pq"), "w", encoding="utf-8").write(silver_mashup)
    deploy("df_Silver_Dimensions", silver_mashup, list(QUERIES))
