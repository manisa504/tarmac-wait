"""A fresh clone holds the report and no trained methods, so the evaluation must train them."""
import json
import pickle

import pandas as pd
import pytest

from tarmac_wait import evaluate


class Method:
    def fit(self, q, horizons):
        self.cases = len(q)
        return self


@pytest.mark.parametrize("score, stops", [(0.1, False), (0.2, True)])
def test_a_fresh_clone_trains_and_keeps_the_report(tmp_path, monkeypatch, score, stops):
    (tmp_path / "data/work").mkdir(parents=True)
    (tmp_path / "reports").mkdir()
    pd.DataFrame({"date": ["2025-06-01", "2025-08-01"]}).to_parquet(tmp_path / "data/work/cases.parquet")
    result = {"cases": 1, "methods": {"model": {"brier": 0.1}}, "change_against_queue_rule": 0, "change_interval": [0, 0], "passed": True}
    report = tmp_path / "reports/results.json"
    report.write_text(json.dumps({"test": result | {"code": "abc"}}))
    before = report.read_text()
    monkeypatch.chdir(tmp_path)
    for n in ("AirportRecord", "QueueRule", "Model"):
        monkeypatch.setattr(evaluate, n, Method)
    monkeypatch.setattr(evaluate, "report", lambda q, methods: result | {"methods": {"model": {"brier": score}}})
    if stops:
        with pytest.raises(SystemExit):
            evaluate.main("test")
        assert report.read_text() == before
    else:
        evaluate.main("test")
        assert json.loads(report.read_text())["test"]["code"] == "abc"
    assert pickle.loads((tmp_path / "data/work/methods.pkl").read_bytes())["model"].cases == 1
