"""The batch facts and the stream facts must agree, and nothing from the future may change a fact."""
import numpy as np
import pandas as pd
import pytest

from tarmac_wait.line import FACTS, facts, order
from tarmac_wait.replay import Flight, Line, events
from tarmac_wait.weather import WEATHER


def invented(seed=1, n=420):
    """A busy invented day with long lines, returns to the gate and one attempt with no known end."""
    r = np.random.default_rng(seed)
    out = np.sort(r.integers(600, 1500, n)).astype(float)
    taxi = np.clip(r.gamma(3, 16, n), 5, 280).round()
    a = pd.DataFrame({"airport": "AAA", "dest": r.choice(["BBB", "CCC", "DDD", "EEE"], n), "airline": r.choice(["X1", "X2", "X3"], n), "number": np.arange(n), "distance": 500.0,
                      "date": "2021-07-01", "sched": out - r.integers(-5, 90, n), "out": out, "end": out + taxi, "how": r.choice(["off", "back"], n, p=[0.93, 0.07])})
    a.loc[7, ["end", "how"]] = [np.nan, "unknown"]
    a.loc[9, "end"] = a.out[9] + 700  # an impossible taxi time
    on = np.sort(r.integers(500, 1700, 300)).astype(float)
    at = np.arange(500.0, 1700, 53)
    w = pd.DataFrame({"airport": "AAA", "at": at, **{c: r.random(len(at)).round(2) for c in WEATHER}})
    return order(a), on, np.sort(a.sched.to_numpy(float)), w


def stream(a, on, plan, w, cases, pace):
    line, rows, todo = Line(pace, plan), [], events(a, on, w, -np.inf, np.inf)
    asks = sorted(((c.t, c.row) for c in cases.itertuples()), key=lambda x: x[0])
    k = 0
    for t, row in asks:
        while k < len(todo) and todo[k][0] <= t:
            line.add(*todo[k])
            k += 1
        rows.append({"row": row, "t": t, **line.facts(row, t)})
    return pd.DataFrame(rows)


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_stream_equals_batch(seed):
    a, on, plan, w = invented(seed)
    batch = facts(a, on, plan, 0.5, w)
    live = stream(a, on, plan, w, batch, 0.5)
    m = batch.merge(live, on=["row", "t"], suffixes=("", "_live"))
    assert len(m) == len(batch) > 200
    for f in FACTS:
        np.testing.assert_allclose(m[f], m[f + "_live"], rtol=1e-5, atol=1e-4, err_msg=f)


def test_the_future_changes_nothing():
    a, on, plan, w = invented()
    full = facts(a, on, plan, 0.5, w)
    now = 1100
    b = a.copy()
    later = b.end > now
    b.loc[later, "end"] = b.end[later] + 17  # every unknown ending moves
    b = b[b.out <= now]
    cut = facts(b, on[on <= now], plan, 0.5, w[w["at"] <= now])
    x, y = full[full.t == now], cut[cut.t == now]
    assert len(x) and x.row.tolist() == y.row.tolist()
    pd.testing.assert_frame_equal(x[FACTS].reset_index(drop=True), y[FACTS].reset_index(drop=True))


def test_events_out_of_order_are_refused():
    line = Line(0.5, [])
    line.add(100, "out", Flight(1, 100, "X1", "BBB", 100, 500))
    with pytest.raises(ValueError):
        line.add(99, "on")


def test_a_repeated_takeoff_counts_once():
    line = Line(0.5, [])
    line.add(100, "out", Flight(1, 100, "X1", "BBB", 100, 500))
    line.add(101, "out", Flight(2, 101, "X1", "BBB", 100, 500))
    line.add(120, "off", 1)
    line.add(121, "off", 1)
    assert line.facts(2, 131)["off_30"] == 1
