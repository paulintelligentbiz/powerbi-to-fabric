"""Build Presentation-RunSheet.xlsx: every demo step, its tasks and how long each takes to run.

Meant for a second monitor during the talk. Durations (seconds, blue = input) come from the timing logs that
Fabric/run_steps.py writes (Fabric/timings/<workspace>.jsonl): for each task, the latest run in any workspace.
Tasks that have never been timed keep the estimate below and are marked "Estimate".
Usage: python build_runsheet.py [output .xlsx]
"""
import glob, json, os, sys
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "Presentation-RunSheet.xlsx")

STEPS = [  # step, command, goal, done when
    ("00", "Restart", "Empty PBI 2 Fabric START (never FINISH) and the local PBIP folder", "Workspace lists no items; PowerBI-Project empty"),
    ("01", "Create Power BI project", "Save the PBIX as a PBIP in PowerBI-Files/PowerBI-Project", ".pbip + .Report + .SemanticModel folders"),
    ("02", "Create lakehouses", "lh_Bronze, lh_Silver, lh_Gold", "3 lakehouses + SQL endpoints"),
    ("03", "Create shortcuts", "Bronze Files → workshop source lakehouse", "4 shortcuts preview files"),
    ("04", "Load Bronze", "Raw CSVs → Bronze Delta tables", "5 Bronze tables; 15,284,144 flight rows"),
    ("05", "Transform Silver", "Clean, type, snake_case; generate flight_date", "6 Silver tables; Silver checks pass"),
    ("06", "Transform Gold", "Star schema with model names; role-playing airports", "9 Gold tables; orphan check"),
    ("07", "Create model", "Direct Lake 'Airline Performance-enterprise'", "10 tables, 6 rels, 48 measures; Certified"),
    ("08", "Create report", "'Airline Performance Trip Planner' bound to the model", "All 12 pages render"),
]
# step, task (as logged by run_steps.py), item / command, how it runs, estimate (s) if never timed
TASKS = [
    ("00", "Clear local PBIP folder", "PowerBI-Files/PowerBI-Project", "run_steps.py 00 --yes", 1),
    ("00", "Delete all workspace items", "Reports, model, notebooks, dataflows, copy job, lakehouses", "run_steps.py 00 --yes", 60),
    ("01", "Save PBIX as PBIP", "PowerBI-Project/Airline Performance-local files.pbip", "Manual (Power BI Desktop); run_steps.py 01 checks it", 60),
    ("02", "Create 3 lakehouses", "lh_Bronze, lh_Silver, lh_Gold", "run_steps.py 02 (fab mkdir)", 30),
    ("03", "Create 4 OneLake shortcuts", "AirlinePerformance_Archive, Dimensions, Aircraft, Birdstrike", "run_steps.py 03 (fab ln)", 20),
    ("04", "Deploy + run copy job", "CopyJob_AirlinePerformance_CSVs_to_Lakehouse", "deploy_copyjob.py", 76),
    ("04", "Deploy aircraft dataflow", "df_Aircraft_CSV_to_Table", "deploy_dataflows.py aircraft", 10),
    ("04", "Run aircraft dataflow", "df_Aircraft_CSV_to_Table", "jobs API (Refresh)", 42),
    ("05", "Deploy dimensions dataflow", "df_Silver_Dimensions (4 queries)", "deploy_dataflows.py silver", 10),
    ("05", "Run dimensions dataflow", "df_Silver_Dimensions", "jobs API (Refresh)", 57),
    ("05", "Deploy Silver notebook", "nb_Silver_AirlinePerformance", "deploy_notebook.py", 10),
    ("05", "Run Silver notebook", "nb_Silver_AirlinePerformance", "fab job run", 229),
    ("06", "Deploy Gold notebook", "nb_Gold_Dimensional_Model", "deploy_notebook.py", 10),
    ("06", "Run Gold notebook", "nb_Gold_Dimensional_Model", "fab job run", 121),
    ("07", "Build Direct Lake TMDL", "Airline Performance-enterprise.SemanticModel", "build_enterprise_model.py", 8),
    ("07", "Deploy model, sync endpoint, refresh, DAX checks", "Airline Performance-enterprise", "deploy_enterprise.py model", 60),
    ("07", "Endorse Certified", "Model settings → Endorsement", "Manual (service UI)", 30),
    ("08", "Deploy report + render all pages", "Airline Performance Trip Planner", "deploy_enterprise.py report", 40),
]

