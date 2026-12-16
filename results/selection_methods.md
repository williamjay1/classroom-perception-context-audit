# CEPS Sample Selection And Differences In Within Class Slopes

## Reproduction

Run `python scripts/selection_ceps.py --source-config config/input_paths.json --output-dir reproduced_results` with the full provider baseline pooled Stata file specified under `ceps`. The output contains aggregate results only. The script can also accept the Stata file through `--ceps` in place of the configuration file. All analyses in this note are exploratory.

The pooled file contained 58,461 records corresponding to 19,487 students. Each student appeared three times. All variables used here agreed across repeated student records, including missing values. We retained one record per student. Class means used all eligible reporters before exclusions for other variables. The classroom score had 19,172 reporters and the school closeness item had 19,120. In both specifications, the comparison sample required the two classroom items, all five affect items, closeness to people at school, the eight student covariates and a positive student weight. The 17,991 retained students attended 438 classes in 112 schools. Primary estimates reproduced those from the original analysis to within 0.00000001 for the within and between coefficients and their standard errors.

## Heterogeneity

The outcome was the mean negative affect score. Both weighted regressions included school indicators, the classroom score deviation and class mean, recorded sex, grade, health, pressure from parental expectations, economic position, maternal and paternal education, and migration status. The second model also included each student's deviation and the class mean for closeness to people at school. Economic position was a five category rating of family circumstances, ordered from very difficult to very affluent. Parental education was entered separately. This rating addresses one dimension of socioeconomic background.

In each model we entered the products of recorded sex, grade and economic position with both classroom terms simultaneously. The model including school closeness also allowed both closeness slopes to vary by these same characteristics. Each factor in a product was centered at its survey weighted sample mean. Main effects remained in the model. The six target tests concerned the slope of the classroom deviation. Standard errors used school clusters with a finite sample correction. Confidence intervals used the t distribution with 111 degrees of freedom. Intervals are pointwise. We adjusted two sided P values by the Holm method over all six tests. The slope comparisons below hold the remaining modifiers at the same survey weighted means.

| Within class interaction | Estimate | SE | 95% CI | P | Holm P |
| --- | ---: | ---: | --- | ---: | ---: |
| Without closeness, female minus male | −0.07551 | 0.02280 | −0.12068 to −0.03034 | 0.00125 | 0.00750 |
| Without closeness, Grade 9 minus Grade 7 | −0.03246 | 0.02604 | −0.08406 to 0.01914 | 0.21521 | 0.86085 |
| Without closeness, per higher economic category | 0.00085 | 0.02061 | −0.04000 to 0.04169 | 0.96736 | 1.00000 |
| With closeness, female minus male | −0.05207 | 0.02688 | −0.10533 to 0.00118 | 0.05521 | 0.27607 |
| With closeness, Grade 9 minus Grade 7 | −0.01393 | 0.02876 | −0.07092 to 0.04305 | 0.62897 | 1.00000 |
| With closeness, per higher economic category | 0.01354 | 0.02427 | −0.03454 to 0.06163 | 0.57788 | 1.00000 |

Without school closeness terms, the fitted within class slopes were −0.225 for girls (SE 0.016, 95% CI −0.257 to −0.193) and −0.149 for boys (SE 0.017, −0.183 to −0.116). With school closeness terms, these slopes were −0.151 (SE 0.019, −0.188 to −0.114) and −0.099 (SE 0.018, −0.135 to −0.064), respectively. We subtracted the school influence contributions of the two models to estimate uncertainty in the change in each interaction. The estimated shift in the sex interaction was 0.0234 (SE 0.0129, −0.0021 to 0.0489, raw P = 0.071, Holm P = 0.214 across the three shifts). The interval includes zero. A claim that school closeness explains the sex difference would exceed this evidence. The data also allow differences by grade or family economic position in either direction.

Only 56 students occupied the highest economic category. A separate sensitivity specification replaced economic position in the interaction terms by an indicator for the two hardship categories versus the remaining three. It included the indicator alongside the original linear economic covariate and repeated the six interaction tests as a separate Holm family. The hardship interaction was −0.0084 (SE 0.0291, −0.0661 to 0.0493) without closeness and −0.0144 (SE 0.0314, −0.0767 to 0.0479) with closeness. The unrestricted shape of the economic gradient remains uncertain. See `selection_interactions.csv`, `selection_margins.csv` and `selection_changes.csv`.

## Selection Into The Analysis

The exclusions affected 1,496 of 19,487 students (7.68%). Missing affect scores accounted for 693 exclusions, missing classroom scores for 315 and missing school closeness ratings for 367, with overlap. Of the excluded students, 1,199 lacked just one required score or covariate. The table shows unweighted means or percentages among available observations. The standardized difference is the included mean minus the excluded mean divided by the square root of the average of their two sample variances.

