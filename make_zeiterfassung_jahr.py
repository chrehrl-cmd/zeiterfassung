from datetime import date
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import FormulaRule

DATE_FMT = "DD.MM.YYYY"
TIME_FMT = "HH:MM"

wb = Workbook()
HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
TITLE_FONT = Font(bold=True, size=14, color="1F4E78")
SUB_FONT = Font(italic=True, size=10, color="595959")
HOLIDAY_FILL = PatternFill("solid", fgColor="FCE4D6")
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
CENTER = Alignment(horizontal="center", vertical="center")
WRAP = Alignment(horizontal="left", vertical="center", wrap_text=True)

def style_header(ws, row, cols):
    for c in range(1, cols + 1):
        cell = ws.cell(row=row, column=c)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = CENTER
        cell.border = BORDER

def set_widths(ws, widths):
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w

Y = "Einstellungen!$B$1"

# ---------------- Einstellungen ----------------
ws = wb.active
ws.title = "Einstellungen"
ws["A1"] = "Jahr"
ws["A1"].font = Font(bold=True)
ws["B1"] = 2027
ws["B1"].font = Font(bold=True, size=12, color="C00000")
ws["A2"] = "Hier das Jahr eintragen (2000–2100). Alle Tage und österreichischen Feiertage (inkl. Ostern) passen sich automatisch an."
ws["A2"].font = SUB_FONT
ws["A2"].alignment = WRAP
dv_year = DataValidation(type="whole", operator="between", formula1="2000", formula2="2100", allow_blank=False)
dv_year.error = "Bitte ein Jahr zwischen 2000 und 2100 eingeben."
ws.add_data_validation(dv_year)
dv_year.add("B1")
ws.column_dimensions["A"].width = 110

# ---------------- Anleitung ----------------
ws = wb.create_sheet("Anleitung")
ws["A1"] = "Zeiterfassung – Jahresvorlage für einen Mitarbeiter (Jahr frei wählbar)"
ws["A1"].font = TITLE_FONT
notes = [
    "1. Im Blatt 'Einstellungen' das gewünschte Jahr eintragen – alle 365/366 Tage und Feiertage werden automatisch erzeugt.",
    "2. Im Blatt 'Mitarbeiter' die Daten des einen Mitarbeiters eintragen (Soll-Wochenstunden, Urlaubsanspruch).",
    "3. Blatt 'Feiertage' enthält alle 13 österreichischen gesetzlichen Feiertage des gewählten Jahres (Ostern per Kalenderformel).",
    "4. Blatt 'Zeiterfassung' ist für das ganze Jahr vorbefüllt. Pro Tag nur Beginn, Ende und Pause ausfüllen.",
    "   Spalten Wochentag, Werktag (Mo–Fr), Feiertag, Monats-Schlüssel und Status (Feiertag = automatisch 'F') werden automatisch befüllt.",
    "   Status an normalen Tagen überschreiben: leer = gearbeitet, U = Urlaub, K = Krank, D = Dienstreise, S = Sonstiges.",
    "5. Blatt 'Auswertung' wertet die 12 Monate automatisch aus.",
    "   Soll-Stunden = (Werktage Mo–Fr ohne Feiertag/Urlaub/Krank) × Tagesarbeitszeit (Soll-Wochenstunden/5).",
    "   Spalte 'Resturlaub' zeigt den verbleibenden Urlaubsanspruch kumulativ zum jeweiligen Monat.",
]
for i, n in enumerate(notes, start=3):
    ws.cell(row=i, column=1, value=n).alignment = WRAP
ws.column_dimensions["A"].width = 120
for i in range(3, 3 + len(notes)):
    ws.row_dimensions[i].height = 28

# ---------------- Mitarbeiter ----------------
ws = wb.create_sheet("Mitarbeiter")
ws["A1"] = "Mitarbeiter (fix)"
ws["A1"].font = TITLE_FONT
fields = ["Personalnr.", "Name", "Vorname", "Abteilung", "Soll-Wochenstunden", "Urlaubstage/Jahr", "Eintrittsdatum"]
values = ["MA-001", "Mustermann", "Max", "Vertrieb", 40, 30, date(2027, 1, 4)]
for c, h in enumerate(fields, start=1):
    ws.cell(row=3, column=c, value=h)
