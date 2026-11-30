"""Builds presentation/presentation.pptx from the figures in figures/.

Run from the repository root:  python presentation/build_presentation.py
All numbers on the slides come from the executed notebook rental_price_prediction.ipynb.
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
OUT = ROOT / 'presentation' / 'presentation.pptx'

# ------------------------------------------------------------------ design tokens
NAVY = RGBColor(0x0F, 0x23, 0x40)      # dark slides, titles
BLUE = RGBColor(0x2A, 0x78, 0xD6)      # primary (same blue as in the figures)
ORANGE = RGBColor(0xEB, 0x68, 0x34)    # accent (same orange as in the figures)
TINT = RGBColor(0xEE, 0xF4, 0xFC)      # card background
TINT2 = RGBColor(0xCD, 0xE2, 0xFB)     # light blue
INK = RGBColor(0x1B, 0x1B, 0x1B)
MUTED = RGBColor(0x52, 0x51, 0x4E)
GREY = RGBColor(0x8A, 0x89, 0x84)
PILL = RGBColor(0xEC, 0xEE, 0xF2)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
ICE = RGBColor(0xB7, 0xD3, 0xF6)
FONT = 'Calibri'

STEPS = ['1 Business case', '2 Data', '3 Preprocessing', '4 Data mining', '5 Tuning', '6 Evaluation', '7 Discussion']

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
            r.text = run_text.replace(' %', ' %')   # keep numbers and % on one line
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
        if w / h > ratio:      # box is wider than the image -> fit height, center horizontally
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
    """Process tracker at the bottom (the recurring motif): shows where we are in the data mining process."""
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
    slide.notes_slide.notes_text_frame.text = f'Presenter: {presenter}\n\n{body.strip()}'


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


# ================================================================== MAIN SLIDES
# 1 ---------------------------------------------------------------- title
s = new_slide(dark=True)
next_page()
text(s, 0.8, 0.75, 7.5, 0.4, 'MACHINE LEARNING · GROUP PROJECT · GROUP 5', size=14, bold=True, color=ICE)
text(s, 0.8, 1.35, 7.6, 2.0, 'Predicting Apartment Rents in the USA', size=46, bold=True, color=WHITE)
text(s, 0.8, 3.25, 7.4, 0.9, 'A regression on 10,000 US rental listings\n(UCI dataset "Apartment for Rent Classified")',
     size=18, color=ICE)
text(s, 0.8, 4.75, 7.6, 1.2, [
    [('Simon Fuchs · Moritz Schnetzer · Nils Gall', {})],
    [('Theresia Fischer · Florian Andreas Knaak', {})],
], size=16, color=WHITE, spacing=4)
text(s, 0.8, 5.85, 7.6, 0.4, 'HWG Ludwigshafen · HWS 2026/27 · Yannik Hahn · 10 December 2026', size=13, color=ICE)
rect(s, 8.95, 1.35, 3.6, 4.2, RGBColor(0x1F, 0x3A, 0x60), radius=0.06)
text(s, 9.25, 1.65, 3.0, 0.4, 'Median monthly rent', size=15, color=ICE)
text(s, 9.25, 2.1, 3.1, 1.0, '$1,270', size=58, bold=True, color=WHITE)
text(s, 9.25, 3.2, 3.0, 0.4, 'but from $200 to $25,000', size=15, color=ICE)
text(s, 9.25, 4.05, 3.0, 1.2, 'Can a model estimate the rent of a listing from its attributes?', size=16, bold=True,
     color=WHITE)
notes(s, 'Simon Fuchs', """
Good morning everyone, we are group 5. Imagine you want to rent out an apartment in the USA, or you are looking for one: what is a fair monthly rent?
In our data the typical apartment costs about 1,270 dollars, but prices range from 200 to 25,000 dollars.
Our question: can a model estimate the rent only from the information in an online listing? We will walk you through the complete data mining process, and each of us presents one part.
""")

# 2 ---------------------------------------------------------------- business case
s = new_slide()
n = next_page()
title(s, 'Use case: a fair price suggestion for every listing')
subtitle(s, 'We predict the monthly rent in USD from the attributes of a listing → supervised learning, regression')
# input -> model -> output flow
rect(s, 0.6, 1.85, 3.6, 1.5, TINT)
text(s, 0.85, 2.0, 3.2, 0.4, 'Input: the listing', size=16, bold=True, color=NAVY)
text(s, 0.85, 2.42, 3.2, 0.9, 'size, bedrooms, bathrooms, location, amenities, pet policy', size=14)
arrow(s, 4.35, 2.42, 0.55, 0.36)
rect(s, 5.05, 1.85, 3.0, 1.5, BLUE)
text(s, 5.25, 2.0, 2.6, 1.2, [[('Regression model', {'bold': True, 'size': 18})], [('trained on 8,000 listings', {'size': 14})]],
     color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
arrow(s, 8.2, 2.42, 0.55, 0.36)
rect(s, 8.9, 1.85, 3.85, 1.5, TINT)
text(s, 9.15, 2.0, 3.4, 0.4, 'Output: predicted rent', size=16, bold=True, color=NAVY)
text(s, 9.15, 2.42, 3.4, 0.9, 'e.g. "about $1,450 per month" for a 900 sqft apartment with two bedrooms', size=14)
# stakeholders
y0 = 3.75
for i, (letter, head, body) in enumerate([
    ('L', 'Landlords', 'Get a data-based asking price: not too high (long vacancy), not too low (lost income).'),
    ('T', 'Tenants', 'Check if an offer is fair compared with similar apartments in the same area.'),
    ('P', 'Platforms', 'Suggest a price when a listing is created and flag listings far away from the prediction (typos, fraud).'),
]):
    x = 0.6 + i * 4.1
    rect(s, x, y0, 3.95, 2.85, TINT)
    circle(s, x + 0.3, y0 + 0.3, 0.7, BLUE if i < 2 else ORANGE, letter, size=22)
    text(s, x + 1.2, y0 + 0.42, 2.6, 0.5, head, size=19, bold=True, color=NAVY)
    text(s, x + 0.3, y0 + 1.2, 3.4, 1.55, body, size=15)
tracker(s, 1)
page_number(s, n)
notes(s, 'Simon Fuchs', """
We predict the monthly rent in dollars. The input is what a landlord types into a listing: size, rooms, location, amenities and the pet policy. The target is a continuous number, so this is supervised regression.
Who benefits? Landlords get a data-based asking price. Tenants can check if an offer is fair. And platforms can suggest a price automatically and flag listings that are far away from the prediction.
To be useful, the model must clearly beat a naive baseline that predicts the same price for every apartment.
""")

# 3 ---------------------------------------------------------------- data overview
s = new_slide()
n = next_page()
title(s, 'The data: 10,000 US rental listings from 2019')
subtitle(s, 'UCI Machine Learning Repository, dataset 555, 10K version · semicolon-separated, Windows-1252 encoded')
for i, (value, label) in enumerate([('10,000', 'listings (rows)'), ('22', 'attributes (columns)'),
                                    ('51', 'states incl. DC, > 1,500 cities'), ('2019', 'collected in Sep and Dec')]):
    stat(s, 0.6 + i * 3.1, 1.75, 2.9, value, label)
groups = [
    ('Size', 'numeric', ['square_feet', 'bedrooms', 'bathrooms']),
    ('Location', 'nominal / numeric', ['state', 'cityname', 'latitude, longitude', 'address (text)']),
    ('Listing details', 'nominal', ['amenities (list of 27)', 'pets_allowed', 'has_photo', 'source (website)', 'time']),
    ('Price and text', 'target / text', ['price  ← TARGET', 'price_display', 'title, body (text)', 'currency, fee, price_type']),
]
for i, (head, kind, items) in enumerate(groups):
    x = 0.6 + i * 3.1
    rect(s, x, 3.35, 2.95, 3.3, TINT)
    text(s, x + 0.25, 3.5, 2.5, 0.45, head, size=18, bold=True, color=NAVY)
    text(s, x + 0.25, 3.92, 2.5, 0.35, kind, size=12, italic=True, color=MUTED)
    paras = []
    for it in items:
        if 'TARGET' in it:
            paras.append([(it, {'bold': True, 'color': ORANGE})])
        else:
            paras.append(it)
    text(s, x + 0.25, 4.35, 2.55, 2.2, paras, size=14, spacing=5)
tracker(s, 2)
page_number(s, n)
notes(s, 'Simon Fuchs', """
The data comes from the UCI repository: 10,000 apartment listings from US websites, collected in September and December 2019, with 22 attributes.
We grouped them into size, location, listing details, and the price, which is our target, plus some text columns.
One practical detail: the file is separated by semicolons and is not UTF-8 encoded, so we read it with the Windows-1252 encoding.
Moritz will now show you what we found in the data.
""")

# 4 ---------------------------------------------------------------- target distribution
s = new_slide()
n = next_page()
title(s, 'The rent is strongly right-skewed, so we model log(price)')
picture(s, '01_target_distribution.png', 0.6, 1.3, w=12.1, h=4.2)
stat(s, 0.6, 5.5, 3.0, '$1,270', 'median rent (mean $1,486)', size=30)
stat(s, 3.9, 5.5, 3.3, '14 → 0.7', 'skewness of price → of log(price)', size=30, value_color=ORANGE)
text(s, 7.6, 5.55, 5.15, 1.2, 'A few expensive apartments create a long tail. On a log scale errors are relative: '
     '$200 off matters for an $800 flat, not for a $5,000 one.', size=14, color=INK)
tracker(s, 2)
page_number(s, n)
notes(s, 'Moritz Schnetzer', """
Let us start with the target. Most apartments cost between 800 and 2,000 dollars, but a long tail of expensive apartments pulls the mean above the median. The skewness is about 14.
After a log transformation, on the right, the distribution is almost symmetric. That is why we train our models on the log price and transform the predictions back into dollars.
We also tested this decision with cross-validation; Nils will show the result.
""")

# 5 ---------------------------------------------------------------- location
s = new_slide()
n = next_page()
title(s, 'Location drives the price: the coasts cost up to three times more')
picture(s, '06_map_price_per_sqft.png', 0.5, 1.4, w=8.7, h=5.3)
x = 9.45
rect(s, x, 1.6, 3.3, 2.25, TINT)
text(s, x + 0.25, 1.75, 2.9, 0.4, 'Median monthly rent', size=15, color=MUTED)
text(s, x + 0.25, 2.15, 2.9, 1.6, [
    [('California  ', {'size': 16}), ('$2,395', {'bold': True, 'color': NAVY, 'size': 22})],
    [('Kentucky  ', {'size': 16}), ('$780', {'bold': True, 'color': NAVY, 'size': 22})],
], spacing=6)
bullets(s, x, 4.15, 3.35, 2.6, [
    'Size is the strongest single driver, but apartments of equal size differ by up to 3×',
    'Many coordinates are only city centers (512 listings share one point in Austin)',
], size=14)
tracker(s, 2)
page_number(s, n)
notes(s, 'Moritz Schnetzer', """
The second big pattern is location. Each dot is one listing, coloured by the price per square foot; darker means more expensive.
You can see the expensive coasts: the Bay Area, Los Angeles, Seattle and the East Coast. The Midwest and the South are much cheaper. The median rent in California is about 2,400 dollars, in Kentucky about 800.
Size is the strongest single driver, but apartments of the same size can differ by a factor of three, mostly because of the location.
One data quality issue: many coordinates are just the city center.
""")

# 6 ---------------------------------------------------------------- data problems
s = new_slide()
n = next_page()
title(s, 'Data problems: missing values, wrong entries and data leakage')
card(s, 0.6, 1.45, 3.9, 3.45, 'Missing values',
     'pets_allowed 42 %, amenities 35 %. Missing means "not specified" → own category, rows kept. '
     'A few missing states, rooms and coordinates are imputed in the pipeline.', number='42 %')
card(s, 4.72, 1.45, 3.9, 3.45, 'Impossible entries',
     'A studio for $52,500 per month, a flat with one bedroom and 40,000 sqft. Price per sqft (analysis only!) reveals 4 clear errors → removed.',
     number='$52,500')
card(s, 8.84, 1.45, 3.9, 3.45, 'Data leakage',
     'price_display is a copy of the target. The description text contains the exact price in 70 % of the listings → both dropped.',
     number='70 %', heading_color=ORANGE)
picture(s, '09_outliers.png', 0.6, 5.05, w=7.0, h=1.75)
rect(s, 7.9, 5.15, 4.85, 1.55, TINT)
text(s, 8.15, 5.25, 4.4, 1.35, [[('Most outliers are real: ', {'bold': True}),
                                 ('e.g. 6-bedroom houses in Montecito for $25,000 → kept; the log target limits their influence.', {})]],
     size=14, anchor=MSO_ANCHOR.MIDDLE)
tracker(s, 2)
page_number(s, n)
notes(s, 'Moritz Schnetzer', """
We found three kinds of data problems.
First, missing values: 42 percent of the listings have no pet policy and 35 percent no amenities. Here missing means "not specified", so we keep these rows and use an own category.
Second, impossible entries, like a studio for 52,500 dollars or a flat with 40,000 square feet. We used the price per square foot only to find such errors, never as a feature, and removed four. Most other outliers, like luxury houses, are real, so we kept them.
Third, and most important, data leakage: price_display is a copy of the price, and the description contains the exact price in 70 percent of the listings. We dropped both, otherwise the model would just read the answer. Nils continues.
""")

# 7 ---------------------------------------------------------------- cleaning + features
s = new_slide()
n = next_page()
title(s, 'Preprocessing: careful cleaning and a few useful new features')
text(s, 0.6, 1.5, 6, 0.4, 'Row filtering: we remove only 11 of 10,000 listings', size=18, bold=True, color=NAVY)
steps = [('10,000', 'raw data'), ('9,998', 'monthly prices only'), ('9,994', 'apartments only'),
         ('9,990', 'plausible price per sqft'), ('9,989', 'without duplicate')]
for i, (num, lab) in enumerate(steps):
    x = 0.6 + i * 2.48
    rect(s, x, 2.0, 2.15, 1.25, TINT if i < 4 else BLUE)
    text(s, x + 0.15, 2.08, 1.85, 0.55, num, size=24, bold=True, color=BLUE if i < 4 else WHITE, align=PP_ALIGN.CENTER)
    text(s, x + 0.15, 2.65, 1.85, 0.5, lab, size=13, color=INK if i < 4 else WHITE, align=PP_ALIGN.CENTER)
    if i < 4:
        arrow(s, x + 2.19, 2.47, 0.25, 0.3)
text(s, 0.6, 3.55, 6, 0.4, 'Feature engineering', size=18, bold=True, color=NAVY)
bullets(s, 0.6, 4.0, 6.0, 2.7, [
    [('27 amenity flags', {'bold': True}), (' (0/1) + number of amenities from the list column', {})],
    [('log(square_feet)', {'bold': True}), (': log price depends linearly on log size', {})],
    [('pets_allowed', {'bold': True}), (': missing → "Not specified"', {})],
    [('Shuffle before every split', {'bold': True}), (': the file is sorted by size!', {})],
], size=15)
text(s, 7.05, 3.55, 5.7, 0.4, 'Dropped columns', size=18, bold=True, color=NAVY)
rect(s, 7.05, 4.0, 5.7, 2.3, TINT)
text(s, 7.3, 4.12, 5.3, 2.4, [
    [('price_display, title, body', {'bold': True}), ('  leakage', {'color': ORANGE, 'bold': True})],
    [('id', {'bold': True}), ('  identifier without meaning', {})],
    [('currency, fee, category, price_type', {'bold': True}), ('  constant', {})],
    [('cityname, address', {'bold': True}), ('  > 1,500 values; lat/long instead', {})],
    [('time', {'bold': True}), ('  only the scraping date', {})],
], size=14, spacing=6)
tracker(s, 3)
page_number(s, n)
notes(s, 'Nils Gall', """
First we cleaned the rows: only monthly prices, only apartments, minus the impossible entries and one duplicate. In total we removed only 11 of 10,000 listings, because cleaning should fix errors, not remove difficult cases.
Then we created features. The amenities list became 27 yes-or-no columns plus a count, we use the logarithm of the size, and a missing pet policy is its own category.
A surprise: the file is sorted by size, so without shuffling all large apartments would end up in the test set.
""")

# 8 ---------------------------------------------------------------- pipeline
s = new_slide()
n = next_page()
title(s, 'One pipeline for everything, fitted on training data only')
subtitle(s, 'scikit-learn Pipeline + ColumnTransformer: no information from the test data can leak into the model')
rect(s, 0.6, 2.85, 1.85, 1.6, NAVY)
text(s, 0.7, 2.95, 1.65, 1.4, [[('Listing', {'bold': True, 'size': 17})], [('37 features', {'size': 14})]], color=WHITE,
     align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
lanes = [
    ('Numeric (6)', 'median imputation → (polynomial terms) → StandardScaler'),
    ('Nominal (4)', 'impute "missing" → One-hot encoding (rare < 20 → "infrequent")'),
    ('Amenities (27)', 'already 0/1 → passthrough'),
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
text(s, 8.85, 2.4, 1.95, 2.5, [[('Model', {'bold': True, 'size': 17})], [('trained on log(price)', {'size': 13})],
                                [('exp() turns predictions back into dollars', {'size': 13})]],
     color=WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, spacing=6)
arrow(s, 11.0, 3.47, 0.4, 0.36)
rect(s, 11.5, 2.85, 1.25, 1.6, NAVY)
text(s, 11.55, 2.95, 1.15, 1.4, [[('Rent', {'bold': True, 'size': 17})], [('in $', {'size': 14})]], color=WHITE,
     align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
bullets(s, 0.6, 5.7, 12.2, 1.1, [
    [('Why scaling? ', {'bold': True}), ('kNN uses distances and Ridge penalizes weights; trees and forests do not need it, but it does not hurt.', {})],
    [('Why log target? ', {'bold': True}), ('5-fold CV: linear regression MAE $371 → $323, R² 0.54 → 0.61.', {})],
], size=14, spacing=4)
tracker(s, 3)
page_number(s, n)
notes(s, 'Nils Gall', """
Everything that learns from the data is inside one scikit-learn pipeline, like in our exercises. Numeric features get the median for missing values and are standardized; nominal features like the state are one-hot encoded, because states have no order; the amenity flags pass through.
The important point: the median, the scaling and the categories are learned only from the training data, also inside every cross-validation fold. So nothing can leak from the test data.
Finally, the model learns the log price, and exp turns the predictions back into dollars. For linear regression this cut the error from 371 to 323 dollars.
""")

# 9 ---------------------------------------------------------------- models
s = new_slide()
n = next_page()
title(s, 'Six regression approaches, from simple to flexible')
subtitle(s, 'From lecture 3 and 6 · compared on the same features and the same cross-validation folds')
models = [
    ('Baseline', 'mean / median', 'Predicts the same rent for every apartment. Every model must beat it.'),
    ('Linear Regression', 'least squares', 'Simple and interpretable. How far does a linear relation get us?'),
    ('Ridge + polynomial', 'L2 penalty', 'Handles correlated size features; polynomial terms add non-linearity.'),
    ('kNN Regression', 'k neighbors', 'Average rent of the most similar apartments ("comparables").'),
    ('Decision Tree', 'regression tree', 'Learns rules and interactions such as size × state; easy to explain.'),
    ('Random Forest', 'ensemble of trees', 'Average of 100 trees on random samples; usually beats one tree (lecture 3).'),
]
for i, (head, tag, body) in enumerate(models):
    col, row = i % 3, i // 3
    x, y = 0.6 + col * 4.1, 1.7 + row * 2.25
    rect(s, x, y, 3.95, 2.05, TINT if i else PILL)
    circle(s, x + 0.25, y + 0.25, 0.55, GREY if i == 0 else BLUE, str(i), size=17)
    text(s, x + 0.95, y + 0.22, 2.9, 0.4, head, size=18, bold=True, color=NAVY)
    text(s, x + 0.95, y + 0.6, 2.9, 0.3, tag, size=12, italic=True, color=MUTED)
    text(s, x + 0.25, y + 1.05, 3.5, 1.1, body, size=14)
text(s, 0.6, 6.3, 12.2, 0.35, [[('Main metric: ', {'bold': True}), ('MAE in dollars (easy to explain, robust to luxury outliers) · also RMSE and R²', {})]],
     size=14, color=MUTED)
tracker(s, 4)
page_number(s, n)
notes(s, 'Nils Gall', """
On this pipeline we compared six approaches from the lectures. The baseline predicts the same rent for everyone.
Linear regression is simple and interpretable. Ridge adds a penalty that helps with the correlated size features, and polynomial terms allow curved relations.
kNN averages the rent of the most similar apartments, like an agent using comparable apartments. The decision tree learns rules such as "in California and large". And the random forest from lecture 3 combines 100 such trees and averages their predictions.
Our main metric is the mean absolute error in dollars, because it is easy to explain. Theresia explains how we tuned the models.
""")

# 10 --------------------------------------------------------------- tuning
s = new_slide()
n = next_page()
title(s, 'Tuning: grid search with 5-fold cross-validation on the training set')
# split diagram
text(s, 0.6, 1.5, 4.6, 0.4, 'Evaluation setup', size=18, bold=True, color=NAVY)
for k in range(5):
    y = 2.05 + k * 0.5
    for f in range(5):
        rect(s, 0.6 + f * 0.62, y, 0.56, 0.38, ORANGE if f == k else TINT2, radius=0.15)
    rect(s, 3.85, y, 0.9, 0.38, PILL, radius=0.15)
text(s, 0.6, 4.6, 3.1, 0.6, [[('■ ', {'color': ORANGE}), ('validation fold  ', {}), ('■ ', {'color': TINT2}), ('training folds', {})]], size=12, color=MUTED)
text(s, 3.75, 4.6, 1.2, 0.6, '20 % test, locked until the end', size=12, color=MUTED, align=PP_ALIGN.CENTER)
text(s, 0.6, 5.3, 4.4, 1.5, 'GridSearchCV tries every combination, picks the lowest CV MAE and refits on all training data.',
     size=14)
# table
rows = [
    ('Model', 'Search space', 'Best parameters', 'CV MAE default → tuned'),
    ('Ridge + polynomial', 'degree 1–3, alpha 0.1–100', 'degree 2, alpha 0.1', '$324 → $317'),
    ('kNN', 'k 1–20, uniform/distance', 'k = 7, distance', '$324 → $311'),
    ('Decision Tree', 'max_depth 3–None, min_samples_leaf 1–50', 'depth 15, leaf 5', '$346 → $312'),
    ('Random Forest', '100 trees; max_depth 10–None, min_samples_leaf 1–5', 'depth None, leaf 1', '$256 → $253'),
]
tbl = s.shapes.add_table(len(rows), 4, Inches(5.3), Inches(1.55), Inches(7.45), Inches(3.4)).table
widths = [1.75, 2.55, 1.6, 1.55]
for j, wdt in enumerate(widths):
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
        r.text = val
        r.font.name = FONT
        r.font.size = Pt(13 if i else 13)
        r.font.bold = (i == 0) or (j == 3)
        r.font.color.rgb = WHITE if i == 0 else (BLUE if j == 3 else INK)
text(s, 5.3, 5.3, 7.45, 1.4, [
    'Tuning helps every model, most of all the tree (it overfits with default settings).',
    'The Random Forest leads by about $58, almost four times the variation between the folds (about $15).',
], size=14, spacing=6)
tracker(s, 5)
page_number(s, n)
notes(s, 'Theresia Fischer', """
We put 20 percent of the data aside as a test set and did not touch it until the end.
On the other 80 percent we ran grid search with 5-fold cross-validation, as in exercise 6: each combination is trained on four folds and validated on the fifth. The best combination is then retrained on all training data.
Tuning improved every model, most of all the tree, from 346 to 312 dollars. The random forest is far ahead with 253 dollars. Its lead is almost four times larger than the variation between the folds, so this is not luck.
""")

# 11 --------------------------------------------------------------- overfitting
s = new_slide()
n = next_page()
title(s, 'Overfitting: a deep tree memorizes its training data')
picture(s, '12_tree_bias_variance.png', 0.6, 1.5, w=12.1, h=4.15)
bullets(s, 0.6, 5.75, 12.2, 1.1, [
    [('Left: ', {'bold': True}), ('deeper trees → training error ≈ $0, but validation error stops improving (overfitting, high variance); depth 3 underfits (high bias).', {})],
    [('Right: ', {'bold': True}), ('at least 5 apartments per leaf keeps the tree from fitting single outliers → lower validation error.', {})],
], size=14, spacing=4)
tracker(s, 5)
page_number(s, n)
notes(s, 'Theresia Fischer', """
This plot shows the bias-variance trade-off. Grey is the training error, orange the validation error.
On the left, without a minimum leaf size, a deeper tree pushes the training error to almost zero: it memorizes the training data, but the validation error does not improve. That is overfitting. Depth 3 is too simple, that is underfitting.
On the right, at least five apartments per leaf keep the tree from fitting single outliers.
The random forest goes the other way: it keeps such deep trees, but averages a hundred of them.
""")

# 12 --------------------------------------------------------------- three model families
s = new_slide()
n = next_page()
title(s, 'Three model families: from a line to a forest')
subtitle(s, 'Cross-validated predictions on the training set (5 folds, tuned models) · each dot = one listing')
picture(s, '10_three_models_cv.png', 0.6, 1.5, w=12.1, h=3.85)
for i, (head, body) in enumerate([
    ('Linear Regression', 'Adds up effects → cannot learn size × location. Widest cloud.'),
    ('Decision Tree', 'Learns rules like "California and large", but one tree is unstable.'),
    ('Random Forest', 'Averages 100 different trees → their errors cancel. Narrowest cloud.'),
]):
    x = 0.6 + i * 4.12
    best = i == 2
    rect(s, x, 5.45, 3.95, 1.3, BLUE if best else TINT)
    text(s, x + 0.2, 5.52, 3.55, 1.2, [[(head, {'bold': True, 'size': 16, 'color': WHITE if best else NAVY})],
                                      [(body, {'size': 13, 'color': WHITE if best else INK})]], spacing=3)
tracker(s, 5)
page_number(s, n)
notes(s, 'Theresia Fischer', """
Here we compare three model families with cross-validated predictions: every dot is an apartment, predicted by a model that has not seen it.
Linear regression has the widest cloud. It can only add up effects, so it cannot express that a square foot is worth much more in San Francisco than in Ohio.
The single tree can learn such interactions, but it is unstable and only slightly better.
The random forest has the narrowest cloud. Each of its 100 trees sees a different sample of the data and makes different mistakes, and the average cancels many of them.
All three underestimate the most expensive apartments. Florian shows the final test results.
""")

# 12 --------------------------------------------------------------- results
s = new_slide()
n = next_page()
title(s, 'Test set: the Random Forest is clearly the best model')
picture(s, '14_test_results.png', 0.5, 1.45, w=8.9, h=3.6)
x = 9.65
stat(s, x, 1.55, 3.2, '$244', 'MAE of the forest (baseline: $535)')
stat(s, x, 2.95, 3.2, '0.69', 'R² (share of explained variance)')
stat(s, x, 4.35, 3.2, '−54 %', 'error compared with the median baseline', value_color=ORANGE)
bullets(s, 0.6, 5.3, 8.9, 1.5, [
    'Averaging 100 trees cuts the error of a single tree by $46; all single models end at $290–$315.',
    'Trade-off: a forest of 100 trees is harder to explain to a landlord than one tree.',
], size=14, spacing=5)
tracker(s, 6)
page_number(s, n)
notes(s, 'Florian Andreas Knaak', """
On the untouched test set, the random forest, which we chose by cross-validation, is also the best: on average 244 dollars off, with an R squared of 0.69. The baseline is 535 dollars off, so we cut the error by 54 percent.
All single models end between 290 and 315 dollars; averaging 100 trees saves another 46 dollars compared with the best single tree.
The price for that: a forest of 100 trees cannot be explained step by step like one tree.
""")

# 13 --------------------------------------------------------------- errors
s = new_slide()
n = next_page()
title(s, 'Where the model struggles: very cheap and luxury apartments')
picture(s, '15_pred_vs_actual_residuals.png', 0.5, 1.4, w=12.3, h=4.15)
for i, (value, label) in enumerate([('71 %', 'of predictions within ±20 % of the real rent'),
                                    ('12 %', 'relative error for $1,000–1,500 (most data)'),
                                    ('−$1,180', 'average underestimate above $3,000')]):
    stat(s, 0.6 + i * 4.1, 5.55, 3.9, value, label, size=30, value_color=ORANGE if i == 2 else BLUE, label_size=13)
tracker(s, 6)
page_number(s, n)
notes(s, 'Florian Andreas Knaak', """
Where does the model fail? The predictions follow the diagonal, and 71 percent are within plus or minus 20 percent of the real rent.
The errors grow with the price. Between 1,000 and 1,500 dollars, where most of the data is, the relative error is only 12 percent. Luxury apartments above 3,000 dollars are underestimated by about 1,180 dollars, because there are few examples and things like a view or a renovation are not in the data.
""")

# 14 --------------------------------------------------------------- discussion
s = new_slide()
n = next_page()
title(s, 'Discussion: a useful price check, limited by the data')
text(s, 0.6, 1.5, 6.3, 0.4, 'How good, how hard?', size=18, bold=True, color=NAVY)
bullets(s, 0.6, 1.95, 6.3, 2.6, [
    'Good enough for a price suggestion and to flag suspicious listings, not for exact pricing',
    'Model choice matters (single models $290–$315, forest $244), but about 30 % of the variance stays unexplained',
    'Missing price drivers: exact address, building age, condition, floor, furnishing',
    'No published price results for this dataset to compare with (one GitHub project predicts square feet instead)',
], size=14, spacing=6)
text(s, 0.6, 4.6, 6.3, 0.4, 'Next steps', size=18, bold=True, color=NAVY)
bullets(s, 0.6, 5.05, 6.3, 1.8, [
    'Use the 100K version: the learning curve is still falling',
    'Exact geocoding, regional income data, text features without the price',
    'Larger forest search; group-aware split by apartment complex',
], size=14, spacing=5, bullet_color=ORANGE)
picture(s, '20_learning_curve.png', 7.2, 1.55, w=5.55, h=3.6)
text(s, 7.2, 5.25, 5.55, 1.2, 'Learning curve of the Random Forest: more training data still lowers the validation error (lecture 6: "use large quantities of interesting training data").',
     size=13, color=MUTED, italic=True)
tracker(s, 7)
page_number(s, n)
notes(s, 'Florian Andreas Knaak', """
So the model is good enough for a price suggestion and to flag suspicious listings, but not for exact pricing.
The model choice matters: single models end between 290 and 315 dollars, the forest at 244. But about 30 percent of the variance stays unexplained, because we do not know the exact address, the age or the condition of the building. We found no published price results for this dataset, so the baseline is our reference.
Next steps: the learning curve is still falling, so the 100K version should help, together with better location data and the texts without the price.
""")

# 15 --------------------------------------------------------------- thank you
s = new_slide(dark=True)
n = next_page()
text(s, 0.8, 0.9, 11.5, 1.0, 'Thank you! Questions?', size=46, bold=True, color=WHITE)
for i, (value, label) in enumerate([('$244', 'average error of the best model (Random Forest) on unseen listings'),
                                    ('−54 %', 'error compared with the baseline'),
                                    ('Leak-free', 'price text and price_display removed; one pipeline fitted on training data only')]):
    x = 0.8 + i * 4.05
    rect(s, x, 2.6, 3.8, 2.6, RGBColor(0x1F, 0x3A, 0x60), radius=0.06)
    text(s, x + 0.3, 2.85, 3.3, 0.8, value, size=38, bold=True, color=WHITE if i != 1 else RGBColor(0xF2, 0xA5, 0x82))
    text(s, x + 0.3, 3.75, 3.3, 1.3, label, size=15, color=ICE)
text(s, 0.8, 5.6, 11.5, 0.5, 'Notebook, data and slides: github.com/Foxi186/Machine-Learning-Projekt', size=15, color=ICE)
tracker(s, 7, dark=True)
page_number(s, n, dark=True)
notes(s, 'Florian Andreas Knaak', """
To sum up: an average error of 244 dollars with the random forest, 54 percent better than the baseline, and no data leakage.
Thank you for your attention. We are happy to answer your questions, and we can run any part of the notebook.
""")

# ================================================================== BACKUP
s = new_slide(dark=True)
n = next_page()
text(s, 0.8, 2.6, 11.5, 1.0, 'Backup slides', size=44, bold=True, color=WHITE)
text(s, 0.8, 3.6, 11.5, 0.6, 'Additional details for the Q&A', size=20, color=ICE)
page_number(s, n, dark=True)
notes(s, 'all', 'Backup section. Only show these slides if a question needs them.')


def backup(title_text, step, presenter, note):
    sl = new_slide()
    title(sl, title_text, size=28)
    text(sl, 10.9, 0.12, 1.85, 0.3, 'BACKUP', size=11, bold=True, color=ORANGE, align=PP_ALIGN.RIGHT)
    tracker(sl, step)
    page_number(sl, next_page())
    notes(sl, presenter, note)
    return sl


# B1 attribute table
s = backup('All 22 attributes, their meaning and scale', 2, 'Simon Fuchs', """
Backup for questions about the attributes. Scale uses the terms from the lecture: nominal, ordinal, numeric. The last column shows how we use the attribute in the model.
""")
attr = [
    ('id', 'unique listing id', 'nominal', 'dropped (identifier)'),
    ('category', 'type of classified ad', 'nominal', 'filter, then dropped'),
    ('title / body', 'listing title / description', 'text', 'dropped (contains price)'),
    ('amenities', 'list of 27 amenities', 'nominal, multi', '27 flags + count'),
    ('bathrooms / bedrooms', 'number of rooms', 'numeric', 'feature'),
    ('currency / fee', 'always USD / always No', 'nominal', 'dropped (constant)'),
    ('has_photo', 'No / Thumbnail / Yes', 'ordinal', 'one-hot'),
    ('pets_allowed', 'Cats, Dogs, both, missing', 'nominal', 'one-hot + "Not specified"'),
    ('price', 'monthly rent in USD', 'numeric', 'TARGET (log)'),
    ('price_display', 'price as text', 'text', 'dropped (leakage)'),
    ('price_type', 'Monthly / Weekly', 'nominal', 'filter, then dropped'),
    ('square_feet', 'living area', 'numeric', 'log_sqft'),
    ('address', 'street address', 'text', 'dropped'),
    ('cityname / state', 'city (1,574) / state (51)', 'nominal', 'state one-hot; city dropped'),
    ('latitude / longitude', 'coordinates', 'numeric', 'feature'),
    ('source', 'website of the listing', 'nominal', 'one-hot'),
    ('time', 'Unix timestamp of collection', 'numeric', 'dropped (scrape date)'),
]
tbl = s.shapes.add_table(len(attr) + 1, 4, Inches(0.6), Inches(1.3), Inches(12.1), Inches(5.4)).table
for j, wdt in enumerate([2.6, 3.9, 1.9, 3.7]):
    tbl.columns[j].width = Inches(wdt)
for i, row in enumerate([('Attribute', 'Meaning', 'Scale', 'Use in the model')] + attr):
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
        r.font.color.rgb = WHITE if i == 0 else (ORANGE if 'TARGET' in val or 'leakage' in val or 'contains price' in val else INK)

# B2 correlation + size
s = backup('Correlations: size features overlap, location is not linear', 2, 'Moritz Schnetzer', """
log size, bedrooms and bathrooms correlate with each other at about 0.7, which is multicollinearity and a reason for Ridge. Latitude and longitude are hardly linearly correlated with the price, because expensive regions are on both coasts. Studios have a higher median rent than one-bedroom apartments because 27 percent of the studios are in California. The vertical stripe at 250 square feet is probably a default value of RentLingo (131 listings).
""")
picture(s, '07_correlation.png', 0.6, 1.3, w=5.0, h=5.4)
picture(s, '03_price_vs_size.png', 5.9, 1.6, w=6.85, h=4.8)

# B3 states
s = backup('Median rent per state', 2, 'Moritz Schnetzer', """
Median monthly rent per state, only states with at least 30 listings. California, Massachusetts and DC are the most expensive, Kentucky and the Dakotas the cheapest. That is why we use the state as a one-hot feature in addition to the coordinates.
""")
picture(s, '05_price_by_state.png', 2.6, 1.25, w=8.1, h=5.55)

# B4 amenities + missing values
s = backup('Amenities and missing values', 2, 'Moritz Schnetzer', """
Left: amenities that go along with higher or lower rents. These are correlations, not causes: elevators are typical for expensive city centers, playgrounds and tennis courts for suburban complexes in cheaper regions. Right: share of missing values per attribute.
""")
picture(s, '08_amenities.png', 0.6, 1.25, w=6.0, h=5.55)
picture(s, '02_missing_values.png', 6.9, 2.0, w=5.85, h=3.8)

# B5 outliers + cleaning rule
s = backup('Outliers and the plausibility rule', 2, 'Nils Gall', """
Boxplots on a log scale. 98 percent of the listings cost between 0.60 and 5.90 dollars per square foot. We remove only listings below 0.25 or above 15 dollars per square foot, far outside the 0.1 to 99.9 percent range. This affects 4 listings that are clearly wrong. The price per square foot uses the target, so we only use it to find data errors, never as a feature. Expensive but real apartments, for example 6-bedroom houses in Montecito, stay in the data.
""")
picture(s, '09_outliers.png', 0.6, 1.3, w=12.1, h=3.6)
bullets(s, 0.6, 5.0, 12.1, 1.8, [
    'Keep: rare but real luxury listings (e.g. $25,000 in Montecito)',
    'Remove: price per sqft < $0.25 or > $15 (4 listings)',
    'Price per sqft is computed from the target → analysis only, never a feature',
    'Debatable: test set is cleaned too; we argue these are wrong labels, not hard cases',
], size=14, spacing=3)

# B6 log target comparison
s = backup('Does the log target help? 5-fold CV on the training set', 3, 'Nils Gall', """
We tested the log transformation with cross-validation. It helps linear regression a lot. For kNN and the tree the MAE is almost the same and the RMSE slightly worse, because these models average real prices anyway. MAE is our main metric, so we use the log target for all models.
""")
rows = [('Model', 'Target', 'CV MAE', 'CV RMSE', 'CV R²'),
        ('Linear Regression', 'price', '$371', '$652', '0.54'), ('Linear Regression', 'log(price)', '$323', '$599', '0.61'),
        ('kNN (k = 5)', 'price', '$331', '$618', '0.59'), ('kNN (k = 5)', 'log(price)', '$324', '$620', '0.59'),
        ('Decision Tree', 'price', '$347', '$684', '0.49'), ('Decision Tree', 'log(price)', '$346', '$688', '0.48')]
tbl = s.shapes.add_table(len(rows), 5, Inches(1.6), Inches(1.6), Inches(10.1), Inches(4.0)).table
for i, row in enumerate(rows):
    for j, val in enumerate(row):
        cell = tbl.cell(i, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY if i == 0 else (TINT if row[1] == 'log(price)' else WHITE)
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = val
        r.font.name = FONT
        r.font.size = Pt(16)
        r.font.bold = i == 0
        r.font.color.rgb = WHITE if i == 0 else INK

# B7 kNN k + feature importance
s = backup('Choosing k for kNN · what the forest looks at', 5, 'Theresia Fischer', """
Left: validation error of kNN for different k. k = 1 is very noisy; the error falls until about k = 7 to 10 and then stays flat. Distance weighting is slightly better. Right: feature importances of the random forest, averaged over its 100 trees. Longitude, size and California are the top three and explain about half of the total importance, followed by latitude, bathrooms and bedrooms.
""")
picture(s, '13_knn_k.png', 0.6, 1.5, w=6.0, h=4.6)
picture(s, '18_feature_importance.png', 6.9, 1.4, w=5.85, h=4.9)

# B8 tree top levels
s = backup('The first three levels of a regression tree', 6, 'Theresia Fischer', """
A small tree with depth 3, only for explanation. The first split is California versus the rest, then size, then longitude and bathrooms. The values are mean log prices: 6.9 is about 1,000 dollars, 7.6 about 2,000 dollars. Numeric features are standardized, so the thresholds are in standard deviations.
""")
picture(s, '19_tree_top_levels.png', 0.4, 1.4, w=12.5, h=5.3)

# B9 error per segment
s = backup('Relative error per price segment (Random Forest, test set)', 6, 'Florian Andreas Knaak', """
MAE in percent of the median price per segment. The model is most accurate where most of the data is, between 1,000 and 2,000 dollars, and least accurate for luxury apartments above 3,000 dollars, which it underestimates by about 1,180 dollars on average.
""")
picture(s, '17_error_by_segment.png', 1.5, 1.35, w=10.3, h=5.35)

# B10 related work + limitations
s = backup('Related work and limitations', 7, 'Florian Andreas Knaak', """
We searched for published results on this dataset and found none for price prediction. The GitHub project maliawan0/apartment-rent-price-prediction uses the same 10K file, but its regression predicts square feet on a sample of 2,000 rows with a Box-Cox target and reports R squared of about 0.72, which is not comparable. Studies on other cities report R squared between 0.6 and 0.9 with ensembles and richer data.
""")
card(s, 0.6, 1.5, 5.9, 4.0, 'Other work on this dataset',
     'No paper or benchmark reports price prediction results on the 10K data.\n\n'
     'GitHub: maliawan0/apartment-rent-price-prediction uses the same file, but predicts square_feet '
     '(2,000-row sample, Box-Cox target, Random Forest R² ≈ 0.72) → not comparable.\n\n'
     'Rent studies on other cities (Dhaka, Lagos, Vilnius): R² ≈ 0.6–0.9 with ensembles and richer features.')
card(s, 6.85, 1.5, 5.9, 4.0, 'Limitations',
     'Data from 2019: rents have risen since, retraining needed.\n\n'
     'Units of the same complex (same coordinates and floor plan) can be in train and test → slightly optimistic.\n\n'
     '4 rows removed with a rule based on the target (price per sqft).\n\n'
     '97 % of listings come from two websites (RentLingo, RentDigs).', heading_color=ORANGE)

prs.save(OUT)
print('saved', OUT, len(prs.slides), 'slides')
