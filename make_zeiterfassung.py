from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from datetime import date

DATE_FMT = "DD.MM.YYYY"
TIME_FMT = "HH:MM"

wb = Workbook()

HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
TITLE_FONT = Font(bold=True, size=14, color="1F4E78")
SUB_FONT = Font(italic=True, size=10, color="595959")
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

# ---------------- Blatt 1: Anleitung ----------------
ws = wb.active
ws.title = "Anleitung"
ws["A1"] = "Zeiterfassung – Anleitung (v1.1)"
ws["A1"].font = TITLE_FONT
notes = [
    "1. Im Blatt 'Mitarbeiter' alle Beschäftigten mit Soll-Wochenarbeitszeit und Urlaubsanspruch eintragen.",
    "2. Im Blatt 'Zeiterfassung' jeden Arbeitstag eine Zeile anlegen: Datum (TT.MM.JJJJ), Personalnr., Beginn, Ende (HH:MM), Pausenminuten.",
    "   Nacht-Schichten (Ende am Folgetag) werden automatisch korrekt berechnet. Arbeitszeit und Überstunden werden automatisch ermittelt.",
    "3. Abwesenheiten im Feld 'Status' auswählen: U = Urlaub, K = Krank, F = Feiertag, D = Dienstreise, S = Sonstiges.",
    "4. Das Blatt 'Monatsübersicht' wertet über SUMIFS/COUNTIFS mit numerischem Monats-Schlüssel aus (robust, locale-unabhängig). Monat als Datum TT.MM.JJJJ eintragen (z. B. 01.12.2026).",
    "5. Eingabefelder sind per Datenvalidierung geschützt (Datum, Uhrzeit, Pausenminuten, Status).",
]
for i, n in enumerate(notes, start=3):
    ws.cell(row=i, column=1, value=n).alignment = WRAP
ws.column_dimensions["A"].width = 120
for i in range(3, 3 + len(notes)):
    ws.row_dimensions[i].height = 28

# ---------------- Blatt 2: Mitarbeiter ----------------
ws = wb.create_sheet("Mitarbeiter")
ws["A1"] = "Mitarbeiterstamm"
ws["A1"].font = TITLE_FONT
headers = ["Personalnr.", "Name", "Vorname", "Abteilung", "Soll-Wochenstunden", "Urlaubstage/Jahr", "Eintrittsdatum"]
for c, h in enumerate(headers, start=1):
    ws.cell(row=3, column=c, value=h)
style_header(ws, 3, len(headers))
mitarbeiter = [
    ["MA-001", "Mustermann", "Max", "Vertrieb", 40, 30, date(2020, 3, 1)],
    ["MA-002", "Musterfrau", "Erika", "Buchhaltung", 40, 30, date(2019, 7, 15)],
    ["MA-003", "Beispiel", "Bea", "IT", 38.5, 28, date(2022, 1, 10)],
]
for r, row in enumerate(mitarbeiter, start=4):
    for c, v in enumerate(row, start=1):
        cell = ws.cell(row=r, column=c, value=v)
        cell.border = BORDER
        if c == 7:
            cell.number_format = DATE_FMT
for r in range(7, 54):
    for c in range(1, len(headers) + 1):
        cell = ws.cell(row=r, column=c)
        cell.border = BORDER
        if c == 7:
            cell.number_format = DATE_FMT
dv_date_emp = DataValidation(type="date", operator="between",
                             formula1="DATE(2000,1,1)", formula2="DATE(2100,12,31)",
                             allow_blank=True)
dv_date_emp.error = "Bitte ein gültiges Datum im Format TT.MM.JJJJ eingeben."
dv_date_emp.errorTitle = "Ungültiges Datum"
ws.add_data_validation(dv_date_emp)
dv_date_emp.add("G4:G53")
set_widths(ws, [12, 18, 14, 16, 18, 16, 15])
ws.freeze_panes = "A4"

