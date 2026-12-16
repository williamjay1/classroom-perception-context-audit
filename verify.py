"""Check distributed file integrity and optionally compare reproduced outputs."""
from pathlib import Path
import argparse
import hashlib
import json
import math

ROOT = Path(__file__).resolve().parent


def compare(x, y, location):
    if isinstance(x, dict):
        if set(x) != set(y):
            raise ValueError(f"{location} keys differ")
        for key in x:
            compare(x[key], y[key], f"{location}/{key}")
    elif isinstance(x, list):
        if len(x) != len(y):
            raise ValueError(f"{location} lengths differ")
        for j, v in enumerate(x):
            compare(v, y[j], f"{location}[{j}]")
    elif isinstance(x, float):
        if not math.isclose(x, y, rel_tol=1e-6, abs_tol=1e-7):
            raise ValueError(f"{location} differs")
    elif x != y:
        raise ValueError(f"{location} differs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, help="Directory created by the reproduction run")
    args = parser.parse_args()
    checks = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    for name, fingerprint in checks.items():
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT) or hashlib.sha256(path.read_bytes()).hexdigest() != fingerprint:
            raise ValueError(f"Digest mismatch for {name}")
    print("Distributed files verified", len(checks))
    if args.results is None:
        return
    import pandas as pd
    reference = ROOT / "results"
    if args.results.resolve() == reference.resolve():
        raise ValueError("Choose the separate directory containing the reproduced outputs")
    tables = sorted(reference.glob("*.csv"))
    for f in tables:
        a, b = [pd.read_csv(x) for x in [f, args.results/f.name]]
        pd.testing.assert_frame_equal(a,b,check_dtype=False,check_exact=False,rtol=1e-6,
                                      atol=1e-5 if f.name in ["ml_checks.csv","ml_variance.csv"] else 1e-7,
                                      obj=f.name)
    files = ["ceps_description", "selection_summary", "measurement", "stats_verified_results",
             "round2_measurement_results"]
    for stem in files:
        a, b = [json.loads((x/(stem+".json")).read_text(encoding="utf-8")) for x in [reference, args.results]]
        compare(a, b, stem)
    audit = json.loads((args.results/"stats_independent_checks.json").read_text(encoding="utf-8"))
    if not audit["all_passed"] or len(audit["checks"]) != 69:
        raise ValueError("Primary numerical checks failed")
    print("Matched tables",len(tables),"and JSON result files",len(files))
    print("All 69 primary checks passed")


if __name__ == "__main__":
    main()
