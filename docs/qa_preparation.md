# Q&A preparation – Group 5 (Rental Price Prediction)

Likely questions from the lecturer and classmates, with short answers. The questions are grouped by notebook chapter. The person named first answers; everyone should be able to answer all of them ("everybody must understand the full project").

Key numbers to know by heart:
* 10,000 listings, 22 attributes → 9,989 after cleaning, 37 features → 88 columns after one-hot encoding
* Train 7,991 / test 1,998 (80/20, `random_state=42`), 5-fold CV on the training set
* Best model **Random Forest**: test **MAE $244, RMSE $483, R² 0.69**; median baseline MAE $535 → **−54 %**
* CV MAE on the training set: Random Forest $253 (± $15 between folds) vs. kNN $311, tree $312, linear $323
* Test MAE of the others: decision tree $290 (R² 0.65), kNN $302, linear $312

---

## 1. Use / Business Case (Simon)

**Q1. Why is this a regression and not a classification problem?**
The target `price` is a continuous number (USD), not a class. Regression predicts numeric values (lecture 6). We could bin prices into classes ("cheap / medium / expensive"), but that throws away information and the business case needs a concrete price.

**Q2. Who would use the model, and is the accuracy good enough for that?**
Landlords (price suggestion), tenants (fairness check), platforms (automatic price suggestion and flagging of suspicious listings). With a median relative error of ~11 % (71 % of predictions within ±20 %) it is good enough for a price suggestion and for plausibility checks, not for setting the exact rent without human judgment.

**Q3. What is the data source and how old is it?**
UCI repository, dataset 555, 10K version. Listings scraped from US classified websites (mostly RentLingo and RentDigs) in September and December 2019. Rents have risen since then, so the model would need retraining on current data.

## 2. Nature of the Data (Moritz)

**Q4. Why did you log-transform the target?**
The price is strongly right-skewed (skewness ≈ 14, log price ≈ 0.7). On the original scale a few expensive apartments dominate squared errors and pull linear models up. Rents behave multiplicatively (10 % more space → x % more rent), which becomes additive on a log scale. We **tested** it with 5-fold CV: linear regression MAE $371 → $323; for kNN and the tree the MAE stayed about the same.

**Q5. How did you handle missing values?**
`pets_allowed` (42 %) and `amenities` (35 %): missing means "not specified" → own category "Not specified" / zero amenities, no rows removed. The few missing `bathrooms`, `bedrooms`, coordinates (median) and `state` (constant "missing") are imputed **inside the pipeline**, so the medians are learned from training data only.

**Q6. What outliers did you find, and why did you remove only 4?**
Most extreme values are real (e.g. 6-bedroom houses for $15,000–$25,000). We only removed clear data errors: price per square foot < $0.25 or > $15 (e.g. a $52,500 studio, a flat with one bedroom and 40,000 sqft). That is far outside the 0.1–99.9 % range. Cleaning should fix errors, not remove difficult cases.

**Q7. You used the price (per sqft) to remove rows. Isn't that leakage?**
Price per square foot is never a feature, so the model cannot use it. We used it once to detect **wrong labels**, applied as a fixed rule (no learned statistic) to the whole dataset. This is debatable, because in practice the price of a new listing is unknown. But wrong labels in the test set would measure data errors, not model quality. On a platform the same rule can be used as a plausibility check once a landlord enters a price.

**Q8. Which data leakage did you find?**
`price_display` is the price as text (identical in 99.98 % of the rows). The `body` text contains the exact price in ~70 % of the listings ("rates range from $1390"). Both were dropped. Otherwise the model would read the answer instead of learning it.

**Q9. Is the data imbalanced?**
There are no classes, but the target distribution is imbalanced: few listings above $3,000 (≈ 4 % of the test set). This is why errors are largest there. The log target and MAE reduce the influence of these rare cases. Geographically, Texas and California have the most listings.

**Q10. What are interesting patterns in the data?**
Size is the strongest single driver (log-log correlation 0.48). Location matters a lot (median rent CA ≈ $2,400 vs. KY ≈ $780). Studios are more expensive than 1-bedroom flats in the median, because most studios are in expensive cities (confounding by location). Some amenities (elevator, wood floors) go along with higher rents, others (playground, tennis) with lower rents. These are correlations, not causes.

## 3. Preprocessing and Transformation (Nils)

**Q11. What does the ColumnTransformer do?**
It applies different transformations to different column groups and concatenates the results: numeric → median imputation + StandardScaler; nominal → constant imputation + one-hot encoding; amenity flags → passthrough. Inside a Pipeline it is fitted on the training data (or the training folds) only, which prevents leakage from the test data.