style_header(ws, 3, len(fields))
for c, v in enumerate(values, start=1):
    cell = ws.cell(row=4, column=c, value=v)
    cell.border = BORDER
    if c == 7:
        cell.number_format = DATE_FMT
set_widths(ws, [12, 18, 14, 16, 18, 16, 15])

# ---------------- Feiertage (dynamisch) ----------------
ws = wb.create_sheet("Feiertage")
ws["A1"] = "Österreichische gesetzliche Feiertage (automatisch zum gewählten Jahr)"
ws["A1"].font = TITLE_FONT
for c, h in enumerate(["Datum", "Feiertag", "Wochentag"], start=1):
    ws.cell(row=3, column=c, value=h)
style_header(ws, 3, 3)
# Ostern per Meeus-Computus in Hilfsspalte F (ausgeblendet)
ws["E3"] = "Ostern-Berechnung (Hilfswerte, ausgeblendet)"
helpers = [
    ("=MOD({y},19)",),                                   # a  F4
    ("=INT({y}/100)",),                                 # b  F5
    ("=MOD({y},100)",),                                 # c  F6
    ("=INT(F5/4)",),                                    # d  F7
    ("=MOD(F5,4)",),                                    # e  F8
    ("=INT((F5+8)/25)",),                               # f  F9
    ("=INT((F5-F9+1)/3)",),                             # g  F10
    ("=MOD(19*F4+F5-F7-F10+15,30)",),                   # h  F11
    ("=INT(F6/4)",),                                    # i  F12
    ("=MOD(F6,4)",),                                    # k  F13
    ("=MOD(32+2*F8+2*F12-F11-F13,7)",),                 # l  F14
    ("=INT((F4+11*F11+22*F14)/451)",),                  # m  F15
    ("=DATE({y},INT((F11+F14-7*F15+114)/31),MOD(F11+F14-7*F15+114,31)+1)",),  # Ostersonntag F16
]
for i, (f,) in enumerate(helpers):
    ws.cell(row=4 + i, column=6, value=f.format(y=Y))
feiertage = [
    (f"=DATE({Y},1,1)", "Neujahr"),
    (f"=DATE({Y},1,6)", "Heilige Drei Könige"),
    ("=$F$16+1", "Ostermontag"),
    (f"=DATE({Y},5,1)", "Staatsfeiertag (Tag der Arbeit)"),
    ("=$F$16+39", "Christi Himmelfahrt"),
    ("=$F$16+50", "Pfingstmontag"),
    ("=$F$16+60", "Fronleichnam"),
    (f"=DATE({Y},8,15)", "Mariä Himmelfahrt"),
    (f"=DATE({Y},10,26)", "Nationalfeiertag"),
    (f"=DATE({Y},11,1)", "Allerheiligen"),
    (f"=DATE({Y},12,8)", "Mariä Empfängnis"),
    (f"=DATE({Y},12,25)", "Christtag (1. Weihnachtsfeiertag)"),
    (f"=DATE({Y},12,26)", "Stefanitag (2. Weihnachtsfeiertag)"),
]
for r, (f, name) in enumerate(feiertage, start=4):
    ws.cell(row=r, column=1, value=f).number_format = DATE_FMT
    ws.cell(row=r, column=2, value=name)
    ws.cell(row=r, column=3, value=f'=IF(ISNUMBER(A{r}),CHOOSE(WEEKDAY(A{r},2),"Mo","Di","Mi","Do","Fr","Sa","So"),"")')
    for c in range(1, 4):
        ws.cell(row=r, column=c).border = BORDER
        ws.cell(row=r, column=c).fill = HOLIDAY_FILL
set_widths(ws, [13, 34, 10, 4])
ws.column_dimensions["E"].hidden = True
ws.column_dimensions["F"].hidden = True
ws.freeze_panes = "A4"

