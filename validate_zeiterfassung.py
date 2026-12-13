import shutil
from datetime import date, time
from openpyxl import load_workbook

SRC = "/workspace/Zeiterfassung_Mitarbeiter_v1.xlsx"
TEST = "/workspace/_test_v1.xlsx"

errors = []
ok = []

wb = load_workbook(SRC)

# ---------- 1. Struktur-Checks ----------
assert wb.sheetnames == ["Anleitung", "Mitarbeiter", "Zeiterfassung", "Monatsübersicht"], wb.sheetnames
ok.append("Blattstruktur ok")

ze = wb["Zeiterfassung"]
date_fmts = {ze.cell(row=r, column=1).number_format for r in range(5, 505)}
time_fmts = {ze.cell(row=r, column=c).number_format for r in range(5, 505) for c in (4, 5)}
if date_fmts != {"DD.MM.YYYY"}:
    errors.append(f"Zeiterfassung Datum-Formate uneinheitlich: {date_fmts}")
else:
    ok.append("Zeiterfassung Datum einheitlich DD.MM.YYYY")
if time_fmts != {"HH:MM"}:
    errors.append(f"Zeiterfassung Zeit-Formate uneinheitlich: {time_fmts}")
else:
    ok.append("Zeiterfassung Beginn/Ende einheitlich HH:MM")

if "MOD(E5-D5,1)" not in ze["G5"].value:
    errors.append("Nacht-Schicht-Formel (MOD) fehlt in G5")
else:
    ok.append("Nacht-Schicht-Formel (MOD) vorhanden")

mo = wb["Monatsübersicht"]
mo_fmts = {mo.cell(row=r, column=1).number_format for r in range(5, 65)}
if mo_fmts != {"DD.MM.YYYY"}:
    errors.append(f"Monatsübersicht Monats-Formate uneinheitlich: {mo_fmts}")
else:
    ok.append("Monatsübersicht Monat einheitlich DD.MM.YYYY")
if "SUMIFS(" in mo["D5"].value and "MONTH(" not in mo["D5"].value.split("SUMIFS")[0] and "TEXT(" not in mo["D5"].value and "DATEVALUE" not in mo["D5"].value:
    ok.append("Monatsübersicht Ist-Stunden via SUMIFS mit numerischem Monats-Schlüssel")
else:
    errors.append(f"Monatsübersicht D5 unerwartete Formel: {mo['D5'].value[:80]}")
if "COUNTIFS(" in mo["G5"].value:
    ok.append("Arbeitstage/Abwesenheit via COUNTIFS")
else:
    errors.append(f"Monatsübersicht G5 nutzt kein COUNTIFS: {mo['G5'].value[:80]}")
if "IFERROR(ROUND(VLOOKUP" in mo["E5"].value:
    ok.append("Soll-Stunden VLOOKUP gegen #NV abgesichert")
else:
    errors.append(f"Soll-Stunden E5 ohne IFERROR: {mo['E5'].value[:80]}")
ze_k = ze["K5"].value or ""
if "YEAR(A5)*100+MONTH(A5)" in ze_k:
    ok.append("Zeiterfassung Monats-Schlüssel (Spalte K) vorhanden")
else:
    errors.append(f"Zeiterfassung K5 ohne Monats-Schlüssel: {ze_k[:60]}")

emp = wb["Mitarbeiter"]
emp_fmts = {emp.cell(row=r, column=7).number_format for r in range(4, 54)}
if emp_fmts != {"DD.MM.YYYY"}:
    errors.append(f"Mitarbeiter Eintrittsdatum-Formate uneinheitlich: {emp_fmts}")
else:
    ok.append("Mitarbeiter Eintrittsdatum einheitlich DD.MM.YYYY")

dv_counts = {ws.title: len(ws.data_validations.dataValidation) for ws in wb.worksheets}
if dv_counts.get("Zeiterfassung", 0) < 4:
    errors.append(f"Zeiterfassung hat zu wenig Validierungen: {dv_counts}")
