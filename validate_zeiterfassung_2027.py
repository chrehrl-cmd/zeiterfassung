import shutil
from datetime import date, time, datetime
from openpyxl import load_workbook

SRC = "/workspace/Zeiterfassung_2027_Monatsvorlage.xlsx"
TEST = "/workspace/_test_2027.xlsx"
errors, ok = [], []

wb = load_workbook(SRC)
assert wb.sheetnames == ["Anleitung", "Mitarbeiter", "Feiertage 2027", "Zeiterfassung 2027", "Auswertung 2027"], wb.sheetnames
ok.append("Blattstruktur ok")

ft = wb["Feiertage 2027"]
holidays = [ft.cell(row=r, column=1).value for r in range(4, 17)]
if len(holidays) == 13 and all(isinstance(h, (date, datetime)) for h in holidays):
    ok.append("13 österreichische Feiertage 2027 vorhanden")
else:
    errors.append(f"Feiertage falsch: {holidays}")

ze = wb["Zeiterfassung 2027"]
def as_date(v):
    return v.date() if isinstance(v, datetime) else v
dates = [as_date(ze.cell(row=r, column=1).value) for r in range(5, 370)]
if dates[0] == date(2027, 1, 1) and dates[-1] == date(2027, 12, 31) and len(dates) == 365 and all((dates[i+1] - dates[i]).days == 1 for i in range(364)):
    ok.append("365 lückenlose Tage 01.01.–31.12.2027 vorbefüllt")
else:
    errors.append("Datumsreihe lückenhaft/falsch")
if {ze.cell(row=r, column=1).number_format for r in range(5, 370)} == {"DD.MM.YYYY"}:
    ok.append("Datum einheitlich DD.MM.YYYY")
else:
    errors.append("Datumsformat uneinheitlich")
if 'IF(J5="Ja","F","")' in (ze["I5"].value or ""):
    ok.append("Status-Spalte trägt Feiertag automatisch als F ein")
else:
    errors.append(f"Status-Formel fehlt: {ze['I5'].value}")

# funktional
shutil.copy(SRC, TEST)
twb = load_workbook(TEST)
tze = twb["Zeiterfassung 2027"]
tze["D8"] = time(8, 0); tze["E8"] = time(16, 30); tze["F8"] = 30   # 04.01. Mo, 8.0 h
tze["I9"] = "U"                                                      # 05.01. Di, Urlaub (überschreibt Formel)
tze["I11"] = "K"                                                     # 07.01. Do, Krank
twb.save(TEST)

import formulas
sol = formulas.ExcelModel().loads(TEST).finish().calculate()
def get(sheet, cell):
    v = sol[f"'[_test_2027.xlsx]{sheet.upper()}'!{cell}"]
    try: return v.value[0, 0]
    except Exception: return v

checks = [
    ("Status 01.01.2027 (Feiertag) automatisch = F", str(get("Zeiterfassung 2027", "I5")), "F"),
    ("Status 06.01.2027 (Feiertag) automatisch = F", str(get("Zeiterfassung 2027", "I10")), "F"),
    ("Status 04.01.2027 (Werktag) = leer", str(get("Zeiterfassung 2027", "I8")), ""),
    ("Status 05.01.2027 (Urlaub manuell) = U", str(get("Zeiterfassung 2027", "I9")), "U"),
    ("Feiertag? 01.01.2027 = Ja", str(get("Zeiterfassung 2027", "J5")), "Ja"),
    ("Werktag? 02.01.2027 (Sa) = Nein", str(get("Zeiterfassung 2027", "K6")), "Nein"),
    ("Arbeitszeit 04.01. = 8.0", float(get("Zeiterfassung 2027", "G8")), 8.0),
    ("Auswertung Jan Ist-Stunden = 8.0", float(get("Auswertung 2027", "C5")), 8.0),
    ("Auswertung Jan Soll = (21 Werktage - 2 Feiertage - 1 Urlaub - 1 Krank) * 8 = 136.0", float(get("Auswertung 2027", "D5")), 136.0),
    ("Auswertung Jan Differenz = -128.0", float(get("Auswertung 2027", "E5")), -128.0),
    ("Auswertung Jan Krank = 1", float(get("Auswertung 2027", "I5")), 1.0),
    ("Auswertung Jan gearbeitete Tage = 1", float(get("Auswertung 2027", "F5")), 1.0),
    ("Auswertung Jan Urlaub = 1", float(get("Auswertung 2027", "G5")), 1.0),
    ("Auswertung Jan Resturlaub = 30 - 1 = 29", float(get("Auswertung 2027", "H5")), 29.0),
    ("Auswertung Feb Resturlaub kumulativ = 29", float(get("Auswertung 2027", "H6")), 29.0),
    ("Auswertung Jan Feiertage = 2", float(get("Auswertung 2027", "J5")), 2.0),
    ("Auswertung Dez Ist = 0", float(get("Auswertung 2027", "C16")), 0.0),
    ("Gesamtjahr Ist = 8.0", float(get("Auswertung 2027", "C17")), 8.0),
    ("Gesamtjahr Resturlaub = 29", float(get("Auswertung 2027", "H17")), 29.0),
]
for name, got, exp in checks:
    good = (got == exp) if isinstance(exp, str) else abs(float(got) - exp) < 1e-6
    (ok if good else errors).append(f"{name}: got={got}" + ("" if good else f" expected={exp}"))

print("=== OK ===")
for o in ok: print("  PASS", o)
if errors:
    print("=== FEHLER ===")
    for e in errors: print("  FAIL", e)
    raise SystemExit(1)
print("Alle Validierungen bestanden.")
