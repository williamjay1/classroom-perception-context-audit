"""Variance partition and moderation diagnostics, with no case level output.

Run alongside stats_reanalysis.py with the same four input paths in JSON.
Python dependencies are those used for the main statistical analysis.
"""
from __future__ import annotations

import os
for opt in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[opt] = "1"

import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
import pyreadstat
from scipy import optimize, stats
from statsmodels.stats.multitest import multipletests
import stats_reanalysis as main


def analytic_samples(paths):
    """Match the original complete cases and the wider valid reporter pools."""
    main.SOURCES.update(paths)
    _, f = main.load_ceps()
    f["migrant2"] = (f.migrant_status == 2).astype(int)
    f["migrant3"] = (f.migrant_status == 3).astype(int)
    controls = ["gender", "grade9", "health", "expectstress_p", "income5",
                "medu", "fedu", "migrant2", "migrant3"]
    for spec, cov in [("primary_joint", controls + ["class_school_within", "class_school_mean"]),
                      ("class_only", controls)]:
        yield ("CEPS", "CHN", spec, "class_support", "distress_score",
               f, "class", cov, True, "sweight", [])

    d = pd.read_csv(paths["ecls"], dtype={"school_key": "string", "J71CLASS": "string"})
    d = d.dropna(subset=["school_key", "J71CLASS"]).copy()
    d["class_key"] = d.school_key + ":" + d.J71CLASS
    reps = ["C7PW" + str(i) for i in range(1, 91)]
    controls = ["prior_internalizing", "W8SESL"]
    for col in ["C7SDQINT", "classmate_support_score", *controls, "C7PW0", *reps]:
        d[col] = pd.to_numeric(d[col], errors="coerce")
    d["C7SDQINT"] = d.C7SDQINT.where(d.C7SDQINT.between(1, 4))
    d = d.copy()
    main.group_scores(d, "classmate_support_score", "class_key", "support")
    f = d.loc[(d.support_n >= 5) & (d.C7PW0 > 0)].dropna(
        subset=["classmate_support_score", "C7SDQINT", *controls]).copy()
    yield ("ECLS", "USA", "weighted_C7PW0_JK2", "support", "C7SDQINT",
           f, "support", controls, False, "C7PW0", reps)

    for code in ["FIN", "ZAF", "KOR"]:
        path = paths["timss_root"] / code / f"bsg{code.lower()}m7.sav"
        domains = {"support": [f"BSBM17{x}" for x in "ABCDEFG"],
                   "disorder": [f"BSBM18{x}" for x in "ABCDEF"]}
        cols = ["IDSCHOOL", "IDCLASS", "TOTWGT", "JKZONE", "JKREP",
                *domains["support"], *domains["disorder"], "BSBGSSB", "BSBGSB"]
        d = pyreadstat.read_sav(path, usecols=cols)[0].dropna(subset=["IDSCHOOL", "IDCLASS"]).copy()
        d["school_key"] = d.IDSCHOOL.astype(str)
        d["class_key"] = d.school_key + ":" + d.IDCLASS.astype(str)
        for p, items in domains.items():
            d[p + "_score"] = 5 - main.item_score(d, items)
            main.group_scores(d, p + "_score", "class_key", p)
        for y in ["BSBGSSB", "BSBGSB"]:
            d[y] = pd.to_numeric(d[y], errors="coerce").where(d[y].between(-10, 100))
            for p in domains:
                f = d.dropna(subset=[y, "TOTWGT", "JKZONE", "JKREP", p + "_within", p + "_mean"])
                f = f.loc[(f.TOTWGT > 0) & (f[p + "_n"] > 1)].copy()
                yield ("TIMSS", code, p + "_" + y, p, y, f, p, [], code == "FIN", "TOTWGT", [])

    for code in ["NOR", "SWE", "POL", "FRA", "DNK", "ITA"]:
        path = paths["iccs_root"] / f"ISG{code}C4.sav"
        meta = pyreadstat.read_sav(path, metadataonly=True)[1]
        reps = sorted(c for c in meta.column_names if c.startswith("SRWGT"))
        items = [f"IS4G16{x}" for x in "ABCDEF"]
        cols = ["IDSCHOOL", "IDCLASS", "TOTWGTS", *reps, *items, "IS4G18H", "IS4G18I"]
        d = pyreadstat.read_sav(path, usecols=cols)[0].dropna(subset=["IDSCHOOL", "IDCLASS"]).copy()
        d["school_key"] = d.IDSCHOOL.astype(str)
        d["class_key"] = d.school_key + ":" + d.IDCLASS.astype(str)
        d["openness_score"] = main.item_score(d, items)
        for item, name in [("IS4G18H", "safety_score"), ("IS4G18I", "bullying_fear")]:
            d[name] = 5 - pd.to_numeric(d[item], errors="coerce").where(d[item].between(1, 4))
        main.group_scores(d, "openness_score", "class_key", "openness")
        main.group_scores(d, "safety_score", "school_key", "safety")
        f = d.dropna(subset=["openness_score", "safety_score", "bullying_fear"]).copy()
        for key in ["class_key", "school_key"]:
            f = f.loc[f.groupby(key)[key].transform("size") >= 5]
        f = f.loc[f.TOTWGTS > 0].copy()
        yield ("ICCS", code, "country_joint", "class_openness", "bullying_fear", f, "openness",
               ["safety_within", "safety_mean"], False, "TOTWGTS", reps)


