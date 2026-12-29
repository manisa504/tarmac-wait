"""Turn a past day into numbered messages, and compare the stored estimates with the local replay."""
import math
import random
from pathlib import Path

import numpy as np
import pandas as pd

from .line import order
from .publish import replay
from .replay import events

WORK = Path("data/work")


def plain(x):
    if isinstance(x, (float, np.floating)):
        return None if math.isnan(x) else float(x)
    return x.item() if isinstance(x, np.generic) else x


def load(airport, date):
    here = [("airport", "==", airport)]
    a, on, plan, w = (pd.read_parquet(WORK / f"{n}.parquet", filters=here) for n in ("attempts", "landings", "plan", "weather"))
    old = a[(a.date < "2025-01-01") & (a.how == "off")]
    pace = len(old) / old.date.nunique() / (18 * 60)
    return order(a), np.sort(on.on.to_numpy(float)), np.sort(plan.sched.to_numpy(float)), w, pace


def messages(run, airport, date, day):
    """The messages of one operating day in order, from seven hours before it. The last clock message is at the last mark that the day needs."""
    a, on, plan, w, pace = day
    _, e, start = replay(a, on, plan, w, pace, None, date)
    first, last = start - 420, int(e.t.max())
    near = a[(a.out >= first) & (a.out <= start + 1440)]
    todo = [(m, 0, kind, what) for m, kind, what in events(near, on, w, first, last)] + [(float(t), 1, "clock", None) for t in range(int(first), last + 1)]
    todo.sort(key=lambda x: x[:2])
    out = [{"kind": "open", "minute": float(first), "what": {"airport": airport, "pace": pace, "plan": plan[(plan >= start - 500) & (plan <= start + 1940)].tolist()}}]
    for m, _, kind, what in todo:
        if kind == "out":
            what = {k: plain(getattr(what, k)) for k in ("key", "out", "airline", "dest", "sched", "distance")}
        elif kind == "weather":
            what = {k: plain(v) for k, v in what.items() if k != "airport"}
        out.append({"kind": kind, "minute": float(m), "what": plain(what)})
    return [{"run": run, "n": n, **m} for n, m in enumerate(out)]


def repeats(count, share=0.05, seed=20270106):
    """For each chosen message, how many messages later it is sent again."""
    r = random.Random(seed)
    return {n: r.choice((0, 1, 3, 10)) for n in r.sample(range(count), round(count * share))}


def compare(records, model, airport, date, day):
    """How the stored estimates differ from the local replay. Extra ones belong to flights from before the day or with no known end."""
    _, e, _ = replay(*day, None, date)
    local = {(int(r.row), int(r.mark)): p for r, p in zip(e.itertuples(), model.chances(e.assign(airport=airport)))}
    stored = {(x["flight"], x["mark"]): x["chances"] for r in records for x in r.get("estimates", [])}
    both = local.keys() & stored.keys()
    worst = max((float(np.abs(np.array(stored[k]) - local[k]).max()) for k in both), default=None)
    return {"expected": len(local), "missing": len(local.keys() - stored.keys()), "extra": len(stored.keys() - local.keys()), "largest_difference": worst}
