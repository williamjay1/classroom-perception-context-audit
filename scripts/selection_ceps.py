"""CEPS baseline selection and interaction analyses. All outputs are aggregates.

Run with --source-config config/input_paths.json --output-dir reproduced_results
or --ceps /path/to/CEPS_baseline_pooled.dta --output-dir reproduced_results.
The input is the full provider pooled baseline derivative, not a reduced extract.
Only the ceps key from the existing analysis configuration is read.
"""
from __future__ import annotations

import os
for variable in ['OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS']:
    os.environ[variable] = '1'
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.special import expit
from scipy.stats import t
from statsmodels.stats.multitest import multipletests

AFFECT = ['depressed', 'blue', 'unhappy', 'pessimistic', 'sad']
ITEMS = ['classmategood', 'classgood']
COV = ['gender', 'grade9', 'health', 'expectstress_p', 'income5', 'medu', 'fedu', 'migrant_status']
AUX = ['std_cog', 'hktype_cur', 'coresi_status4', 'boarding', 'onlychild', 'hk_cur']
SEED = 20261214
DRAWS = 9999


def read_ceps(path):
    cols = ['ids', 'schids', 'clsids', 'sweight', 'age', 'friendly', *ITEMS, *AFFECT, *COV, *AUX]
    raw = pd.read_stata(path, columns=cols, convert_categoricals=False).astype(float)
    eligible = raw.loc[(raw.ids > 0) & raw.grade9.isin([0, 1]) &
                       raw.schids.between(1, 112) & raw.clsids.between(1, 438)]
    # Check repeated student records, including agreement on missing values.
    if eligible.groupby('ids')[cols[1:]].nunique(dropna=False).gt(1).any().any():
        raise ValueError('Discordant student records')
    d = eligible.drop_duplicates('ids').reset_index(drop=True).copy()
    limits = {c: (1, 5) for c in [*AFFECT, 'health', 'expectstress_p', 'income5']}
    limits.update({c: (1, 4) for c in [*ITEMS, 'friendly']})
    limits.update(gender=(0, 1), migrant_status=(1, 3), medu=(1, 9), fedu=(1, 9))
    for k, (low, high) in limits.items():
        d[k] = d[k].where(d[k].between(low, high))
    if not d.sweight.gt(0).all() or d[['gender', 'grade9', *AUX]].isna().any().any():
        raise ValueError('Expected positive weights and complete auxiliary variables')
    if d.groupby('clsids')[['schids', 'grade9']].nunique().gt(1).any().any():
        raise ValueError('Class must be nested in school and grade')
    d['rating'] = d[ITEMS].mean(axis=1, skipna=False)
    d['affect'] = d[AFFECT].mean(axis=1, skipna=False)
    for prefix, value in [('class', 'rating'), ('closeness', 'friendly')]:
        group = d.groupby('clsids')[value]
        if group.count().min() < 2:
            raise ValueError('Insufficient reporters')
        d[prefix + '_mean'] = group.transform('mean')
        d[prefix + '_within'] = d[value] - d[prefix + '_mean']
    req = ['rating', 'affect', 'friendly', *COV]
    d['complete'] = d[req].notna().all(axis=1)
    if not d.groupby('clsids').complete.any().all():
        raise ValueError('Calibration requires retained students in each class')
    d['hardship'] = (d.income5 <= 2).astype(float).where(d.income5.notna())
    d['migrant2'] = d.migrant_status.eq(2).astype(float).where(d.migrant_status.notna())
    d['migrant3'] = d.migrant_status.eq(3).astype(float).where(d.migrant_status.notna())
    desc = dict(source_rows=len(raw), valid_rows=len(eligible), roster=len(d),
                included=int(d.complete.sum()), excluded=int((~d.complete).sum()),
                schools=d.schids.nunique(), classes=d.clsids.nunique(),
                reporters=d.rating.count(), closeness_reporters=d.friendly.count(),
                missing_counts=d[req].isna().sum().to_dict(),
                count_missing_domains=d[req].isna().sum(axis=1).value_counts().sort_index().to_dict(),
                included_economic_categories=d.loc[d.complete, 'income5'].value_counts().sort_index().to_dict())
    return d, desc


