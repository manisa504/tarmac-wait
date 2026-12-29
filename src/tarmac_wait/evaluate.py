"""Run the test in specs/evaluation.md. Writes reports/results.json.

python -m tarmac_wait.evaluate test       July 2025 to September 2026
python -m tarmac_wait.evaluate october    the final month, with the model that the test already used

The trained methods are saved. A second call can add measures, and it stops when an earlier number would change.
"""
import json
import pickle
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from .model import HORIZONS, MAIN, SEED, AirportRecord, Model, QueueRule, minutes_until, took_off

PERIOD = {"test": ("data/work", "2025-07-01", "2026-09-30"), "october": ("data/work_october", "2026-10-01", "2026-10-31")}
TEST_START = "2025-07-01"


def brier_rows(q, chance):
    """The squared error of each case, averaged over takeoff within 15, 30 and 60 minutes."""
    return np.mean([(chance[h] - took_off(q, h)) ** 2 for h in MAIN], axis=0)


def interval(dates, a, b, rounds=1000):
    """The 95% interval of the relative change of mean a against mean b, resampling whole dates."""
    g = pd.DataFrame({"d": dates, "a": a, "b": b, "n": 1}).groupby("d")[["a", "b", "n"]].sum().to_numpy()
    r = np.random.default_rng(SEED)
    s = np.array([g[r.integers(0, len(g), len(g))].sum(axis=0) for _ in range(rounds)])
    change, difference = s[:, 0] / s[:, 1] - 1, (s[:, 0] - s[:, 1]) / s[:, 2]
    return [float(v) for v in np.percentile(change, [2.5, 97.5])], [float(v) for v in np.percentile(difference, [2.5, 97.5])]


def summary(q, chance, p):
    """Errors in minutes for one group of cases. p: the chances of a method at every horizon."""
    flew = ~q.back.to_numpy()
    half, most = minutes_until(p, 0.5), minutes_until(p, 0.8)
    top = max(HORIZONS)
    miss = np.abs(np.nan_to_num(half, nan=top) - q.left.to_numpy())[flew]
    return {"brier": float(brier_rows(q, chance).mean()), "middle_miss_minutes": float(np.median(miss)) if len(miss) else None, "mean_miss_minutes": float(miss.mean()) if len(miss) else None,
            "under_half_mark": float((took_off(q, 1e9) & (q.left.to_numpy() <= np.nan_to_num(half, nan=1e9))).mean()),
            "under_most_mark": float((took_off(q, 1e9) & (q.left.to_numpy() <= np.nan_to_num(most, nan=1e9))).mean()),
            "no_half_mark": float(np.isnan(half).mean()), "no_most_mark": float(np.isnan(most).mean()),
            "off_by_half_mark": by(q, half), "off_by_most_mark": by(q, most)}


def by(q, mark):
    """The share that took off by the time the method gave, among the cases for which it gave a time."""
    known = ~np.isnan(mark)
    return float((took_off(q, 1e9) & (q.left.to_numpy() <= np.nan_to_num(mark)))[known].mean()) if known.any() else None


def score(q, methods):
    P = {}
    for n, m in methods.items():
        P[n] = m.chances(q) if n == "model" else np.maximum.accumulate(np.column_stack([m.chance(q, h) for h in HORIZONS]), axis=1)
    C = {n: {h: P[n][:, HORIZONS.index(h)] for h in MAIN} for n in P}
    return P, C


def report(q, methods):
    P, C = score(q, methods)
    rows = {n: brier_rows(q, C[n]) for n in C}
    change, difference = interval(q.date.to_numpy(), rows["model"], rows["queue_rule"])
    long30 = ~took_off(q, 30)
    r = {"first_date": q.date.min(), "last_date": q.date.max(), "cases": len(q), "attempts": int(q.drop_duplicates(["airport", "row"]).shape[0]),
         "back_to_gate": int(q[q.back].drop_duplicates(["airport", "row"]).shape[0]),
         "methods": {n: summary(q, C[n], P[n]) | {"auc_not_off_within_30": float(roc_auc_score(long30, -C[n][30]))} for n in P},
         "change_against_queue_rule": float(rows["model"].mean() / rows["queue_rule"].mean() - 1), "change_interval": change, "difference_interval": difference}
    r["passed"] = bool(r["change_against_queue_rule"] <= -0.05 and difference[1] < 0)
    bad = q.assign(long=long30).groupby("date").long.sum()
    worst = set(bad.sort_values(ascending=False).index[: max(1, round(len(bad) / 10))])
    groups = {f"mark {m}": (q.mark == m).to_numpy() for m in sorted(q.mark.unique().astype(int))} | {f"airport {a}": (q.airport == a).to_numpy() for a in sorted(q.airport.unique())}
    groups |= {"worst 10% of dates": q.date.isin(worst).to_numpy(), "other dates": ~q.date.isin(worst).to_numpy()}
    r["groups"] = {}
    for n, s in groups.items():
        r["groups"][n] = {"cases": int(s.sum()), "back_share": float(q.back[s].mean()), "model": summary(q[s], {h: C["model"][h][s] for h in MAIN}, P["model"][s]),
                          "queue_rule": summary(q[s], {h: C["queue_rule"][h][s] for h in MAIN}, P["queue_rule"][s])}
    r["calibration"] = {}
    for h in MAIN:
        c = pd.DataFrame({"p": C["model"][h], "y": took_off(q, h)}).groupby(pd.cut(C["model"][h], np.linspace(0, 1, 11), include_lowest=True), observed=True).agg(p=("p", "mean"), y=("y", "mean"), n=("y", "size"))
        r["calibration"][h] = [[round(float(x.p), 4), round(float(x.y), 4), int(x.n)] for x in c.itertuples()]
    return r


def main(name):
    folder, first, last = PERIOD[name]
    out, saved = Path("reports/results.json"), Path("data/work/methods.pkl")
    results = json.loads(out.read_text()) if out.is_file() else {}
    old = results.get(name)
    if name == "test" and (old is None or not saved.is_file()):  # a fresh clone has the report and no trained methods
        past = pd.read_parquet("data/work/cases.parquet", filters=[("date", "<", TEST_START)])
        methods = {"airport_record": AirportRecord().fit(past, HORIZONS), "queue_rule": QueueRule().fit(past, HORIZONS), "model": Model().fit(past, HORIZONS)}
        saved.write_bytes(pickle.dumps(methods))
        results["training"] = {"cases": len(past), "first_date": past.date.min(), "last_date": past.date.max()}
        del past
    methods = pickle.loads(saved.read_bytes())
    q = pd.read_parquet(f"{folder}/cases.parquet", filters=[("date", ">=", first), ("date", "<=", last)])
    results[name] = report(q, methods) | {"code": old["code"] if old else subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()}
    if old:  # a period is scored once. A second call may only add measures, with the same trained methods.
        for n in old["methods"]:
            for k, v in old["methods"][n].items():
                if results[name]["methods"][n][k] != v:
                    raise SystemExit(f"{n} {k} changed after the test. Nothing was written.")
    out.write_text(json.dumps(results, indent=1, allow_nan=False) + "\n")
    r = results[name]
    print(json.dumps({k: r[k] for k in ("cases", "methods", "change_against_queue_rule", "change_interval", "passed")}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
