# Additional File 2. Analysis Code And Aggregate Results

## A Multilevel Study Of Classroom Perceptions And Adolescent Negative Affect In China

The ten Python scripts reproduce the analyses and the data for Figure 1. The reference outputs in `results` contain aggregate statistics only. The data providers distribute the individual records under their own access conditions. All analyses are exploratory. Each survey retains its original outcome scale.

## Where To Find Each Result

| Manuscript or supplement | Script | Reference output under `results` |
| --- | --- | --- |
| Table 1 and S1, samples, scoring and reporter pools | `stats_reanalysis.py`, `stats_extract_ecls.py` | `stats_verified_results.json`, `stats_ecls_survey_extraction_audit.json` |
| CEPS descriptive examples and same school gaps | `description.py` | `ceps_description.json` |
| Tables 2 and 3, paired changes and simultaneous item models | `paired.py`, `stats_reanalysis.py` | `paired.csv`, `stats_coefficients.csv` |
| Figure 1 | `figure.py` | Reads `paired.csv` and creates a PDF and an SVG |
| Table 4 and S7, variance components and incremental changes | `ml_analysis.py` | `ml_variance.csv`, `ml_fixed.csv`, `ml_checks.csv` |
| S2, CEPS item covariance and ECLS-K peer means | `measurement.py` | `measurement.json` |
| S3, inclusion, balance, weighting and expanded sample | `selection_ceps.py` | `selection_summary.json`, `selection_comparison.csv`, `selection_balance.csv`, `selection_slopes.csv`, `selection_expanded.csv` |
| S4, moderation and adjusted changes | `selection_ceps.py` | `selection_interactions.csv`, `selection_margins.csv`, `selection_changes.csv` |
| S5, CEPS and ECLS-K sensitivities | `stats_reanalysis.py`, `paired.py`, `round2_measurement_sensitivity.py` | `stats_verified_results.json`, `paired.csv`, `round2_measurement_coefficients.csv`, `round2_measurement_results.json` |
| S6, TIMSS and ICCS | `stats_reanalysis.py` | `stats_coefficients.csv`, `stats_verified_results.json` |
| S8, interactions with group means | `ml_analysis.py` | `ml_interactions.csv`, `ml_other_interactions.csv`, `ml_design.csv` |
| Numerical checks and provider labels | `stats_checks.py` | `stats_independent_checks.json` |

In the CEPS output, Model A is `basic` or `class_only`. Model B is `joint` or `primary_joint`. The latter includes school closeness and its class mean. Labels containing `school_belonging` or `class_school` refer to this closeness item in CEPS. The CEPS variable `kind` measures perceived treatment by classmates and `atm` measures classroom atmosphere. The original classification of Model B as the primary model is retained in the output labels to preserve the analysis history.

The slope of the individual deviation is W, the slope of the group mean is B and their difference B minus W is C. In `stats_coefficients.csv` these rows are labelled `within`, `between` and `contextual`. Use the observed scale columns `estimate`, `se`, `ci95_low` and `ci95_high` to check the manuscript. TIMSS `BSBGSSB` measures school belonging and `BSBGSB` has higher values for less frequent bullying. In ICCS, safety uses a school mean and discussion openness uses a class mean. The country models and the analyses restricted to schools with several classrooms use different comparison groups.

## Inputs

Obtain the following files from the providers. Only locally held inputs are read. The scripts do not download data. Paths below are relative to the extracted package root. Alternatively, supply your own paths in a copy of `config/input_paths.example.json` and replace the configuration argument in the commands.