def comparison(d):
    rows = []
    fields = ['gender', 'grade9', 'age', 'income5', 'hardship', 'medu', 'fedu', 'migrant2',
              'migrant3', 'health', 'expectstress_p', 'rating', 'friendly', 'affect', 'std_cog',
              'boarding', 'hktype_cur', 'hk_cur', 'classmategood', 'classgood', *AFFECT]
    for k in fields:
        a = d.loc[d.complete, k].dropna()
        b = d.loc[~d.complete, k].dropna()
        smd = (a.mean() - b.mean()) / np.sqrt((a.var() + b.var()) / 2)
        rows.append(dict(variable=k, included_n=len(a), included_mean=a.mean(), included_sd=a.std(),
                         excluded_n=len(b), excluded_mean=b.mean(), excluded_sd=b.std(),
                         smd_included_minus_excluded=smd))
    return pd.DataFrame(rows)


def quantiles(x):
    return dict(zip(['min', 'p25', 'median', 'p75', 'max'], np.quantile(x, [0, .25, .5, .75, 1])))


def permutation_test(d, unit, strata, rng):
    """Fixed margins, comparing binary exclusion rates between units in each stratum."""
    rows = d.groupby(unit).complete.agg(['size', 'sum'])
    rates = 1 - rows['sum'] / rows['size']
    test = np.zeros(DRAWS + 1)
    contributing = 0
    units = 0
    for _, subset in d.groupby(strata):
        cells = subset.groupby(unit).complete.agg(['size', 'sum'])
        n = cells['size'].to_numpy(int)
        m = n - cells['sum'].to_numpy(int)
        p = m.sum() / n.sum()
        if len(n) < 2 or p == 0 or p == 1:
            continue
        contributing += 1
        units += len(n)
        draw = rng.multivariate_hypergeometric(n, m.sum(), size=DRAWS)
        observed_and_draws = np.vstack([m, draw])
        test += (((observed_and_draws - n*p)**2) / (n*p*(1-p))).sum(axis=1)
    return dict(rate_distribution=quantiles(rates), units=len(rates),
                units_with_zero_excluded=int((rates == 0).sum()),
                strata=strata, informative_strata=contributing, informative_cells=units,
                Pearson_statistic=test[0], permutation_draws=DRAWS,
                permutation_p=(1 + np.sum(test[1:] >= test[0] - 1e-10)) / (DRAWS + 1))


def base_design(f, adjusted):
    signals = ['class_within', 'class_mean']
    if adjusted:
        signals.extend(['closeness_within', 'closeness_mean'])
    return f[signals + COV[:-1] + ['migrant2', 'migrant3']].copy(), signals


def wls(X, y, w, school, robust=True, return_influence=False):
    """Weighted residualization against school indicators and CR1 covariance."""
    _, s = np.unique(school, return_inverse=True)
    total = np.bincount(s, weights=w)
    G = len(total)
    def center(v):
        return v - (np.bincount(s, weights=w*v) / total)[s]
    x = np.column_stack([center(a) for a in X.T])
    yc = center(y)
    H = x.T @ (w[:, None] * x)
    beta = np.linalg.solve(H, x.T @ (w * yc))
    if not robust:
        return beta
    n, k = X.shape
    bread = np.linalg.inv(H)
    scores = (w * (yc - x @ beta))[:, None] * x
    cluster = np.column_stack([np.bincount(s, weights=a) for a in scores.T])
    influence = cluster @ bread.T
    cr1 = G / (G-1) * (n-1) / (n-k-G)
    if return_influence:
        return beta, np.sqrt(cr1)*influence
    return beta, cr1 * influence.T @ influence


def contrast(b, V, v, df):
    estimate = v @ b
    se = np.sqrt(v @ V @ v)
    width = t.ppf(.975, df) * se
    return dict(estimate=estimate, se=se, ci95_low=estimate-width, ci95_high=estimate+width,
                p_two_sided=2*t.sf(abs(estimate/se), df))


def interaction_design(f, adjusted, hardship):
    w = f.sweight.to_numpy()
    mods = ['gender', 'grade9', 'hardship' if hardship else 'income5']
    means = {k: np.average(f[k], weights=w) for k in mods}
    x, signals = base_design(f, adjusted)
    if hardship:
        # A threshold term allows a shift beyond the original linear adjustment.
        x['hardship'] = f.hardship
    for k in mods:
        for signal in signals:
            x[signal + '_x_' + k] = (f[signal]-np.average(f[signal], weights=w))*(f[k]-means[k])
    return x, means


