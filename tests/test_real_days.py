"""The stream and the batch version must also agree on real days. The data is not in git, so this runs only where it was built."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from tarmac_wait.line import FACTS, order
from tarmac_wait.publish import replay

WORK = Path("data/work")
DAYS = [("DEN", "2026-03-06"), ("JFK", "2025-12-14"), ("SEA", "2026-06-22")]


@pytest.mark.skipif(not (WORK / "cases.parquet").is_file(), reason="run the pipeline first")
@pytest.mark.parametrize("airport,date", DAYS)
def test_a_real_day(airport, date):
    here = [("airport", "==", airport)]
    a, on, plan, w, q = (pd.read_parquet(WORK / f"{n}.parquet", filters=here) for n in ("attempts", "landings", "plan", "weather", "cases"))
    pace = (a[(a.date < "2025-01-01") & (a.how == "off")].shape[0] / a[(a.date < "2025-01-01") & (a.how == "off")].date.nunique()) / (18 * 60)
    a = order(a)
    day, e, start = replay(a, np.sort(on.on.to_numpy(float)), np.sort(plan.sched.to_numpy(float)), w, pace, None, date)
    m = e.merge(q, on=["row", "t"], suffixes=("", "_batch"))
    assert len(m) == len(e) > 50
    for f in FACTS:
        np.testing.assert_allclose(m[f].astype(float), m[f + "_batch"].astype(float), rtol=1e-4, atol=1e-3, err_msg=f)


def test_a_browser_can_read_every_file():
    def refuse(x):
        raise ValueError(x)
    files = [Path("reports/results.json"), *Path("web/data").glob("*.json")]
    assert len(files) == 62
    for f in files:
        json.loads(f.read_text(), parse_constant=refuse)


def test_the_page_uses_the_reported_results():
    page, report = json.loads(Path("web/data/index.json").read_text())["results"], json.loads(Path("reports/results.json").read_text())
    assert page["test"] == report["test"] and len(page) == len([k for k in report if k != "training"])


def test_the_readme_matches_the_report():
    r = json.loads(Path("reports/results.json").read_text())["test"]
    text, m, q, a = Path("README.md").read_text(), r["methods"]["model"], r["methods"]["queue_rule"], r["methods"]["airport_record"]
    two = r["groups"]["mark 120"]
    numbers = [f"{x['brier']:.4f} | {x['middle_miss_minutes']:.1f}" for x in (m, q, a)] + [f"{-r['change_against_queue_rule'] * 100:.1f}% lower", f"{-r['change_interval'][1] * 100:.1f}% to {-r['change_interval'][0] * 100:.1f}%",
              f"misses by {two['model']['middle_miss_minutes']:.1f} minutes and the queue rule by {two['queue_rule']['middle_miss_minutes']:.1f}", f"two hours, {two['back_share'] * 100:.0f}% went back"]
    october = json.loads(Path("reports/results.json").read_text())["october"]
    numbers += [f"{-october['change_against_queue_rule'] * 100:.1f}% lower", f"Only {october['groups']['mark 120']['cases']} flights"]
    assert [n for n in numbers if n not in text] == []
