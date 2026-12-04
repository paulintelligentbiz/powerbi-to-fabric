# Power BI to Fabric – Presentation Instructions

Step-by-step commands for the conference demo. Each step has a **step number** and a **command name**; say or run the command by that name (for example, *"run 04 Load Bronze"*).

The demo takes the local-files Power BI project in this repo (`PowerBI-Files/PowerBI-Project/Airline Performance-local files.*`) and rebuilds it as an enterprise Fabric solution: medallion lakehouses, Fabric transformations, a Direct Lake semantic model and a new report.

## Conventions

| Item | Value |
|---|---|
| Presentation workspace | **PBI 2 Fabric START** – reset to step 00 before the talk; every object is created here live |
| Reference workspace | **PBI 2 Fabric FINISH** – the completed solution (all steps run), kept as the fallback to switch to if a live step stalls |
| Source workspace (reference only) | `11e3f539-ae96-4aa3-9a09-c231bc9a3c57` (Power BI Workshop) |
| Source lakehouse (shortcut target) | `e691b2ce-0831-4cf4-91af-8955fb84eabb` in the source workspace |
| Transformation reference | The Power Query logic in `PowerBI-Files/PowerBI-Project/Airline Performance-local files.SemanticModel/definition` (`expressions.tmdl` and each table's partition), which matches the Power BI Workshop solution (`Airline Performance_solution_ex08_1`) and `Solution/Documents/AirlinePerformance_dataflow.m` |
| Semantic model reference | The same local-files semantic model: table names, column names, data types, relationships, hierarchies, measures and the `Time Series` calculation group |

**Naming by layer**

| Layer | Lakehouse | Table and column names |
|---|---|---|
| Bronze | `lh_Bronze` | Raw: as delivered by the source files |
| Silver | `lh_Silver` | Lakehouse standard: `snake_case`, singular nouns, `_code` / `_name` / `_minutes` suffixes, e.g. `airline_performance.dep_delay_minutes` |
| Gold | `lh_Gold` | Identical to the semantic model, e.g. table `Airline Performance`, column `Dep Delay` (enable Delta column mapping so names can contain spaces) |

> Gold **table** names use underscores for spaces (`Airline_Performance`, `Flight_Date`, …) because lakehouse table names can't safely contain spaces. The semantic model maps them back to the model names in step 07. Gold **column** names keep their spaces exactly.

**Every step ends with a check.** Don't start the next step until the "Done when" list passes.

**Repo branches** (`paulintelligentbiz/powerbi-to-fabric`)

| Branch | Contents | Use |
|---|---|---|
| `Start` | Only `PowerBI-Files/Airline Performance-local files.pbix` | The starting point shown to the audience: a Power BI file on local CSVs |
| `Finish` | Everything: the local-files PBIP and PBIX, the `Fabric/` scripts, the enterprise PBIP, these instructions and the run sheet | The finished solution; run the demo from a clone of this branch |
| `main` | Same as `Finish` | Ongoing work |

**Workspace Git integration** (Workspace settings → Git integration, through the GitHub connection *GitHub powerbi-to-fabric*)

| Workspace | Branch | Git folder | Notes |
|---|---|---|---|
| PBI 2 Fabric START | `Start` | `/` (root) | Empty at step 00. **Don't commit from START**: it would add Fabric item folders to the `Start` branch, which should hold only the PBIX. After 00 Restart, Source control shows nothing to commit. |
| PBI 2 Fabric FINISH | `Finish` | `/Fabric-Workspace` | Fabric's own copy of all 10 items (3 lakehouses, copy job, 2 dataflows, 2 notebooks, model, report). Commit from the workspace's **Source control** pane after changing an item. The hand-written sources stay in `Fabric/` and `PowerBI-Files/`. |

[Presentation-RunSheet.xlsx](Presentation-RunSheet.xlsx) lists every step with its measured run time and a status column. Show it on the second monitor.

## Before you start: accounts and sign-in

| Tool | Account |
|---|---|
| Fabric / Power BI service and Fabric CLI (`fab`) | `paul@intelligentbiz.net` |
| GitHub (`paulintelligentbiz/powerbi-to-fabric`) | IntelligentBiz GitHub identity; this repo commits as `Paul Turley <paul@intelligentbiz.net>` (set in the repo's local git config) |

### Sign the Fabric CLI in to the IntelligentBiz account

The Fabric CLI uses Windows' built-in sign-in (WAM), not a browser tab. If Windows already knows another work account, `fab auth login` picks that account **silently** and never shows a prompt. Always sign out first:

```powershell
fab auth logout
```

```powershell
fab auth login
```

1. At *How would you like to authenticate Fabric CLI?*, press **Enter** to accept **Interactive with a web browser**.
2. A Windows **Sign in to your account / Pick an account** dialog opens. It often opens **behind** other windows, so check the taskbar.
3. Choose **Use another account** (or `paul@intelligentbiz.net` if listed) and sign in.

Check the result before step 00:

```powershell
fab auth status
```

```powershell
fab ls
```

**Signed in correctly when:** `fab ls` lists **PBI 2 Fabric START**, **PBI 2 Fabric FINISH** and the Power BI Workshop workspace. If it instead lists other clients' workspaces (e.g. ShopGoodwill, Sales BI), the CLI is still on another identity: run the logout/login again.

Signing in replaces the CLI's previous sign-in. Sign back in to that identity afterwards if you need it for other work.

### Run book: every step from the command line

Every step runs from **Git Bash** in the repo root (a clone of the `Finish` branch) with [Fabric/run_steps.py](Fabric/run_steps.py). No step needs the Fabric editor.

- `FABRIC_WORKSPACE` picks the target workspace by name; the default is **PBI 2 Fabric START**. Workspace, lakehouse and SQL endpoint ids are looked up by name every time, so the scripts work in either workspace and after 00 Restart.
- Start every Git Bash session with `export MSYS_NO_PATHCONV=1`. Without it, Git Bash rewrites `fab` paths that start with `/`.
- Each task's run time is appended to `Fabric/timings/<workspace>.jsonl`, the source for the run sheet.

```bash
export MSYS_NO_PATHCONV=1
export FABRIC_WORKSPACE="PBI 2 Fabric START"

python -I Fabric/run_steps.py 00          # 00 Restart: lists the items and local PBIP files it would delete, deletes nothing
python -I Fabric/run_steps.py 00 --yes    # 00 Restart: empties PowerBI-Files/PowerBI-Project, deletes every workspace item (permanent)
python -I Fabric/run_steps.py 01          # 01 Create Power BI project: checks the .pbip you saved from Power BI Desktop
python -I Fabric/run_steps.py 02          # 02 Create lakehouses
python -I Fabric/run_steps.py 03          # 03 Create shortcuts
python -I Fabric/run_steps.py 04          # 04 Load Bronze: copy job + aircraft dataflow (deploy, run, wait)
python -I Fabric/run_steps.py 05          # 05 Transform Silver: dimensions dataflow + Silver notebook, prints checks
python -I Fabric/run_steps.py 06          # 06 Transform Gold: Gold notebook, prints orphan-key checks
python -I Fabric/run_steps.py 07          # 07 Create model: build TMDL, deploy, sync endpoint, refresh, DAX checks
python -I Fabric/run_steps.py 08          # 08 Create report: deploy bound to the model, render all pages
```

Rebuild the FINISH workspace the same way (it starts empty, or run `00 --yes` first):

```bash
FABRIC_WORKSPACE="PBI 2 Fabric FINISH" python -I Fabric/run_steps.py all
```

What each step calls, if you want to run a piece by hand:

| Step | Scripts / commands |
|---|---|
| 00 | Deletes the content of `PowerBI-Files/PowerBI-Project`; `fab api -X delete workspaces/<id>/items/<id>` for every item: reports, models, notebooks, dataflows, copy jobs, then lakehouses |
| 01 | Power BI Desktop: **File → Save as** the PBIX to `PowerBI-Files/PowerBI-Project/Airline Performance-local files.pbip`; `run_steps.py 01` checks the files are there |
| 02 | `fab mkdir "<workspace>.Workspace/lh_Bronze.Lakehouse"` (and `lh_Silver`, `lh_Gold`) |
| 03 | `fab ln "<workspace>.Workspace/lh_Bronze.Lakehouse/Files/<folder>.Shortcut" --type oneLake --target "/Power BI Workshop.Workspace/lh_AirlinePerformance.Lakehouse/Files/<folder>"` for `AirlinePerformance_Archive`, `Dimensions`, `Aircraft`, `Birdstrike` |
| 04 | `deploy_copyjob.py <tmp>` (creates, runs, waits); `deploy_dataflows.py <tmp> aircraft`, then run the dataflow |
| 05 | `deploy_dataflows.py <tmp> silver`, then run the dataflow; `deploy_notebook.py Fabric/notebooks/nb_Silver_AirlinePerformance.py <tmp>`; `fab job run "<workspace>.Workspace/nb_Silver_AirlinePerformance.Notebook"` |
| 06 | `deploy_notebook.py Fabric/notebooks/nb_Gold_Dimensional_Model.py <tmp>`; `fab job run "<workspace>.Workspace/nb_Gold_Dimensional_Model.Notebook"` |
| 07 | `build_enterprise_model.py` (writes the PBIP's Direct Lake TMDL for the target workspace's `lh_Gold`); `deploy_enterprise.py <tmp> model` |
| 08 | `deploy_enterprise.py <tmp> report` |

**Run a dataflow.** `fab job run` doesn't start dataflows or copy jobs, so call the jobs API and poll it:

```bash
W="$FABRIC_WORKSPACE.Workspace"; WS=$(fab get "$W" -q id | tr -d '"')
ID=$(fab get "$W/df_Silver_Dimensions.Dataflow" -q id | tr -d '"')
fab api -X post "workspaces/$WS/items/$ID/jobs/instances?jobType=Refresh"
fab api "workspaces/$WS/items/$ID/jobs/instances"     # value[0].status: InProgress → Completed / Failed
```

> **Dataflow connection: no setup on a rerun.** Both dataflows read and write lakehouses through one **shareable cloud connection** of type Lakehouse (OAuth, `paul@intelligentbiz.net`, id `89e97687-3054-4167-9274-6cb8f96c0dbe`, shown as *lh_Airplanes_and_Animals* under **Settings → Manage connections and gateways**). The connection belongs to the tenant, not the workspace, so 00 Restart doesn't delete it. `deploy_dataflows.py` binds it in each dataflow's `queryMetadata.json`. The binding uses this format; a bare connection id is rejected:
> `{"path":"Lakehouse","kind":"Lakehouse","connectionId":"{\"ClusterId\":\"cef13e5c-…\",\"DatasourceId\":\"89e97687-…\"}"}`
> If that connection is ever deleted or its OAuth credential expires, a run fails with *"Credentials are required to connect to the Lakehouse source"*. To fix it, edit the connection's credentials in **Manage connections and gateways**. If the connection was deleted, open one dataflow in the editor, sign in to a new Lakehouse connection, save, and put the new `DatasourceId` in `CONNECTION_ID` in [Fabric/deploy_dataflows.py](Fabric/deploy_dataflows.py).

> **Don't save the script-built dataflows in the editor.** Saving in the editor can silently drop a data destination. The run then succeeds, but no table is written. If you edit one in the editor, run `deploy_dataflows.py` again afterwards.

---

## 00 Restart

**Command:** `00 Restart`
**Goal:** Return the **PBI 2 Fabric START** workspace to empty, and empty the local project folder, so the demo can run from the top. Never run it against **PBI 2 Fabric FINISH**.

1. Delete the content of `PowerBI-Files/PowerBI-Project` in your clone (the local-files `.pbip` and its `.Report` and `.SemanticModel` folders). Step 01 creates them again. Close the project in Power BI Desktop first. On the `Finish` branch the files are tracked, so `git status` shows them as deleted until step 01 saves them again; `git restore PowerBI-Files/PowerBI-Project` brings back the committed copy.
2. List every item in the **PBI 2 Fabric START** workspace (`run_steps.py 00` without `--yes`).
3. Show the list and confirm before deleting anything. Deletion is permanent.
4. Delete the items in dependency order so nothing is blocked by a dependent item:
   1. Reports (including *Airline Performance Trip Planner*)
   2. Semantic models (including *Airline Performance-enterprise*)
   3. Notebooks, dataflows, copy jobs and pipelines
   4. Lakehouses (`lh_Gold`, `lh_Silver`, `lh_Bronze`) and their SQL analytics endpoints
   5. The dataflow staging items Fabric creates automatically (`StagingLakehouseForDataflows_*`, `StagingWarehouseForDataflows_*`)
5. Leave the workspace itself, its capacity assignment and its role assignments in place.
6. Don't touch the source workspace, **PBI 2 Fabric FINISH**, or anything outside **PBI 2 Fabric START**.

**Done when:** the workspace lists no items and `PowerBI-Files/PowerBI-Project` is empty.

---

## 01 Create Power BI project

**Command:** `01 Create Power BI project`
**Goal:** Save the local-files report as a Power BI project (PBIP), the source for the Fabric model and report.

1. Open `PowerBI-Files/Airline Performance-local files.pbix` in Power BI Desktop.
2. Choose **File → Save as**, set **Save as type** to **Power BI project files (*.pbip)**, and save it as `PowerBI-Files/PowerBI-Project/Airline Performance-local files.pbip`. Desktop writes the `.pbip` with the `Airline Performance-local files.Report` and `.SemanticModel` folders next to it. Step 07 builds the Direct Lake model from this TMDL, and step 08 builds the report from this report definition.
3. Run `run_steps.py 01`. It lists the project files, or stops with these instructions if the `.pbip` isn't there.

**Done when:** `PowerBI-Files/PowerBI-Project` holds the `.pbip` and its `.Report` and `.SemanticModel` folders.

---

## 02 Create lakehouses

**Command:** `02 Create lakehouses`
**Goal:** Create the three medallion lakehouses.

| Lakehouse | Purpose |
|---|---|
| `lh_Bronze` | Raw files (shortcuts) and raw tables loaded as-is |
| `lh_Silver` | Cleaned, typed, conformed tables with standard lakehouse names |
| `lh_Gold` | Dimensional (star) schema with semantic-model names, read by Direct Lake |

**Done when:** all three lakehouses and their SQL analytics endpoints exist in the workspace.

---

## 03 Create shortcuts

**Command:** `03 Create shortcuts`
**Goal:** Point `lh_Bronze/Files` at the workshop source data without copying it.

1. Open the source lakehouse: <https://app.powerbi.com/groups/11e3f539-ae96-4aa3-9a09-c231bc9a3c57/lakehouses/e691b2ce-0831-4cf4-91af-8955fb84eabb>
2. List **every folder** under its `Files` section.
3. In `lh_Bronze`, create one OneLake shortcut under `Files/` for each of those folders, using the same folder name. Expected folders include:
   - `AirlinePerformance_Archive` – monthly flight CSVs (`ontime_td_YYYYMM.csv`, Jan 2024 – Dec 2025)
   - The dimension CSVs: `Airports.csv`, `Carriers.csv`, `CancellationCodes.csv`
   - The aircraft CSV used by `df_Aircraft_CSV_to_Table`
   Create a shortcut for any other folder found too, so Bronze mirrors the source exactly.

**Done when:** every source folder appears under `lh_Bronze/Files` and its files can be previewed.

---

## 04 Load Bronze

**Command:** `04 Load Bronze`
**Goal:** Land the shortcut files as raw Delta tables in `lh_Bronze/Tables`.

### Copy job: `CopyJob_AirlinePerformance_CSVs_to_Lakehouse`

Model it on the existing copy job in the source workspace: [CopyJob_AirlinePerformance_CSVs_to_Lakehouse](https://app.powerbi.com/groups/11e3f539-ae96-4aa3-9a09-c231bc9a3c57/copyjobs/c3660e26-a210-4904-b3ff-44c9e9cb6bf4?experience=fabric-developer&selectedPath=Files). Create a new copy job with the same name in **PBI 2 Fabric START** with these settings:

| Setting | Value |
|---|---|
| Source | `lh_Bronze` → `Files` (the shortcut folders from step 03) |
| Files | The flight CSVs in `AirlinePerformance_Archive`, plus `Airports.csv`, `Carriers.csv` and `CancellationCodes.csv` |
| Format | Delimited text, comma, header row, UTF-8 |
| Destination | `lh_Bronze` → `Tables` |
| Destination tables | `airline_performance` (all flight files appended), `airports`, `carriers`, `cancellation_codes` |
| Mode | Full copy (overwrite) so the demo can be rerun |
| Schema | Keep the source column names and load as text; typing happens in Silver |

### Dataflow Gen2: `df_Aircraft_CSV_to_Table`

| Setting | Value |
|---|---|
| Source | `lh_Bronze/Files/Aircraft/T_F41SCHEDULE_B43.csv` (shortcut) |
| Steps | Same as the reference dataflow in the source workspace: read CSV (17 columns) → promote headers → set types → rename to title case (`TAIL_NUMBER` → `Tail Number`, …) → `Acquisition Date` as date |
| Destination | `lh_Bronze` → `Tables` → `aircraft` (replace, manual mapping of all 17 columns) |
| Definition | [Fabric/dataflows/df_Aircraft_CSV_to_Table.template.pq](Fabric/dataflows/df_Aircraft_CSV_to_Table.template.pq); deploy with `python -I Fabric/deploy_dataflows.py <tmp folder> aircraft` |

The copy job definition is [Fabric/copyjobs/CopyJob_AirlinePerformance_CSVs_to_Lakehouse.template.json](Fabric/copyjobs/CopyJob_AirlinePerformance_CSVs_to_Lakehouse.template.json). `python -I Fabric/deploy_copyjob.py <tmp folder>` creates or updates the copy job, runs it and waits for it to finish (measured: about 2 minutes for the 24 monthly files, 15.3M rows).

Run both, then refresh the `lh_Bronze` SQL analytics endpoint.

**Done when:**
- `lh_Bronze/Tables` contains `airline_performance`, `airports`, `carriers`, `cancellation_codes` and `aircraft`.
- `airline_performance` row count equals the total row count of the source flight CSVs.

---

## 05 Transform Silver

**Command:** `05 Transform Silver`
**Goal:** Clean, type and conform every Bronze table into `lh_Silver`, re-implementing the local model's Power Query logic in Fabric.

- **One Dataflow Gen2, `df_Silver_Dimensions`**, for all tables except Airline Performance. It has one query per Silver table (`airports`, `carriers`, `cancellation_reasons`, `aircraft`), and each query has its own `lh_Silver` destination (replace, manual column mapping). Generated by [Fabric/deploy_dataflows.py](Fabric/deploy_dataflows.py), which also writes the M to [Fabric/dataflows/df_Silver_Dimensions.pq](Fabric/dataflows/df_Silver_Dimensions.pq); deploy with `python -I Fabric/deploy_dataflows.py <tmp folder> silver`.
- A **notebook** (`nb_Silver_AirlinePerformance`, PySpark) for Airline Performance. Source: [Fabric/notebooks/nb_Silver_AirlinePerformance.py](Fabric/notebooks/nb_Silver_AirlinePerformance.py); deploy with `python -I Fabric/deploy_notebook.py <notebook .py> <tmp folder>` (target: `FABRIC_WORKSPACE`).
- The flight date table is generated in Silver.
- Every table: explicit data types, `snake_case` table and column names, overwrite on each run.

> **Dimension sources are the Bronze CSV files, not the copy-job tables.** The copy job writes `airports`, `carriers` and `cancellation_codes` with Delta **column mapping** because their source headers contain spaces. The Dataflow Lakehouse connector doesn't list column-mapped tables, so a lookup by table fails with *"The key didn't match any rows in the table"*. The `airports`, `carriers` and `cancellation_reasons` queries therefore read `lh_Bronze/Files/Dimensions/*.csv` (the same files the copy job loads). `aircraft` reads the Bronze `aircraft` table, which `df_Aircraft_CSV_to_Table` writes without column mapping.
>
> The connection needs no setup; see *Dataflow connection* in the run book above.

### `airports` (query in `df_Silver_Dimensions`)

Reference: the `Airports` query in `expressions.tmdl`.

| Bronze column | Silver column | Type |
|---|---|---|
| Airport Code | `airport_code` | string |
| Airport | `airport_name` | string |
| City | `city` | string |
| State | `state` | string |
| Latitude | `latitude` | double |
| Longitude | `longitude` | double |
| Hub Size | `hub_size` | string |
| Metro Area | `metro_area` | string |

One table only. The Origin and Destination roles are created in Gold (step 06), not here.

### `carriers` (query in `df_Silver_Dimensions`)

Reference: the `Airline Carriers` partition. Put the key column first.

| Bronze column | Silver column | Type |
|---|---|---|
| Carrier Code | `carrier_code` | string |
| Carrier Name | `carrier_name` | string |

### `cancellation_reasons` (query in `df_Silver_Dimensions`)

Reference: the `Cancellation Reason` partition. Keep only code and reason; drop `Description`.

| Bronze column | Silver column | Type |
|---|---|---|
| Cancellation Code | `cancellation_code` | string |
| Cancellation Reason | `cancellation_reason` | string |

### `aircraft` (query in `df_Silver_Dimensions`)

Source: Bronze `aircraft`, loaded by `df_Aircraft_CSV_to_Table` from `Aircraft/T_F41SCHEDULE_B43.csv` (that dataflow already types and title-cases the 17 columns). Rename to `snake_case` and type:

| Bronze column | Silver column | Type |
|---|---|---|
| As of Year | `as_of_year` | int |
| Carrier Code | `carrier_code` | string |
| Carrier Name | `carrier_name` | string |
| Manufacture Year | `manufacture_year` | int |
| Unique Carrier Name | `unique_carrier_name` | string |
| Serial Number | `serial_number` | string |
| Tail Number | `tail_number` | string |
| Aircraft Status | `aircraft_status` | string |
| Operation Status | `operation_status` | string |
| Number of Seats | `number_of_seats` | int |
| Manufacturer | `manufacturer` | string |
| Aircraft Type | `aircraft_type` | int |
| Model | `model` | string |
| Capacity in Pounds | `capacity_lbs` | int |
| Acquisition Date | `acquisition_date` | date |
| AirlineID | `airline_id` | int |
| Unique Carrier Code | `unique_carrier_code` | string |

Remove blank tail numbers and keep one row per tail number (latest `as_of_year`), so `tail_number` is a unique key.

### `airline_performance` (notebook `nb_Silver_AirlinePerformance`)

Reproduce the `Airline Performance` partition logic exactly:

1. Read `lh_Bronze.airline_performance`.
2. **Flight date:** the source value is `yyyyMMdd` → cast to `date` (`flight_date`).
3. **Time columns:** `Scheduled Dep Time`, `Actual Dep Time`, `Scheduled Arr Time`, `Actual Arr Time`, `Wheels Off Time`, `Wheels On Time`:
   1. Null or empty stays null.
   2. Replace `2400` with `0000` (fix midnight).
   3. Left-pad to 4 characters with `0` (e.g. `5` → `0005`, `930` → `0930`).
   4. Convert `HHmm` to a timestamp on the Power BI base date `1899-12-30`. This matches the `dateTime` type these columns have in the model.
4. **Integers:** `Flight Num`, `Scheduled Elapse Time`, `Gate to Gate Time`, `Dep Delay`, `Arr Delay`, `Elapsed Time`, `Taxi Out`, `Taxi In`, `Air Time`, `Carrier Delay`, `Weather Delay`, `NAS Delay`, `Security Delay`, `Late Arriving Delay` → `int`.
5. **Text:** `Carrier`, `Origin`, `Dest`, `Tail Num`, `Cancellation Code` → string. Keep empty `Cancellation Code` as null.
6. **Derived columns** (were DAX calculated columns in the local model; Direct Lake can't use calculated columns, so they are materialized here):
   - `time_of_day_order` = `floor(hour(scheduled_dep_time) / 6)` → 0 Night, 1 Morning, 2 Afternoon, 3 Evening
   - `time_of_day` = `Night` (< 6), `Morning` (< 12), `Afternoon` (< 18), else `Evening`, based on the scheduled departure hour
7. Don't carry over `Flight Date Time`. It only existed for the incremental refresh policy, which has been removed, and no report visual uses it.
8. Rename to Silver names and write `lh_Silver.airline_performance` (overwrite, partitioned by `flight_date` month if the volume warrants it).

| Source column | Silver column | Type |
|---|---|---|
| Carrier | `carrier_code` | string |
| Flight Num | `flight_number` | int |
| Origin | `origin_airport_code` | string |
| Dest | `destination_airport_code` | string |
| Flight Date | `flight_date` | date |
| Scheduled Dep Time | `scheduled_dep_time` | timestamp |
| Actual Dep Time | `actual_dep_time` | timestamp |
| Scheduled Arr Time | `scheduled_arr_time` | timestamp |
| Actual Arr Time | `actual_arr_time` | timestamp |
| Scheduled Elapse Time | `scheduled_elapsed_minutes` | int |
| Gate to Gate Time | `gate_to_gate_minutes` | int |
| Dep Delay | `dep_delay_minutes` | int |
| Arr Delay | `arr_delay_minutes` | int |
| Elapsed Time | `elapsed_minutes` | int |
| Wheels Off Time | `wheels_off_time` | timestamp |
| Wheels On Time | `wheels_on_time` | timestamp |
| Tail Num | `tail_number` | string |
| Taxi Out | `taxi_out_minutes` | int |
| Taxi In | `taxi_in_minutes` | int |
| Air Time | `air_minutes` | int |
| Cancellation Code | `cancellation_code` | string |
| Carrier Delay | `carrier_delay_minutes` | int |
| Weather Delay | `weather_delay_minutes` | int |
| NAS Delay | `nas_delay_minutes` | int |
| Security Delay | `security_delay_minutes` | int |
| Late Arriving Delay | `late_arriving_delay_minutes` | int |
| *(derived)* | `time_of_day` | string |
| *(derived)* | `time_of_day_order` | int |

### `flight_date` (generated in the same notebook)

Reference: the `Flight Date` partition, plus the `Month short` DAX column (materialized here). Generate one row per day from the first to the last day covered by the data: **2024-01-01 to 2025-12-31**, the local model's `StartDate` and `EndDate`.

| Silver column | Rule | Type |
|---|---|---|
| `flight_date` | The day | date |
| `year` | Year | int |
| `month` | Month number 1–12 | int |
| `month_name` | Full month name (`January`) | string |
| `month_short` | 3-letter month (`Jan`) | string |
| `day_of_week` | Sunday = 0 … Saturday = 6 (Power Query `Date.DayOfWeek` default) | int |
| `day_name` | Full day name (`Monday`) | string |
| `day_type` | `Weekend` for Saturday and Sunday, else `Weekday` | string |

**Done when:**
- `lh_Silver` contains `airline_performance`, `flight_date`, `airports`, `carriers`, `cancellation_reasons` and `aircraft`.
- Spot check: no time value is `24:00`; every `flight_date` in `airline_performance` exists in `flight_date`; `time_of_day` has exactly four values.

---

## 06 Transform Gold

**Command:** `06 Transform Gold`
**Goal:** Build the dimensional (star) schema in `lh_Gold` with **exactly** the semantic model's table and column names.

Use notebooks (PySpark), one per Gold table (`nb_Gold_<table>`) or one orchestrating notebook. Each Gold table is a one-for-one projection of a Silver table, renamed to model names. Enable Delta column mapping (`delta.columnMapping.mode = name`) so column names can contain spaces.

### Role-playing dimensions

`lh_Silver.airports` becomes **two** Gold tables:

| Gold table | Column renames from Silver `airports` |
|---|---|
| `Origin Airport` | `airport_code` → `Origin Airport Code`, `airport_name` → `Origin Airport` |
| `Destination Airport` | `airport_code` → `Destination Airport Code`, `airport_name` → `Destination Airport` |

In both tables the remaining columns become `City`, `State`, `Latitude`, `Longitude`, `Hub Size` and `Metro Area`.

### Gold tables

| Gold table | From Silver | Columns (model names) |
|---|---|---|
| `Airline Performance` (fact) | `airline_performance` | `Carrier`, `Flight Num`, `Origin`, `Dest`, `Flight Date`, `Scheduled Dep Time`, `Actual Dep Time`, `Scheduled Arr Time`, `Actual Arr Time`, `Scheduled Elapse Time`, `Gate to Gate Time`, `Dep Delay`, `Arr Delay`, `Elapsed Time`, `Wheels Off Time`, `Wheels On Time`, `Tail Num`, `Taxi Out`, `Taxi In`, `Air Time`, `Cancellation Code`, `Carrier Delay`, `Weather Delay`, `NAS Delay`, `Security Delay`, `Late Arriving Delay`, `Time of Day`, `Time of Day Order` |
| `Flight Date` | `flight_date` | `Flight Date`, `Year`, `Month`, `Month name`, `Month short`, `Day of week`, `Day name`, `Day Type` |
| `Airline Carriers` | `carriers` | `Carrier Code`, `Carrier Name` |
| `Cancellation Reason` | `cancellation_reasons` | `Cancellation Code`, `Cancellation Reason` |
| `Origin Airport` | `airports` | see above |
| `Destination Airport` | `airports` | see above |
| `Aircraft` | `aircraft` | `Tail Number`, `Manufacturer`, `Model`, `Year Built`, `Seats`, `Capacity (lbs)`, `Operator`, `Carrier Code`, `Ownership`, `Operating Status`, `Acquisition Date`, `Inventory Year`. One row per tail number (latest inventory year, then latest acquisition date). |
| `Delay Cause` | *(generated)* | `Delay Cause`, `Sort Order`: Carrier 1, Weather 2, NAS 3, Security 4, Late Aircraft 5. A `DATATABLE` calculated table in the local model; a physical Gold table here, because Direct Lake reads tables from the lakehouse. |
| `_Measures` | *(generated)* | One row, one column `Column1` (int, value 1). It is the home table for the model's measures, as in the local model. |

`Flight Date` in the fact and dimension is a `date` type. Keep the exact capitalization shown, e.g. `Month name` and `Day of week` are lower case after the first word.

**Done when:**
- `lh_Gold` has the 9 tables above.
- Every fact key matches its dimension: `Carrier` → `Carrier Code`, `Origin` → `Origin Airport Code`, `Dest` → `Destination Airport Code`, `Flight Date` → `Flight Date`, `Cancellation Code` → `Cancellation Code`, `Tail Num` → `Tail Number`.
- Report any keys that don't match: unmatched carriers, airports, cancellation codes or tail numbers.

---

## 07 Create model

**Command:** `07 Create model`
**Goal:** A Direct Lake semantic model on `lh_Gold` with the same features as the local-files model in this repo.

**Name:** `Airline Performance-enterprise`
**Storage mode:** Direct Lake on `lh_Gold` (all tables)

Start from the local model's TMDL (`PowerBI-Files/PowerBI-Project/Airline Performance-local files.SemanticModel/definition`) and change only what Direct Lake requires:

| Feature | Local-files model | Enterprise model |
|---|---|---|
| Table partitions | Import, Power Query (M) | Direct Lake entity partitions on the `lh_Gold` tables |
| Parameters and helper queries (`DataFilePath`, `StartDate`, `EndDate`, `Sample file`, `Transform file`, `Airports`, …) | Present | Removed (not used by Direct Lake) |
| `Time of Day`, `Time of Day Order`, `Month short` | DAX calculated columns | Physical Gold columns; keep the sort-by settings |
| `Flight Date Time` | Column | Removed (see step 05) |
| `Delay Cause` | Calculated table (`DATATABLE`) | Direct Lake entity on Gold `Delay_Cause` |

The model's features match the local-files model exactly, and both match the model behind the original *Airline Performance_solution_ex08_5_Dream_Report* (Power BI Workshop workspace), except that model's system-managed automatic aggregation table.

Keep these the same as the local model:
- **Relationships:** fact → `Airline Carriers`, `Cancellation Reason`, `Destination Airport`, `Origin Airport` and `Flight Date`, all many-to-one with single-direction filtering; fact `Tail Num` → `Aircraft[Tail Number]`, many-to-one with **both-direction** filtering.
- **Date table:** `Flight Date` marked as a date table on `Flight Date`, with `Month name` and `Month short` sorted by `Month`, and `Day name` sorted by `Day of week`.
- **Hierarchies:** `Flight Date Hierarchy` (Year › Month short › Flight Date); for both airport tables, the State hierarchy (State › City › Airport) and the Metro Area hierarchy (State › Metro Area › Airport).
- **Data categories:** City, StateOrProvince, Latitude and Longitude on both airport tables.
- **Hidden columns:** the same columns hidden as in the local model (fact keys, the minute columns, `Column1`, `Time of Day Order`).
- **Measures:** all 48 `_Measures` measures, copied verbatim with their format strings and display folders. The report adds 10 report-level measures of its own (`reportExtensions.json`: the nine `Aircraft …` text measures and `Selected Date Range`).
- **Calculation group:** `Time Series` and its items Current, MTD, Previous Day, Change from Previous Day, 7-Day Average, Prior Month, PM % Change, Prior Year and PY % Change.
- **Model settings:** `discourageImplicitMeasures`.

[Fabric/build_enterprise_model.py](Fabric/build_enterprise_model.py) makes exactly these changes. It writes the result to the PBIP in `PowerBI-Files/Airline Performance-enterprise/` and points `DatabaseQuery` at the current `lh_Gold` SQL endpoint. [Fabric/deploy_enterprise.py](Fabric/deploy_enterprise.py) then imports the model with `fab import`.

Then:
1. Sync the `lh_Gold` SQL analytics endpoint (`refreshMetadata`), then refresh (frame) the model. If you refresh before the endpoint has synced the new Gold tables, it fails with *"We cannot access the source Delta table 'Airline_Performance'"*. `deploy_enterprise.py` syncs first, then refreshes and runs the DAX checks.
2. **Endorse the model as Certified.** This needs the tenant's certification setting enabled and the presenter to be in the certifiers group. If it isn't allowed, endorse it as Promoted and say so.

**Done when:**
- The model opens with 10 tables (the 9 Gold tables plus `Time Series`), 6 relationships and 48 measures.
- `Flights` matches the Gold fact row count.
- The model shows the Certified badge.

---

## 08 Create report

**Command:** `08 Create report`
**Goal:** Add the enterprise solution to this repo as a Power BI project: the model definition plus a new report.

Create this folder structure in the repo:

```
PowerBI-Files/
  Airline Performance-enterprise/
    Airline Performance-enterprise.pbip
    Airline Performance-enterprise.SemanticModel/      ← TMDL definition of the step 07 model
    Airline Performance Trip Planner.Report/           ← the new report
```

1. **Semantic model definition:** the TMDL written by `build_enterprise_model.py` in step 07 (the same definition that was deployed), in `Airline Performance-enterprise.SemanticModel`. Set its `.platform` `displayName` to `Airline Performance-enterprise`.
2. **Report:** `Airline Performance Trip Planner.Report`
   - `.platform` `displayName`: `Airline Performance Trip Planner`
   - `definition.pbir` references the model by path: `../Airline Performance-enterprise.SemanticModel`
   - Copy the local-files report definition (`Airline Performance-local files.Report/definition` and `StaticResources`) unchanged. That definition is the original *Airline Performance_solution_ex08_5_Dream_Report* (`C:\Power BI Workshop\Solution Files`): 12 pages (Origin & Dest Performance, Delay Overview, On-Time Performance, Delays, Delay Causes, Cancellations, Taxi Times, plus the hidden Airline Details, Airline Tooltip, Origin Airport Details, Origin Airport Tooltip and Aircraft Tooltip), 153 visuals, the dark theme, the report-level filter, the report-level measures and the AppSource Sankey visual. `build_enterprise_model.py` copies it; only the report name and the model reference change.
   - The *Origin & Dest Performance* page uses **Azure Maps**, which must be enabled in the tenant admin settings (and in Desktop's options) to render.
3. `Airline Performance-enterprise.pbip` points at the report folder.
4. Publish the report to the workspace. `deploy_enterprise.py` imports a temp copy whose `definition.pbir` uses `byConnection` (`semanticmodelid=<deployed model id>`), because the service can't resolve a `byPath` reference. The repo copy keeps `byPath`. The script then exports the report to PDF, which renders every page in the service.
5. Optionally open the `.pbip` in Power BI Desktop to show the project files against the Direct Lake model.
6. Commit the new folder. Don't commit `.pbi/localSettings.json` or `cache.abf`; the root `.gitignore` already excludes them.

**Done when:**
- The project opens in Power BI Desktop.
- *Airline Performance Trip Planner* shows data on every page.
- The folder is committed to the repo.
