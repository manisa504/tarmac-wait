"""Replay chosen days event by event and write the files that the web page reads.

For each airport the rule takes two dates of the test period: the one with the most attempts that waited 30 more minutes
at the 45 minute mark, and the one in the middle of that ranking.
"""
import json
import pickle
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

from .evaluate import PERIOD
from .line import MARKS, order, usual_pace
from .model import HORIZONS, minutes_until
from .replay import Line, events
from .weather import WEATHER

AIRLINES = {"9E": "Endeavor Air", "AA": "American Airlines", "AS": "Alaska Airlines", "B6": "JetBlue", "C5": "CommuteAir", "DL": "Delta Air Lines", "F9": "Frontier Airlines", "G4": "Allegiant Air", "G7": "GoJet Airlines",
            "HA": "Hawaiian Airlines", "MQ": "Envoy Air", "NK": "Spirit Airlines", "OH": "PSA Airlines", "OO": "SkyWest Airlines", "PT": "Piedmont Airlines", "QX": "Horizon Air", "UA": "United Airlines", "WN": "Southwest Airlines",
            "YV": "Mesa Airlines", "YX": "Republic Airways", "ZW": "Air Wisconsin"}


def pick(q):
    """The worst and the middle date of each airport."""
    m = q[q.mark == 45].assign(long=lambda x: (x.left > 30) | x.back)
    g = m.groupby(["airport", "date"]).long.sum().reset_index().sort_values(["airport", "long", "date"], ascending=[True, False, True], kind="stable")
    return [(a, x.date.iloc[k], kind) for a, x in g.groupby("airport") for k, kind in ((0, "worst"), (len(x) // 2, "typical"))]


def replay(a, on, plan, weather, pace, model, date):
    """The estimates that the stream version makes on one day, in the order in which it makes them."""
    start = (pd.Timestamp(date) - pd.Timestamp("2021-07-01")).days * 1440 + 180  # an operating day runs from 03:00 to 03:00
    stop = start + 1440
    near = a[(a.out >= start - 420) & (a.out <= stop)]
    line, todo, k, rows = Line(pace, plan[(plan >= start - 500) & (plan <= stop + 500)]), events(near, on, weather, start - 420, stop + 400), 0, []
    day = near[(near.out >= start) & (near.out < stop)]
    asks = sorted((r.out + m, i, m) for i, r in zip(day.index, day.itertuples(index=False)) for m in MARKS if r.end > r.out + m and r.how != "unknown")
    for t, i, m in asks:
        while k < len(todo) and todo[k][0] <= t:
            line.add(*todo[k])
            k += 1
        rows.append({"row": i, "t": t, "airline": a.airline[i], **line.facts(i, t)})
    e = pd.DataFrame(rows)
    return day, e, start


def write(name, model, a, on, plan, weather, pace, date, kind, out):
    day, e, start = replay(a, on, plan, weather, pace, model, date)
    p = model.chances(e.assign(airport=name))
    half, most = minutes_until(p, 0.5), minutes_until(p, 0.8)
    whole = lambda x: None if np.isnan(x) else int(round(x))
    guess = {}
    for r, h, m, c in zip(e.itertuples(), half, most, p):
        guess.setdefault(r.row, []).append([int(r.t - start), whole(h), whole(m), *[round(float(c[HORIZONS.index(x)]) * 100) for x in (15, 30, 60)], int(r.ahead), int(r.off_30), int(r.waiting) + 1])
    flights = []
    for i, r in zip(day.index, day.itertuples(index=False)):
        end = None if r.how == "unknown" else int(r.end - start)
        flights.append([r.airline, int(r.number), r.dest, int(r.sched - start), int(r.out - start), end, {"off": 1, "back": 2, "unknown": 0}[r.how], guess.get(i, [])])
    w = weather[(weather["at"] >= start - 60) & (weather["at"] < start + 1440)]
    reports = [[int(r["at"] - start), "".join(c for c, k in zip("TSIR", ("storm", "snow", "ice", "rain")) if r[k]), None if np.isnan(r["visibility"]) else r["visibility"]] for r in w.to_dict("records")]
    (out / f"{name}-{date}.json").write_text(json.dumps({"airport": name, "date": date, "kind": kind, "flights": flights, "weather": reports}, separators=(",", ":")))
    return {"airport": name, "date": date, "kind": kind, "departures": len(day), "over_45": int((day.end - day.out > 45).sum()), "back": int((day.how == "back").sum()),
            "longest": int((day.end - day.out)[day.how != "unknown"].max())}


def main(folder="data/work", out="web/data"):
    out = Path(out)
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    _, first, last = PERIOD["test"]
    q = pd.read_parquet(f"{folder}/cases.parquet", columns=["airport", "date", "mark", "left", "back"], filters=[("date", ">=", first), ("date", "<=", last)])
    chosen = pick(q)
    a, on, plan, w = (pd.read_parquet(f"{folder}/{n}.parquet") for n in ("attempts", "landings", "plan", "weather"))
    pace = usual_pace(a, "2025-01-01")
    a = a[a.date >= "2025-06-28"]
    model = pickle.loads(Path(f"{folder}/methods.pkl").read_bytes())["model"]
    index = []
    for name in sorted(pace):
        x = order(a[a.airport == name])
        y, z = np.sort(on.on[on.airport == name].to_numpy(float)), np.sort(plan.sched[plan.airport == name].to_numpy(float))
        for date, kind in [(d, k) for n, d, k in chosen if n == name]:
            index.append(write(name, model, x, y, z, w[w.airport == name], pace[name], date, kind, out))
            print(index[-1], flush=True)
    results = json.loads(Path("reports/results.json").read_text())
    (out / "index.json").write_text(json.dumps({"days": index, "airlines": AIRLINES, "results": {k: results[k] for k in results if k != "training"}}, separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    main()