def describe(record):
    source, country, model, domain, y, f, p, controls, fe, weight, reps = record
    covs = [p + "_within", p + "_mean", *controls]
    assert np.isfinite(f[[y, *covs, weight, *reps]].to_numpy(dtype=float)).all()
    assert f.groupby("class_key")["school_key"].nunique().max() == 1
    return dict(source=source, country=country, model=model, domain=domain, outcome=y,
                **main.summary(f), y_min=f[y].min(), y_max=f[y].max(), y_mean=f[y].mean(),
                y_sd=f[y].std(ddof=1), center=f[p + "_mean"].mean())


def nested_ml(y, x, class_index, school_of_class, use_school):
    """Profile Gaussian ML using class and school sufficient statistics.

    V / residual_variance = I + a * Zclass Zclass' + b * Zschool Zschool'.
    Apply the two rank updates sequentially, with their associated log
    determinants. Optimize variance ratios constrained to be nonnegative.
    Both zero boundaries and two interior starting points are checked.
    """
    n = len(y)
    z = np.column_stack((x, y))
    gram = z.T @ z
    counts = np.bincount(class_index)
    g = len(counts)
    h = school_of_class.max() + 1
    sums = np.stack([np.bincount(class_index, v, minlength=g) for v in z.T], axis=1)

    def evaluate(ab, details=False):
        a, b = ab
        divisors = 1.0 + a * counts
        logdet = np.log(divisors).sum()
        scaled_sums = sums / divisors[:, None]
        wgram = gram - a * (sums.T @ scaled_sums)
        if b > 0:
            s_count = np.bincount(school_of_class, counts / divisors, minlength=h)
            s_sum = np.stack([np.bincount(school_of_class, v, minlength=h)
                              for v in scaled_sums.T], axis=1)
            divisors = 1.0 + b * s_count
            logdet += np.log(divisors).sum()
            wgram -= b * (s_sum.T @ (s_sum / divisors[:, None]))
        xtx, xty = wgram[:-1, :-1], wgram[:-1, -1]
        beta = np.linalg.solve(xtx, xty)
        sig2 = (wgram[-1, -1] - beta @ xty) / n
        if not (sig2 > 0):
            raise ValueError("Nonpositive student variance")
        value = n * np.log(sig2) + logdet
        if not details:
            return value
        tau_c, tau_s = a * sig2, b * sig2
        total = sig2 + tau_c + tau_s
        result = dict(student=sig2, classroom=tau_c, school=tau_s if use_school else np.nan,
                      icc_same_class=(tau_c + tau_s) / total,
                      icc_same_school=tau_s / total if use_school else np.nan,
                      loglik=-0.5 * (value + n * (1 + np.log(2 * np.pi))))
        return result, beta, np.linalg.inv(xtx) * sig2

    # The upper ratio of 20 is checked after optimization, never used as a reported bound.
    candidates = [(0.0, 0.0)]
    for j in range(1 + int(use_school)):
        vec = np.eye(2)[j]
        res = optimize.minimize_scalar(lambda t: evaluate(t * vec), method="bounded",
                                       bounds=(0, 20), options={"xatol": 1e-10})
        if not res.success:
            raise RuntimeError(res.message)
        candidates.append(res.x * vec)
    if use_school:
        for x0 in [(0.02, 0.02), (0.12, 0.06)]:
            res = optimize.minimize(evaluate, x0, method="L-BFGS-B", bounds=[(0, 20)] * 2,
                                    options={"ftol": 1e-14, "gtol": 1e-7, "maxls": 75})
            if res.success:
                candidates.append(res.x)
        if len(candidates) < 4:
            raise RuntimeError("No successful joint optimization")
    objectives = np.array([evaluate(ab) for ab in candidates])
    # Prefer the exact zero solution for a numerical tie.
    best = candidates[np.where(objectives <= objectives.min() + 1e-8)[0][0]]
    if max(best) >= 19.99:
        raise RuntimeError("Variance ratio hit numerical search bound")
    for j in range(1 + int(use_school)):
        for direction in (-1, 1):
            t = np.maximum(0, best + direction * np.eye(2)[j] * 1e-5)
            if evaluate(t) < evaluate(best) - 1e-6:
                raise RuntimeError("Profile optimum did not pass local check")
    return evaluate(best, details=True)


