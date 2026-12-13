from datetime import date, timedelta
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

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

# ---------------- Anleitung ----------------
ws = wb.active
ws.title = "Anleitung"
ws["A1"] = "Zeiterfassung 2027 – Monatsvorlage für einen Mitarbeiter"
ws["A1"].font = TITLE_FONT
notes = [
    "1. Im Blatt 'Mitarbeiter' die Daten des einen Mitarbeiters eintragen (Soll-Wochenstunden, Urlaubsanspruch).",
    "2. Blatt 'Feiertage 2027' enthält alle 13 österreichischen gesetzlichen Feiertage 2027.",
    "3. Blatt 'Zeiterfassung 2027' ist für alle 365 Tage des Jahres 2027 vorbereitet. Pro Tag nur Beginn, Ende und Pause ausfüllen.",
    "   Spalten Wochentag, Werktag (Mo–Fr), Feiertag, Monats-Schlüssel und Status (Feiertag = automatisch 'F') werden automatisch befüllt.",
    "   Status an normalen Tagen überschreiben: leer = gearbeitet, U = Urlaub, K = Krank, D = Dienstreise, S = Sonstiges.",
    "4. Blatt 'Auswertung 2027' wertet die Monate Januar–Dezember 2027 automatisch aus.",
    "   Soll-Stunden = (Werktage Mo–Fr ohne Feiertag/Urlaub/Krank) × Tagesarbeitszeit (Soll-Wochenstunden/5).",
    "   Jeder Feiertag, Urlaubstag und Krankenstand an einem Werktag wird mit dem fixen Tagessatz von den zu leistenden Stunden abgezogen.",
    "   Spalte 'Resturlaub' zeigt den verbleibenden Urlaubsanspruch kumulativ zum jeweiligen Monat.",
    "5. Arbeitszeit = (Ende − Beginn) inkl. Nacht-Schichten, abzüglich Pause. Überstunden = Arbeitszeit über 8 h/Tag.",
]
for i, n in enumerate(notes, start=3):
    ws.cell(row=i, column=1, value=n).alignment = WRAP
ws.column_dimensions["A"].width = 120
for i in range(3, 3 + len(notes)):
    ws.row_dimensions[i].height = 28

# ---------------- Mitarbeiter (ein fester Mitarbeiter) ----------------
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

# ---------------- Feiertage 2027 (Österreich) ----------------
ws = wb.create_sheet("Feiertage 2027")
ws["A1"] = "Österreichische gesetzliche Feiertage 2027"
ws["A1"].font = TITLE_FONT
for c, h in enumerate(["Datum", "Feiertag", "Wochentag"], start=1):
    ws.cell(row=3, column=c, value=h)
style_header(ws, 3, 3)
oster = date(2027, 3, 28)
feiertage = [
    (date(2027, 1, 1), "Neujahr"),
    (date(2027, 1, 6), "Heilige Drei Könige"),
    (oster + timedelta(days=1), "Ostermontag"),
    (date(2027, 5, 1), "Staatsfeiertag (Tag der Arbeit)"),
    (oster + timedelta(days=39), "Christi Himmelfahrt"),
    (oster + timedelta(days=50), "Pfingstmontag"),
    (oster + timedelta(days=60), "Fronleichnam"),
    (date(2027, 8, 15), "Mariä Himmelfahrt"),
    (date(2027, 10, 26), "Nationalfeiertag"),
    (date(2027, 11, 1), "Allerheiligen"),
    (date(2027, 12, 8), "Mariä Empfängnis"),
    (date(2027, 12, 25), "Christtag (1. Weihnachtsfeiertag)"),
    (date(2027, 12, 26), "Stefanitag (2. Weihnachtsfeiertag)"),
]
for r, (d, name) in enumerate(feiertage, start=4):
    ws.cell(row=r, column=1, value=d).number_format = DATE_FMT
    ws.cell(row=r, column=2, value=name)
    ws.cell(row=r, column=3, value=f'=CHOOSE(WEEKDAY(A{r},2),"Mo","Di","Mi","Do","Fr","Sa","So")')
    for c in range(1, 4):
        ws.cell(row=r, column=c).border = BORDER
        ws.cell(row=r, column=c).fill = HOLIDAY_FILL