# ---------------- Zeiterfassung (dynamisch, 365/366 Tage) ----------------
ws = wb.create_sheet("Zeiterfassung")
ws["A1"] = "Zeiterfassung – alle Tage des gewählten Jahres vorbefüllt"
ws["A1"].font = TITLE_FONT
ws["A2"] = "Nur Beginn, Ende, Pause und ggf. Status ausfüllen. Werktag = Mo–Fr. Feiertage automatisch laut Blatt 'Feiertage'."
ws["A2"].font = SUB_FONT
headers = ["Datum", "Personalnr.", "Name (automatisch)", "Beginn", "Ende", "Pause (Min)",
           "Arbeitszeit (h)", "Überstunden (h)", "Status", "Feiertag?", "Werktag?", "Wochentag",
           "Monats-Schlüssel", "Bemerkung"]
for c, h in enumerate(headers, start=1):
    ws.cell(row=4, column=c, value=h)
style_header(ws, 4, len(headers))

FIRST, LAST = 5, 370  # 366 Zeilen: Zeile 370 nur in Schaltjahren befüllt
FT = "Feiertage!$A$4:$A$16"
for r in range(FIRST, LAST + 1):
    if r == FIRST:
        ws.cell(row=r, column=1, value=f"=DATE({Y},1,1)")
    else:
        ws.cell(row=r, column=1, value=f'=IF(YEAR(A{r-1}+1)={Y},A{r-1}+1,"")')
    ws.cell(row=r, column=1).number_format = DATE_FMT
    ws.cell(row=r, column=2, value="=Mitarbeiter!$A$4")
    ws.cell(row=r, column=3, value='=Mitarbeiter!$C$4&" "&Mitarbeiter!$B$4')
    for c in (4, 5):
        ws.cell(row=r, column=c).number_format = TIME_FMT
    ws.cell(row=r, column=7, value=f'=IF(OR(A{r}="",D{r}="",E{r}=""),"",ROUND(MOD(E{r}-D{r},1)*24-F{r}/60,2))')
    ws.cell(row=r, column=8, value=f'=IF(G{r}="","",MAX(0,G{r}-8))')
    ws.cell(row=r, column=9, value=f'=IF(A{r}="","",IF(J{r}="Ja","F",""))')
    ws.cell(row=r, column=10, value=f'=IF(A{r}="","",IF(COUNTIF({FT},A{r})>0,"Ja","Nein"))')
    ws.cell(row=r, column=11, value=f'=IF(A{r}="","",IF(WEEKDAY(A{r},2)<=5,"Ja","Nein"))')
    ws.cell(row=r, column=12, value=f'=IF(A{r}="","",CHOOSE(WEEKDAY(A{r},2),"Mo","Di","Mi","Do","Fr","Sa","So"))')
    ws.cell(row=r, column=13, value=f'=IF(ISNUMBER(A{r}),YEAR(A{r})*100+MONTH(A{r}),"")')
    for c in range(1, len(headers) + 1):
        ws.cell(row=r, column=c).border = BORDER

dv_status = DataValidation(type="list", formula1='"U,K,F,D,S"', allow_blank=True)
dv_status.error = "Bitte U, K, F, D oder S wählen."
ws.add_data_validation(dv_status)
dv_status.add(f"I{FIRST}:I{LAST}")
dv_time = DataValidation(type="time", operator="between", formula1="TIME(0,0,0)", formula2="TIME(23,59,59)", allow_blank=True)
dv_time.error = "Bitte Uhrzeit im Format HH:MM eingeben."
ws.add_data_validation(dv_time)
dv_time.add(f"D{FIRST}:E{LAST}")
dv_pause = DataValidation(type="decimal", operator="between", formula1="0", formula2="720", allow_blank=True)
dv_pause.error = "Pausenminuten zwischen 0 und 720."
ws.add_data_validation(dv_pause)
dv_pause.add(f"F{FIRST}:F{LAST}")

set_widths(ws, [12, 12, 20, 9, 9, 11, 13, 14, 8, 10, 10, 10, 12, 26])
ws.column_dimensions["M"].hidden = True
ws.freeze_panes = "A5"

# farbliche Hervorhebung: Feiertage rot, Wochenende grau
HOLIDAY_RULE_FILL = PatternFill("solid", fgColor="F8CBAD")
WEEKEND_RULE_FILL = PatternFill("solid", fgColor="D9D9D9")
rng = f"A{FIRST}:N{LAST}"
ws.conditional_formatting.add(rng, FormulaRule(
    formula=[f'AND($A{FIRST}<>"",$J{FIRST}="Ja")'], fill=HOLIDAY_RULE_FILL, stopIfTrue=True))