def check_blocks(y, x, cls, sch, fit, beta, cov, use_school):
    """Check the profiled ML fit by direct inversion of school covariance blocks.

    Return discrepancies in the log likelihood, the GLS solution and the
    first-order conditions for the variance components. For a variance at
    zero, only a derivative towards lower deviance violates the constraint.
    """
    info = np.zeros_like(cov)
    xy = np.zeros_like(beta)
    dev = len(y) * np.log(2 * np.pi)
    score, scale = np.zeros(3), np.zeros(3)
    blocks = sch if use_school else cls
    order = np.argsort(blocks, kind="stable")
    for ix in np.split(order, np.cumsum(np.bincount(blocks))[:-1]):
        group = cls[ix]
        same_class = group[:, None] == group[None, :]
        V = fit["student"] * np.eye(len(ix)) + fit["classroom"] * same_class
        if use_school:
            V += fit["school"]
        sign, logdet = np.linalg.slogdet(V)
        assert sign > 0
        iv = np.linalg.inv(V)
        m = x[ix].T @ iv
        info += m @ x[ix]
        xy += m @ y[ix]
        r = y[ix] - x[ix] @ beta
        v = iv @ r
        dev += logdet + r @ v
        trace = np.array([iv.trace(), iv[same_class].sum(), iv.sum()])
        score += trace - np.array([v @ v, (v[:, None] * v)[same_class].sum(), v.sum() ** 2])
        scale += np.abs(trace)
    discrepancy = score / scale
    if not use_school:
        discrepancy[-1] = 0
    for j, name in enumerate(["student", "classroom", "school"]):
        if fit[name] == 0:
            discrepancy[j] = min(discrepancy[j], 0)
    return dict(loglik_error=abs(fit["loglik"] + dev / 2),
                coef_error=np.max(np.abs(beta - np.linalg.solve(info, xy))),
                vcov_error=np.max(np.abs(cov - np.linalg.inv(info))),
                scaled_deviance_gradient=np.max(np.abs(discrepancy)))