def fit_interactions(f):
    rows = []
    margins = []
    w = f.sweight.to_numpy()
    df = f.schids.nunique()-1
    for hardship in [False, True]:
        family = 'economic_hardship_check' if hardship else 'ordinal_economic_position'
        grid = {'gender':[0,1], 'grade9':[0,1], 'income5':[2,3,4], 'hardship':[0,1]}
        for adjusted in [False, True]:
            x, means = interaction_design(f, adjusted, hardship)
            b, V = wls(x.to_numpy(), f.affect.to_numpy(), w, f.schids.to_numpy())
            basis = dict(zip(x.columns, np.eye(x.shape[1])))
            for k in means:
                v = basis['class_within_x_' + k]
                label = dict(family=family, closeness_adjusted=adjusted, moderator=k)
                rows.append({**label, **contrast(b, V, v, df)})
                for point in grid[k]:
                    z = basis['class_within'] + (point-means[k])*v
                    margins.append({**label, 'value':point, **contrast(b, V, z, df)})
    out = pd.DataFrame(rows)
    out['p_Holm_six'] = out.groupby('family').p_two_sided.transform(
        lambda p: multipletests(p, method='holm')[1])
    return out, pd.DataFrame(margins)


def response_design(d):
    # Fully observed auxiliary variables. No inclusion-defining missingness indicators.
    x = d[['gender', 'grade9', 'std_cog', 'hktype_cur', 'hk_cur', 'boarding']].copy()
    x['cog_sq'] = d.std_cog**2
    x['only_child'] = (d.onlychild == 1).astype(float)
    for i in [2,3,4]:
        x['coresidence_' + str(i)] = (d.coresi_status4 == i).astype(float)
    x['log_weight'] = np.log(d.sweight)
    x['constant'] = 1.
    return x


def logistic(x, r):
    # Unweighted likelihood on the full deduplicated roster.
    b = np.zeros(x.shape[1])
    for _ in range(50):
        p = expit(x @ b)
        step = np.linalg.solve(x.T @ ((p*(1-p))[:, None]*x), x.T @ (r-p))
        b += step
        if np.max(abs(step)) < 1e-10:
            return expit(x @ b)
    raise RuntimeError('No logistic convergence')


def corrected_weights(response_x, r, classes, survey):
    p = logistic(response_x, r.astype(float))
    uncalibrated = survey[r] / p[r]
    _, c = np.unique(classes, return_inverse=True)
    target = np.bincount(c, weights=survey)
    actual = np.bincount(c[r], weights=uncalibrated)
    calibrated = uncalibrated * (target / actual)[c[r]]
    np.testing.assert_allclose(np.bincount(c[r], weights=calibrated), target, rtol=1e-10)
    return calibrated, p


def balance(d, corrected, response_x):
    r = d.complete.to_numpy()
    rows = []
    for k, column in response_x.drop(columns='constant').items():
        x = column.to_numpy()
        weights = d.sweight.to_numpy()
        target = np.average(x, weights=weights)
        sd = np.sqrt(np.average((x-target)**2, weights=weights))
        before = np.average(x[r], weights=weights[r])
        after = np.average(x[r], weights=corrected)
        rows.append(dict(variable=k, roster=target, ordinary=before, corrected=after,
                         std_difference_before=(before-target)/sd, std_difference_after=(after-target)/sd))
    return pd.DataFrame(rows)