ws.conditional_formatting.add(rng, FormulaRule(
    formula=[f'AND($A{FIRST}<>"",$K{FIRST}="Nein")'], fill=WEEKEND_RULE_FILL, stopIfTrue=True))

# ---------------- Auswertung (12 Monate, dynamisch) ----------------
ws = wb.create_sheet("Auswertung")
ws["A1"] = "Monatsauswertung (automatisch zum gewählten Jahr)"
ws["A1"].font = TITLE_FONT
ws["A2"] = "Soll-Stunden = Werktage (Mo–Fr ohne Feiertag/Urlaub/Krank) × tägliche Soll-Arbeitszeit (Soll-Wochenstunden/5)."
ws["A2"].font = SUB_FONT
headers = ["Monat", "Monats-Schlüssel", "Ist-Stunden", "Soll-Stunden", "Differenz (h)", "Gearbeitete Tage",
           "Urlaub", "Resturlaub", "Krank", "Feiertage", "Dienstreisen", "Sonstiges", "Überstunden (h)"]
for c, h in enumerate(headers, start=1):
    ws.cell(row=4, column=c, value=h)
style_header(ws, 4, len(headers))

ZE = "Zeiterfassung"
MR = f"{ZE}!$M$5:$M$370"
GR = f"{ZE}!$G$5:$G$370"
HR = f"{ZE}!$H$5:$H$370"
IR = f"{ZE}!$I$5:$I$370"
JR = f"{ZE}!$J$5:$J$370"
KR = f"{ZE}!$K$5:$K$370"
for i in range(12):
    r = 5 + i
    ws.cell(row=r, column=1, value=f"=DATE({Y},{i+1},1)").number_format = "MMMM YYYY"
    ws.cell(row=r, column=2, value=f"=YEAR(A{r})*100+MONTH(A{r})")
    ws.cell(row=r, column=3, value=f"=SUMIFS({GR},{MR},$B{r})")
    ws.cell(row=r, column=4, value=f'=(COUNTIFS({MR},$B{r},{KR},"Ja",{JR},"Nein")-COUNTIFS({MR},$B{r},{IR},"U",{KR},"Ja",{JR},"Nein")-COUNTIFS({MR},$B{r},{IR},"K",{KR},"Ja",{JR},"Nein"))*Mitarbeiter!$E$4/5')
    ws.cell(row=r, column=5, value=f"=ROUND(C{r}-D{r},2)")
    ws.cell(row=r, column=6, value=f'=COUNTIFS({MR},$B{r},{GR},">0")')
    ws.cell(row=r, column=7, value=f'=COUNTIFS({MR},$B{r},{IR},"U")')
    ws.cell(row=r, column=8, value=f'=Mitarbeiter!$F$4-SUM($G$5:G{r})')
    for col, status in ((9, "K"), (10, "F"), (11, "D"), (12, "S")):
        ws.cell(row=r, column=col, value=f'=COUNTIFS({MR},$B{r},{IR},"{status}")')
    ws.cell(row=r, column=13, value=f"=SUMIFS({HR},{MR},$B{r})")
    for c in range(1, len(headers) + 1):
        ws.cell(row=r, column=c).border = BORDER
r = 17
ws.cell(row=r, column=1, value="Gesamt").font = Font(bold=True)
for col in (3, 4, 5, 6, 7, 9, 10, 11, 12, 13):
    L = get_column_letter(col)
    ws.cell(row=r, column=col, value=f"=SUM({L}5:{L}16)").font = Font(bold=True)
    ws.cell(row=r, column=col).border = BORDER
ws.cell(row=r, column=8, value="=Mitarbeiter!$F$4-SUM(G5:G16)").font = Font(bold=True)
ws.cell(row=r, column=8).border = BORDER
ws.cell(row=r, column=2).border = BORDER
ws.cell(row=r, column=1).border = BORDER

set_widths(ws, [14, 12, 12, 12, 13, 14, 9, 11, 8, 10, 12, 10, 14])
ws.column_dimensions["B"].hidden = True
ws.freeze_panes = "A5"

wb.save("/workspace/Zeiterfassung_Jahresvorlage.xlsx")
print("Gespeichert: /workspace/Zeiterfassung_Jahresvorlage.xlsx")