def fit_partition(record, key):
    source, country, model, domain, y, f, p, controls, fe, weight, reps = record
    cls = pd.factorize(f.class_key)[0]
    sch = pd.factorize(f.school_key)[0]
    school_of_class = np.zeros(cls.max() + 1, dtype=int)
    school_of_class[cls] = sch
    use_school = key["schools_multiple_classes"] >= 10
    w, b = p + "_within", p + "_mean"
    states = {"empty": [], "controls": controls, "within": controls + [w],
              "between": controls + [b], "full": controls + [w, b]}
    models, coefs, diagnostics = {}, [], []
    for step, features in states.items():
        x = np.column_stack([np.ones(len(f)), f[features].to_numpy(dtype=float)])
        fit, beta, v = nested_ml(f[y].to_numpy(float), x, cls, school_of_class, use_school)
        diagnostics.append({**key, "step": step, **check_blocks(
            f[y].to_numpy(float), x, cls, sch, fit, beta, v, use_school)})
        models[step] = fit
        for j, lab in enumerate(["Intercept", *features]):
            coefs.append({**key, "step": step, "term": lab,
                          **main.effect(beta, v, np.eye(len(beta))[j])})
    comparisons = {"total": ("empty", "full"), "covariates": ("empty", "controls"),
                   "both": ("controls", "full"), "w_alone": ("controls", "within"),
                   "b_alone": ("controls", "between"), "w_last": ("between", "full"),
                   "b_last": ("within", "full")}
    changes = {}
    for label, (ref, expanded) in comparisons.items():
        if models[expanded]["loglik"] + 1e-6 < models[ref]["loglik"]:
            raise RuntimeError("Log likelihood decreased after adding terms")
        for component in ("student", "classroom", "school"):
            a, b = models[ref][component], models[expanded][component]
            changes[label + "_" + component] = 100 * (1 - b / a) if a > 0 else np.nan
    summary = {**key, **{step + "_" + k: v for step, fit in models.items()
                        for k, v in fit.items()}, **changes}
    return summary, coefs, diagnostics


def design_fit(record, key, focus=None):
    """Replicate the design based additive model or add one product term."""
    source, country, model, domain, y, f, p, controls, fe, weight, reps = record
    columns = [p + "_within", p + "_mean", *controls]
    names = list(columns)
    x = f[columns].to_numpy(dtype=float)
    center = None
    if focus:
        center = float(f[focus + "_mean"].mean())
        product = f[focus + "_within"] * (f[focus + "_mean"] - center)
        x = np.column_stack((x, np.asarray(product, dtype=float)))
        names.append(focus + "_product")
    y = f[y].to_numpy(dtype=float)
    w = f[weight].to_numpy(dtype=float)
    g = pd.factorize(f.school_key)[0]
    groups = int(g.max()) + 1
    if not fe:
        x = np.column_stack((np.ones(len(f)), x))
        names = ["Intercept", *names]
    fecodes = g if fe else None
    beta = main.solve(x, y, w, fecodes)
    df = None
    if source == "CEPS":
        # School clustered sandwich on the weighted, within-school projection.
        # Count all absorbed school indicators for the finite sample correction.
        df = groups - 1
        den = np.bincount(g, weights=w)
        def demean(arr):
            return arr - (np.bincount(g, weights=w * arr) / den)[g]
        wx = np.stack([demean(v) for v in x.T], axis=1)
        resid = demean(y) - wx @ beta
        bread = np.linalg.inv(wx.T @ (w[:, None] * wx))
        scores = np.stack([np.bincount(g, weights=v * w * resid) for v in wx.T], axis=1)
        correction = groups / df * (len(f) - 1) / (len(f) - groups - len(beta))
        cov = correction * bread @ (scores.T @ scores) @ bread
    else:
        def replicates():
            if source == "TIMSS":
                zone = f.JKZONE.to_numpy(int)
                pair = f.JKREP.to_numpy(int)
                assert np.isin(zone, np.arange(1, 76)).all() and np.isin(pair, [0, 1]).all()
                for z in range(1, 76):
                    for kept in [0, 1]:
                        yield w * np.where(zone == z, 2 * (pair == kept), 1)
            else:
                assert len(reps) == (90 if source == "ECLS" else 75)
                for col in reps:
                    yield f[col].to_numpy(float)
        differences = np.array([main.solve(x, y, rw, fecodes) - beta for rw in replicates()])
        cov = (0.5 if source == "TIMSS" else 1.0) * differences.T @ differences
    rows = []
    for j, lab in enumerate(names):
        rows.append({**key, "interaction": focus or "", "center": center if focus else key["center"],
                     "term": lab, **main.effect(beta, cov, np.eye(len(beta))[j], df)})
    return rows


