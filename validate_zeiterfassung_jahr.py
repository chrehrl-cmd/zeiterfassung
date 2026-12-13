import shutil
from datetime import date, time, datetime
from openpyxl import load_workbook

SRC = "/workspace/Zeiterfassung_Jahresvorlage.xlsx"
errors, ok = [], []

def as_date(v):
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, (int, float)):
        from datetime import timedelta
        return (datetime(1899, 12, 30) + timedelta(days=float(v))).date()
    return v

def build_test(year, path):
    shutil.copy(SRC, path)
    twb = load_workbook(path)
    twb["Einstellungen"]["B1"] = year
    tze = twb["Zeiterfassung"]
    if year == 2027:
        tze["D8"] = time(8, 0); tze["E8"] = time(16, 30); tze["F8"] = 30   # 04.01., Mo, 8.0 h
        tze["I9"] = "U"                                                      # 05.01. Urlaub
        tze["I11"] = "K"                                                     # 07.01. Krank
    twb.save(path)

def calc(path):
    import formulas
    sol = formulas.ExcelModel().loads(path).finish().calculate()
    base = path.split("/")[-1].lower()
    def get(sheet, cell):
        v = sol[f"'[{base}]{sheet.upper()}'!{cell}"]
        try: return v.value[0, 0]
        except Exception: return v
    return get

# ---------- strukturell ----------
wb = load_workbook(SRC)
assert wb.sheetnames == ["Einstellungen", "Anleitung", "Mitarbeiter", "Feiertage", "Zeiterfassung", "Auswertung"], wb.sheetnames
ok.append("Blattstruktur ok (inkl. Einstellungen)")
if wb["Einstellungen"]["B1"].value == 2027:
    ok.append("Standardjahr 2027 in Einstellungen gesetzt")
else:
    errors.append("Standardjahr fehlt")

ze = wb["Zeiterfassung"]
cf = list(ze.conditional_formatting)
rules = [(str(cf_range.sqref), [r.formula[0] for r in cf_range.rules]) for cf_range in cf]
if any('$J5="Ja"' in f for _, fs in rules for f in fs) and any('$K5="Nein"' in f for _, fs in rules for f in fs):
    ok.append(f"Bedingte Formatierung vorhanden: Feiertag- und Wochenende-Regeln auf {rules[0][0]}")
else:
    errors.append(f"Bedingte Formatierung fehlt: {rules}")

# ---------- funktional: Jahr 2027 ----------
build_test(2027, "/workspace/_t2027.xlsx")
get = calc("/workspace/_t2027.xlsx")
checks = [
    ("2027: Ostersonntag = 28.03.2027", as_date(get("Feiertage", "F16")), date(2027, 3, 28)),
    ("2027: Ostermontag = 29.03.2027", as_date(get("Feiertage", "A6")), date(2027, 3, 29)),
    ("2027: Fronleichnam = 27.05.2027", as_date(get("Feiertage", "A10")), date(2027, 5, 27)),
    ("2027: erster Tag = 01.01.2027", as_date(get("Zeiterfassung", "A5")), date(2027, 1, 1)),
    ("2027: letzter Tag (Zeile 369) = 31.12.2027", as_date(get("Zeiterfassung", "A369")), date(2027, 12, 31)),
    ("2027: Zeile 370 leer (kein Schaltjahr)", str(get("Zeiterfassung", "A370")), ""),
    ("2027: Status 01.01. automatisch F", str(get("Zeiterfassung", "I5")), "F"),
    ("2027: Arbeitszeit 04.01. = 8.0", float(get("Zeiterfassung", "G8")), 8.0),
    ("2027: Auswertung Jan Ist = 8.0", float(get("Auswertung", "C5")), 8.0),
    ("2027: Auswertung Jan Soll = (21-2-1-1)*8 = 136.0", float(get("Auswertung", "D5")), 136.0),
    ("2027: Auswertung Jan Resturlaub = 29", float(get("Auswertung", "H5")), 29.0),
    ("2027: Auswertung Jan Feiertage = 2", float(get("Auswertung", "J5")), 2.0),
    ("2027: Auswertung Jan Krank = 1", float(get("Auswertung", "I5")), 1.0),
]
for name, got, exp in checks:
    good = (got == exp) if isinstance(exp, (str, date)) else abs(float(got) - exp) < 1e-6
    (ok if good else errors).append(f"{name}: got={got}" + ("" if good else f" expected={exp}"))

# ---------- funktional: Jahr 2028 (Schaltjahr, Ostern 16.04.2028) ----------
build_test(2028, "/workspace/_t2028.xlsx")
get28 = calc("/workspace/_t2028.xlsx")
checks28 = [
    ("2028: Ostersonntag = 16.04.2028", as_date(get28("Feiertage", "F16")), date(2028, 4, 16)),
    ("2028: Ostermontag = 17.04.2028", as_date(get28("Feiertage", "A6")), date(2028, 4, 17)),
    ("2028: Christi Himmelfahrt = 25.05.2028", as_date(get28("Feiertage", "A8")), date(2028, 5, 25)),
    ("2028: 29.02. vorhanden (Zeile 64)", as_date(get28("Zeiterfassung", "A64")), date(2028, 2, 29)),
    ("2028: Zeile 370 = 31.12.2028 (Schaltjahr)", as_date(get28("Zeiterfassung", "A370")), date(2028, 12, 31)),
    ("2028: Auswertung Feb Soll = (21 Werktage - 0 F)*8 = 168.0", float(get28("Auswertung", "D6")), 168.0),
]
for name, got, exp in checks28:
    good = (got == exp) if isinstance(exp, (str, date)) else abs(float(got) - exp) < 1e-6
    (ok if good else errors).append(f"{name}: got={got}" + ("" if good else f" expected={exp}"))

print("=== OK ===")
for o in ok: print("  PASS", o)
if errors:
    print("=== FEHLER ===")
    for e in errors: print("  FAIL", e)
    raise SystemExit(1)
print("Alle Validierungen bestanden.")
