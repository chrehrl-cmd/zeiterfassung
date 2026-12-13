import shutil
from datetime import date, time
from openpyxl import load_workbook

SRC = "/workspace/Zeiterfassung_2027_Monatsvorlage.xlsx"
TEST = "/workspace/_test_2027.xlsx"
errors, ok = [], []

wb = load_workbook(SRC)
assert wb.sheetnames == ["Anleitung", "Mitarbeiter", "Feiertage 2027", "Zeiterfassung 2027", "Auswertung 2027"], wb.sheetnames
ok.append("Blattstruktur ok")

ft = wb["Feiertage 2027"]
holidays = [ft.cell(row=r, column=1).value for r in range(4, 17)]
if len(holidays) == 13 and all(isinstance(h, date) for h in holidays):
    ok.append(f"13 österreichische Feiertage 2027 vorhanden ({holidays[0]} .. {holidays[-1]})")
else:
    errors.append(f"Feiertage falsch: {holidays}")

ze = wb["Zeiterfassung 2027"]
from datetime import datetime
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

# funktional
shutil.copy(SRC, TEST)
twb = load_workbook(TEST)
tze = twb["Zeiterfassung 2027"]
# 04.01.2027 (Mo): 08:00-16:30, 30 Min Pause -> 8.0 h
tze["D8"] = time(8, 0); tze["E8"] = time(16, 30); tze["F8"] = 30
# 05.01.2027 (Di): Urlaub
tze["I9"] = "U"
# 01.01.2027 Feiertag, 06.01.2027 Feiertag -> Status F
tze["I5"] = "F"; tze["I10"] = "F"
twb.save(TEST)

import formulas
sol = formulas.ExcelModel().loads(TEST).finish().calculate()
def get(sheet, cell):
    v = sol[f"'[_test_2027.xlsx]{sheet.upper()}'!{cell}"]
    try: return v.value[0, 0]
    except Exception: return v

checks = [
    ("Feiertag? 01.01.2027 = Ja", str(get("Zeiterfassung 2027", "J5")), "Ja"),
    ("Feiertag? 04.01.2027 = Nein", str(get("Zeiterfassung 2027", "J8")), "Nein"),
    ("Werktag? 02.01.2027 (Sa) = Nein", str(get("Zeiterfassung 2027", "K6")), "Nein"),
    ("Werktag? 04.01.2027 (Mo) = Ja", str(get("Zeiterfassung 2027", "K8")), "Ja"),
    ("Wochentag 04.01.2027 = Mo", str(get("Zeiterfassung 2027", "L8")), "Mo"),
    ("Arbeitszeit 04.01. = 8.0", float(get("Zeiterfassung 2027", "G8")), 8.0),
    ("Personalnr. automatisch = MA-001", str(get("Zeiterfassung 2027", "B8")), "MA-001"),
    ("Name automatisch = Max Mustermann", str(get("Zeiterfassung 2027", "C8")), "Max Mustermann"),
    ("Monats-Schlüssel Jan = 202701", float(get("Zeiterfassung 2027", "M8")), 202701.0),
    ("Auswertung Jan Ist-Stunden = 8.0", float(get("Auswertung 2027", "C5")), 8.0),
    ("Auswertung Jan Soll = 19 Werktage * 8 = 152.0", float(get("Auswertung 2027", "D5")), 152.0),
    ("Auswertung Jan Differenz = -144.0", float(get("Auswertung 2027", "E5")), -144.0),
    ("Auswertung Jan gearbeitete Tage = 1", float(get("Auswertung 2027", "F5")), 1.0),
    ("Auswertung Jan Urlaub = 1", float(get("Auswertung 2027", "G5")), 1.0),
    ("Auswertung Jan Feiertage = 2", float(get("Auswertung 2027", "I5")), 2.0),
    ("Auswertung Dez Ist = 0 (leer)", float(get("Auswertung 2027", "C16")), 0.0),
    ("Gesamtjahr Ist = 8.0", float(get("Auswertung 2027", "C17")), 8.0),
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