else:
    ok.append(f"Datenvalidierungen vorhanden: {dv_counts}")

# ---------- 2. Funktionale Auswertung mit formulas-Engine ----------
shutil.copy(SRC, TEST)
twb = load_workbook(TEST)
tze = twb["Zeiterfassung"]
tze["A5"] = date(2025, 1, 6); tze["B5"] = "MA-001"; tze["D5"] = time(8, 0); tze["E5"] = time(16, 30); tze["F5"] = 30
tze["A6"] = date(2025, 1, 7); tze["B6"] = "MA-001"; tze["D6"] = time(22, 0); tze["E6"] = time(6, 0); tze["F6"] = 30  # Nacht-Schicht
tze["A7"] = date(2025, 1, 8); tze["B7"] = "MA-001"; tze["I7"] = "U"  # Urlaub
tze["A8"] = date(2025, 2, 3); tze["B8"] = "MA-002"; tze["D8"] = time(9, 0); tze["E8"] = time(17, 0); tze["F8"] = 0
tmo = twb["Monatsübersicht"]
tmo["A5"] = date(2025, 1, 1); tmo["B5"] = "MA-001"
tmo["A6"] = date(2025, 2, 1); tmo["B6"] = "MA-002"
twb.save(TEST)

import formulas
xl = formulas.ExcelModel().loads(TEST).finish()
sol = xl.calculate()

def get(sheet, cell):
    key = f"'[_test_v1.xlsx]{sheet.upper()}'!{cell}"
    if key in sol:
        v = sol[key]
        try:
            return v.value[0, 0]
        except Exception:
            return v
    raise KeyError(key)

# Erwartung: Tag 1 = 8h30 - 0h30 = 8.0 ; Nacht = 8h - 0h30 = 7.5 ; Überstunden 0
g5 = float(get("Zeiterfassung", "G5"))
g6 = float(get("Zeiterfassung", "G6"))
h5 = float(get("Zeiterfassung", "H5"))
c5 = str(get("Zeiterfassung", "C5"))
d5 = float(get("Monatsübersicht", "D5"))   # Ist-Stunden Jan MA-001 = 8.0 + 7.5 = 15.5
e5 = float(get("Monatsübersicht", "E5"))   # Soll = 40/5*4 = 32
f5 = float(get("Monatsübersicht", "F5"))   # Differenz = 15.5 - 32 = -16.5
g7 = float(get("Monatsübersicht", "G5"))   # Arbeitstage Jan = 2
h5m = float(get("Monatsübersicht", "H5"))  # Urlaubstage Jan = 1
d6 = float(get("Monatsübersicht", "D6"))   # Ist-Stunden Feb MA-002 = 8.0

checks = [
    ("Arbeitszeit normaler Tag = 8.0", g5, 8.0),
    ("Arbeitszeit Nacht-Schicht = 7.5", g6, 7.5),
    ("Überstunden = 0", h5, 0.0),
    ("Name per SVERWEIS = 'Max Mustermann'", c5, "Max Mustermann"),
    ("Monatsübersicht Ist-Stunden Jan = 15.5", d5, 15.5),
    ("Monatsübersicht Soll-Stunden = 32.0", e5, 32.0),
    ("Monatsübersicht Differenz = -16.5", f5, -16.5),
    ("Monatsübersicht Arbeitstage = 2", g7, 2.0),
    ("Monatsübersicht Urlaubstage = 1", h5m, 1.0),
    ("Monatsübersicht Feb MA-002 Ist = 8.0", d6, 8.0),
]
for name, got, exp in checks:
    if isinstance(exp, str):
        good = got == exp
    else:
        good = abs(float(got) - exp) < 1e-6
    (ok if good else errors).append(f"{name}: got={got}" + ("" if good else f" expected={exp}"))

print("=== OK ===")
for o in ok:
    print("  PASS", o)
if errors:
    print("=== FEHLER ===")
    for e in errors:
        print("  FAIL", e)
    raise SystemExit(1)
print("Alle Validierungen bestanden.")