**Q12. Why one-hot encoding and not ordinal/label encoding?**
`state`, `source`, `pets_allowed` are nominal: there is no order. Numbers 1, 2, 3 would invent an order and distances (bad for kNN, linear models). `has_photo` could be ordinal, but with 3 values one-hot loses nothing. Rare categories (< 20 listings) are combined into "infrequent", and unknown categories in the test set are handled without errors.

**Q13. Why do you scale the features? Does the tree need it?**
kNN uses distances (otherwise features with large ranges would dominate). Linear regression gives the same predictions with or without scaling. Trees and random forests split on single features and do not need scaling, but it does not hurt them. The same preprocessing for all models keeps the comparison fair.

**Q14. Why did you drop `cityname`? Isn't the city important?**
It has 1,574 values, many with only 1–2 listings. One-hot encoding would create > 1,500 sparse columns that the models cannot learn from. Latitude/longitude and state describe the location more compactly. Target encoding of the city (inside the CV) is a possible next step.

**Q15. Why did you not use the text columns?**
They contain the price (leakage), and text mining is outside the course. With the price removed, words like "luxury" or "renovated" could be useful features (next step).

**Q16. Why shuffle? `train_test_split` already does that.**
Yes, and so does our `KFold(shuffle=True)`. We point it out because the file is sorted by `square_feet`. A non-shuffled split, e.g. `KFold` without `shuffle`, would put only large apartments in one fold and give misleading results.

## 4. Data Mining (Nils)

**Q17. Why these models?**
They are the regression methods of lecture 6 plus the Random Forest from lecture 3, from simple (high bias) to flexible: linear regression, kNN, regression tree, random forest. The baseline (DummyRegressor) shows what "no knowledge" achieves.

**Q17a. Why no neural network (MLP)?**
The lecturer advised us to keep the model set simple. An MLP is hard to explain (black box) and needs much more tuning (architecture, learning rate, regularization). The random forest is easier to justify from the lecture and performs well on tabular data like ours.

**Q17b. Random Forest was taught for classification. How does it work for regression?**
Exactly the same way: many trees, each trained on a bootstrap sample of the data (bagging) and with a random subset of the features at each split (lecture 3). The only difference: instead of a majority vote, the forest takes the **average** of the trees' predictions. Each tree is a regression tree (splits that reduce the MSE, leaf = mean price).

**Q17c. Why no Ridge regression, although size, bedrooms and bathrooms are correlated?**
Multicollinearity makes the single weights of linear regression unstable, but it hardly hurts the predictions. With about 8,000 training rows and 88 columns linear regression does not overfit; its problem is bias (it cannot learn interactions such as size × location). A penalty does not fix that, the tree models do. We tested Ridge in an earlier version: with default settings its CV MAE was the same as plain linear regression ($324 vs. $323), so we kept the model set small.

**Q18. Why MAE as main metric and not RMSE or R²?**
MAE is in dollars and easy to explain ("$244 off on average"). It is less dominated by the few luxury apartments than RMSE. We still report RMSE (punishes large errors) and R² (share of explained variance), like exercise 5.

**Q19. What is the baseline and why do you need it?**
`DummyRegressor` that always predicts the mean or median rent of the training data. Without a baseline, an MAE of $244 has no meaning. With it we can say: 54 % less error than knowing nothing.