# ---------------- Blatt 3: Zeiterfassung ----------------
ws = wb.create_sheet("Zeiterfassung")
ws["A1"] = "Tägliche Zeiterfassung"
ws["A1"].font = TITLE_FONT
ws["A2"] = "Status leer = normaler Arbeitstag. U = Urlaub, K = Krank, F = Feiertag, D = Dienstreise, S = Sonstiges. Nacht-Schichten (Ende < Beginn) sind zulässig."
ws["A2"].font = SUB_FONT
headers = ["Datum", "Personalnr.", "Name (automatisch)", "Beginn", "Ende", "Pause (Min)", "Arbeitszeit (h)", "Überstunden (h)", "Status", "Bemerkung", "Monats-Schlüssel (automatisch)"]
for c, h in enumerate(headers, start=1):
    ws.cell(row=4, column=c, value=h)
style_header(ws, 4, len(headers))

FIRST, LAST = 5, 504
for r in range(FIRST, LAST + 1):
    ws.cell(row=r, column=1).number_format = DATE_FMT
    for c in (4, 5):
        ws.cell(row=r, column=c).number_format = TIME_FMT
    # MOD(Ende-Beginn,1) behandelt Nacht-Schichten korrekt
    ws.cell(row=r, column=7, value=f'=IF(OR(D{r}="",E{r}=""),"",ROUND(MOD(E{r}-D{r},1)*24-F{r}/60,2))')
    ws.cell(row=r, column=8, value=f'=IF(G{r}="","",MAX(0,G{r}-8))')
    ws.cell(row=r, column=3, value=f'=IF(B{r}="","",IFERROR(VLOOKUP(B{r},Mitarbeiter!$A$4:$C$53,3,FALSE)&" "&VLOOKUP(B{r},Mitarbeiter!$A$4:$B$53,2,FALSE),"?"))')
    # numerischer Monats-Schlüssel JJJJMM, robust gegen Text/Leerzellen
    ws.cell(row=r, column=11, value=f'=IF(ISNUMBER(A{r}),YEAR(A{r})*100+MONTH(A{r}),"")')
    for c in range(1, len(headers) + 1):
        ws.cell(row=r, column=c).border = BORDER

dv_status = DataValidation(type="list", formula1='"U,K,F,D,S"', allow_blank=True)
dv_status.error = "Bitte U, K, F, D oder S wählen."
dv_status.errorTitle = "Ungültiger Status"
ws.add_data_validation(dv_status)
dv_status.add(f"I{FIRST}:I{LAST}")

dv_date = DataValidation(type="date", operator="between",
                         formula1="DATE(2000,1,1)", formula2="DATE(2100,12,31)",
                         allow_blank=True)
dv_date.error = "Bitte ein gültiges Datum im Format TT.MM.JJJJ eingeben."
dv_date.errorTitle = "Ungültiges Datum"
ws.add_data_validation(dv_date)
dv_date.add(f"A{FIRST}:A{LAST}")

dv_time = DataValidation(type="time", operator="between",
                         formula1="TIME(0,0,0)", formula2="TIME(23,59,59)",
                         allow_blank=True)
dv_time.error = "Bitte eine gültige Uhrzeit im Format HH:MM eingeben."
dv_time.errorTitle = "Ungültige Uhrzeit"
ws.add_data_validation(dv_time)
dv_time.add(f"D{FIRST}:E{LAST}")

dv_pause = DataValidation(type="decimal", operator="between", formula1="0", formula2="720", allow_blank=True)
dv_pause.error = "Pausenminuten zwischen 0 und 720 eingeben."
dv_pause.errorTitle = "Ungültige Pause"
ws.add_data_validation(dv_pause)
dv_pause.add(f"F{FIRST}:F{LAST}")

set_widths(ws, [12, 12, 24, 9, 9, 12, 14, 15, 8, 30, 14])
ws.column_dimensions["K"].hidden = True
ws.freeze_panes = "A5"