| Characteristic | Included n | Included | Excluded n | Excluded | Standardized difference |
| --- | ---: | ---: | ---: | ---: | ---: |
| Female, % | 17,991 | 49.06 | 1,496 | 41.31 | 0.156 |
| Grade 9, % | 17,991 | 48.13 | 1,496 | 36.70 | 0.233 |
| Economic hardship, % | 17,991 | 20.63 | 1,437 | 25.40 | −0.114 |
| Economic category | 17,991 | 2.821 | 1,437 | 2.747 | 0.120 |
| Maternal education category | 17,991 | 3.837 | 1,450 | 3.509 | 0.170 |
| Paternal education category | 17,991 | 4.208 | 1,450 | 3.819 | 0.200 |
| Classroom rating | 17,991 | 3.206 | 1,181 | 3.057 | 0.192 |
| School closeness | 17,991 | 2.941 | 1,129 | 2.749 | 0.199 |
| Negative affect | 17,991 | 2.088 | 803 | 2.043 | 0.054 |
| Standardized cognitive test score | 17,991 | 0.028 | 1,496 | −0.332 | 0.416 |

Exclusion rates ranged from 0 to 18.18% across schools (median 7.41%, interquartile range 4.95% to 10.35%) and from 0 to 37.93% across classes (median 6.52%, interquartile range 3.03% to 10.87%). One school and 45 classes had no exclusions. We compared school rates within grades and class rates within combinations of school and grade. For each comparison we summed Pearson statistics across informative strata. We randomly reassigned exclusions within each stratum under fixed stratum totals and unit sizes, using 9,999 draws and adding one to both the exceedance count and the number of draws. Both comparisons gave P = 0.0001. These diagnostics assess whether exclusions were distributed as expected under exchangeability within strata. They identify heterogeneity in the observed roster without assigning its cause. See `selection_summary.json` and `selection_comparison.csv`.

## Calibrated Inverse Probability Weighting

We modeled complete case inclusion in the full roster by unweighted logistic regression with fully observed sex, grade, standardized cognitive test score and its square, agricultural and local residence registration indicators, boarding, only child status, parental coresidence categories and log survey weight. We divided student survey weights by fitted inclusion probabilities. Within each classroom we rescaled these weights so their sum matched the sum of survey weights for the full student roster. All classrooms retained at least one complete case. Fitted probabilities ranged from 0.648 to 0.982. The ratio of the final to original weights ranged from 0.938 to 1.796. The largest absolute mean difference across the response model terms between weighted complete cases and the weighted full roster fell from 0.0333 to 0.0062 in units of weighted roster standard deviations.

Each of 112 jackknife replicates omitted one school, refitted the inclusion model, recalibrated weights and refitted the outcome model. For each coefficient or contrast we multiplied the sum of squared deviations from its replicate mean by 111/112. Intervals used the t distribution with 111 degrees of freedom. All class means used the same reporting rule as the main models.

| Model | Term | Estimate | SE | 95% CI |
| --- | --- | ---: | ---: | --- |
| Without closeness | Within | −0.17555 | 0.01241 | −0.20014 to −0.15097 |
| Without closeness | Between | −0.24811 | 0.06734 | −0.38156 to −0.11467 |
| Without closeness | Between minus within | −0.07256 | 0.06521 | −0.20178 to 0.05666 |
| With closeness | Within | −0.11719 | 0.01312 | −0.14319 to −0.09120 |
| With closeness | Between | −0.09984 | 0.09807 | −0.29417 to 0.09449 |
| With closeness | Between minus within | 0.01735 | 0.09583 | −0.17254 to 0.20724 |

A separate analysis without the school closeness terms reinstated 186 students missing only that item and used the original survey weights and school clustered intervals. In 18,177 students the within slope was −0.180 (SE 0.012, −0.204 to −0.157), the between slope was −0.231 (SE 0.064, −0.357 to −0.105) and their difference was −0.051 (SE 0.061, −0.172 to 0.071). See `selection_slopes.csv`, `selection_balance.csv` and `selection_expanded.csv`.

The weighting check addresses selection associated with measured auxiliaries and classroom representation. Its interpretation depends on adequate overlap and on the ability of these variables and the response model to capture relevant differences in inclusion. Missing affect could itself influence participation. Among excluded students, only 803 had complete affect data. Similar estimates after weighting leave open bias associated with unmeasured differences or missing outcomes. The analysis also retains observed reporter means and cannot restore missing classroom reports.
