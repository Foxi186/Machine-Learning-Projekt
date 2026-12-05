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
notes(s, 'Nils Gall', """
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
text(s, 5.25, 2.0, 2.6, 1.2, [[('Regression model', {'bold': True, 'size': 18})], [('trained on 7,900 listings', {'size': 14})]],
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
notes(s, 'Nils Gall', """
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
notes(s, 'Nils Gall', """
The data comes from the UCI repository: 10,000 apartment listings from US websites, collected in September and December 2019, with 22 attributes.
We grouped them into size, location, listing details, and the price, which is our target, plus some text columns.
One practical detail: the file is separated by semicolons and is not UTF-8 encoded, so we read it with the Windows-1252 encoding.
Simon will now show you what we found in the data.
""")

# 4 ---------------------------------------------------------------- target distribution
s = new_slide()
n = next_page()
title(s, 'The rent is strongly right-skewed: a few expensive apartments')
picture(s, '01_target_distribution.png', 0.6, 1.3, w=12.1, h=4.2)
stat(s, 0.6, 5.5, 3.0, '$1,270', 'median rent (mean $1,486)', size=30)
stat(s, 3.9, 5.5, 3.3, '5 %', 'of the listings cost more than $3,000', size=30, value_color=ORANGE)
text(s, 7.6, 5.55, 5.15, 1.2, 'These listings are real, so we keep them. Their errors in dollars are the largest, '
     'and our main metric RMSE gives large errors a high weight.', size=14, color=INK)
tracker(s, 2)
page_number(s, n)
notes(s, 'Simon Fuchs', """
Let us start with the target. Most apartments cost between 800 and 2,000 dollars, but a long tail of expensive apartments pulls the mean above the median. Only about 5 percent of the listings cost more than 3,000 dollars.
These expensive apartments are real, so we keep them. They will be the hardest to predict, and our main metric, the RMSE, squares the errors, so large misses on them count a lot.
We predict the price directly. Following lecture 6, we use the logarithm only for an input variable, the size.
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
notes(s, 'Simon Fuchs', """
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
     'The 1 % of rows with missing state, rooms or coordinates are removed.', number='42 %')
card(s, 4.72, 1.45, 3.9, 3.45, 'Impossible entries',
     'A studio for $52,500 per month, a flat with one bedroom and 40,000 sqft. Price per sqft (analysis only!) reveals 4 clear errors → removed.',
     number='$52,500')
card(s, 8.84, 1.45, 3.9, 3.45, 'Data leakage',
     'price_display is a copy of the target. The description text contains the exact price in 70 % of the listings → both dropped.',
     number='70 %', heading_color=ORANGE)
picture(s, '09_outliers.png', 0.6, 5.05, w=7.0, h=1.75)
rect(s, 7.9, 5.15, 4.85, 1.55, TINT)
text(s, 8.15, 5.25, 4.4, 1.35, [[('Most outliers are real: ', {'bold': True}),
                                 ('e.g. 6-bedroom houses in Montecito for $25,000 → kept, although they cause the largest errors.', {})]],
     size=14, anchor=MSO_ANCHOR.MIDDLE)
tracker(s, 3)
page_number(s, n)
notes(s, 'Simon Fuchs', """
We found three kinds of data problems.
First, missing values: 42 percent of the listings have no pet policy and 35 percent no amenities. Here missing means "not specified", so we keep these rows and use an own category. About one percent of the listings have no state, rooms or coordinates; we removed them.
Second, impossible entries, like a studio for 52,500 dollars or a flat with 40,000 square feet. We used the price per square foot only to find such errors, never as a feature, and removed four. Most other outliers, like luxury houses, are real, so we kept them.
Third, and most important, data leakage: price_display is a copy of the price, and the description contains the exact price in 70 percent of the listings. We dropped both, otherwise the model would just read the answer. Theresia continues.
""")

# 7 ---------------------------------------------------------------- models
s = new_slide()
n = next_page()
title(s, 'Four models against a baseline, from simple to flexible')
subtitle(s, 'From lecture 3 and 6 · same features and the same cross-validation folds for all models')
models = [
    ('Baseline', 'mean of the training data', 'Predicts the same rent for every apartment. Every model must beat it.'),
    ('Linear Regression', 'least squares', 'Simple and interpretable. How far does a linear relation get us?'),
    ('kNN Regression', 'k neighbors', 'Average rent of the most similar apartments ("comparables").'),
    ('Decision Tree', 'regression tree', 'Learns rules and interactions such as size × state; easy to explain.'),
    ('Random Forest', 'ensemble of trees', 'Average of 100 trees on random samples; usually beats one tree (lecture 3).'),
]
for i, (head, tag, body) in enumerate(models):
    col, row = i % 3, i // 3
    x, y = 0.6 + col * 4.1 + row * 2.05, 1.7 + row * 2.25   # 3 cards on top, 2 centered below
    rect(s, x, y, 3.95, 2.05, TINT if i else PILL)
    circle(s, x + 0.25, y + 0.25, 0.55, GREY if i == 0 else BLUE, str(i), size=17)
    text(s, x + 0.95, y + 0.22, 2.9, 0.4, head, size=18, bold=True, color=NAVY)
    text(s, x + 0.95, y + 0.6, 2.9, 0.3, tag, size=12, italic=True, color=MUTED)
    text(s, x + 0.25, y + 1.05, 3.5, 1.1, body, size=14)
text(s, 0.6, 6.3, 12.2, 0.35, [[('Main metric: ', {'bold': True}), ('RMSE in dollars (squares the errors, so large misses count more) · also R²', {})]],
     size=14, color=MUTED)
tracker(s, 4)
page_number(s, n)
notes(s, 'Theresia Fischer', """
We compared four models from the lectures against a baseline. All of them get the same features and the same cross-validation folds. The baseline predicts the mean rent for everyone.
Linear regression is simple and interpretable: it shows how far a linear relation gets us.
kNN averages the rent of the most similar apartments, like an agent using comparable apartments. The decision tree learns rules such as "in California and large". And the random forest from lecture 3 combines 100 such trees and averages their predictions.
Our main metric is the root mean squared error in dollars, from lecture 6. It squares the errors, so one listing that is 2,000 dollars off counts more than four listings that are 500 dollars off. For a price suggestion, large misses are what we want to avoid. Next: how we tuned the models.
""")

# 8 ---------------------------------------------------------------- tuning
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
text(s, 0.6, 5.3, 4.4, 1.5, 'GridSearchCV tries every combination, picks the lowest CV RMSE and refits on all training data.',
     size=14)
# table
rows = [
    ('Model', 'Search space', 'Best parameters', 'CV RMSE default → tuned'),
    ('kNN', 'k 1–20, uniform/distance', 'k = 7, distance', '$617 → $596'),
    ('Decision Tree', 'max_depth 3–None, min_samples_leaf 1–50', 'depth 15, leaf 5', '$660 → $576'),
    ('Random Forest', '100 trees; max_depth 10–None, min_samples_leaf 1–5', 'depth None, leaf 1', '$501 → $497'),
]
tbl = s.shapes.add_table(len(rows), 4, Inches(5.3), Inches(1.55), Inches(7.45), Inches(2.8)).table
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
    'The Random Forest leads by about $79 and is the best model in each of the 5 folds (backup).',
], size=14, spacing=6)
tracker(s, 5)
page_number(s, n)
notes(s, 'Theresia Fischer', """
We put 20 percent of the data aside as a test set and did not touch it until the end.
On the other 80 percent we ran grid search with 5-fold cross-validation, as in exercise 6: each combination is trained on four folds and validated on the fifth. The best combination is then retrained on all training data.
Tuning improved every model, most of all the tree, from 660 to 576 dollars. The random forest is far ahead with 497 dollars. The error differs between the folds, because some folds contain more luxury apartments, but the forest is the best model in every single fold, so this is not luck.
Moritz shows what overfitting means for a single tree.
""")