**Q20. Does kNN interpolate or extrapolate? Why does it matter here?**
kNN, trees and random forests interpolate: they can never predict more than the most expensive training apartments (the forest's highest cross-validated prediction is about $10,400, although rents go up to $25,000). Linear regression extrapolates (lecture 6): for unusual inputs it can predict rents outside the training range.

## 5. Parameter Tuning and model comparison (Theresia)

**Q21. How did you tune the hyperparameters, and why not on the test set?**
`GridSearchCV` with 5-fold `KFold` on the 80 % training set, selection by lowest mean CV MAE, then refit on the whole training set. The test set is used only once at the end. If we tuned on the test set, the selected model would be fitted to the test set and the error estimate would be too optimistic (lecture 7).

**Q22. Why not nested cross-validation?**
The lecture recommends a fixed holdout split for large datasets (> 5,000 rows), long computation and exact replicability. All three apply. Nested CV would give a more robust estimate and is listed as a next step.

**Q23. What is overfitting in your decision tree?**
Without pruning (`min_samples_leaf=1`, no depth limit) the training MAE goes to ~$0: every leaf memorizes single apartments, outliers included. The validation MAE stops improving at depth ~12–15 and then gets worse. That is high variance. Our tuned tree uses `max_depth=15` and at least 5 apartments per leaf (pre-pruning).

**Q24. What are the best parameters of each model?**
Linear regression: no hyperparameters · kNN: k = 7, weights = distance · Tree: max_depth 15, min_samples_leaf 5 · Random Forest: 100 trees, `max_features=0.33` (fixed), best `max_depth=None` and `min_samples_leaf=1`, i.e. fully grown trees.

**Q24a. Why did you fix `n_estimators=100` and `max_features=0.33` instead of tuning them?**
More trees only make the average more stable; they do not cause overfitting, they just cost run time. `max_features=0.33` makes the trees more different from each other (the "random" in random forest). In a pre-test, using all features per split gave about the same error but took more than twice as long. Fixing both keeps the notebook fast on a laptop.

**Q25. Why is kNN's training error almost 0?**
With `weights='distance'` every training point is its own nearest neighbour at distance 0 and gets (almost) all the weight. So training error says nothing for kNN; only the CV error counts.

**Q25a. The random forest has a training MAE of $99 but a CV MAE of $253. Isn't that overfitting?**
Each single tree is fully grown and memorizes its bootstrap sample, so the training error is low. But the trees make *different* mistakes, and averaging 100 of them cancels much of this. What counts is the validation error: at $253 it is by far the lowest of all models. The forest reduces variance compared with one deep tree without increasing bias (bias–variance trade-off, lecture 6).

**Q25b. What does the slide "Three model families" show?**
Cross-validated predictions (`cross_val_predict`, as in exercise 5) on the training set for linear regression, the tuned tree and the tuned forest. Every point is predicted by a model that did not see it. The test set is still untouched there. The forest has the narrowest cloud around the diagonal (MAE $253 vs. $312 and $324).

## 6. Evaluation (Florian)

**Q26. Which model is best and why?**
The Random Forest (test MAE $244, R² 0.69). Like a single tree it learns non-linear combinations such as size × location. But a single deep tree is unstable (high variance); the forest averages 100 different trees, so their errors partly cancel. The lead is clear: $58 better than the next model in cross-validation (fold-to-fold variation ~$15) and $46 better than the tree on the test set. Downside: 100 trees cannot be explained step by step like one tree.

**Q26a. Which features matter most?**
Feature importances of the forest (averaged over 100 trees): longitude, log size and the state California are the top three (about half of the total importance), followed by latitude, bathrooms and bedrooms. Amenities play a small role.

**Q27. Why are the test errors lower than the CV errors?**
The final models are trained on 100 % of the training data instead of 80 % (more data helps, see learning curve), and the test set happens to contain fewer extreme prices (std $870 vs. $966 in training).

**Q28. Where does the model fail?**
Luxury apartments above $3,000 are underestimated by ~$1,180 on average, and very cheap ones are overestimated by ~$130. Predictions are pulled towards the middle, because there are few training examples there and important price drivers (view, renovation, exact address) are missing.

**Q29. Did others work on this dataset?**
We found no published price-prediction results for the 10K data. One GitHub project uses the same file but predicts `square_feet` (2,000-row sample, Box-Cox target, R² ≈ 0.72), so it is not comparable. Rent studies on other cities report R² 0.6–0.9 with ensembles and richer data.

## 7. Discussion (Florian)

**Q30. How could the results be improved?**
More data (100K version; the learning curve is still falling), exact geocoding and regional data (income per ZIP code), text features without the price, a larger forest search (more trees, other `max_features`) or gradient boosting (not in the course), target encoding of the city, feature selection for kNN, and a group-aware split by apartment complex.

**Q31. What would you do differently next time?**
Use a `GroupKFold` by apartment complex (identical units can be in train and test), nested cross-validation for the final estimate, and RandomizedSearchCV for larger search spaces.

## Showing the notebook live

If asked to run code: open `rental_price_prediction.ipynb` and use *Run All* (≈ 2–4 minutes). Single cells can be run after the setup and data cells. Useful cells to show:
* section 2.8: leakage check (`price_display`, price in body)
* section 3.4: the ColumnTransformer and the transformed shape (7,991 × 88)
* section 5.2: `tuned_results` table (best parameters, CV MAE)
* section 5.4: three model families (linear regression, tree, random forest) with cross-validated predictions
* section 6.1: `test_results` table