# latest measured seconds per (step, task) from the run_steps.py logs; "06-07" (older combined runs) is ignored
measured = {}
for log in glob.glob(os.path.join(HERE, "timings", "*.jsonl")):
    for line in open(log, encoding="utf-8"):
        r = json.loads(line)
        k = (r["step"], r["task"])
        if k not in measured or r["at"] > measured[k]["at"]:
            measured[k] = r
TASKS = [(st, t, item, how, measured[(st, t)]["seconds"] if (st, t) in measured else est,
          f"Measured {measured[(st, t)]['at'][:10]} ({measured[(st, t)]['workspace']})" if (st, t) in measured else "Estimate")
         for st, t, item, how, est in TASKS]

FONT = "Arial"
NAVY, TEAL, LIGHT, GRID = "1F2A44", "0E7C86", "EEF3F8", "C9D3DF"
thin = Side(style="thin", color=GRID)
box = Border(left=thin, right=thin, top=thin, bottom=thin)
hdr_font = Font(name=FONT, size=14, bold=True, color="FFFFFF")
body = Font(name=FONT, size=14)
inp = Font(name=FONT, size=14, color="0000FF")
wrap = Alignment(wrap_text=True, vertical="center")
center = Alignment(horizontal="center", vertical="center", wrap_text=True)
DUR = '[m]:ss'

wb = Workbook()

# ---------- Run Sheet (summary per step) ----------
ws = wb.active
ws.title = "Run Sheet"
ws.sheet_view.showGridLines = False
ws.sheet_view.zoomScale = 100
ws["A1"] = "Power BI to Fabric – Demo Run Sheet"
ws["A1"].font = Font(name=FONT, size=24, bold=True, color=NAVY)
ws["A2"] = "Present in: PBI 2 Fabric START   ·   Fallback: PBI 2 Fabric FINISH   ·   Run times measured by run_steps.py (see Tasks); mm:ss"
ws["A2"].font = Font(name=FONT, size=12, italic=True, color="555555")
heads = ["Step", "Command", "What it does", "Run time", "Elapsed at end", "Done when", "Status"]
widths = [9, 24, 52, 14, 16, 44, 16]
HR = 4
for c, (h, w) in enumerate(zip(heads, widths), 1):
    cell = ws.cell(HR, c, h)
    cell.font, cell.fill, cell.alignment, cell.border = hdr_font, PatternFill("solid", fgColor=NAVY), center, box
    ws.column_dimensions[cell.column_letter].width = w
ws.row_dimensions[HR].height = 30
first = HR + 1
for i, (step, cmd, goal, done) in enumerate(STEPS):
    r = first + i
    ws.cell(r, 1, step); ws.cell(r, 2, cmd); ws.cell(r, 3, goal); ws.cell(r, 6, done)
    ws.cell(r, 4, f'=SUMIF(Tasks!$A:$A,A{r},Tasks!$F:$F)/86400')
    ws.cell(r, 5, f'=SUM($D${first}:D{r})')
    ws.cell(r, 7, "Not started")
    for c in range(1, 8):
        cell = ws.cell(r, c)
        cell.font, cell.border = body, box
        cell.alignment = center if c in (1, 4, 5, 7) else wrap
        if i % 2: cell.fill = PatternFill("solid", fgColor=LIGHT)
    ws.cell(r, 1).font = Font(name=FONT, size=16, bold=True, color=TEAL)
    ws.cell(r, 2).font = Font(name=FONT, size=14, bold=True)
    ws.cell(r, 4).number_format = DUR
    ws.cell(r, 5).number_format = DUR
    ws.row_dimensions[r].height = 42
last = first + len(STEPS) - 1
tr = last + 1
ws.cell(tr, 3, "Total run time")
ws.cell(tr, 4, f"=SUM(D{first}:D{last})")
for c in range(1, 8):
    cell = ws.cell(tr, c)
    cell.font = Font(name=FONT, size=14, bold=True, color="FFFFFF")
    cell.fill = PatternFill("solid", fgColor=TEAL)
    cell.alignment = center if c != 3 else Alignment(horizontal="right", vertical="center")
    cell.border = box
