from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from datetime import date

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
ws["A1"] = "Zeiterfassung – Anleitung"
ws["A1"].font = TITLE_FONT
notes = [
    "1. Im Blatt 'Mitarbeiter' alle Beschäftigten mit Soll-Wochenarbeitszeit und Urlaubsanspruch eintragen.",
    "2. Im Blatt 'Zeiterfassung' jeden Arbeitstag eine Zeile anlegen: Datum, Mitarbeiter, Beginn, Ende, Pausenminuten.",
    "   Arbeitszeit und Überstunden werden automatisch berechnet.",
    "3. Abwesenheiten (Urlaub, Krank, Feiertag, Dienstreise ...) im Feld 'Status' auswählen; dann zählen sie nicht als Arbeitszeit.",
    "4. Das Blatt 'Monatsübersicht' fasst Ist-/Soll-Stunden, Urlaubs- und Kranktage pro Mitarbeiter und Monat automatisch zusammen.",
    "5. Alle Summen aktualisieren sich automatisch, sobald neue Zeilen eingetragen werden.",
]
for i, n in enumerate(notes, start=3):
    ws.cell(row=i, column=1, value=n).alignment = WRAP
ws.column_dimensions["A"].width = 110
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
            cell.number_format = "DD.MM.YYYY"
for r in range(7, 54):
    for c in range(1, len(headers) + 1):
        ws.cell(row=r, column=c).border = BORDER
set_widths(ws, [12, 18, 14, 16, 18, 16, 15])
ws.freeze_panes = "A4"

# ---------------- Blatt 3: Zeiterfassung ----------------
ws = wb.create_sheet("Zeiterfassung")
ws["A1"] = "Tägliche Zeiterfassung"
ws["A1"].font = TITLE_FONT
ws["A2"] = "Status leer = normaler Arbeitstag. Abwesenheit: U = Urlaub, K = Krank, F = Feiertag, D = Dienstreise, S = Sonstiges."
ws["A2"].font = SUB_FONT
headers = ["Datum", "Personalnr.", "Name (automatisch)", "Beginn", "Ende", "Pause (Min)", "Arbeitszeit (h)", "Überstunden (h)", "Status", "Bemerkung"]
for c, h in enumerate(headers, start=1):
    ws.cell(row=4, column=c, value=h)
style_header(ws, 4, len(headers))

FIRST, LAST = 5, 504
for r in range(FIRST, LAST + 1):
    ws.cell(row=r, column=1).number_format = "DD.MM.YYYY"
    for c in (4, 5):
        ws.cell(row=r, column=c).number_format = "HH:MM"
    ws.cell(row=r, column=7, value=f'=IF(OR(D{r}="",E{r}=""),"",ROUND((E{r}-D{r})*24-F{r}/60,2))')
    ws.cell(row=r, column=8, value=f'=IF(G{r}="","",MAX(0,G{r}-8))')
    ws.cell(row=r, column=3, value=f'=IF(B{r}="","",IFERROR(VLOOKUP(B{r},Mitarbeiter!$A$4:$C$53,3,FALSE)&" "&VLOOKUP(B{r},Mitarbeiter!$A$4:$B$53,2,FALSE),"?"))')
    for c in range(1, len(headers) + 1):
        ws.cell(row=r, column=c).border = BORDER

dv_status = DataValidation(type="list", formula1='"U,K,F,D,S"', allow_blank=True)
dv_status.error = "Bitte U, K, F, D oder S wählen."
dv_status.errorTitle = "Ungültiger Status"
ws.add_data_validation(dv_status)
dv_status.add(f"I{FIRST}:I{LAST}")

set_widths(ws, [12, 12, 24, 9, 9, 12, 14, 15, 8, 30])
ws.freeze_panes = "A5"

# ---------------- Blatt 4: Monatsübersicht ----------------
ws = wb.create_sheet("Monatsübersicht")
ws["A1"] = "Monatsübersicht pro Mitarbeiter"
ws["A1"].font = TITLE_FONT
ws["A2"] = "Monat im Format MM.JJJJ eintragen (z. B. 01.2025). Alle Werte werden per Formel aus 'Zeiterfassung' berechnet."
ws["A2"].font = SUB_FONT
headers = ["Monat", "Personalnr.", "Name (automatisch)", "Ist-Stunden", "Soll-Stunden", "Differenz (h)", "Arbeitstage", "Urlaubstage", "Kranktage", "Feiertage", "Dienstreisen"]
for c, h in enumerate(headers, start=1):
    ws.cell(row=4, column=c, value=h)
style_header(ws, 4, len(headers))

FIRST, LAST = 5, 64
ZE = "Zeiterfassung"
for r in range(FIRST, LAST + 1):
    ws.cell(row=r, column=3, value=f'=IF(B{r}="","",IFERROR(VLOOKUP(B{r},Mitarbeiter!$A$4:$C$53,3,FALSE)&" "&VLOOKUP(B{r},Mitarbeiter!$A$4:$B$53,2,FALSE),"?"))')
    ws.cell(row=r, column=4, value=(
        f'=IF(OR(A{r}="",B{r}=""),"",SUMPRODUCT((TEXT({ZE}!$A${5}:$A${504},"MM.YYYY")=TEXT(DATEVALUE("01."&A{r}),"MM.YYYY"))'
        f'*({ZE}!$B${5}:$B${504}=B{r})*IFERROR({ZE}!$G${5}:$G${504},0)))'
    ))
    ws.cell(row=r, column=5, value=f'=IF(OR(A{r}="",B{r}=""),"",ROUND(IFERROR(VLOOKUP(B{r},Mitarbeiter!$A$4:$E$53,5,FALSE),0)/5*4,2))')
    ws.cell(row=r, column=6, value=f'=IF(OR(D{r}="",E{r}=""),"",ROUND(D{r}-E{r},2))')
    ws.cell(row=r, column=7, value=(
        f'=IF(OR(A{r}="",B{r}=""),"",SUMPRODUCT((TEXT({ZE}!$A${5}:$A${504},"MM.YYYY")=TEXT(DATEVALUE("01."&A{r}),"MM.YYYY"))'
        f'*({ZE}!$B${5}:$B${504}=B{r})*({ZE}!$I${5}:$I${504}=""))'
    ))
    for col, status in ((8, "U"), (9, "K"), (10, "F"), (11, "D")):
        ws.cell(row=r, column=col, value=(
            f'=IF(OR(A{r}="",B{r}=""),"",SUMPRODUCT((TEXT({ZE}!$A${5}:$A${504},"MM.YYYY")=TEXT(DATEVALUE("01."&A{r}),"MM.YYYY"))'
            f'*({ZE}!$B${5}:$B${504}=B{r})*({ZE}!$I${5}:$I${504}="{status}")))'
        ))
    for c in range(1, len(headers) + 1):
        ws.cell(row=r, column=c).border = BORDER

set_widths(ws, [10, 12, 24, 12, 12, 13, 11, 12, 11, 10, 12])
ws.freeze_panes = "A5"

wb.save("/workspace/Zeiterfassung_Mitarbeiter.xlsx")
print("Gespeichert: /workspace/Zeiterfassung_Mitarbeiter.xlsx")
