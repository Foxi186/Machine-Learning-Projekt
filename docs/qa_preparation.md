# Q&A preparation – Group 5 (Rental Price Prediction)

Likely questions from the lecturer and classmates, with short answers. The questions are grouped by notebook chapter. The person named first answers; everyone should be able to answer all of them ("everybody must understand the full project").

Key numbers to know by heart:
* 10,000 listings, 22 attributes → 9,875 after cleaning, 37 features → 103 columns after one-hot encoding
* Train 7,900 / test 1,975 (80/20, `random_state=42`), 5-fold CV on the training set
* Main metric **RMSE** (in dollars), plus R²
* Best model **Random Forest**: test **RMSE $480, R² 0.72**; baseline (mean) RMSE $913 → **−47 %**
* CV RMSE on the training set: Random Forest $497 vs. decision tree $576, kNN $596, linear $639; the forest is best in **each** of the 5 folds
* Test RMSE of the others: decision tree $556 (R² 0.63), kNN $558 (R² 0.63), linear $615 (R² 0.55)

---

## 1. Use / Business Case (Nils)

**Q1. Why is this a regression and not a classification problem?**
The target `price` is a continuous number (USD), not a class. Regression predicts numeric values (lecture 6). We could bin prices into classes ("cheap / medium / expensive"), but that throws away information and the business case needs a concrete price.

**Q2. Who would use the model, and is the accuracy good enough for that?**
Landlords (price suggestion), tenants (fairness check), platforms (automatic price suggestion and flagging of suspicious listings). The RMSE is $480; the median relative error is about 11 % and 70 % of the predictions are within ±20 % of the real rent. That is good enough for a price suggestion and for plausibility checks, not for setting the exact rent without human judgment, especially for luxury apartments.

**Q3. What is the data source and how old is it?**
UCI repository, dataset 555, 10K version. Listings scraped from US classified websites (mostly RentLingo and RentDigs) in September and December 2019. Rents have risen since then, so the model would need retraining on current data.

## 2. Nature of the Data (Simon)

**Q4. The price is very skewed. Why did you not transform the target?**
The price is strongly right-skewed (mean $1,486 vs. median $1,270; about 5 % of the listings cost more than $3,000). We kept the price in dollars as the target, so the RMSE is directly in dollars and easy to explain. The lecture uses the log transformation for **input** variables (lecture 6), so we log-transformed the size (`log_sqft`), not the price. The consequence: expensive apartments have a large influence on the squared error, and the errors are largest there (see Q28). We show this openly with the error per price segment.

**Q5. How did you handle missing values?**
`pets_allowed` (42 %) and `amenities` (35 %): missing means "not specified" → own category "Not specified" / zero amenities, no rows removed. 66 placeholder coordinates were set to missing first. Then the 114 listings (about 1 %) with missing `bathrooms`, `bedrooms`, coordinates or `state` were removed with `dropna`. Removing rows is a fixed rule, not a statistic learned from the data, so it does not leak information from the test set.

**Q6. What outliers did you find, and why did you remove only 4?**
Most extreme values are real (e.g. 6-bedroom houses for $15,000–$25,000). We only removed clear data errors: price per square foot < $0.25 or > $15 (e.g. a $52,500 studio, a flat with one bedroom and 40,000 sqft). That is far outside the 0.1–99.9 % range. Cleaning should fix errors, not remove difficult cases.

**Q7. You used the price (per sqft) to remove rows. Isn't that leakage?**
Price per square foot is never a feature, so the model cannot use it. We used it once to detect **wrong labels**, applied as a fixed rule (no learned statistic) to the whole dataset. This is debatable, because in practice the price of a new listing is unknown. But wrong labels in the test set would measure data errors, not model quality. On a platform the same rule can be used as a plausibility check once a landlord enters a price.

**Q8. Which data leakage did you find?**
`price_display` is the price as text (identical in 99.98 % of the rows). The `body` text contains the exact price in ~70 % of the listings ("rates range from $1390"). Both were dropped. Otherwise the model would read the answer instead of learning it.