ws.cell(tr, 4).number_format = DUR
ws.row_dimensions[tr].height = 34

dv = DataValidation(type="list", formula1='"Not started,Running,Done,Issue"', allow_blank=True)
ws.add_data_validation(dv)
dv.add(f"G{first}:G{last}")
rng = f"A{first}:G{last}"
for val, color in (("Running", "FFF2CC"), ("Done", "D9EAD3"), ("Issue", "F4CCCC")):
    ws.conditional_formatting.add(rng, FormulaRule(formula=[f'$G{first}="{val}"'], fill=PatternFill("solid", fgColor=color)))

nr = tr + 2
notes = [
    "Status: pick Not started / Running / Done / Issue; the row colours to match.",
    "Run time = sum of that step's tasks on the Tasks sheet. Edit seconds there (blue) and everything updates.",
    "Spark notebooks include ~20–40 s session start. Dataflows and the copy job include queueing.",
    "Not included: talking time. Steps 04–06 (Bronze to Gold) are the long-running part; talk through the design while they run.",
]
for k, n in enumerate(notes):
    ws.cell(nr + k, 1, "•  " + n).font = Font(name=FONT, size=12, color="444444")
ws.freeze_panes = f"A{first}"
ws.page_setup.orientation = "landscape"
ws.page_setup.fitToWidth = 1
ws.sheet_properties.pageSetUpPr.fitToPage = True

# ---------- Tasks (detail; inputs) ----------
wt = wb.create_sheet("Tasks")
wt.sheet_view.showGridLines = False
th = ["Step", "Task", "Fabric item / command", "How it runs", "Basis", "Seconds", "Run time", "Elapsed at end"]
tw = [8, 42, 46, 34, 36, 11, 12, 15]
for c, (h, w) in enumerate(zip(th, tw), 1):
    cell = wt.cell(1, c, h)
    cell.font, cell.fill, cell.alignment, cell.border = Font(name=FONT, size=12, bold=True, color="FFFFFF"), PatternFill("solid", fgColor=NAVY), center, box
    wt.column_dimensions[cell.column_letter].width = w
for i, (step, task, item, how, secs, basis) in enumerate(TASKS):
    r = 2 + i
    vals = [step, task, item, how, basis, secs, f"=F{r}/86400", f"=SUM($G$2:G{r})"]
    for c, v in enumerate(vals, 1):
        cell = wt.cell(r, c, v)
        cell.font = Font(name=FONT, size=12)
        cell.border = box
        cell.alignment = center if c in (1, 5, 6, 7, 8) else wrap
    wt.cell(r, 6).font = Font(name=FONT, size=12, color="0000FF")
    wt.cell(r, 7).number_format = DUR
    wt.cell(r, 8).number_format = DUR
    if basis == "Estimate":
        wt.cell(r, 5).font = Font(name=FONT, size=12, italic=True, color="9C5700")
        wt.cell(r, 6).comment = Comment("Estimate: not timed in the test run. Replace with your own timing.", "Run sheet")
    else:
        wt.cell(r, 6).comment = Comment("Measured by Fabric/run_steps.py (wall time, including queueing and Spark start).", "Run sheet")
end = 1 + len(TASKS)
wt.cell(end + 1, 5, "Total").font = Font(name=FONT, size=12, bold=True)
wt.cell(end + 1, 6, f"=SUM(F2:F{end})").font = Font(name=FONT, size=12, bold=True)
wt.cell(end + 1, 7, f"=F{end + 1}/86400").font = Font(name=FONT, size=12, bold=True)
wt.cell(end + 1, 7).number_format = DUR
wt.cell(end + 3, 1, "Blue = input (seconds). Basis: Measured = wall time logged by Fabric/run_steps.py (latest run); "
                    "Estimate = not timed yet. Regenerate with python Fabric/build_runsheet.py after a rehearsal.").font = Font(name=FONT, size=10, italic=True, color="555555")
wt.freeze_panes = "A2"

wb.calculation.fullCalcOnLoad = True
wb.save(OUT)
print("saved", OUT)
