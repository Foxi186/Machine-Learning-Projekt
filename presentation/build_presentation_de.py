"""Builds presentation/presentation_de.pptx: German version of the slides, for studying and rehearsing.

The submitted and presented version must be in English (course rule): presentation/presentation.pptx.
Run from the repository root:  python presentation/build_presentation_de.py
All numbers come from the executed notebook rental_price_prediction.ipynb. The figures keep their English labels.
"""
from pathlib import Path

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / 'figures'
OUT = ROOT / 'presentation' / 'presentation_de.pptx'

# ------------------------------------------------------------------ design tokens (same as the English deck)
NAVY = RGBColor(0x0F, 0x23, 0x40)
BLUE = RGBColor(0x2A, 0x78, 0xD6)
ORANGE = RGBColor(0xEB, 0x68, 0x34)
TINT = RGBColor(0xEE, 0xF4, 0xFC)
TINT2 = RGBColor(0xCD, 0xE2, 0xFB)
INK = RGBColor(0x1B, 0x1B, 0x1B)
MUTED = RGBColor(0x52, 0x51, 0x4E)
GREY = RGBColor(0x8A, 0x89, 0x84)
PILL = RGBColor(0xEC, 0xEE, 0xF2)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
ICE = RGBColor(0xB7, 0xD3, 0xF6)
FONT = 'Calibri'

STEPS = ['1 Business Case', '2 Daten', '3 Vorverarbeitung', '4 Data Mining', '5 Tuning', '6 Evaluation', '7 Diskussion']

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