**Q9. Is the data imbalanced?**
There are no classes, but the target distribution is imbalanced: few listings above $3,000 (87 of 1,975 in the test set, ≈ 4 %). Because RMSE squares the errors, these rare cases count a lot, and the errors are largest there. That is why we also report the error per price segment. Geographically, Texas and California have the most listings.

**Q10. What are interesting patterns in the data?**
Size is the strongest single driver (clear upward trend in the log-log scatter plot). Location matters a lot (median rent CA ≈ $2,400 vs. KY ≈ $780). Studios are more expensive than 1-bedroom flats in the median, because most studios are in expensive cities (confounding by location). Some amenities (elevator, wood floors) go along with higher rents, others (playground, tennis) with lower rents. These are correlations, not causes.

## 3. Preprocessing and Transformation (Simon)

**Q11. What does the ColumnTransformer do?**
It applies different transformations to different column groups and concatenates the results, as in exercise 4: numeric → `StandardScaler`; nominal → `OneHotEncoder`; amenity flags (already 0/1) → passthrough. Inside a Pipeline it is fitted on the training data (or the training folds) only, which prevents leakage from the test data.

**Q12. Why one-hot encoding and not ordinal/label encoding?**
`state`, `source`, `pets_allowed` are nominal: there is no order. Numbers 1, 2, 3 would invent an order and distances (bad for kNN and linear models). `has_photo` could be ordinal, but with 3 values one-hot loses nothing. With `handle_unknown='ignore'`, a category that only appears in the test set gets zeros in all its columns instead of causing an error.

**Q13. Why do you scale the features? Does the tree need it?**
kNN uses distances (otherwise features with large ranges would dominate). Linear regression gives the same predictions with or without scaling. Trees and random forests split on single features and do not need scaling, but it does not hurt them. The same preprocessing for all models keeps the comparison fair.

**Q14. Why did you drop `cityname`? Isn't the city important?**
It has 1,574 values, many with only 1–2 listings. One-hot encoding would create > 1,500 sparse columns that the models cannot learn from. Latitude/longitude and state describe the location more compactly. Using the city only for the cities with many listings is a possible next step.

**Q15. Why did you not use the text columns?**
They contain the price (leakage), and text mining is outside the course. With the price removed, words like "luxury" or "renovated" could be useful features (next step).

**Q16. Why shuffle? `train_test_split` already does that.**
Yes. We point it out because the file is sorted by `square_feet` (the scatter plot of row number vs. size shows a rising line). `GridSearchCV` and `cross_val_score` with `cv=5` split the data into 5 folds in the given order without shuffling. That is fine for us because `train_test_split` has already shuffled the training data. Without this, one fold would contain only large apartments and the results would be misleading.

## 4. Data Mining (Simon)

**Q17. Why these models?**
They are the regression methods of lecture 6 plus the Random Forest from lecture 3, from simple (high bias) to flexible: linear regression, kNN, regression tree, random forest. The baseline (always predict the mean price of the training data) shows what "no knowledge" achieves.

**Q17a. Why no neural network (MLP)?**
The lecturer advised us to keep the model set simple. An MLP is hard to explain (black box) and needs much more tuning (architecture, learning rate, regularization). The random forest is easier to justify from the lecture and performs well on tabular data like ours.

**Q17b. Random Forest was taught for classification. How does it work for regression?**
Exactly the same way: many trees, each trained on a bootstrap sample of the data (bagging) and with a random subset of the features at each split (lecture 3). The only difference: instead of a majority vote, the forest takes the **average** of the trees' predictions. Each tree is a regression tree (splits that reduce the squared error, leaf = mean price).

**Q17c. Why no Ridge regression, although size, bedrooms and bathrooms are correlated?**
Multicollinearity makes the single weights of linear regression unstable, but it hardly hurts the predictions. With 7,900 training rows and 103 columns linear regression does not overfit; its problem is bias (it cannot learn interactions such as size × location). A penalty does not fix that, the tree models do. In an earlier version, Ridge with default settings had practically the same CV error as plain linear regression, so we kept the model set small and within the methods of the exercises.