set_widths(ws, [13, 34, 10])
ws.freeze_panes = "A4"

# ---------------- Zeiterfassung 2027 (365 Tage vorbefüllt) ----------------
ws = wb.create_sheet("Zeiterfassung 2027")
ws["A1"] = "Zeiterfassung 2027 – alle Tage vorbefüllt (01.01.–31.12.2027)"
ws["A1"].font = TITLE_FONT
ws["A2"] = "Nur Beginn, Ende, Pause und ggf. Status ausfüllen. Werktag = Mo–Fr. Feiertage laut Blatt 'Feiertage 2027'."
ws["A2"].font = SUB_FONT
headers = ["Datum", "Personalnr.", "Name (automatisch)", "Beginn", "Ende", "Pause (Min)",
           "Arbeitszeit (h)", "Überstunden (h)", "Status", "Feiertag?", "Werktag?", "Wochentag",
           "Monats-Schlüssel", "Bemerkung"]
for c, h in enumerate(headers, start=1):
    ws.cell(row=4, column=c, value=h)
style_header(ws, 4, len(headers))

FIRST, LAST = 5, 369
FT = "'Feiertage 2027'!$A$4:$A$16"
for r in range(FIRST, LAST + 1):
    d = date(2027, 1, 1) + timedelta(days=r - FIRST)
    ws.cell(row=r, column=1, value=d).number_format = DATE_FMT
    ws.cell(row=r, column=2, value="=Mitarbeiter!$A$4")
    ws.cell(row=r, column=3, value='=Mitarbeiter!$C$4&" "&Mitarbeiter!$B$4')
    for c in (4, 5):
        ws.cell(row=r, column=c).number_format = TIME_FMT
    ws.cell(row=r, column=7, value=f'=IF(OR(D{r}="",E{r}=""),"",ROUND(MOD(E{r}-D{r},1)*24-F{r}/60,2))')
    ws.cell(row=r, column=8, value=f'=IF(G{r}="","",MAX(0,G{r}-8))')
    ws.cell(row=r, column=10, value=f'=IF(COUNTIF({FT},A{r})>0,"Ja","Nein")')
    ws.cell(row=r, column=9, value=f'=IF(J{r}="Ja","F","")')
    ws.cell(row=r, column=11, value=f'=IF(WEEKDAY(A{r},2)<=5,"Ja","Nein")')
    ws.cell(row=r, column=12, value=f'=CHOOSE(WEEKDAY(A{r},2),"Mo","Di","Mi","Do","Fr","Sa","So")')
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

# ---------------- Auswertung 2027 (Jan–Dez) ----------------
ws = wb.create_sheet("Auswertung 2027")
ws["A1"] = "Monatsauswertung 2027"
ws["A1"].font = TITLE_FONT
ws["A2"] = "Soll-Stunden = Werktage (Mo–Fr ohne Feiertag) × tägliche Soll-Arbeitszeit (Soll-Wochenstunden/5)."
ws["A2"].font = SUB_FONT
headers = ["Monat", "Monats-Schlüssel", "Ist-Stunden", "Soll-Stunden", "Differenz (h)", "Gearbeitete Tage",
           "Urlaub", "Resturlaub", "Krank", "Feiertage", "Dienstreisen", "Sonstiges", "Überstunden (h)"]
for c, h in enumerate(headers, start=1):
    ws.cell(row=4, column=c, value=h)
style_header(ws, 4, len(headers))

ZE = "'Zeiterfassung 2027'"
MR = f"{ZE}!$M$5:$M$369"
GR = f"{ZE}!$G$5:$G$369"
HR = f"{ZE}!$H$5:$H$369"
IR = f"{ZE}!$I$5:$I$369"
JR = f"{ZE}!$J$5:$J$369"
KR = f"{ZE}!$K$5:$K$369"
for i in range(12):
    r = 5 + i
    m = date(2027, i + 1, 1)
    ws.cell(row=r, column=1, value=m).number_format = "MMMM YYYY"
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
# Jahressumme
r = 17
ws.cell(row=r, column=1, value="Gesamt 2027").font = Font(bold=True)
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

wb.save("/workspace/Zeiterfassung_2027_Monatsvorlage.xlsx")
print("Gespeichert: /workspace/Zeiterfassung_2027_Monatsvorlage.xlsx")
