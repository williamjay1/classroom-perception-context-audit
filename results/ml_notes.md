# Variance partitions and interactions

Run from the analysis package root after the main models, with the same four source paths and the same versions of the survey files.

```
python scripts/ml_analysis.py --source-config config/input_paths.json --output-dir reproduced_results --reference reproduced_results/stats_coefficients.csv
```

The optional reference argument checks the 42 focal slope estimates and standard errors from the additive survey models. Omitting that argument allows a stand-alone run with the original input data and the companion stats_reanalysis.py module. All outputs are aggregates. The columns for sample size, number of classes and schools, outcome range, mean and sample SD describe the unweighted analytic sample for that row. The range is observed in the analytic data. In particular, the TIMSS outcome ranges need not span every value possible under the scoring model.

## Data and sample selection

The analyses use CEPS, ECLS-K, three TIMSS countries and six ICCS countries. CEPS has two specifications on the same 17,991 students. The first includes both school closeness terms and the second omits them. The 3,623 ECLS-K students have a valid official internalizing score. Each TIMSS country contributes four specifications for two domains and two outcomes. Each ICCS country contributes the national joint model. These are 21 analysis specifications, with overlapping samples. The script reuses the scoring, valid reporter pool and complete case requirements of the corresponding additive models.

In CEPS the observed range of negative affect is 1 to 5. ECLS-K internalizing and ICCS fear of bullying each range from 1 to 4. In all three TIMSS samples school closeness spans 3.92440 to 13.27199. Freedom from bullying spans 1.95344 to 12.93734 in Finland and South Africa and 2.11035 to 12.86503 in Korea.

## Random intercept diagnostics

The five stages in ml_variance.csv are empty, controls, within, between and full. The last three include all controls. The within stage adds only the individual deviation W to the controls. The between stage adds only the class mean B to the controls. The full stage adds both terms to the controls. The controls follow each specification, including the two school closeness terms in the first CEPS specification and both safety terms in ICCS. TIMSS has no added covariates in this exercise. Its empty and controls stages coincide. Every stage uses the same students within each specification.

The variance models use unweighted Gaussian maximum likelihood. All have a classroom random intercept and student residual. When at least ten schools contributed multiple classrooms, the models include a school random intercept as well. This descriptive rule separates CEPS, ECLS-K, Finland, Norway, Poland and Denmark, with 64 or more such schools each, from the other samples with zero to two. The latter class component includes school differences. The models assume independent normal random effects and homogeneous residual variance. They treat the reported aggregates as observed. The survey regressions retain their own weighting and school adjustment.

Suffixes student, classroom and school are the level specific variances, in squared outcome units. Blank school components indicate that the model combined school and classroom variation. A fitted zero marks a boundary estimate. The same class correlation is the sum of class and school variances divided by total variance. Where school variance is estimated separately, the same school correlation applies to students in different classes and equals the school variance divided by the total. These outcome correlations have different purposes from predictor reliability diagnostics.

Changes are percentages of reference variance removed when the model expands, using unrounded quantities. Negative values mean the variance increased. Percent reductions are blank for a zero or unavailable denominator. Small denominators can produce very large changes. These descriptive changes need not add across levels or specifications.

| Prefix | Reference | Expanded model |
| --- | --- | --- |
| total | empty | full |
| covariates | empty | controls |
| both | controls | full |
| w_alone | controls | within |
| b_alone | controls | between |
| w_last | between | full |
| b_last | within | full |

In the CEPS model with school closeness, estimated student, classroom and school variances decreased by 13.48%, 59.63% and 51.82% from the empty to the full model. Conditional on the other terms, adding W last reduced student variance by 0.74% and adding B last reduced classroom variance by 0.12%. The corresponding conditional reductions without school closeness were 2.69% and 19.61%. The adjustment changes the variation still available to explain.

The file ml_fixed.csv contains the regression coefficients at each step, with model based standard errors and pointwise normal intervals. These are descriptive fits. The interaction results below use the original survey estimators.

## Weighted regression and interaction tests

The file ml_design.csv gives slopes and standard errors for the additive models and the separate models with a single product term. The empty interaction field denotes the additive fit. The product is W times the difference between the group mean and its unweighted mean over the analytic student records. The column center reports that constant. The focal group is the classroom, except for ICCS safety, where it is the school. Absorbed school intercepts are omitted from this output. CEPS uses weighted least squares and school clustered t inference, with a finite sample correction counting all absorbed intercepts. ECLS-K, TIMSS and ICCS use their respective replicate designs. The reporter means stay fixed for these calculations.

The file ml_interactions.csv contains the 21 classroom product terms. Seven additional terms in ml_other_interactions.csv cover CEPS school closeness averaged by classroom and ICCS safety averaged by school. Each model retains both main terms and all original adjustments. The interaction estimates changes in the individual slope per point higher group mean. The 95% intervals are pointwise. The column p_holm_28 covers all 28 products as a single exploratory family. The adjusted threshold of 0.05 was met in four TIMSS applications. The two CEPS classroom interaction intervals spanned zero.

## Numerical checks

For each random intercept model the script profiles the Gaussian likelihood over nonnegative variance ratios, considers exact boundary solutions and checks the likelihood locally. The log determinant and inverse use nested rank updates. An independent calculation inverts the covariance matrix for each school or classroom block directly. The file ml_checks.csv gives discrepancies in the log likelihood, fixed coefficients and their covariance matrix. It also reports the largest absolute variance gradient for the deviance scaled by the corresponding inverse covariance trace. At a zero boundary only a direction that could lower deviance counts as a discrepancy. The reference run returned a maximum log likelihood difference below 0.000000003 across the 105 fits. The maximum absolute discrepancy in the 42 weighted additive slopes was below 0.000000008 and the corresponding standard error discrepancy was below 0.000000002.
