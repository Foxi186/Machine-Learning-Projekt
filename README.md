# Predicting Apartment Rents in the USA

Group project for the course **Machine Learning** (HWS 2026/2027, Yannik Hahn, HWG Ludwigshafen).

**Group 5:** Simon Fuchs · Moritz Schnetzer · Nils Gall · Theresia Fischer · Florian Andreas Knaak

We predict the **monthly rent (USD)** of US apartment listings from their attributes (size, rooms, location, amenities, pet policy). This is a supervised **regression** task. We go through the whole data mining process: data exploration, cleaning, leakage checks, a leakage-free preprocessing pipeline, baselines, six model types, hyperparameter tuning with cross-validation, and evaluation on a held-out test set.

## Dataset

*Apartment for Rent Classified*, UCI Machine Learning Repository, dataset 555, **10K version**
<https://archive.ics.uci.edu/dataset/555/apartment+for+rent+classified>

* 10,000 listings, 22 attributes, collected from US classified websites in 2019
* File: `data/apartments_for_rent_classified_10K.csv`, unchanged from the UCI download
* Format: **semicolon-separated**, **Windows-1252 encoded** (not UTF-8), missing values written as `null`

```python
pd.read_csv('data/apartments_for_rent_classified_10K.csv', sep=';', encoding='cp1252', na_values=['null'])
```

## Results (test set, 1,998 listings)

| Model | MAE | RMSE | R² |
|---|---|---|---|
| Baseline (median) | $535 | $888 | −0.04 |
| Linear Regression | $312 | $531 | 0.63 |
| Ridge + polynomial features | $313 | $583 | 0.55 |
| kNN (k = 7, distance) | $302 | $545 | 0.61 |
| Decision Tree (depth 15, leaf 5) | $290 | $512 | 0.65 |
| **Random Forest (100 trees, fully grown)** | **$244** | **$483** | **0.69** |

The Random Forest was selected by 5-fold cross-validation on the training set (CV MAE $253 vs. $311–$324 for the other models). It reduces the mean absolute error by 54 % compared with the baseline.

## How to run

Requires Python ≥ 3.11 (tested with 3.13).

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
jupyter notebook rental_price_prediction.ipynb
```

**Windows note:** create the virtual environment in a short path (e.g. `C:\ml\.venv`). scikit-learn contains files with long names, and installing into a very deep folder can exceed the Windows path limit of 260 characters (`ModuleNotFoundError` inside `sklearn`).

Then run *Kernel → Restart & Run All*. The notebook needs about 2–4 minutes on a laptop. All paths are relative and `random_state=42` is used everywhere. Figures are written to `figures/`.

To execute the notebook without opening it:

```bash
jupyter nbconvert --to notebook --execute --inplace rental_price_prediction.ipynb
```

To rebuild the slides from the figures: `python presentation/build_presentation.py`. The PDF was exported with PowerPoint.

## Folder structure

```
├── rental_price_prediction.ipynb   # main notebook (all 7 chapters, executed with outputs)
├── data/                           # UCI dataset, 10K version
├── figures/                        # all plots from the notebook (used in the slides)
├── presentation/
│   ├── presentation.pptx           # slides with speaker notes (presenter per slide) – submitted version
│   ├── presentation.pdf
│   ├── build_presentation.py       # python-pptx script that builds the PPTX
│   ├── presentation_de.pptx/.pdf   # German version for studying and rehearsing (not for submission)
│   └── build_presentation_de.py
├── docs/
│   └── qa_preparation.md           # likely questions and short answers, by chapter
├── submission/
│   └── group5_notebook.zip         # notebook + data + requirements.txt for the submission
└── requirements.txt                # pinned package versions
```

## Notebook chapters and presenters

| Chapter | Slides | Presenter |
|---|---|---|
| 1 Use / Business Case, dataset overview | 1–3 | Simon Fuchs |
| 2 Nature of the Data | 4–6 | Moritz Schnetzer |
| 3 Preprocessing and Transformation, 4 Data Mining (model overview) | 7–9 | Nils Gall |
| 5 Parameter Tuning, three model families compared | 10–12 | Theresia Fischer |
| 6 Evaluation, 7 Discussion | 13–16 | Florian Andreas Knaak |