# ---------------- Blatt 4: Monatsübersicht ----------------
ws = wb.create_sheet("Monatsübersicht")
ws["A1"] = "Monatsübersicht pro Mitarbeiter"
ws["A1"].font = TITLE_FONT
ws["A2"] = "Monat als Datum im Format TT.MM.JJJJ eintragen (z. B. 01.12.2026). Auswertung via SUMIFS/COUNTIFS über numerischen Monats-Schlüssel – robust und locale-unabhängig."
ws["A2"].font = SUB_FONT
headers = ["Monat", "Personalnr.", "Name (automatisch)", "Ist-Stunden", "Soll-Stunden", "Differenz (h)", "Arbeitstage", "Urlaubstage", "Kranktage", "Feiertage", "Dienstreisen", "Monats-Schlüssel (automatisch)"]
for c, h in enumerate(headers, start=1):
    ws.cell(row=4, column=c, value=h)
style_header(ws, 4, len(headers))

FIRST, LAST = 5, 64
ZE = "Zeiterfassung"
KR = f"{ZE}!$K${FIRST}:$K${504}"
BR = f"{ZE}!$B${FIRST}:$B${504}"
GR = f"{ZE}!$G${FIRST}:$G${504}"
IR = f"{ZE}!$I${FIRST}:$I${504}"
for r in range(FIRST, LAST + 1):
    ws.cell(row=r, column=1).number_format = DATE_FMT
    ws.cell(row=r, column=12, value=f'=IF(ISNUMBER(A{r}),YEAR(A{r})*100+MONTH(A{r}),"")')
    guard = f'OR(NOT(ISNUMBER(A{r})),B{r}="")'
    ws.cell(row=r, column=3, value=f'=IF(B{r}="","",IFERROR(VLOOKUP(B{r},Mitarbeiter!$A$4:$C$53,3,FALSE)&" "&VLOOKUP(B{r},Mitarbeiter!$A$4:$B$53,2,FALSE),"?"))')
    ws.cell(row=r, column=4, value=f'=IF({guard},"",SUMIFS({GR},{KR},$L{r},{BR},$B{r}))')
    ws.cell(row=r, column=5, value=f'=IF({guard},"",IFERROR(ROUND(VLOOKUP(B{r},Mitarbeiter!$A$4:$E$53,5,FALSE)/5*4,2),""))')
    ws.cell(row=r, column=6, value=f'=IF(OR(NOT(ISNUMBER(D{r})),NOT(ISNUMBER(E{r}))),"",ROUND(D{r}-E{r},2))')
    ws.cell(row=r, column=7, value=f'=IF({guard},"",COUNTIFS({KR},$L{r},{BR},$B{r},{IR},""))')
    for col, status in ((8, "U"), (9, "K"), (10, "F"), (11, "D")):
        ws.cell(row=r, column=col, value=f'=IF({guard},"",COUNTIFS({KR},$L{r},{BR},$B{r},{IR},"{status}"))')
    for c in range(1, len(headers) + 1):
        ws.cell(row=r, column=c).border = BORDER

dv_month = DataValidation(type="date", operator="between",
                          formula1="DATE(2000,1,1)", formula2="DATE(2100,12,31)",
                          allow_blank=True)
dv_month.error = "Bitte ein gültiges Datum im Format TT.MM.JJJJ eingeben."
dv_month.errorTitle = "Ungültiges Datum"
ws.add_data_validation(dv_month)
dv_month.add(f"A{FIRST}:A{LAST}")

set_widths(ws, [12, 12, 24, 12, 12, 13, 11, 12, 11, 10, 12, 14])
ws.column_dimensions["L"].hidden = True
ws.freeze_panes = "A5"

wb.save("/workspace/Zeiterfassung_Mitarbeiter_v1.xlsx")
print("Gespeichert: /workspace/Zeiterfassung_Mitarbeiter_v1.xlsx")