# ------------------------------------------------------------------ helpers
def text(slide, x, y, w, h, content, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         italic=False, margin=0.0, spacing=None, name=None):
    """content: str or list of paragraphs; a paragraph is str or list of (text, {opts}) runs."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        box.name = name
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for side in ('margin_left', 'margin_right', 'margin_top', 'margin_bottom'):
        setattr(tf, side, Inches(margin))
    paragraphs = content if isinstance(content, list) else [content]
    for i, para in enumerate(paragraphs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if spacing:
            p.space_after = Pt(spacing)
        runs = para if isinstance(para, list) else [(para, {})]
        for run_text, opts in runs:
            r = p.add_run()
            # keep numbers together with % and $ (German format "285 $")
            r.text = run_text.replace(' %', ' %').replace(' $', ' $')
            f = r.font
            f.name = FONT
            f.size = Pt(opts.get('size', size))
            f.bold = opts.get('bold', bold)
            f.italic = opts.get('italic', italic)
            f.color.rgb = opts.get('color', color)
    return box


def bullets(slide, x, y, w, h, items, size=16, color=INK, spacing=8, bullet_color=BLUE):
    """Real PowerPoint bullets (coloured square, hanging indent)."""
    paras = [item if isinstance(item, list) else [(item, {})] for item in items]
    box = text(slide, x, y, w, h, paras, size=size, color=color, spacing=spacing)
    indent = int(Inches(0.26))
    for p in box.text_frame.paragraphs:
        pPr = p._p.get_or_add_pPr()
        pPr.set('marL', str(indent))
        pPr.set('indent', str(-indent))
        bu_clr = etree.SubElement(pPr, qn('a:buClr'))
        etree.SubElement(bu_clr, qn('a:srgbClr')).set('val', str(bullet_color))
        etree.SubElement(pPr, qn('a:buFont')).set('typeface', 'Arial')
        etree.SubElement(pPr, qn('a:buChar')).set('char', '▪')
    return box


def rect(slide, x, y, w, h, fill, rounded=True, radius=0.08, line=None):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,
                                   Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(1)
    shape.shadow.inherit = False
    if rounded:
        shape.adjustments[0] = radius
    return shape


def circle(slide, x, y, d, fill, label, size=16, color=WHITE):
    shape = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.fill.background()
    shape.shadow.inherit = False
    tf = shape.text_frame
    for side in ('margin_left', 'margin_right', 'margin_top', 'margin_bottom'):
        setattr(tf, side, Inches(0))
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.name = FONT
    r.font.size = Pt(size)
    r.font.bold = True
    r.font.color.rgb = color
    return shape


def arrow(slide, x, y, w, h, fill=GREY):
    shape = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


def picture(slide, name, x, y, w=None, h=None):
    """Insert a figure, keeping its aspect ratio inside the box (w, h)."""
    path = FIG / name
    iw, ih = Image.open(path).size
    ratio = iw / ih
    if w is not None and h is not None:
        if w / h > ratio:
            new_w = h * ratio
            x, w = x + (w - new_w) / 2, new_w
        else:
            new_h = w / ratio
            y, h = y + (h - new_h) / 2, new_h
    elif w is not None:
        h = w / ratio
    else:
        w = h * ratio
    return slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))


def tracker(slide, active, dark=False):
    """Process tracker at the bottom: shows where we are in the data mining process."""
    x, y, w, h, gap = 0.6, 6.92, 1.62, 0.3, 0.08
    for i, label in enumerate(STEPS):
        is_active = (i + 1) == active
        fill = BLUE if is_active else (RGBColor(0x1F, 0x3A, 0x60) if dark else PILL)
        color = WHITE if is_active else (ICE if dark else GREY)
        pill = rect(slide, x + i * (w + gap), y, w, h, fill, radius=0.5)
        tf = pill.text_frame
        for side in ('margin_left', 'margin_right', 'margin_top', 'margin_bottom'):
            setattr(tf, side, Inches(0))
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = label
        r.font.name = FONT
        r.font.size = Pt(10.5)
        r.font.bold = is_active
        r.font.color.rgb = color


def page_number(slide, n, dark=False):
    text(slide, 12.25, 6.92, 0.5, 0.3, str(n), size=11, color=ICE if dark else GREY, align=PP_ALIGN.RIGHT,
         anchor=MSO_ANCHOR.MIDDLE)


def title(slide, content, dark=False, size=32):
    text(slide, 0.6, 0.38, 12.1, 0.75, content, size=size, bold=True, color=WHITE if dark else NAVY,
         anchor=MSO_ANCHOR.MIDDLE, name='Title')


def subtitle(slide, content, dark=False):
    text(slide, 0.6, 1.08, 12.1, 0.45, content, size=17, color=ICE if dark else MUTED, name='Subtitle')


def new_slide(dark=False):
    slide = prs.slides.add_slide(BLANK)
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = NAVY if dark else WHITE
    return slide


def notes(slide, presenter, body):
    slide.notes_slide.notes_text_frame.text = f'Vortrag: {presenter}\n\n{body.strip()}'


def stat(slide, x, y, w, value, label, value_color=BLUE, size=40, label_color=MUTED, label_size=13):
    text(slide, x, y, w, 0.75, value, size=size, bold=True, color=value_color)
    text(slide, x, y + size / 72 * 1.3 + 0.05, w, 0.6, label, size=label_size, color=label_color)


def card(slide, x, y, w, h, heading, body, number=None, fill=TINT, heading_color=NAVY, body_size=14):
    rect(slide, x, y, w, h, fill)
    top = y + 0.22
    if number is not None:
        text(slide, x + 0.25, top, w - 0.5, 0.65, number, size=30, bold=True, color=BLUE)
        top += 0.7
    text(slide, x + 0.25, top, w - 0.5, 0.45, heading, size=17, bold=True, color=heading_color)
    text(slide, x + 0.25, top + 0.45, w - 0.5, h - (top - y) - 0.55, body, size=body_size, color=INK)


page = 0


def next_page():
    global page
    page += 1
    return page


# ================================================================== HAUPTFOLIEN
# 1 ---------------------------------------------------------------- Titel
s = new_slide(dark=True)
next_page()
text(s, 0.8, 0.75, 7.5, 0.4, 'MACHINE LEARNING · GRUPPENPROJEKT · GRUPPE 5', size=14, bold=True, color=ICE)
text(s, 0.8, 1.35, 7.6, 2.0, 'Mietpreise in den USA vorhersagen', size=46, bold=True, color=WHITE)
text(s, 0.8, 3.25, 7.4, 0.9, 'Eine Regression auf 10.000 US-Mietinseraten\n(UCI-Datensatz „Apartment for Rent Classified“)',
     size=18, color=ICE)
text(s, 0.8, 4.75, 7.6, 1.2, [
    [('Simon Fuchs · Moritz Schnetzer · Nils Gall', {})],
    [('Theresia Fischer · Florian Andreas Knaak', {})],
], size=16, color=WHITE, spacing=4)
text(s, 0.8, 5.85, 7.6, 0.4, 'HWG Ludwigshafen · HWS 2026/27 · Yannik Hahn · 10. Dezember 2026', size=13, color=ICE)
rect(s, 8.95, 1.35, 3.6, 4.2, RGBColor(0x1F, 0x3A, 0x60), radius=0.06)
text(s, 9.25, 1.65, 3.0, 0.4, 'Monatsmiete im Median', size=15, color=ICE)
text(s, 9.25, 2.1, 3.1, 1.0, '1.270 $', size=58, bold=True, color=WHITE)
text(s, 9.25, 3.2, 3.0, 0.4, 'aber von 200 $ bis 25.000 $', size=15, color=ICE)
text(s, 9.25, 4.05, 3.0, 1.3, 'Kann ein Modell die Miete einer Anzeige aus ihren Merkmalen schätzen?', size=16, bold=True,
     color=WHITE)
notes(s, 'Simon Fuchs', """
Guten Morgen zusammen, wir sind Gruppe 5. Stellt euch vor, ihr wollt in den USA eine Wohnung vermieten oder sucht eine: Was ist eine faire Monatsmiete?
In unseren Daten kostet eine typische Wohnung etwa 1.270 Dollar, die Preise reichen aber von 200 bis 25.000 Dollar.
Unsere Frage: Kann ein Modell die Miete allein aus den Angaben in einer Online-Anzeige schätzen? Wir führen euch durch den kompletten Data-Mining-Prozess, und jede und jeder von uns stellt einen Teil vor.
""")

# 2 ---------------------------------------------------------------- Business Case
s = new_slide()
n = next_page()
title(s, 'Use Case: ein fairer Preisvorschlag für jede Anzeige')
subtitle(s, 'Vorhersage der Monatsmiete (USD) aus den Merkmalen einer Anzeige → überwachtes Lernen, Regression')
rect(s, 0.6, 1.85, 3.6, 1.5, TINT)
text(s, 0.85, 2.0, 3.2, 0.4, 'Eingabe: die Anzeige', size=16, bold=True, color=NAVY)
text(s, 0.85, 2.42, 3.2, 0.9, 'Größe, Schlafzimmer, Bäder, Lage, Ausstattung, Haustierregel', size=14)
arrow(s, 4.35, 2.42, 0.55, 0.36)
rect(s, 5.05, 1.85, 3.0, 1.5, BLUE)
text(s, 5.25, 2.0, 2.6, 1.2, [[('Regressionsmodell', {'bold': True, 'size': 18})], [('trainiert auf 8.000 Anzeigen', {'size': 14})]],
     color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
arrow(s, 8.2, 2.42, 0.55, 0.36)
rect(s, 8.9, 1.85, 3.85, 1.5, TINT)
text(s, 9.15, 2.0, 3.4, 0.4, 'Ausgabe: geschätzte Miete', size=16, bold=True, color=NAVY)
text(s, 9.15, 2.42, 3.4, 0.9, 'z. B. „ca. 1.450 $ pro Monat“ für 900 sqft mit zwei Schlafzimmern', size=14)
y0 = 3.75
for i, (letter, head, body) in enumerate([
    ('V', 'Vermieter', 'Datenbasierter Angebotspreis: nicht zu hoch (lange Leerstände), nicht zu niedrig (entgangene Einnahmen).'),
    ('M', 'Mieter', 'Prüfen, ob ein Angebot im Vergleich zu ähnlichen Wohnungen in der Gegend fair ist.'),
    ('P', 'Plattformen', 'Beim Erstellen einer Anzeige einen Preis vorschlagen und Anzeigen markieren, die weit von der Prognose abweichen (Tippfehler, Betrug).'),
]):
    x = 0.6 + i * 4.1
    rect(s, x, y0, 3.95, 2.85, TINT)
    circle(s, x + 0.3, y0 + 0.3, 0.7, BLUE if i < 2 else ORANGE, letter, size=22)
    text(s, x + 1.2, y0 + 0.42, 2.6, 0.5, head, size=19, bold=True, color=NAVY)
    text(s, x + 0.3, y0 + 1.2, 3.4, 1.55, body, size=15)
tracker(s, 1)
page_number(s, n)
notes(s, 'Simon Fuchs', """
Wir sagen die Monatsmiete in Dollar vorher. Die Eingabe ist das, was ein Vermieter in eine Anzeige schreibt: Größe, Zimmer, Lage, Ausstattung und die Haustierregel. Die Zielgröße ist eine kontinuierliche Zahl, also ist das überwachtes Lernen, genauer eine Regression.
Wer profitiert davon? Vermieter bekommen einen datenbasierten Angebotspreis. Mieter können prüfen, ob ein Angebot fair ist. Und Plattformen können automatisch einen Preis vorschlagen und Anzeigen markieren, die weit von der Prognose abweichen.
Damit das Modell nützlich ist, muss es eine naive Baseline klar schlagen, die für jede Wohnung denselben Preis vorhersagt.
""")

# 3 ---------------------------------------------------------------- Datenüberblick
s = new_slide()
n = next_page()
title(s, 'Die Daten: 10.000 US-Mietinserate aus dem Jahr 2019')
subtitle(s, 'UCI Machine Learning Repository, Datensatz 555, 10K-Version · Semikolon-getrennt, Windows-1252-kodiert')
for i, (value, label) in enumerate([('10.000', 'Inserate (Zeilen)'), ('22', 'Attribute (Spalten)'),
                                    ('51', 'Bundesstaaten inkl. DC, > 1.500 Städte'), ('2019', 'gesammelt im September und Dezember')]):
    stat(s, 0.6 + i * 3.1, 1.75, 2.9, value, label)
groups = [
    ('Größe', 'numerisch', ['square_feet', 'bedrooms', 'bathrooms']),
    ('Lage', 'nominal / numerisch', ['state', 'cityname', 'latitude, longitude', 'address (Text)']),
    ('Anzeigendetails', 'nominal', ['amenities (Liste mit 27)', 'pets_allowed', 'has_photo', 'source (Website)', 'time']),
    ('Preis und Text', 'Zielgröße / Text', ['price  ← ZIELGRÖSSE', 'price_display', 'title, body (Text)', 'currency, fee, price_type']),
]
for i, (head, kind, items) in enumerate(groups):
    x = 0.6 + i * 3.1
    rect(s, x, 3.35, 2.95, 3.3, TINT)
    text(s, x + 0.25, 3.5, 2.5, 0.45, head, size=18, bold=True, color=NAVY)
    text(s, x + 0.25, 3.92, 2.5, 0.35, kind, size=12, italic=True, color=MUTED)
    paras = []
    for it in items:
        if 'ZIEL' in it:
            paras.append([(it, {'bold': True, 'color': ORANGE})])
        else:
            paras.append(it)
    text(s, x + 0.25, 4.35, 2.55, 2.2, paras, size=14, spacing=5)
tracker(s, 2)
page_number(s, n)
notes(s, 'Simon Fuchs', """
Die Daten stammen aus dem UCI-Repository: 10.000 Wohnungsanzeigen von US-Websites, gesammelt im September und Dezember 2019, mit 22 Attributen.
Wir haben sie in Gruppen eingeteilt: Größe, Lage, Anzeigendetails und den Preis, unsere Zielgröße, dazu einige Textspalten.
Ein praktisches Detail: Die Datei ist mit Semikolons getrennt und nicht UTF-8-kodiert, deshalb lesen wir sie mit der Kodierung Windows-1252 ein.
Moritz zeigt euch jetzt, was wir in den Daten gefunden haben.
""")

# 4 ---------------------------------------------------------------- Zielverteilung
s = new_slide()
n = next_page()
title(s, 'Stark rechtsschiefe Mieten → wir modellieren log(price)')
picture(s, '01_target_distribution.png', 0.6, 1.3, w=12.1, h=4.2)
stat(s, 0.6, 5.5, 3.0, '1.270 $', 'Median der Miete (Mittelwert 1.486 $)', size=30)
stat(s, 3.9, 5.5, 3.3, '14 → 0,7', 'Schiefe von price → von log(price)', size=30, value_color=ORANGE)
text(s, 7.6, 5.55, 5.15, 1.25, 'Wenige teure Wohnungen erzeugen einen langen Ausläufer. Auf der Log-Skala sind Fehler relativ: '
     '200 $ daneben ist bei 800 $ viel, bei 5.000 $ wenig.', size=14, color=INK)
tracker(s, 2)
page_number(s, n)
notes(s, 'Moritz Schnetzer', """
Wir fangen mit der Zielgröße an. Die meisten Wohnungen kosten zwischen 800 und 2.000 Dollar, aber ein langer Ausläufer teurer Wohnungen zieht den Mittelwert über den Median. Die Schiefe liegt bei etwa 14.
Nach einer Log-Transformation, rechts, ist die Verteilung fast symmetrisch. Deshalb trainieren wir unsere Modelle auf dem logarithmierten Preis und rechnen die Vorhersagen zurück in Dollar.
Diese Entscheidung haben wir auch mit Kreuzvalidierung geprüft; Nils zeigt gleich das Ergebnis.
""")

# 5 ---------------------------------------------------------------- Lage
s = new_slide()
n = next_page()
title(s, 'Die Lage treibt den Preis: Küsten bis zu dreimal teurer')
picture(s, '06_map_price_per_sqft.png', 0.5, 1.4, w=8.7, h=5.3)
x = 9.45
rect(s, x, 1.6, 3.3, 2.25, TINT)
text(s, x + 0.25, 1.75, 2.9, 0.4, 'Monatsmiete im Median', size=15, color=MUTED)
text(s, x + 0.25, 2.15, 2.9, 1.6, [
    [('Kalifornien  ', {'size': 16}), ('2.395 $', {'bold': True, 'color': NAVY, 'size': 22})],
    [('Kentucky  ', {'size': 16}), ('780 $', {'bold': True, 'color': NAVY, 'size': 22})],
], spacing=6)
bullets(s, x, 4.15, 3.35, 2.6, [
    'Größe ist der stärkste Einzelfaktor, aber gleich große Wohnungen unterscheiden sich bis zum 3-Fachen',
    'Viele Koordinaten sind nur Stadtmittelpunkte (512 Inserate teilen sich einen Punkt in Austin)',
], size=14)
tracker(s, 2)
page_number(s, n)
notes(s, 'Moritz Schnetzer', """
Das zweite große Muster ist die Lage. Jeder Punkt ist eine Anzeige, eingefärbt nach dem Preis pro Quadratfuß; je dunkler, desto teurer.
Man sieht die teuren Küsten: die Bay Area, Los Angeles, Seattle und die Ostküste. Der Mittlere Westen und der Süden sind deutlich günstiger. Der Median der Miete liegt in Kalifornien bei etwa 2.400 Dollar, in Kentucky bei etwa 800.
Die Größe ist der stärkste Einzelfaktor, aber gleich große Wohnungen können sich um den Faktor drei unterscheiden, vor allem wegen der Lage.
Ein Datenqualitätsproblem: Viele Koordinaten sind nur der Stadtmittelpunkt.
""")

# 6 ---------------------------------------------------------------- Datenprobleme
s = new_slide()
n = next_page()
title(s, 'Datenprobleme: fehlende Werte, Fehleinträge und Data Leakage')
card(s, 0.6, 1.45, 3.9, 3.45, 'Fehlende Werte',
     'pets_allowed 42 %, amenities 35 %. Fehlend heißt „nicht angegeben“ → eigene Kategorie, Zeilen bleiben. '
     'Wenige fehlende Staaten, Zimmer und Koordinaten werden in der Pipeline ergänzt.', number='42 %')
card(s, 4.72, 1.45, 3.9, 3.45, 'Unmögliche Einträge',
     'Ein Studio für 52.500 $ im Monat, eine Wohnung mit einem Schlafzimmer und 40.000 sqft. Der Preis pro sqft '
     '(nur zur Analyse!) zeigt 4 klare Fehler → entfernt.', number='52.500 $')
card(s, 8.84, 1.45, 3.9, 3.45, 'Data Leakage',
     'price_display ist eine Kopie der Zielgröße. Die Beschreibung enthält in 70 % der Inserate den genauen Preis → beides gestrichen.',
     number='70 %', heading_color=ORANGE)
picture(s, '09_outliers.png', 0.6, 5.05, w=7.0, h=1.75)
rect(s, 7.9, 5.15, 4.85, 1.55, TINT)
text(s, 8.15, 5.2, 4.4, 1.45, [[('Die meisten Ausreißer sind echt: ', {'bold': True}),
                                ('z. B. Häuser mit 6 Schlafzimmern in Montecito für 25.000 $ → bleiben; der Log-Zielwert begrenzt ihren Einfluss.', {})]],
     size=14, anchor=MSO_ANCHOR.MIDDLE)
tracker(s, 2)
page_number(s, n)
notes(s, 'Moritz Schnetzer', """
Wir haben drei Arten von Datenproblemen gefunden.
Erstens fehlende Werte: 42 Prozent der Anzeigen haben keine Haustierregel und 35 Prozent keine Ausstattung. Fehlend heißt hier „nicht angegeben“, deshalb behalten wir diese Zeilen und nutzen eine eigene Kategorie.
Zweitens unmögliche Einträge, etwa ein Studio für 52.500 Dollar oder eine Wohnung mit 40.000 Quadratfuß. Den Preis pro Quadratfuß haben wir nur genutzt, um solche Fehler zu finden, nie als Feature, und vier Einträge entfernt. Die meisten anderen Ausreißer, zum Beispiel Luxushäuser, sind echt und bleiben drin.
Drittens, und am wichtigsten, Data Leakage: price_display ist eine Kopie des Preises, und die Beschreibung enthält in 70 Prozent der Anzeigen den genauen Preis. Beides haben wir gestrichen, sonst würde das Modell die Antwort einfach ablesen. Nils macht weiter.
""")

# 7 ---------------------------------------------------------------- Bereinigung + Features
s = new_slide()
n = next_page()
title(s, 'Vorverarbeitung: Bereinigung und neue Features')
text(s, 0.6, 1.5, 12, 0.4, 'Zeilenfilter: wir entfernen nur 11 von 10.000 Inseraten', size=18, bold=True, color=NAVY)
steps = [('10.000', 'Rohdaten'), ('9.998', 'nur Monatspreise'), ('9.994', 'nur Apartments'),
         ('9.990', 'plausibler Preis pro sqft'), ('9.989', 'ohne Duplikat')]
for i, (num, lab) in enumerate(steps):
    x = 0.6 + i * 2.48
    rect(s, x, 2.0, 2.15, 1.25, TINT if i < 4 else BLUE)
    text(s, x + 0.15, 2.08, 1.85, 0.55, num, size=24, bold=True, color=BLUE if i < 4 else WHITE, align=PP_ALIGN.CENTER)
    text(s, x + 0.1, 2.65, 1.95, 0.5, lab, size=13, color=INK if i < 4 else WHITE, align=PP_ALIGN.CENTER)
    if i < 4:
        arrow(s, x + 2.19, 2.47, 0.25, 0.3)
text(s, 0.6, 3.55, 6, 0.4, 'Feature Engineering', size=18, bold=True, color=NAVY)
bullets(s, 0.6, 4.0, 6.0, 2.7, [
    [('27 Ausstattungs-Flags', {'bold': True}), (' (0/1) + Anzahl der Ausstattungsmerkmale', {})],
    [('log(square_feet)', {'bold': True}), (': Log-Preis hängt linear von der Log-Größe ab', {})],
    [('pets_allowed', {'bold': True}), (': fehlend → „Not specified“', {})],
    [('Vor jedem Split mischen', {'bold': True}), (': die Datei ist nach Größe sortiert!', {})],
], size=15)
text(s, 7.05, 3.55, 5.7, 0.4, 'Gestrichene Spalten', size=18, bold=True, color=NAVY)
rect(s, 7.05, 4.0, 5.7, 2.3, TINT)
text(s, 7.3, 4.12, 5.3, 2.4, [
    [('price_display, title, body', {'bold': True}), ('  Leakage', {'color': ORANGE, 'bold': True})],
    [('id', {'bold': True}), ('  Kennung ohne Bedeutung', {})],
    [('currency, fee, category, price_type', {'bold': True}), ('  konstant', {})],
    [('cityname, address', {'bold': True}), ('  > 1.500 Werte → Koordinaten', {})],
    [('time', {'bold': True}), ('  nur das Sammeldatum', {})],
], size=14, spacing=6)
tracker(s, 3)
page_number(s, n)
notes(s, 'Nils Gall', """
Zuerst haben wir die Zeilen bereinigt: nur Monatspreise, nur Apartments, ohne die unmöglichen Einträge und ohne ein Duplikat. Insgesamt haben wir nur 11 von 10.000 Anzeigen entfernt, denn Bereinigung soll Fehler beheben und keine schwierigen Fälle wegwerfen.
Dann haben wir Features erzeugt. Aus der Ausstattungsliste wurden 27 Ja-Nein-Spalten plus eine Anzahl, wir nutzen den Logarithmus der Größe, und eine fehlende Haustierregel ist eine eigene Kategorie.
Eine Überraschung: Die Datei ist nach Größe sortiert. Ohne Mischen würden alle großen Wohnungen im Testset landen.
""")

# 8 ---------------------------------------------------------------- Pipeline
s = new_slide()
n = next_page()
title(s, 'Eine Pipeline für alles, nur auf Trainingsdaten angepasst')
subtitle(s, 'scikit-learn Pipeline + ColumnTransformer: keine Information aus den Testdaten gelangt ins Modell')
rect(s, 0.6, 2.85, 1.85, 1.6, NAVY)
text(s, 0.7, 2.95, 1.65, 1.4, [[('Inserat', {'bold': True, 'size': 17})], [('37 Features', {'size': 14})]], color=WHITE,
     align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
lanes = [
    ('Numerisch (6)', 'Median-Imputation → (Polynomterme) → StandardScaler'),
    ('Nominal (4)', '„missing“ ergänzen → One-Hot-Encoding (selten < 20 → „infrequent“)'),
    ('Ausstattung (27)', 'schon 0/1 → passthrough'),
]
arrow(s, 2.55, 3.47, 0.4, 0.36)
rect(s, 3.05, 1.85, 5.1, 3.6, TINT)
text(s, 3.25, 1.92, 4.7, 0.4, 'ColumnTransformer', size=15, bold=True, color=NAVY)
for i, (head, body) in enumerate(lanes):
    y = 2.4 + i * 1.0
    rect(s, 3.25, y, 4.7, 0.85, WHITE)
    text(s, 3.4, y + 0.06, 4.45, 0.75, [[(head, {'bold': True, 'color': BLUE, 'size': 14})], [(body, {'size': 13})]])
arrow(s, 8.25, 3.47, 0.4, 0.36)
rect(s, 8.75, 2.3, 2.15, 2.7, BLUE)
text(s, 8.85, 2.4, 1.95, 2.5, [[('Modell', {'bold': True, 'size': 17})], [('trainiert auf log(price)', {'size': 13})],
                                [('exp() rechnet die Prognose zurück in Dollar', {'size': 13})]],
     color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, spacing=6)
arrow(s, 11.0, 3.47, 0.4, 0.36)
rect(s, 11.5, 2.85, 1.25, 1.6, NAVY)
text(s, 11.55, 2.95, 1.15, 1.4, [[('Miete', {'bold': True, 'size': 17})], [('in $', {'size': 14})]], color=WHITE,
     align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
bullets(s, 0.6, 5.6, 12.2, 1.2, [
    [('Warum skalieren? ', {'bold': True}), ('kNN nutzt Abstände und Ridge bestraft Gewichte; Bäume und Wälder brauchen es nicht, es schadet aber nicht.', {})],
    [('Warum Log-Zielwert? ', {'bold': True}), ('5-fache CV: lineare Regression MAE 371 $ → 323 $, R² 0,54 → 0,61.', {})],
], size=14, spacing=4)
tracker(s, 3)
page_number(s, n)
notes(s, 'Nils Gall', """
Alles, was aus den Daten lernt, steckt in einer einzigen scikit-learn-Pipeline, wie in unseren Übungen. Numerische Features bekommen für fehlende Werte den Median und werden standardisiert; nominale Features wie der Bundesstaat werden One-Hot-kodiert, weil Bundesstaaten keine Reihenfolge haben; die Ausstattungs-Flags gehen unverändert durch.
Der entscheidende Punkt: Median, Skalierung und Kategorien werden nur aus den Trainingsdaten gelernt, auch in jedem einzelnen Fold der Kreuzvalidierung. So kann nichts aus den Testdaten durchsickern.
Zum Schluss lernt das Modell den logarithmierten Preis, und exp rechnet die Vorhersagen zurück in Dollar. Bei der linearen Regression sank der Fehler dadurch von 371 auf 323 Dollar.
""")

# 9 ---------------------------------------------------------------- Modelle
s = new_slide()
n = next_page()
title(s, 'Sechs Regressionsansätze, von einfach bis flexibel')
subtitle(s, 'Aus Vorlesung 3 und 6 · verglichen mit denselben Features und denselben CV-Folds')
models = [
    ('Baseline', 'Mittelwert / Median', 'Sagt für jede Wohnung dieselbe Miete vorher. Jedes Modell muss sie schlagen.'),
    ('Lineare Regression', 'kleinste Quadrate', 'Einfach und interpretierbar. Wie weit kommt man mit einem linearen Zusammenhang?'),
    ('Ridge + Polynom', 'L2-Strafterm', 'Kommt mit korrelierten Größen-Features klar; Polynomterme erlauben Nichtlinearität.'),
    ('kNN-Regression', 'k Nachbarn', 'Mittlere Miete der ähnlichsten Wohnungen („Vergleichsobjekte“).'),
    ('Entscheidungsbaum', 'Regressionsbaum', 'Lernt Regeln und Wechselwirkungen wie Größe × Bundesstaat; leicht erklärbar.'),
    ('Random Forest', 'Ensemble aus Bäumen', 'Mittel aus 100 Bäumen auf Zufallsstichproben; meist besser als ein Baum (Vorl. 3).'),
]
for i, (head, tag, body) in enumerate(models):
    col, row = i % 3, i // 3
    x, y = 0.6 + col * 4.1, 1.7 + row * 2.25
    rect(s, x, y, 3.95, 2.05, TINT if i else PILL)
    circle(s, x + 0.25, y + 0.25, 0.55, GREY if i == 0 else BLUE, str(i), size=17)
    text(s, x + 0.95, y + 0.22, 2.9, 0.4, head, size=18, bold=True, color=NAVY)
    text(s, x + 0.95, y + 0.6, 2.9, 0.3, tag, size=12, italic=True, color=MUTED)
    text(s, x + 0.25, y + 1.0, 3.5, 1.0, body, size=14)
text(s, 0.6, 6.3, 12.2, 0.35, [[('Hauptmetrik: ', {'bold': True}),
                               ('MAE in Dollar (leicht erklärbar, robust gegen Luxus-Ausreißer) · zusätzlich RMSE und R²', {})]],
     size=14, color=MUTED)
tracker(s, 4)
page_number(s, n)
notes(s, 'Nils Gall', """
Auf dieser Pipeline haben wir sechs Ansätze aus den Vorlesungen verglichen. Die Baseline sagt für alle dieselbe Miete vorher.
Die lineare Regression ist einfach und interpretierbar. Ridge ergänzt einen Strafterm, der bei den korrelierten Größen-Features hilft, und Polynomterme erlauben gekrümmte Zusammenhänge.
kNN mittelt die Miete der ähnlichsten Wohnungen, so wie ein Makler mit Vergleichsobjekten arbeitet. Der Entscheidungsbaum lernt Regeln wie „in Kalifornien und groß“. Und der Random Forest aus Vorlesung 3 kombiniert 100 solcher Bäume und mittelt ihre Vorhersagen.
Unsere Hauptmetrik ist der mittlere absolute Fehler in Dollar, weil er leicht zu erklären ist. Theresia erklärt, wie wir die Modelle getunt haben.
""")

# 10 --------------------------------------------------------------- Tuning
s = new_slide()
n = next_page()
title(s, 'Tuning: Grid Search mit 5-facher CV auf den Trainingsdaten')
text(s, 0.6, 1.5, 4.6, 0.4, 'Evaluations-Setup', size=18, bold=True, color=NAVY)
for k in range(5):
    y = 2.05 + k * 0.5
    for f in range(5):
        rect(s, 0.6 + f * 0.62, y, 0.56, 0.38, ORANGE if f == k else TINT2, radius=0.15)
    rect(s, 3.85, y, 0.9, 0.38, PILL, radius=0.15)
text(s, 0.6, 4.6, 3.1, 0.6, [[('■ ', {'color': ORANGE}), ('Validierungs-Fold  ', {})],
                             [('■ ', {'color': TINT2}), ('Trainings-Folds', {})]], size=12, color=MUTED)
text(s, 3.7, 4.6, 1.3, 0.7, '20 % Test, bis zum Schluss gesperrt', size=12, color=MUTED, align=PP_ALIGN.CENTER)
text(s, 0.6, 5.4, 4.4, 1.4, 'GridSearchCV testet jede Kombination, wählt den kleinsten CV-MAE und trainiert damit neu auf allen Trainingsdaten.',
     size=14)
rows = [
    ('Modell', 'Suchraum', 'Beste Parameter', 'CV-MAE Standard → getunt'),
    ('Ridge + Polynom', 'degree 1–3, alpha 0,1–100', 'degree 2, alpha 0,1', '324 $ → 317 $'),
    ('kNN', 'k 1–20, uniform/distance', 'k = 7, distance', '324 $ → 311 $'),
    ('Entscheidungs­baum', 'max_depth 3–None, min_samples_leaf 1–50', 'Tiefe 15, Blatt 5', '346 $ → 312 $'),
    ('Random Forest', '100 Bäume; max_depth 10–None, min_samples_leaf 1–5', 'Tiefe None, Blatt 1', '256 $ → 253 $'),
]
tbl = s.shapes.add_table(len(rows), 4, Inches(5.3), Inches(1.55), Inches(7.45), Inches(3.4)).table
for j, wdt in enumerate([1.75, 2.55, 1.6, 1.55]):
    tbl.columns[j].width = Inches(wdt)
for i, row in enumerate(rows):
    for j, val in enumerate(row):
        cell = tbl.cell(i, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY if i == 0 else (TINT if i % 2 else WHITE)
        cell.margin_left = cell.margin_right = Inches(0.08)
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        r = p.add_run()
        r.text = val.replace(' $', ' $')
        r.font.name = FONT
        r.font.size = Pt(13)
        r.font.bold = (i == 0) or (j == 3)
        r.font.color.rgb = WHITE if i == 0 else (BLUE if j == 3 else INK)
text(s, 5.3, 5.3, 7.45, 1.45, [
    'Tuning verbessert jedes Modell, am stärksten den Baum (er overfittet mit Standardeinstellungen).',
    'Der Random Forest führt mit ca. 58 $ Vorsprung, fast das Vierfache der Schwankung zwischen den Folds (ca. 15 $).',
], size=14, spacing=6)
tracker(s, 5)
page_number(s, n)
notes(s, 'Theresia Fischer', """
Wir haben 20 Prozent der Daten als Testset beiseitegelegt und bis zum Schluss nicht angefasst.
Auf den übrigen 80 Prozent lief eine Grid Search mit 5-facher Kreuzvalidierung, wie in Übung 6: Jede Kombination wird auf vier Folds trainiert und auf dem fünften validiert. Die beste Kombination wird danach auf allen Trainingsdaten neu trainiert.
Tuning hat jedes Modell verbessert, am stärksten den Baum, von 346 auf 312 Dollar. Der Random Forest liegt mit 253 Dollar weit vorne. Sein Vorsprung ist fast viermal so groß wie die Schwankung zwischen den Folds, das ist also kein Zufall.
""")

# 11 --------------------------------------------------------------- Overfitting
s = new_slide()
n = next_page()
title(s, 'Overfitting: ein tiefer Baum lernt auswendig')
picture(s, '12_tree_bias_variance.png', 0.6, 1.4, w=12.1, h=4.1)
bullets(s, 0.6, 5.55, 12.2, 1.3, [
    [('Links: ', {'bold': True}), ('tiefere Bäume → Trainingsfehler ≈ 0 $, aber der Validierungsfehler sinkt nicht weiter (Overfitting, hohe Varianz); Tiefe 3 ist zu einfach (Underfitting, hoher Bias).', {})],
    [('Rechts: ', {'bold': True}), ('mindestens 5 Wohnungen pro Blatt verhindern, dass der Baum einzelne Ausreißer lernt → kleinerer Validierungsfehler.', {})],
], size=14, spacing=4)
tracker(s, 5)
page_number(s, n)
notes(s, 'Theresia Fischer', """
Diese Grafik zeigt den Bias-Varianz-Tradeoff. Grau ist der Trainingsfehler, orange der Validierungsfehler.
Links, ohne Mindestgröße für die Blätter, drückt ein tieferer Baum den Trainingsfehler fast auf null: Er lernt die Trainingsdaten auswendig, aber der Validierungsfehler wird nicht besser. Das ist Overfitting. Tiefe 3 ist zu einfach, das ist Underfitting.
Rechts verhindern mindestens fünf Wohnungen pro Blatt, dass der Baum einzelne Ausreißer lernt.
Der Random Forest geht den umgekehrten Weg: Er behält solche tiefen Bäume, mittelt aber hundert davon.
""")

# 12 --------------------------------------------------------------- drei Modellfamilien
s = new_slide()
n = next_page()
title(s, 'Drei Modellfamilien: von der Geraden zum Wald')
subtitle(s, 'Kreuzvalidierte Vorhersagen auf den Trainingsdaten (5 Folds, getunte Modelle) · jeder Punkt = ein Inserat')
picture(s, '10_three_models_cv.png', 0.6, 1.5, w=12.1, h=3.85)
for i, (head, body) in enumerate([
    ('Lineare Regression', 'Addiert nur Effekte → kann Größe × Lage nicht lernen. Breiteste Punktwolke.'),
    ('Entscheidungsbaum', 'Lernt Regeln wie „Kalifornien und groß“, aber ein einzelner Baum ist instabil.'),
    ('Random Forest', 'Mittelt 100 verschiedene Bäume → Fehler heben sich auf. Schmalste Punktwolke.'),
]):
    x = 0.6 + i * 4.12
    best = i == 2
    rect(s, x, 5.45, 3.95, 1.3, BLUE if best else TINT)
    text(s, x + 0.2, 5.52, 3.55, 1.2, [[(head, {'bold': True, 'size': 16, 'color': WHITE if best else NAVY})],
                                      [(body, {'size': 13, 'color': WHITE if best else INK})]], spacing=3)
tracker(s, 5)
page_number(s, n)
notes(s, 'Theresia Fischer', """
Hier vergleichen wir drei Modellfamilien mit kreuzvalidierten Vorhersagen: Jeder Punkt ist eine Wohnung, vorhergesagt von einem Modell, das sie nicht gesehen hat.
Die lineare Regression hat die breiteste Punktwolke. Sie kann Effekte nur addieren und deshalb nicht ausdrücken, dass ein Quadratfuß in San Francisco viel mehr wert ist als in Ohio.
Der einzelne Baum kann solche Wechselwirkungen lernen, ist aber instabil und nur etwas besser.
Der Random Forest hat die schmalste Punktwolke. Jeder seiner 100 Bäume sieht eine andere Stichprobe der Daten und macht andere Fehler, und der Mittelwert hebt viele davon auf.
Alle drei unterschätzen die teuersten Wohnungen. Florian zeigt die finalen Testergebnisse.
""")

# 12 --------------------------------------------------------------- Ergebnisse
s = new_slide()
n = next_page()
title(s, 'Testset: der Random Forest ist klar am besten')
picture(s, '14_test_results.png', 0.5, 1.45, w=8.9, h=3.6)
x = 9.65
stat(s, x, 1.55, 3.2, '244 $', 'MAE des Waldes (Baseline: 535 $)')
stat(s, x, 2.95, 3.2, '0,69', 'R² (Anteil erklärter Varianz)')
stat(s, x, 4.35, 3.2, '−54 %', 'Fehler im Vergleich zur Median-Baseline', value_color=ORANGE)
bullets(s, 0.6, 5.3, 8.9, 1.5, [
    'Der Mittelwert aus 100 Bäumen senkt den Fehler eines Einzelbaums um 46 $; alle Einzelmodelle landen bei 290–315 $.',
    'Kehrseite: ein Wald aus 100 Bäumen ist einem Vermieter schwerer zu erklären als ein einzelner Baum.',
], size=14, spacing=5)
tracker(s, 6)
page_number(s, n)
notes(s, 'Florian Andreas Knaak', """
Auf dem unberührten Testset ist der Random Forest, den wir per Kreuzvalidierung ausgewählt haben, ebenfalls am besten: im Mittel 244 Dollar daneben, mit einem R-Quadrat von 0,69. Die Baseline liegt 535 Dollar daneben, wir haben den Fehler also um 54 Prozent gesenkt.
Alle Einzelmodelle landen zwischen 290 und 315 Dollar; der Mittelwert aus 100 Bäumen spart gegenüber dem besten Einzelbaum weitere 46 Dollar.
Der Preis dafür: Einen Wald aus 100 Bäumen kann man nicht Schritt für Schritt erklären wie einen einzelnen Baum.
""")

# 13 --------------------------------------------------------------- Fehler
s = new_slide()
n = next_page()
title(s, 'Wo das Modell scheitert: sehr günstige und Luxuswohnungen')
picture(s, '15_pred_vs_actual_residuals.png', 0.5, 1.4, w=12.3, h=4.15)
for i, (value, label) in enumerate([('71 %', 'der Prognosen liegen innerhalb ±20 % der echten Miete'),
                                    ('12 %', 'relativer Fehler bei 1.000–1.500 $ (meiste Daten)'),
                                    ('−1.180 $', 'mittlere Unterschätzung über 3.000 $')]):
    stat(s, 0.6 + i * 4.1, 5.55, 3.9, value, label, size=30, value_color=ORANGE if i == 2 else BLUE, label_size=13)
tracker(s, 6)
page_number(s, n)
notes(s, 'Florian Andreas Knaak', """
Wo liegt das Modell daneben? Die Vorhersagen folgen der Diagonalen, und 71 Prozent liegen innerhalb von plus minus 20 Prozent der echten Miete.
Die Fehler wachsen mit dem Preis. Zwischen 1.000 und 1.500 Dollar, wo die meisten Daten liegen, beträgt der relative Fehler nur 12 Prozent. Luxuswohnungen über 3.000 Dollar werden um etwa 1.180 Dollar unterschätzt, weil es wenige Beispiele gibt und Dinge wie Aussicht oder Renovierung nicht in den Daten stehen.
""")

# 14 --------------------------------------------------------------- Diskussion
s = new_slide()
n = next_page()
title(s, 'Diskussion: nützlicher Preischeck, begrenzt durch die Daten')
text(s, 0.6, 1.45, 6.3, 0.4, 'Wie gut, wie schwer?', size=18, bold=True, color=NAVY)
bullets(s, 0.6, 1.9, 6.3, 2.75, [
    'Gut genug für einen Preisvorschlag und zum Markieren verdächtiger Anzeigen, nicht für exakte Preise',
    'Die Modellwahl zählt (Einzelmodelle 290–315 $, Wald 244 $), aber ca. 30 % der Varianz bleiben unerklärt',
    'Fehlende Preistreiber: genaue Adresse, Baujahr, Zustand, Stockwerk, Möblierung',
    'Keine veröffentlichten Preis-Ergebnisse zu diesem Datensatz (ein GitHub-Projekt sagt stattdessen die Fläche vorher)',
], size=14, spacing=6)
text(s, 0.6, 4.75, 6.3, 0.4, 'Nächste Schritte', size=18, bold=True, color=NAVY)
bullets(s, 0.6, 5.2, 6.3, 1.65, [
    'Die 100K-Version nutzen: die Lernkurve fällt noch',
    'Genaue Geokodierung, regionale Einkommensdaten, Textfeatures ohne Preis',
    'Größere Suche beim Random Forest; gruppierter Split nach Wohnanlage',
], size=14, spacing=4, bullet_color=ORANGE)
picture(s, '20_learning_curve.png', 7.2, 1.55, w=5.55, h=3.6)
text(s, 7.2, 5.25, 5.55, 1.3, 'Lernkurve des Random Forest: mehr Trainingsdaten senken den Validierungsfehler weiter '
     '(Vorlesung 6: „use large quantities of interesting training data“).', size=13, color=MUTED, italic=True)
tracker(s, 7)
page_number(s, n)
notes(s, 'Florian Andreas Knaak', """
Das Modell ist also gut genug für einen Preisvorschlag und um verdächtige Anzeigen zu markieren, aber nicht für exakte Preise.
Die Modellwahl zählt: Einzelmodelle landen zwischen 290 und 315 Dollar, der Wald bei 244. Aber etwa 30 Prozent der Varianz bleiben unerklärt, weil wir weder die genaue Adresse noch das Alter oder den Zustand des Gebäudes kennen. Veröffentlichte Preis-Ergebnisse zu diesem Datensatz haben wir nicht gefunden, deshalb ist die Baseline unser Vergleichsmaßstab.
Nächste Schritte: Die Lernkurve fällt noch, also sollte die 100K-Version helfen, zusammen mit besseren Lagedaten und den Texten ohne Preis.
""")

# 15 --------------------------------------------------------------- Danke
s = new_slide(dark=True)
n = next_page()
text(s, 0.8, 0.9, 11.5, 1.0, 'Danke! Fragen?', size=46, bold=True, color=WHITE)
for i, (value, label) in enumerate([('244 $', 'mittlerer Fehler des besten Modells (Random Forest) auf neuen Inseraten'),
                                    ('−54 %', 'Fehler im Vergleich zur Baseline'),
                                    ('Leak-frei', 'Preistext und price_display entfernt; eine Pipeline, nur auf Trainingsdaten angepasst')]):
    x = 0.8 + i * 4.05
    rect(s, x, 2.6, 3.8, 2.6, RGBColor(0x1F, 0x3A, 0x60), radius=0.06)
    text(s, x + 0.3, 2.85, 3.3, 0.8, value, size=38, bold=True, color=WHITE if i != 1 else RGBColor(0xF2, 0xA5, 0x82))
    text(s, x + 0.3, 3.75, 3.3, 1.35, label, size=15, color=ICE)
text(s, 0.8, 5.6, 11.5, 0.5, 'Notebook, Daten und Folien: github.com/Foxi186/Machine-Learning-Projekt', size=15, color=ICE)
tracker(s, 7, dark=True)
page_number(s, n, dark=True)
notes(s, 'Florian Andreas Knaak', """
Zusammengefasst: ein mittlerer Fehler von 244 Dollar mit dem Random Forest, 54 Prozent besser als die Baseline, und kein Data Leakage.
Danke für eure Aufmerksamkeit. Wir beantworten gern eure Fragen und können jeden Teil des Notebooks live ausführen.
""")

# ================================================================== BACKUP
s = new_slide(dark=True)
n = next_page()
text(s, 0.8, 2.6, 11.5, 1.0, 'Backup-Folien', size=44, bold=True, color=WHITE)
text(s, 0.8, 3.6, 11.5, 0.6, 'Zusätzliche Details für die Fragerunde', size=20, color=ICE)
page_number(s, n, dark=True)
notes(s, 'alle', 'Backup-Teil. Diese Folien nur zeigen, wenn eine Frage sie braucht.')


def backup(title_text, step, presenter, note):
    sl = new_slide()
    title(sl, title_text, size=28)
    text(sl, 10.9, 0.12, 1.85, 0.3, 'BACKUP', size=11, bold=True, color=ORANGE, align=PP_ALIGN.RIGHT)
    tracker(sl, step)
    page_number(sl, next_page())
    notes(sl, presenter, note)
    return sl


# B1 Attributtabelle
s = backup('Alle 22 Attribute mit Bedeutung und Skala', 2, 'Simon Fuchs', """
Backup für Fragen zu den Attributen. Die Skala nutzt die Begriffe aus der Vorlesung: nominal, ordinal, numerisch. Die letzte Spalte zeigt, wie wir das Attribut im Modell verwenden.
""")
attr = [
    ('id', 'eindeutige Inserats-ID', 'nominal', 'gestrichen (Kennung)'),
    ('category', 'Art der Kleinanzeige', 'nominal', 'gefiltert, dann gestrichen'),
    ('title / body', 'Titel / Beschreibung', 'Text', 'gestrichen (enthält Preis)'),
    ('amenities', 'Liste mit 27 Ausstattungsmerkmalen', 'nominal, mehrwertig', '27 Flags + Anzahl'),
    ('bathrooms / bedrooms', 'Anzahl Bäder / Schlafzimmer', 'numerisch', 'Feature'),
    ('currency / fee', 'immer USD / immer No', 'nominal', 'gestrichen (konstant)'),
    ('has_photo', 'No / Thumbnail / Yes', 'ordinal', 'One-Hot'),
    ('pets_allowed', 'Cats, Dogs, beide, fehlend', 'nominal', 'One-Hot + „Not specified“'),
    ('price', 'Monatsmiete in USD', 'numerisch', 'ZIELGRÖSSE (log)'),
    ('price_display', 'Preis als Text', 'Text', 'gestrichen (Leakage)'),
    ('price_type', 'Monthly / Weekly', 'nominal', 'gefiltert, dann gestrichen'),
    ('square_feet', 'Wohnfläche', 'numerisch', 'log_sqft'),
    ('address', 'Straßenadresse', 'Text', 'gestrichen'),
    ('cityname / state', 'Stadt (1.574) / Bundesstaat (51)', 'nominal', 'Staat One-Hot; Stadt gestrichen'),
    ('latitude / longitude', 'Koordinaten', 'numerisch', 'Feature'),
    ('source', 'Website des Inserats', 'nominal', 'One-Hot'),
    ('time', 'Unix-Zeitstempel der Erfassung', 'numerisch', 'gestrichen (Sammeldatum)'),
]
tbl = s.shapes.add_table(len(attr) + 1, 4, Inches(0.6), Inches(1.3), Inches(12.1), Inches(5.4)).table
for j, wdt in enumerate([2.6, 3.9, 1.9, 3.7]):
    tbl.columns[j].width = Inches(wdt)
for i, row in enumerate([('Attribut', 'Bedeutung', 'Skala', 'Verwendung im Modell')] + attr):
    tbl.rows[i].height = Inches(0.3)
    for j, val in enumerate(row):
        cell = tbl.cell(i, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY if i == 0 else (TINT if i % 2 else WHITE)
        cell.margin_top = cell.margin_bottom = Inches(0.02)
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = val
        r.font.name = FONT
        r.font.size = Pt(12)
        r.font.bold = i == 0 or j == 0
        highlight = 'ZIEL' in val or 'Leakage' in val or 'enthält Preis' in val
        r.font.color.rgb = WHITE if i == 0 else (ORANGE if highlight else INK)

# B2 Korrelation + Größe
s = backup('Korrelationen: Größen-Features überlappen, Lage wirkt nicht linear', 2, 'Moritz Schnetzer', """
Log-Größe, Schlafzimmer und Bäder korrelieren untereinander mit etwa 0,7. Das ist Multikollinearität und ein Grund für Ridge. Breiten- und Längengrad hängen kaum linear mit dem Preis zusammen, weil die teuren Regionen an beiden Küsten liegen. Studios haben einen höheren Median als Wohnungen mit einem Schlafzimmer, weil 27 Prozent der Studios in Kalifornien liegen. Der senkrechte Streifen bei 250 Quadratfuß ist vermutlich ein Standardwert von RentLingo (131 Inserate).
""")
picture(s, '07_correlation.png', 0.6, 1.3, w=5.0, h=5.4)
picture(s, '03_price_vs_size.png', 5.9, 1.6, w=6.85, h=4.8)

# B3 Bundesstaaten
s = backup('Median-Miete pro Bundesstaat', 2, 'Moritz Schnetzer', """
Median der Monatsmiete pro Bundesstaat, nur Staaten mit mindestens 30 Inseraten. Kalifornien, Massachusetts und DC sind am teuersten, Kentucky und die Dakotas am günstigsten. Deshalb nutzen wir den Bundesstaat zusätzlich zu den Koordinaten als One-Hot-Feature.
""")
picture(s, '05_price_by_state.png', 2.6, 1.25, w=8.1, h=5.55)

# B4 Ausstattung + fehlende Werte
s = backup('Ausstattung und fehlende Werte', 2, 'Moritz Schnetzer', """
Links: Ausstattungsmerkmale, die mit höheren oder niedrigeren Mieten einhergehen. Das sind Korrelationen, keine Ursachen: Aufzüge sind typisch für teure Innenstädte, Spielplätze und Tennisplätze für Wohnanlagen am Stadtrand in günstigeren Regionen. Rechts: Anteil fehlender Werte pro Attribut.
""")
picture(s, '08_amenities.png', 0.6, 1.25, w=6.0, h=5.55)
picture(s, '02_missing_values.png', 6.9, 2.0, w=5.85, h=3.8)

# B5 Ausreißer + Regel
s = backup('Ausreißer und die Plausibilitätsregel', 2, 'Nils Gall', """
Boxplots auf Log-Skala. 98 Prozent der Inserate kosten zwischen 0,60 und 5,90 Dollar pro Quadratfuß. Wir entfernen nur Inserate unter 0,25 oder über 15 Dollar pro Quadratfuß, weit außerhalb des Bereichs von 0,1 bis 99,9 Prozent. Das betrifft 4 eindeutig falsche Inserate. Der Preis pro Quadratfuß nutzt die Zielgröße, deshalb verwenden wir ihn nur zum Finden von Datenfehlern, nie als Feature. Teure, aber echte Wohnungen, etwa Häuser mit 6 Schlafzimmern in Montecito, bleiben in den Daten.
""")
picture(s, '09_outliers.png', 0.6, 1.3, w=12.1, h=3.6)
bullets(s, 0.6, 5.0, 12.1, 1.8, [
    'Behalten: seltene, aber echte Luxusinserate (z. B. 25.000 $ in Montecito)',
    'Entfernen: Preis pro sqft < 0,25 $ oder > 15 $ (4 Inserate)',
    'Preis pro sqft wird aus der Zielgröße berechnet → nur zur Analyse, nie als Feature',
    'Diskutabel: auch das Testset wird bereinigt; unser Argument: falsche Labels, keine schweren Fälle',
], size=14, spacing=3)

# B6 Log-Zielwert
s = backup('Hilft der Log-Zielwert? 5-fache CV auf den Trainingsdaten', 3, 'Nils Gall', """
Wir haben die Log-Transformation mit Kreuzvalidierung getestet. Sie hilft der linearen Regression deutlich. Bei kNN und dem Baum bleibt der MAE fast gleich und der RMSE wird etwas schlechter, weil diese Modelle ohnehin echte Preise mitteln. Unsere Hauptmetrik ist der MAE, deshalb nutzen wir den Log-Zielwert für alle Modelle.
""")
rows = [('Modell', 'Zielgröße', 'CV-MAE', 'CV-RMSE', 'CV-R²'),
        ('Lineare Regression', 'price', '371 $', '652 $', '0,54'), ('Lineare Regression', 'log(price)', '323 $', '599 $', '0,61'),
        ('kNN (k = 5)', 'price', '331 $', '618 $', '0,59'), ('kNN (k = 5)', 'log(price)', '324 $', '620 $', '0,59'),
        ('Entscheidungsbaum', 'price', '347 $', '684 $', '0,49'), ('Entscheidungsbaum', 'log(price)', '346 $', '688 $', '0,48')]
tbl = s.shapes.add_table(len(rows), 5, Inches(1.6), Inches(1.6), Inches(10.1), Inches(4.0)).table
for i, row in enumerate(rows):
    for j, val in enumerate(row):
        cell = tbl.cell(i, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY if i == 0 else (TINT if row[1] == 'log(price)' else WHITE)
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = val.replace(' $', ' $')
        r.font.name = FONT
        r.font.size = Pt(16)
        r.font.bold = i == 0
        r.font.color.rgb = WHITE if i == 0 else INK

# B7 kNN k + Feature Importance
s = backup('k für kNN wählen · worauf der Wald schaut', 5, 'Theresia Fischer', """
Links: Validierungsfehler von kNN für verschiedene k. k = 1 ist sehr verrauscht; der Fehler sinkt bis etwa k = 7 bis 10 und bleibt dann flach. Gewichtung nach Abstand ist etwas besser. Rechts: Feature Importances des Random Forest, gemittelt über seine 100 Bäume. Längengrad, Größe und Kalifornien sind die Top 3 und erklären etwa die Hälfte der gesamten Importance, danach folgen Breitengrad, Bäder und Schlafzimmer.
""")
picture(s, '13_knn_k.png', 0.6, 1.5, w=6.0, h=4.6)
picture(s, '18_feature_importance.png', 6.9, 1.4, w=5.85, h=4.9)

# B8 Baum
s = backup('Die ersten drei Ebenen eines Regressionsbaums', 6, 'Theresia Fischer', """
Ein kleiner Baum mit Tiefe 3, nur zur Erklärung. Der erste Split ist Kalifornien gegen den Rest, dann die Größe, dann Längengrad und Bäder. Die Werte sind mittlere Log-Preise: 6,9 entspricht etwa 1.000 Dollar, 7,6 etwa 2.000 Dollar. Numerische Features sind standardisiert, die Schwellenwerte sind also in Standardabweichungen angegeben.
""")
picture(s, '19_tree_top_levels.png', 0.4, 1.4, w=12.5, h=5.3)

# B9 Fehler pro Segment
s = backup('Relativer Fehler pro Preissegment (Random Forest, Testset)', 6, 'Florian Andreas Knaak', """
MAE in Prozent des Median-Preises pro Segment. Das Modell ist dort am genauesten, wo die meisten Daten liegen, zwischen 1.000 und 2.000 Dollar, und am ungenauesten bei Luxuswohnungen über 3.000 Dollar, die es im Mittel um etwa 1.180 Dollar unterschätzt.
""")
picture(s, '17_error_by_segment.png', 1.5, 1.35, w=10.3, h=5.35)

# B10 Verwandte Arbeiten + Grenzen
s = backup('Verwandte Arbeiten und Grenzen', 7, 'Florian Andreas Knaak', """
Wir haben nach veröffentlichten Ergebnissen zu diesem Datensatz gesucht und keine zur Preisvorhersage gefunden. Das GitHub-Projekt maliawan0/apartment-rent-price-prediction nutzt dieselbe 10K-Datei, sagt aber in seiner Regression die Wohnfläche vorher, auf einer Stichprobe von 2.000 Zeilen mit Box-Cox-Zielwert, und berichtet ein R-Quadrat von etwa 0,72. Das ist nicht vergleichbar. Studien zu anderen Städten berichten R-Quadrat zwischen 0,6 und 0,9 mit Ensembles und reicheren Daten.
""")
card(s, 0.6, 1.5, 5.9, 4.1, 'Andere Arbeiten zu diesem Datensatz',
     'Kein Paper und kein Benchmark berichtet Ergebnisse zur Preisvorhersage auf den 10K-Daten.\n\n'
     'GitHub: maliawan0/apartment-rent-price-prediction nutzt dieselbe Datei, sagt aber square_feet vorher '
     '(Stichprobe von 2.000 Zeilen, Box-Cox-Zielwert, Random Forest R² ≈ 0,72) → nicht vergleichbar.\n\n'
     'Mietstudien zu anderen Städten (Dhaka, Lagos, Vilnius): R² ≈ 0,6–0,9 mit Ensembles und reicheren Features.')
card(s, 6.85, 1.5, 5.9, 4.1, 'Grenzen',
     'Daten von 2019: Die Mieten sind seitdem gestiegen, das Modell müsste neu trainiert werden.\n\n'
     'Wohnungen derselben Anlage (gleiche Koordinaten und Grundriss) können in Train und Test landen → leicht optimistisch.\n\n'
     '4 Zeilen wurden mit einer Regel auf Basis der Zielgröße entfernt (Preis pro sqft).\n\n'
     '97 % der Inserate stammen von zwei Websites (RentLingo, RentDigs).', heading_color=ORANGE)

prs.save(OUT)
print('saved', OUT, len(prs.slides), 'slides')
