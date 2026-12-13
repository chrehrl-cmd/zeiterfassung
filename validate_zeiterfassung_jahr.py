import shutil
from datetime import date, time, datetime, timedelta
from openpyxl import load_workbook

SRC = "/workspace/Zeiterfassung_Jahresvorlage.xlsx"
errors, ok = [], []

def as_date(v):
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, (int, float)):
        return (datetime(1899, 12, 30) + timedelta(days=float(v))).date()
    return v

def build_test(year, path):
    shutil.copy(SRC, path)
    twb = load_workbook(path)
    twb["Einstellungen"]["B1"] = year
    tze = twb["Zeiterfassung"]
    if year == 2027:
        tze["E8"] = time(8, 0); tze["F8"] = time(16, 30); tze["G8"] = 30   # 04.01., Mo, 8.0 h
        tze["J9"] = "U"                                                      # 05.01. Urlaub
        tze["J11"] = "K"                                                     # 07.01. Krank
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
if ze.cell(row=4, column=1).value == "Datum" and ze.cell(row=4, column=2).value == "Wochentag":
    ok.append("Wochentag steht direkt hinter dem Datum (Spalte B)")
else:
    errors.append(f"Spaltenkopf falsch: {ze.cell(row=4, column=1).value} / {ze.cell(row=4, column=2).value}")
cf = list(ze.conditional_formatting)
rules = [(str(c.sqref), [r.formula[0] for r in c.rules], [r.dxf.fill.bgColor.rgb if r.dxf and r.dxf.fill else None for r in c.rules]) for c in cf]
has_h = any('$K5="Ja"' in f for _, fs, _ in rules for f in fs)
has_w = any('$L5="Nein"' in f for _, fs, _ in rules for f in fs)
colors_ok = any(rgb and rgb.endswith("F8CBAD") for _, _, rgbs in rules for rgb in rgbs) and any(rgb and rgb.endswith("D9D9D9") for _, _, rgbs in rules for rgb in rgbs)
if has_h and has_w and colors_ok:
    ok.append(f"CF-Regeln ok (Feiertag $K, Wochenende $L) mit bgColor-Farben auf {rules[0][0]}")
else:
    errors.append(f"CF-Regeln: Regeln={rules}")

# ---------- funktional: Jahr 2027 ----------
build_test(2027, "/workspace/_t2027.xlsx")
get = calc("/workspace/_t2027.xlsx")
checks = [
    ("2027: Ostersonntag = 28.03.2027", as_date(get("Feiertage", "F16")), date(2027, 3, 28)),
    ("2027: Ostermontag = 29.03.2027", as_date(get("Feiertage", "A6")), date(2027, 3, 29)),
    ("2027: Fronleichnam = 27.05.2027", as_date(get("Feiertage", "A10")), date(2027, 5, 27)),
    ("2027: erster Tag = 01.01.2027", as_date(get("Zeiterfassung", "A5")), date(2027, 1, 1)),
    ("2027: Wochentag 04.01. (Spalte B) = Mo", str(get("Zeiterfassung", "B8")), "Mo"),
    ("2027: letzter Tag (Zeile 369) = 31.12.2027", as_date(get("Zeiterfassung", "A369")), date(2027, 12, 31)),
    ("2027: Zeile 370 leer (kein Schaltjahr)", str(get("Zeiterfassung", "A370")), ""),
    ("2027: Status 01.01. automatisch F", str(get("Zeiterfassung", "J5")), "F"),
    ("2027: Feiertag? 01.01. = Ja", str(get("Zeiterfassung", "K5")), "Ja"),
    ("2027: Werktag? 02.01. (Sa) = Nein", str(get("Zeiterfassung", "L6")), "Nein"),
    ("2027: Arbeitszeit 04.01. = 8.0", float(get("Zeiterfassung", "H8")), 8.0),
    ("2027: Auswertung Jan Ist = 8.0", float(get("Auswertung", "C5")), 8.0),
    ("2027: Auswertung Jan Soll = (21-2-1-1)*8 = 136.0", float(get("Auswertung", "D5")), 136.0),
    ("2027: Auswertung Jan Resturlaub = 29", float(get("Auswertung", "H5")), 29.0),
    ("2027: Auswertung Jan Feiertage = 2", float(get("Auswertung", "J5")), 2.0),
    ("2027: Auswertung Jan Krank = 1", float(get("Auswertung", "I5")), 1.0),
]
for name, got, exp in checks:
    good = (got == exp) if isinstance(exp, (str, date)) else abs(float(got) - exp) < 1e-6
    (ok if good else errors).append(f"{name}: got={got}" + ("" if good else f" expected={exp}"))

# ---------- funktional: Jahr 2028 (Schaltjahr) ----------
build_test(2028, "/workspace/_t2028.xlsx")
get28 = calc("/workspace/_t2028.xlsx")
checks28 = [
    ("2028: Ostersonntag = 16.04.2028", as_date(get28("Feiertage", "F16")), date(2028, 4, 16)),
    ("2028: Christi Himmelfahrt = 25.05.2028", as_date(get28("Feiertage", "A8")), date(2028, 5, 25)),
    ("2028: 29.02. vorhanden (Zeile 64)", as_date(get28("Zeiterfassung", "A64")), date(2028, 2, 29)),
    ("2028: Zeile 370 = 31.12.2028 (Schaltjahr)", as_date(get28("Zeiterfassung", "A370")), date(2028, 12, 31)),
    ("2028: Auswertung Feb Soll = 21 Werktage * 8 = 168.0", float(get28("Auswertung", "D6")), 168.0),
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