def fit_selection(d):
    f = d[d.complete]
    survey = d.sweight.to_numpy()
    r = d.complete.to_numpy()
    X = response_design(d)
    sx = X.to_numpy()
    schools = d.schids.to_numpy()
    classes = d.clsids.to_numpy()
    w, p = corrected_weights(sx, r, classes, survey)
    y = f.affect.to_numpy()
    groups = schools[r]
    G = f.schids.nunique()
    designs = [base_design(f, adjusted)[0].to_numpy() for adjusted in [False, True]]
    theta = np.array([wls(x, y, w, groups, False)[:2] for x in designs])
    # Delete whole schools. Each retained classroom keeps its full reporting pool.
    replicates = []
    for omitted in np.unique(schools):
        keep = schools != omitted
        retained = groups != omitted
        rw, _ = corrected_weights(sx[keep], r[keep], classes[keep], survey[keep])
        replicates.append([wls(x[retained], y[retained], rw, groups[retained], False)[:2] for x in designs])
    centered = np.array(replicates) - np.mean(replicates, axis=0)
    rows = []
    for i, x in enumerate(designs):
        b, V = wls(x, y, survey[r], groups)
        jack = (G-1) / G * centered[:, i].T @ centered[:, i]
        for kind, beta, cov in [('survey_CR1', b[:2], V[:2,:2]), ('calibrated_IPW_JK', theta[i], jack)]:
            for term, vector in [('within', [1., 0.]), ('between', [0., 1.]), ('difference', [-1.,1.])]:
                rows.append(dict(closeness_adjusted=bool(i), weighting=kind, term=term,
                                 **contrast(beta, cov, np.asarray(vector), G-1)))
    diagnostics = dict(response_columns=list(X.columns), inclusion_probability_roster=quantiles(p),
                       adjustment_multiplier=quantiles(w / survey[r]),
                       school_deletions=len(replicates))
    return pd.DataFrame(rows), diagnostics, balance(d, w, X)


def adjustment_changes(f):
    # Compare interactions across the two models by paired school influences.
    y = f.affect.to_numpy()
    w = f.sweight.to_numpy()
    groups = f.schids.to_numpy()
    G = f.schids.nunique()
    terms = ['gender', 'grade9', 'income5']
    packed = []
    for adjusted in [False, True]:
        x, _ = interaction_design(f, adjusted, False)
        indices = [x.columns.get_loc('class_within_x_' + k) for k in terms]
        b, influence = wls(x.to_numpy(), y, w, groups, return_influence=True)
        packed.append((b[indices], influence[:, indices]))
    delta = packed[1][0] - packed[0][0]
    diff = packed[1][1] - packed[0][1]
    V = diff.T @ diff
    out = pd.DataFrame([dict(adjusted_minus_unadjusted=term,
                             **contrast(delta,V,vector,G-1))
                        for term, vector in zip(terms, np.eye(len(terms)))])
    out['p_Holm_three'] = multipletests(out.p_two_sided, method='holm')[1]
    return out


def expanded_sample(d):
    # Without the closeness terms, missing this item alone need not cause exclusion.
    f = d.dropna(subset=['rating', 'affect', *COV])
    x, _ = base_design(f, False)
    b, V = wls(x.to_numpy(), f.affect.to_numpy(), f.sweight.to_numpy(), f.schids.to_numpy())
    rows = []
    v = np.eye(x.shape[1])
    for term, vector in [('within', v[0]), ('between', v[1]), ('difference', v[1]-v[0])]:
        rows.append(dict(n=len(f), classes=f.clsids.nunique(), schools=f.schids.nunique(), term=term,
                         **contrast(b,V,vector,f.schids.nunique()-1)))
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--ceps', type=Path)
    source.add_argument('--source-config', type=Path)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    path = args.ceps or Path(json.loads(args.source_config.read_text(encoding='utf-8-sig'))['ceps'])
    dest = args.output_dir.resolve()
    dest.mkdir(parents=True, exist_ok=True)
    d, info = read_ceps(path)
    rng = np.random.default_rng(SEED)
    info['permutation_seed'] = SEED
    info['school_exclusion'] = permutation_test(d, 'schids', ['grade9'], rng)
    info['class_exclusion'] = permutation_test(d, 'clsids', ['schids', 'grade9'], rng)
    interactions, margins = fit_interactions(d[d.complete])
    slopes, info['selection_weights'], diagnostic = fit_selection(d)
    for name, result in dict(comparison=comparison(d), interactions=interactions, margins=margins,
                             slopes=slopes, balance=diagnostic, expanded=expanded_sample(d),
                             changes=adjustment_changes(d[d.complete])).items():
        result.to_csv(dest / ('selection_' + name + '.csv'), index=False)
    (dest/'selection_summary.json').write_text(json.dumps(info, indent=2, default=lambda a:a.item(),
                                                           allow_nan=False), encoding='utf-8')


if __name__ == '__main__':
    main()