**Q18. Why RMSE as main metric?**
RMSE is in dollars, like the price, so it is easy to explain. It squares the errors before averaging, so large misses count more: for a price suggestion one mistake of $2,000 is worse than two mistakes of $1,000. It is the metric of lecture 6 and exercise 5 (`sqrt(mean_squared_error)`). For tuning we built an RMSE scorer with `make_scorer(..., greater_is_better=False)`, like the cost scorer in exercise 6. We also report R² (share of explained variance). Downside: RMSE is dominated by the few expensive apartments, so we also show the error per price segment.

**Q19. What is the baseline and why do you need it?**
It always predicts the mean rent of the training data. The mean is the best constant prediction for the squared error, so it is the fair baseline for RMSE. Its R² is 0 by definition. Without a baseline, an RMSE of $480 has no meaning. With it we can say: 47 % less error than knowing nothing ($913 → $480).

**Q20. Does kNN interpolate or extrapolate? Why does it matter here?**
kNN, trees and random forests interpolate: they can never predict more than the most expensive training apartments (the forest's highest cross-validated prediction is about $12,200, although rents go up to $25,000). Linear regression extrapolates (lecture 6): its cross-validated predictions range from about −$290 to $6,700, i.e. it even predicts **negative rents** for some cheap listings.

## 5. Parameter Tuning and model comparison (Simon, Moritz)

**Q21. How did you tune the hyperparameters, and why not on the test set?**
`GridSearchCV` with 5 folds on the 80 % training set (as in exercise 6), with our RMSE scorer. It selects the combination with the lowest mean CV RMSE and then refits on the whole training set. The test set is used only once at the end. If we tuned on the test set, the selected model would be fitted to the test set and the error estimate would be too optimistic (lecture 7).

**Q22. Why not nested cross-validation?**
The lecture recommends a fixed holdout split for large datasets (> 5,000 rows), long computation and exact replicability. All three apply. Nested CV would give a more robust estimate and is listed as a next step.

**Q23. What is overfitting in your decision tree?**
Without pruning (`min_samples_leaf=1`, no depth limit) the training RMSE goes to ~$0: every leaf memorizes single apartments, outliers included. The validation RMSE stops improving at a depth of about 8 and then gets slightly worse. That is high variance. A depth of 3 is too simple (high bias). Our tuned tree uses `max_depth=15` and at least 5 apartments per leaf (pre-pruning): CV RMSE $576 instead of $660 with default settings.

**Q24. What are the best parameters of each model?**
Linear regression: no hyperparameters · kNN: k = 7, weights = distance · Tree: max_depth 15, min_samples_leaf 5 · Random Forest: 100 trees, `max_features=0.33` (fixed), best `max_depth=None` and `min_samples_leaf=1`, i.e. fully grown trees.

**Q24a. Why did you fix `n_estimators=100` and `max_features=0.33` instead of tuning them?**
More trees only make the average more stable; they do not cause overfitting, they just cost run time. `max_features=0.33` makes the trees more different from each other (the "random" in random forest). With all features per split (the default) the CV RMSE was about the same ($501 vs. $497), but the training takes longer. Fixing both keeps the notebook fast on a laptop.

**Q25. Why is kNN's training error almost 0?**
With `weights='distance'` every training point is its own nearest neighbour at distance 0 and gets (almost) all the weight (training RMSE $21). So the training error says nothing for kNN; only the CV error counts.

**Q25a. The random forest has a training RMSE of $197 but a CV RMSE of $497. Isn't that overfitting?**
Each single tree is fully grown and memorizes its bootstrap sample, so the training error is low. But the trees make *different* mistakes, and averaging 100 of them cancels much of this. What counts is the validation error: at $497 it is by far the lowest of all models. The forest reduces variance compared with one deep tree without increasing bias (bias–variance trade-off, lecture 6).

**Q25b. What does the slide "Three model families" show?**
Cross-validated predictions (`cross_val_predict`, as in exercise 5) on the training set for linear regression, the tuned tree and the tuned forest. Every point is predicted by a model that did not see it. The test set is still untouched there. The forest has the narrowest cloud around the diagonal (RMSE $503 vs. $580 for the tree and $645 for linear regression). These values are computed over all predictions at once, so they differ slightly from the mean of the 5 fold RMSEs ($497 / $576 / $639).

**Q25c. Is the lead of the forest real or just luck with the folds?**
The RMSE varies a lot between folds (from $420 to $605 for the forest), because some folds contain more luxury apartments. But inside **each** fold the forest is the best model, $46 to $116 better than the tree (backup slide with the per-fold table). So the lead is not luck with the folds.

## 6. Evaluation (Florian)

**Q26. Which model is best and why?**
The Random Forest (test RMSE $480, R² 0.72). Like a single tree it learns non-linear combinations such as size × location. But a single deep tree is unstable (high variance); the forest averages 100 different trees, so their errors partly cancel. The lead is clear: $79 better than the next model in cross-validation, best in all 5 folds, and $76 better than the tree on the test set. Downside: 100 trees cannot be explained step by step like one tree.

**Q26a. Which features matter most?**
The small tree of depth 3 (backup slide) shows it: the first split is California vs. the rest of the USA, then the size (`log_sqft`), then longitude (east vs. west) and size again. This agrees with the data exploration: size shows the clearest trend with the price in the scatter plots, and location explains the large differences between states. We did not compute an importance ranking for the whole forest, because that is not part of the course.

**Q27. Why is the test error lower than the CV error?**
Test RMSE $480 vs. CV RMSE $497. Mostly chance: the test set happens to contain fewer extreme prices (the baseline RMSE is $913 on the test set vs. $958 on the training set). The difference is small compared with the variation between the CV folds ($420–$605). Also, the final models are trained on 100 % of the training data instead of 80 %.

**Q28. Where does the model fail?**
Luxury apartments above $3,000 are underestimated by about $820 on average (RMSE in % of the median price: 47 %), and very cheap ones below $1,000 are overestimated by about $160 (32 %). The middle segment $1,000–1,500 has the smallest relative error (18 %). Predictions are pulled towards the middle, because there are few training examples at the extremes and important price drivers (view, renovation, exact address) are missing.

**Q29. Did others work on this dataset?**
We found no published price-prediction results for the 10K data. One GitHub project uses the same file but predicts `square_feet` (2,000-row sample, Box-Cox target, R² ≈ 0.72), so it is not comparable. Rent studies on other cities report R² 0.6–0.9 with ensembles and richer data.

## 7. Discussion (Florian, Theresia)

**Q30. How could the results be improved?**
Better features before more rows: the learning curve is almost flat at the end (validation RMSE about $480–$500 from 4,700 training listings on). So: exact geocoding and regional data (income per ZIP code), more structured attributes (year built, floor, furnished), text features without the price (outside the course), a larger forest search with `RandomizedSearchCV` (lecture 7, exercise 6), feature selection for kNN (lecture 7), and a split by apartment complex.

**Q31. What would you do differently next time?**
Split by apartment complex (identical units can be in both train and test), nested cross-validation for the final estimate, and a random search for larger search spaces.

## Showing the notebook live

If asked to run code: open `rental_price_prediction.ipynb` and use *Run All* (≈ 1 minute). Single cells can be run after the setup and data cells. Useful cells to show:
* section 2.8: leakage check (`price_display`, price in body)
* section 3.4: the ColumnTransformer and the transformed shape (7,900 × 103)
* section 5.2: `tuned_results` table (best parameters, CV RMSE) and the RMSE per fold
* section 5.4: three model families (linear regression, tree, random forest) with cross-validated predictions
* section 6.1: `test_results` table
