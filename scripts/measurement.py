"""CEPS item covariation and ECLS-K peer mean uncertainty.

Run beside stats_reanalysis.py with --source-config input_paths.json
and --output-dir results. Only the ceps and ecls entries are read.
All analyses use previously defined survey fields, without modifying input data.
"""
from __future__ import annotations

import argparse
import itertools
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import numpy as np
import pandas as pd
from scipy import stats
import stats_reanalysis as a

SEED = 20261214
DRAWS = 5000
ITEMS = ["classmategood", "classgood"]


def ceps_moments(d):
    """Sufficient cross products for a two-item nested variance decomposition."""
    x = d[ITEMS].to_numpy(dtype=float)
    xb = d.groupby("class_key")[ITEMS].transform("mean").to_numpy(dtype=float)
    xs = d.groupby("school_key")[ITEMS].transform("mean").to_numpy(dtype=float)
    n = d.groupby("class_key").size().to_numpy(dtype=float)
    w = (x - xb).T @ (x - xb)
    b = (xb - xs).T @ (xb - xs)
    # This function is called separately within each school.
    return np.r_[len(x) - len(n), len(n) - 1, len(x) - n @ n / len(x),
                 w[0, 0], w[1, 1], w[0, 1], b[0, 0], b[1, 1], b[0, 1]]


def ceps_statistics(m):
    # m is one row of pooled sufficient cross products per draw.
    wdf, bdf, den = m[:, :3].T
    w = m[:, 3:6] / wdf[:, None]
    msc = m[:, 6:] / bdf[:, None]
    n_eff = den / bdf
    b = (msc - w) / n_eff[:, None]
    def corr(v):
        return v[:, 2] / np.sqrt(v[:, 0] * v[:, 1])
    if (w[:, :2] <= 0).any() or (b[:, :2] <= 0).any():
        raise ValueError("Nonpositive variance in at least one draw. Review before reporting.")
    return {"within_treatment_var": w[:, 0], "within_atmosphere_var": w[:, 1],
            "within_cov": w[:, 2], "within_r": corr(w),
            "class_treatment_var": b[:, 0], "class_atmosphere_var": b[:, 1],
            "class_cov": b[:, 2], "class_r": corr(b), "raw_class_r": corr(msc),
            "effective_class_size": n_eff}


def run_ceps():
    d, f = a.load_ceps()
    pool = d.loc[d.class_key.isin(f.class_key.unique())].dropna(subset=ITEMS).copy()
    assert pool.groupby("class_key").school_key.nunique().max() == 1
    assert len(pool) == 19172 and len(f) == 17991
    assert np.allclose(pool[ITEMS].mean(axis=1), pool.class_score)
    parts = np.array([ceps_moments(group) for _, group in pool.groupby("school_key")])
    S = len(parts)
    assert S == 112 and parts.sum(axis=0)[1] == 326
    sample = ceps_statistics(parts.sum(axis=0, keepdims=True))
    rng = np.random.default_rng(SEED)
    freq = rng.multinomial(S, np.full(S, 1 / S), size=DRAWS)
    boot = ceps_statistics(freq @ parts)
    summary = {}
    for key, value in sample.items():
        low, high = np.quantile(boot[key], [0.025, 0.975])
        summary[key] = {"estimate": value[0], "se": boot[key].std(ddof=1),
                        "ci95_low": low, "ci95_high": high}
    assert max(np.abs(boot["class_r"])) < 1 and max(np.abs(boot["within_r"])) < 1
    # Compare every unordered pair exactly once within its own school.
    c_means = pool.groupby(["school_key", "class_key"])[["class_score", *ITEMS]].mean()
    gaps = {}
    for item in c_means.columns:
        pair_diffs = [abs(x-y) for _, group in c_means[item].groupby(level="school_key")
                      for x, y in itertools.combinations(group, 2)]
        gaps[item] = {"pairs": len(pair_diffs),
                      **dict(zip(["min", "p25", "median", "p75", "max"],
                                 np.quantile(pair_diffs, [0, .25, .50, .75, 1])))}
    assert gaps["class_score"]["pairs"] == 648
    return {"reporters": a.summary(pool), "item_order": ITEMS,
            "within_df": int(parts.sum(axis=0)[0]), "between_class_within_school_df": int(parts.sum(axis=0)[1]),
            "replicates": DRAWS, "seed": SEED, "resampling": "whole school percentile bootstrap",
            "method": "Unweighted item scores. Pooled within class residual covariance and expected mean squares for class differences within schools. Raw class correlation uses class size weighted school centered class means.",
            "moments": summary, "absolute_differences_in_observed_class_means_within_school": gaps}


def fieller(n,d,V,critical):
    """Invert the two-sided test for n - theta d = 0. No forced finite interval."""
    aa = d*d - critical**2 * V[1, 1]
    bb = -2*n*d + 2*critical**2 * V[0, 1]
    cc = n*n - critical**2 * V[0, 0]
    disc = bb*bb - 4*aa*cc
    if aa == 0:
        if bb == 0:
            return {"set": "all_real" if cc <= 0 else "empty"}
        return {"set": "upper_bounded" if bb > 0 else "lower_bounded", "limit": -cc/bb}
    if disc < 0:
        return {"set": "all_real" if aa < 0 else "empty"}
    if disc == 0 and aa < 0:
        return {"set":"all_real"}
    lower, upper = sorted([(-bb - np.sqrt(disc))/(2*aa), (-bb + np.sqrt(disc))/(2*aa)])
    return {"set": "bounded" if aa > 0 else "outside_interval", "low": lower, "high": upper}