1. The [CEPS baseline catalogue](https://doi.org/10.18170/DVN/KURJUU) describes the survey. Use the full [pooled Stata derivative, version 1](https://doi.org/10.17632/8mnvhf2rd8.1) at `inputs/ceps/CEPS_baseline_pooled.dta`. The file has 58,461 records for 19,487 students. The sample construction checks repeated records before retaining one per student.
2. From the [NCES ECLS-K public use files](https://nces.ed.gov/ecls/dataproducts.asp), obtain the kindergarten through eighth grade child catalogue for the 1998 to 1999 cohort. Place the expanded file `childk8p.dat` and the matching SPSS syntax `ECLSK_Kto8_child_SPSS.sps` under `inputs/eclsk`. The extractor reads 15 physical records per child. Its private CSV contains individual data and must be kept separate from any public release.
3. From the [TIMSS 2019 international database](https://doi.org/10.58150/IEA_TIMSS_2019_G8), place the mathematics student files `FIN/bsgfinm7.sav`, `ZAF/bsgzafm7.sav` and `KOR/bsgkorm7.sav` under `inputs/timss2019`. The South African participants are in Grade 9.
4. From the [ICCS 2022 international database, edition 2](https://doi.org/10.58150/ICCS_2022_data_edition_2_including_process_data), place the six student files under `inputs/iccs2022`. Their names are `ISGNORC4.sav`, `ISGSWEC4.sav`, `ISGPOLC4.sav`, `ISGFRAC4.sav`, `ISGDNKC4.sav` and `ISGITAC4.sav`.

The runtime manifest records file sizes and SHA256 digests for the eleven analysis inputs, using generic names for the CEPS file and the derived ECLS-K CSV. The extraction audit records the SPSS syntax digest, field locations and aggregate checks. Line endings can change the digest of a CSV even when the parsed values agree.

## Reproduction

The reference run used Python 3.12.10. Create a separate Python environment using that interpreter and run the commands below from the extracted package directory. The supplied example configuration works as written for the layout above. An existing private CSV is protected against replacement. After the first extraction, rerun from the regression step or use a new private filename and update the `ecls` entry. Keep the supplied `results` folder intact.

```text
python -m pip install -r requirements.txt
python scripts/stats_extract_ecls.py --child-file inputs/eclsk/childk8p.dat --syntax-file inputs/eclsk/ECLSK_Kto8_child_SPSS.sps --output private/ecls_grade8.csv --audit-output reproduced_results/stats_ecls_survey_extraction_audit.json
python scripts/stats_reanalysis.py --source-config config/input_paths.example.json --output-dir reproduced_results
python scripts/stats_checks.py --source-config config/input_paths.example.json --output-dir reproduced_results
python scripts/paired.py --source-config config/input_paths.example.json --output-dir reproduced_results
python scripts/description.py --source-config config/input_paths.example.json --output-dir reproduced_results
python scripts/round2_measurement_sensitivity.py --source-config config/input_paths.example.json --output-dir reproduced_results
python scripts/selection_ceps.py --source-config config/input_paths.example.json --output-dir reproduced_results
python scripts/measurement.py --source-config config/input_paths.example.json --output-dir reproduced_results
python scripts/ml_analysis.py --source-config config/input_paths.example.json --output-dir reproduced_results --reference reproduced_results/stats_coefficients.csv
python scripts/figure.py --results reproduced_results --output-dir reproduced_figures
python verify.py --results reproduced_results
```

For a check without individual data, run `python verify.py` to verify the distributed files. The figure can also be regenerated using `python scripts/figure.py --results results --output-dir reproduced_figures`.

## Interpreting The Checks

The reference analysis retained 17,991 CEPS students in 438 classrooms and 112 schools and 3,623 ECLS-K students in 538 classrooms and 433 schools. The input audit recovered 21,409 distinct ECLS-K child records before analytic restrictions. The two adjusted CEPS slopes in Model B are approximately −0.12004 and −0.09612. Their difference is approximately 0.02392. The paired changes use school contributions to both fitted models.

The primary checks test slope arithmetic, equivalence of parameterizations, category validity, sample counts and the identity for the mean excluding the focal student. All 69 checks passed. The multilevel script performs 105 additional likelihood checks and verifies the 42 additive survey slopes and standard errors. The 28 interaction tests form one Holm family. The six student moderation tests in each economic coding specification form separate families. The model descriptions in `measurement_methods.md`, `selection_methods.md` and `ml_notes.md` give further details. Their example commands use `config/input_paths.json` for a user supplied copy of the input configuration.

The reference run used one BLAS thread. Floating point routines and graphics metadata may vary across environments. The verification utility checks the distributed package against its file manifest and compares reproduced numerical tables and selected JSON results with the reference output. The scripts themselves enforce the primary arithmetic and optimization checks. A successful numerical comparison does not address the assumptions behind aggregation, response selection or the observational design.

