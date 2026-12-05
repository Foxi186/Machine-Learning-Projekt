# Predicting Apartment Rents in the USA

Group project for the course **Machine Learning** (HWS 2026/2027, Yannik Hahn, HWG Ludwigshafen).

**Group 5:** Simon Fuchs · Moritz Schnetzer · Nils Gall · Theresia Fischer · Florian Andreas Knaak

We predict the **monthly rent (USD)** of US apartment listings from their attributes (size, rooms, location, amenities, pet policy). This is a supervised **regression** task. We go through the whole data mining process: data exploration, cleaning, leakage checks, a leakage-free preprocessing pipeline, a baseline, four model types (linear regression, kNN, decision tree, random forest), hyperparameter tuning with cross-validation, and evaluation on a held-out test set.

## Dataset

*Apartment for Rent Classified*, UCI Machine Learning Repository, dataset 555, **10K version**
<https://archive.ics.uci.edu/dataset/555/apartment+for+rent+classified>

* 10,000 listings, 22 attributes, collected from US classified websites in 2019
* File: `data/apartments_for_rent_classified_10K.csv`, unchanged from the UCI download
* Format: **semicolon-separated**, **Windows-1252 encoded** (not UTF-8), missing values written as `null`

```python
pd.read_csv('data/apartments_for_rent_classified_10K.csv', sep=';', encoding='cp1252', na_values=['null'])
```

## Results (test set, 1,975 listings)

Main metric: **RMSE** in dollars (lecture 6), plus R².

| Model | RMSE | R² | RMSE vs. baseline |
|---|---|---|---|
| Baseline (mean of the training prices) | $913 | 0.00 | – |
| Linear Regression | $615 | 0.55 | −33 % |
| kNN (k = 7, distance) | $558 | 0.63 | −39 % |
| Decision Tree (depth 15, leaf 5) | $556 | 0.63 | −39 % |
| **Random Forest (100 trees, fully grown)** | **$480** | **0.72** | **−47 %** |

The Random Forest was selected by 5-fold cross-validation on the training set (CV RMSE $497 vs. $576–$639 for the other models) and is the best model in each of the 5 folds. On the test set it reduces the RMSE by 47 % compared with the baseline.

Only methods and code patterns from the course (lectures and exercise notebooks e00–e06) are used: `Pipeline` + `ColumnTransformer`, `GridSearchCV` with an RMSE scorer from `make_scorer`, `cross_val_score` / `cross_val_predict`, `mean_squared_error` and `r2_score`.

## How to run

Requires Python ≥ 3.11 (tested with 3.13).

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
jupyter notebook rental_price_prediction.ipynb
```

**Windows note:** create the virtual environment in a short path (e.g. `C:\ml\.venv`). scikit-learn contains files with long names, and installing into a very deep folder can exceed the Windows path limit of 260 characters (`ModuleNotFoundError` inside `sklearn`).

Then run *Kernel → Restart & Run All*. The notebook needs about 1 minute on a laptop. All paths are relative and `random_state=42` is used everywhere. Figures are written to `figures/`.

To execute the notebook without opening it:

```bash
jupyter nbconvert --to notebook --execute --inplace rental_price_prediction.ipynb
```

To rebuild the slides from the figures: `python presentation/build_presentation.py` (German version: `build_presentation_de.py`). The PDFs were exported with PowerPoint.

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
| 1 Use / Business Case, dataset overview | 1–3 | Nils Gall |
| 2 Nature of the Data, 3 Data Preparation | 4–6 | Simon Fuchs |
| 4 Data Mining (models), 5 Parameter Tuning | 7–8 | Theresia Fischer |
| 5 Overfitting, three model families compared | 9–10 | Moritz Schnetzer |
| 6 Evaluation, 7 Discussion | 11–13 | Florian Andreas Knaak |
| Summary and questions, backup slides | 14–25 | Theresia Fischer |