def infer(nd, V, critical):
    n, d = nd
    r = n/d
    diff = np.array([1., -r])/d
    return {"residual_covariance": n, "covariance_se": np.sqrt(V[0, 0]),
            "residual_variance": d, "variance_se": np.sqrt(V[1, 1]),
            "variance_ci95_low": d-critical*np.sqrt(V[1, 1]),
            "variance_ci95_high": d+critical*np.sqrt(V[1, 1]),
            "joint_variance_matrix": V.tolist(), "peer_slope": r,
            "delta_se": np.sqrt(diff @ V @ diff),
            "fieller95": fieller(n, d, V, critical)}


def run_ecls():
    e = pd.read_csv(a.SOURCES["ecls"], dtype={"school_key":"string", "J71CLASS":"string"})
    assert e.CHILDID.is_unique
    e = e.dropna(subset=["school_key", "J71CLASS", "classmate_support_score"]).copy()
    e["class_key"] = e.school_key + ":" + e.J71CLASS
    e["C7SDQINT"] = e.C7SDQINT.where(e.C7SDQINT.between(1,4))
    e["x"] = e.classmate_support_score
    e["x2"] = e.x**2
    g = e.groupby("class_key")
    # Retain all other valid support reporters, regardless of outcome data.
    e["k"] = g.x.transform("size") - 1
    e["s"] = g.x.transform("sum") - e.x
    e["ss"] = g.x2.transform("sum") - e.x2
    f = e.loc[(e.k >= 4) & (e.C7PW0 > 0)].dropna(subset=["C7SDQINT","prior_internalizing","W8SESL"]).copy()
    pool = e[e.class_key.isin(f.class_key.unique())]
    assert len(f) == 3623 and len(pool) == 4038 and f.class_key.nunique() == 538
    m = (f.s/f.k).to_numpy()
    q = ((f.s**2-f.ss)/(f.k*(f.k-1))).to_numpy()
    noise = m*m-q
    assert np.allclose(noise, (f.ss - f.s**2/f.k)/((f.k-1)*f.k))
    assert noise.min() > -1e-10
    X = np.column_stack([np.ones(len(f)), f.x, f.prior_internalizing, f.W8SESL])
    y = f.C7SDQINT.to_numpy()
    def components(w):
        w = w/w.sum()
        # The regression conditions on one's own support and two covariates.
        pair = np.column_stack([m, y])
        u, v = (pair - X @ np.linalg.solve(X.T @ (w[:,None]*X), X.T @ (w[:,None]*pair))).T
        z = np.column_stack([u*v, u*u, u*u-noise])
        return w @ z, z
    w = f.C7PW0.to_numpy(dtype=float)
    moments, z = components(w)
    rep = np.asarray([components(f["C7PW"+str(j)].to_numpy(dtype=float))[0] for j in range(1,91)])
    # Replicates change sampling weights, not the previously constructed reports.
    JK = (rep-moments).T @ (rep-moments)
    school_scores = pd.DataFrame((z-moments)*(w/w.sum())[:,None]).groupby(f.school_key.to_numpy()).sum().to_numpy()
    G = len(school_scores)
    assert G == 433
    cluster = school_scores.T @ school_scores * G/(G-1)
    results = {}
    for j,label in [(1,"observed_others_mean"),(2,"distinct_peer_correction")]:
        cols = [0,j]
        results[label] = {"JK2":infer(moments[cols], JK[np.ix_(cols,cols)], stats.norm.ppf(.975)),
                          "current_school_cluster":infer(moments[cols], cluster[np.ix_(cols,cols)],
                                                       stats.t.ppf(.975,G-1))}
        # Independent check against the corresponding weighted normal equations.
        Z = np.column_stack([X, m])
        H = Z.T @ (w[:,None]*Z)
        if j==2:
            H[-1,-1] = w @ q
        slope = np.linalg.solve(H, Z.T @ (w*y))[-1]
        assert abs(slope-results[label]["JK2"]["peer_slope"]) < 1e-10
    return {"analytic":a.summary(f), "reporters":a.summary(pool), "minimum_peers":int(f.k.min()),
            "maximum_peers":int(f.k.max()), "mean_noise_variance":float(w @ noise / w.sum()),
            "terms":"Own support report, mean support from other English class reporters, prior internalizing, SES, intercept. Outcome C7SDQINT. C7PW0 weights.",
            "assumption":"Distinct other reporters represent independent draws about a common conditional mean. Their deviations are unrelated to the focal outcome, covariates and weighting conditional on that mean and reporter count.",
            "inference":"JK2 sum of 90 C7PW replicate differences in pooled moment pairs, fixed peer statistics. Sensitivity uses current school cluster scores. SE for slope by local delta method only. Fieller sets use the joint moment covariance.",
            "models":results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-config", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.source_config.read_text(encoding="utf-8-sig"))
    a.SOURCES.update({key:Path(config[key]).resolve() for key in ["ceps","ecls"]})
    out = args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    result = {"status":"Exploratory measurement analyses", "CEPS":run_ceps(), "ECLS":run_ecls()}
    (out/"measurement.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