def verify_against_prior(reference, estimates):
    base = pd.read_csv(reference)
    keys = ["source", "country", "model", "domain", "measure"]
    matched = estimates.merge(base, on=keys, validate="one_to_one", suffixes=("_fit", "_reference"))
    assert len(matched) == len(estimates) == 42
    delta = {k: float((matched[k + "_fit"] - matched[k + "_reference"]).abs().max())
             for k in ["n", "classes", "schools", "estimate", "se", "ci95_low", "ci95_high", "p_two_sided"]}
    if max(delta.values()) > 1e-6:
        raise ValueError(f"Original checks differ: {delta}")
    print("Maximum absolute differences from the design based estimates", delta)


def run():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source-config", type=Path, required=True)
    cli.add_argument("--output-dir", type=Path, required=True)
    cli.add_argument("--reference", type=Path, help="Optional stats_coefficients.csv for a numerical check")
    args = cli.parse_args()
    paths = {k: Path(v) for k, v in json.loads(args.source_config.read_text(encoding="utf-8-sig")).items()}
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    summaries, fixed, design, checks, interaction, other = [], [], [], [], [], []
    diagnostics = []
    for record in analytic_samples(paths):
        source, country, model, domain, y, f, p, controls, fe, weight, reps = record
        key = describe(record)
        print(source, country, model, key["n"], flush=True)
        summary, coefs, tests = fit_partition(record, key)
        diagnostics.extend(tests)
        summaries.append(summary)
        fixed.extend(coefs)
        additive = design_fit(record, key)
        design.extend(additive)
        for col, measure in [("_within", "within"), ("_mean", "between")]:
            checks.append({**next(v for v in additive if v["term"] == p + col), "measure": measure})
        product = design_fit(record, key, p)
        design.extend(product)
        interaction.append(product[-1])
        if (source == "CEPS" and model == "primary_joint") or source == "ICCS":
            focus = "class_school" if source == "CEPS" else "safety"
            extra = design_fit(record, key, focus)
            design.extend(extra)
            other.append(extra[-1])
    if args.reference:
        verify_against_prior(args.reference, pd.DataFrame(checks))
    assert len(summaries) == len(interaction) == 21 and len(other) == 7
    # All products considered as a single exploratory family.
    products = pd.DataFrame(interaction + other)
    products["p_holm_28"] = multipletests(products.p_two_sided, method="holm")[1]
    tests = pd.DataFrame(diagnostics)
    print("Maximum errors across", len(tests), "block checks", tests.iloc[:, -4:].max().to_dict())
    if tests.iloc[:, -4:-1].abs().max().max() > 1e-5 or tests.scaled_deviance_gradient.max() > 1e-4:
        raise ValueError("Check fitted likelihood or optimality diagnostics")
    files = {"ml_variance": pd.DataFrame(summaries), "ml_fixed": pd.DataFrame(fixed),
             "ml_checks": tests,
             "ml_design": pd.DataFrame(design), "ml_interactions": products.iloc[:21],
             "ml_other_interactions": products.iloc[21:]}
    for stem, data in files.items():
        data.to_csv(output / (stem + ".csv"), index=False)


if __name__ == "__main__":
    run()