# 9 ---------------------------------------------------------------- overfitting
s = new_slide()
n = next_page()
title(s, 'Overfitting: a deep tree memorizes its training data')
picture(s, '12_tree_bias_variance.png', 0.6, 1.5, w=12.1, h=4.15)
bullets(s, 0.6, 5.75, 12.2, 1.1, [
    [('Left: ', {'bold': True}), ('deeper trees → training error ≈ $0, but validation error stops improving (overfitting, high variance); depth 3 underfits (high bias).', {})],
    [('Right: ', {'bold': True}), ('at least 5 apartments per leaf keeps the tree from fitting single outliers → lower validation error ($576 instead of $635).', {})],
], size=14, spacing=4)
tracker(s, 5)
page_number(s, n)
notes(s, 'Moritz Schnetzer', """
This plot shows the bias-variance trade-off. Grey is the training error, orange the validation error.
On the left, without a minimum leaf size, a deeper tree pushes the training error to almost zero: it memorizes the training data, but the validation error does not improve. That is overfitting. Depth 3 is too simple, that is underfitting.
On the right, at least five apartments per leaf keep the tree from fitting single outliers.
The random forest goes the other way: it keeps such deep trees, but averages a hundred of them.
""")

# 10 --------------------------------------------------------------- three model families
s = new_slide()
n = next_page()
title(s, 'Three model families: from a line to a forest')
subtitle(s, 'Cross-validated predictions on the training set (5 folds, tuned models) · each dot = one listing')
picture(s, '10_three_models_cv.png', 0.6, 1.5, w=12.1, h=3.85)
for i, (head, body) in enumerate([
    ('Linear Regression', 'Adds up effects → cannot learn size × location. Widest cloud, even negative rents.'),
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
notes(s, 'Moritz Schnetzer', """
Here we compare three model families with cross-validated predictions: every dot is an apartment, predicted by a model that has not seen it.
Linear regression has the widest cloud. It can only add up effects, so it cannot express that a square foot is worth much more in San Francisco than in Ohio.
It even predicts negative rents for a few listings, because a linear model extrapolates.
The single tree can learn such interactions, but it is unstable: many apartments end in the same leaf and get exactly the same price.
The random forest has the narrowest cloud. Each of its 100 trees sees a different sample of the data and makes different mistakes, and the average cancels many of them.
All three underestimate the most expensive apartments. Florian shows the final test results.
""")

# 11 --------------------------------------------------------------- results
s = new_slide()
n = next_page()
title(s, 'Test set: the Random Forest is clearly the best model')
picture(s, '14_test_results.png', 0.5, 1.45, w=8.9, h=3.6)
x = 9.65
stat(s, x, 1.55, 3.2, '$480', 'RMSE of the forest (baseline: $913)')
stat(s, x, 2.95, 3.2, '0.72', 'R² (share of explained variance)')
stat(s, x, 4.35, 3.2, '−47 %', 'error compared with the baseline', value_color=ORANGE)
bullets(s, 0.6, 5.3, 8.9, 1.5, [
    'Averaging 100 trees cuts the error of a single tree by $76; all single models end at $556–$615.',
    'Trade-off: a forest of 100 trees is harder to explain to a landlord than one tree.',
], size=14, spacing=5)
tracker(s, 6)
page_number(s, n)
notes(s, 'Florian Andreas Knaak', """
On the untouched test set, the random forest, which we chose by cross-validation, is also the best: an RMSE of 480 dollars and an R squared of 0.72. The baseline has an RMSE of 913 dollars, so we cut the error by 47 percent.
All single models end between 556 and 615 dollars; averaging 100 trees saves another 76 dollars compared with the best single tree.
The price for that: a forest of 100 trees cannot be explained step by step like one tree.
""")

# 12 --------------------------------------------------------------- errors
s = new_slide()
n = next_page()
title(s, 'Where the model struggles: very cheap and luxury apartments')
picture(s, '15_pred_vs_actual_residuals.png', 0.5, 1.4, w=12.3, h=4.15)
for i, (value, label) in enumerate([('70 %', 'of predictions within ±20 % of the real rent'),
                                    ('18 %', 'RMSE in % of the price for $1,000–1,500 (most data)'),
                                    ('−$820', 'average underestimate above $3,000')]):
    stat(s, 0.6 + i * 4.1, 5.55, 3.9, value, label, size=30, value_color=ORANGE if i == 2 else BLUE, label_size=13)
tracker(s, 6)
page_number(s, n)
notes(s, 'Florian Andreas Knaak', """
Where does the model fail? The predictions follow the diagonal, and 70 percent are within plus or minus 20 percent of the real rent.
The errors grow with the price. Between 1,000 and 1,500 dollars, where most of the data is, the RMSE is about 18 percent of the price. Luxury apartments above 3,000 dollars are underestimated by about 820 dollars on average, because there are few examples and things like a view or a renovation are not in the data. These 4 percent of the test listings cause a large part of the total RMSE.
""")

# 13 --------------------------------------------------------------- discussion
s = new_slide()
n = next_page()
title(s, 'Discussion: a useful price check, limited by the data')
text(s, 0.6, 1.5, 6.3, 0.4, 'How good, how hard?', size=18, bold=True, color=NAVY)
bullets(s, 0.6, 1.95, 6.3, 2.6, [
    'Good enough for a price suggestion and to flag suspicious listings, not for exact pricing',
    'Model choice matters (single models $556–$615 RMSE, forest $480), but about 28 % of the variance stays unexplained',
    'Missing price drivers: exact address, building age, condition, floor, furnishing',
    'No published price results for this dataset to compare with (one GitHub project predicts square feet instead)',
], size=14, spacing=6)
text(s, 0.6, 4.6, 6.3, 0.4, 'Next steps', size=18, bold=True, color=NAVY)
bullets(s, 0.6, 5.05, 6.3, 1.8, [
    'Better features before more rows: the learning curve flattens at the end',
    'Exact geocoding, regional income data, text features without the price',
    'Larger forest search; group-aware split by apartment complex',
], size=14, spacing=5, bullet_color=ORANGE)
picture(s, '20_learning_curve.png', 7.2, 1.55, w=5.55, h=3.6)
text(s, 7.2, 5.25, 5.55, 1.2, 'Learning curve of the Random Forest (lecture 5 and 6): the validation error falls up to about 4,700 listings and then stays flat.',
     size=13, color=MUTED, italic=True)
tracker(s, 7)
page_number(s, n)
notes(s, 'Florian Andreas Knaak', """
So the model is good enough for a price suggestion and to flag suspicious listings, but not for exact pricing.
The model choice matters: single models end between 556 and 615 dollars RMSE, the forest at 480. But about 28 percent of the variance stays unexplained, because we do not know the exact address, the age or the condition of the building. We found no published price results for this dataset, so the baseline is our reference.
Next steps: the learning curve is flat at the end, so more listings of the same kind help only a little. Better features are more promising: exact location, regional data and the texts without the price.
Theresia sums up.
""")

# 14 --------------------------------------------------------------- thank you
s = new_slide(dark=True)
n = next_page()
text(s, 0.8, 0.9, 11.5, 1.0, 'Thank you! Questions?', size=46, bold=True, color=WHITE)
for i, (value, label) in enumerate([('$480', 'RMSE of the best model (Random Forest) on unseen listings'),
                                    ('−47 %', 'error compared with the baseline'),
                                    ('Leak-free', 'price text and price_display removed; one pipeline fitted on training data only')]):
    x = 0.8 + i * 4.05
    rect(s, x, 2.6, 3.8, 2.6, RGBColor(0x1F, 0x3A, 0x60), radius=0.06)
    text(s, x + 0.3, 2.85, 3.3, 0.8, value, size=38, bold=True, color=WHITE if i != 1 else RGBColor(0xF2, 0xA5, 0x82))
    text(s, x + 0.3, 3.75, 3.3, 1.3, label, size=15, color=ICE)
text(s, 0.8, 5.6, 11.5, 0.5, 'Notebook, data and slides: github.com/Foxi186/Machine-Learning-Projekt', size=15, color=ICE)
tracker(s, 7, dark=True)
page_number(s, n, dark=True)
notes(s, 'Theresia Fischer', """
To sum up: an RMSE of 480 dollars with the random forest, 47 percent better than the baseline, and no data leakage.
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
s = backup('All 22 attributes, their meaning and scale', 2, 'Theresia Fischer', """
Backup for questions about the attributes. Scale uses the terms from the lecture: nominal, ordinal, numeric. The last column shows how we use the attribute in the model.
""")
attr = [
    ('id', 'unique listing id', 'nominal', 'dropped (identifier)'),
    ('category', 'type of classified ad', 'nominal', 'filter, then dropped'),
    ('title / body', 'listing title / description', 'text', 'dropped (contains price)'),
    ('amenities', 'list of 27 amenities', 'nominal, multi', '27 flags + count'),
    ('bathrooms / bedrooms', 'number of rooms', 'numeric', 'feature (rows with missing values removed)'),
    ('currency / fee', 'always USD / always No', 'nominal', 'dropped (constant)'),
    ('has_photo', 'No / Thumbnail / Yes', 'ordinal', 'one-hot'),
    ('pets_allowed', 'Cats, Dogs, both, missing', 'nominal', 'one-hot + "Not specified"'),
    ('price', 'monthly rent in USD', 'numeric', 'TARGET'),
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
s = backup('Correlations: size features overlap, location is not linear', 2, 'Theresia Fischer', """
log size, bedrooms and bathrooms correlate with each other at about 0.7, which is multicollinearity: the single weights of linear regression become unstable and hard to interpret. Latitude and longitude are hardly linearly correlated with the price, because expensive regions are on both coasts. Studios have a higher median rent than one-bedroom apartments because 27 percent of the studios are in California. The vertical stripe at 250 square feet is probably a default value of RentLingo (131 listings).
""")
picture(s, '07_correlation.png', 0.6, 1.3, w=5.0, h=5.4)
picture(s, '03_price_vs_size.png', 5.9, 1.6, w=6.85, h=4.8)

# B3 states
s = backup('Median rent per state', 2, 'Theresia Fischer', """
Median monthly rent per state, only states with at least 30 listings. California, Massachusetts and DC are the most expensive, Kentucky and the Dakotas the cheapest. That is why we use the state as a one-hot feature in addition to the coordinates.
""")
picture(s, '05_price_by_state.png', 2.6, 1.25, w=8.1, h=5.55)

# B4 amenities + missing values
s = backup('Amenities and missing values', 2, 'Theresia Fischer', """
Left: amenities that go along with higher or lower rents. These are correlations, not causes: elevators are typical for expensive city centers, playgrounds and tennis courts for suburban complexes in cheaper regions. Right: share of missing values per attribute.
""")
picture(s, '08_amenities.png', 0.6, 1.25, w=6.0, h=5.55)
picture(s, '02_missing_values.png', 6.9, 2.0, w=5.85, h=3.8)

# B5 outliers + cleaning rule
s = backup('Outliers and the plausibility rule', 3, 'Theresia Fischer', """
Boxplots on a log scale. 98 percent of the listings cost between 0.60 and 5.90 dollars per square foot. We remove only listings below 0.25 or above 15 dollars per square foot, far outside the 0.1 to 99.9 percent range. This affects 4 listings that are clearly wrong. The price per square foot uses the target, so we only use it to find data errors, never as a feature. Expensive but real apartments, for example 6-bedroom houses in Montecito, stay in the data.
""")
picture(s, '09_outliers.png', 0.6, 1.3, w=12.1, h=3.6)
bullets(s, 0.6, 5.0, 12.1, 1.8, [
    'Keep: rare but real luxury listings (e.g. $25,000 in Montecito)',
    'Remove: price per sqft < $0.25 or > $15 (4 listings)',
    'Price per sqft is computed from the target → analysis only, never a feature',
    'Debatable: test set is cleaned too; we argue these are wrong labels, not hard cases',
], size=14, spacing=3)

# B6 per-fold comparison
s = backup('Is the lead of the forest real? CV RMSE per fold (training set)', 5, 'Theresia Fischer', """
The RMSE of the tuned models in each of the 5 cross-validation folds. Folds 3 and 5 contain more luxury apartments and are harder for every model. But within each fold the random forest is always the best model, 46 to 116 dollars better than the tree. So the lead is not luck with the folds.
""")
rows = [('Fold', 'Random Forest', 'Decision Tree', 'kNN', 'Linear Regression'),
        ('1', '$442', '$506', '$542', '$591'), ('2', '$435', '$551', '$547', '$593'), ('3', '$581', '$627', '$681', '$708'),
        ('4', '$420', '$505', '$507', '$536'), ('5', '$605', '$690', '$705', '$769'),
        ('mean', '$497', '$576', '$596', '$639')]
tbl = s.shapes.add_table(len(rows), 5, Inches(1.6), Inches(1.6), Inches(10.1), Inches(4.0)).table
for j, w in enumerate([1.3, 2.0, 2.6, 1.8, 2.4]):
    tbl.columns[j].width = Inches(w)
for i, row in enumerate(rows):
    for j, val in enumerate(row):
        cell = tbl.cell(i, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY if i == 0 else (TINT if j == 1 else WHITE)
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = val
        r.font.name = FONT
        r.font.size = Pt(16)
        r.font.bold = i == 0 or j == 1 or row[0] == 'mean'
        r.font.color.rgb = WHITE if i == 0 else INK

# B7 kNN k
s = backup('Choosing k for kNN (5-fold CV on the training set)', 5, 'Theresia Fischer', """
Validation RMSE of kNN for different k. k = 1 is very noisy, about 740 dollars. The error falls until k = 7 and then rises slowly, because local price differences are averaged out. Distance weighting is slightly better for every k above 1. Best setting: k = 7 with distance weighting.
""")
picture(s, '13_knn_k.png', 2.2, 1.4, w=8.9, h=5.3)

# B8 tree top levels
s = backup('The first three levels of a regression tree', 6, 'Theresia Fischer', """
A small tree with depth 3, only for explanation. The first split is California versus the rest, then size, then longitude and size again. The values are mean prices in dollars. Numeric features are standardized, so the thresholds are in standard deviations. On the right, the tree already separates two luxury listings for 25,000 and 19,500 dollars: with the squared error, a tree spends splits on such extreme values.
""")
picture(s, '19_tree_top_levels.png', 0.4, 1.4, w=12.5, h=5.3)

# B9 error per segment
s = backup('Relative error per price segment (Random Forest, test set)', 6, 'Theresia Fischer', """
RMSE in percent of the median price per segment. The model is most accurate where most of the data is, between 1,000 and 1,500 dollars (18 percent), and least accurate for luxury apartments above 3,000 dollars (47 percent), which it underestimates by about 820 dollars on average.
""")
picture(s, '17_error_by_segment.png', 1.5, 1.35, w=10.3, h=5.35)

# B10 related work + limitations
s = backup('Related work and limitations', 7, 'Theresia Fischer', """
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
     '4 rows removed with a rule based on the target (price per sqft); 114 incomplete rows removed.\n\n'
     '97 % of listings come from two websites (RentLingo, RentDigs).', heading_color=ORANGE)

prs.save(OUT)
print('saved', OUT, len(prs.slides), 'slides')
