"""Batch version: the facts about the departure line for every attempt at every mark.

Everything is counted at minute t = out + mark from events at or before t. The published plan is the one exception.
replay.py computes the same facts from a stream of events, and a test compares the two.
"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .weather import WEATHER, at

MARKS = tuple(range(30, 166, 15))
LONGEST = 300  # an attempt with no known end leaves the line after this many minutes
FACTS = ["mark", "minute_of_day", "weekday", "month", "delay", "distance", "waiting", "ahead", "waiting_45", "longest_wait", "off_10", "off_30", "off_60",
         "pace", "since_last_off", "recent_taxi", "passed_by", "back_60", "same_dest_waiting", "same_dest_off_60", "same_airline_waiting", "same_airline_off_30",
         "out_30", "planned_60", "on_30", "on_60", "clear",
         "ahead_at_start", "ahead_15_ago", "own_clear", "same_dest_taxi", "waiting_90", *WEATHER]


def order(a):
    a = a.copy()
    a["end"] = a.end.fillna(np.inf)
    long = a.end - a.out > LONGEST
    a.loc[long, "end"], a.loc[long, "how"] = np.inf, "unknown"
    a["number"] = a.number.fillna(0).astype(int)
    return a.sort_values(["out", "airline", "number"], kind="stable").reset_index(drop=True)


def usual_pace(attempts, before):
    """Takeoffs per minute at each airport over an 18 hour day, from dates before the cut."""
    a = attempts[(attempts.date < before) & (attempts.how == "off")]
    return (a.groupby("airport").size() / a.date.nunique() / (18 * 60)).to_dict()


def facts(a, on, plan, pace, weather):
    """a: ordered attempts of one airport. on, plan: sorted minutes. weather: its reports in time order. Returns one row per case."""
    out, end = a.out.to_numpy(float), a.end.to_numpy(float)
    dest, airline = pd.factorize(a.dest)[0], pd.factorize(a.airline)[0]
    flew = a.how.to_numpy() == "off"
    off_i = np.where(flew)[0]
    off_i = off_i[np.argsort(end[off_i], kind="stable")]
    off = end[off_i]
    back = np.sort(end[a.how.to_numpy() == "back"])
    taxi = end - out
    i, m = [], []
    for mark in MARKS:
        hit = np.where(taxi > mark)[0]
        i.append(hit)
        m.append(np.full(len(hit), mark))
    i, m = np.concatenate(i), np.concatenate(m)
    keep = np.isfinite(end[i])
    i, m = i[keep], m[keep]
    t = out[i] + m
    n = lambda s, x: np.searchsorted(s, x, "right")
    o0, o10, o30, o60 = n(off, t), n(off, t - 10), n(off, t - 30), n(off, t - 60)
    lo, hi = np.searchsorted(out, t - LONGEST), n(out, t)
    W = np.zeros((len(i), 14))
    for k in range(len(i)):
        me, now = i[k], t[k]
        w = np.arange(lo[k], hi[k])
        w = w[end[w] > now]
        w = w[w != me]
        ow = out[w]
        g30, g60 = off_i[o30[k]:o0[k]], off_i[o60[k]:o0[k]]
        W[k] = (len(w), (ow < out[me]).sum(), (ow <= now - 45).sum(), now - ow[0] if len(w) else 0, taxi[g30].mean() if len(g30) else -1, (out[g30] > out[me]).sum(),
                (dest[w] == dest[me]).sum(), (dest[g60] == dest[me]).sum(), (airline[w] == airline[me]).sum(), (airline[g30] == airline[me]).sum(),
                *before(end[lo[k]:me][out[lo[k]:me] < out[me]], out[me], now), taxi[g60[dest[g60] == dest[me]]].mean() if (dest[g60] == dest[me]).any() else -1, (ow <= now - 90).sum())
    last = np.where(o0 > 0, t - off[np.maximum(o0 - 1, 0)], 999)
    day = np.floor(t / 1440)
    date = pd.Timestamp("2021-07-01") + pd.to_timedelta(day, unit="D")
    r = {"mark": m, "minute_of_day": t % 1440, "weekday": date.dayofweek, "month": date.month, "delay": out[i] - a.sched.to_numpy(float)[i], "distance": a.distance.to_numpy(float)[i],
         "waiting": W[:, 0], "ahead": W[:, 1], "waiting_45": W[:, 2], "longest_wait": W[:, 3], "off_10": o0 - o10, "off_30": o0 - o30, "off_60": o0 - o60,
         "pace": (o0 - o30) / (30 * pace), "since_last_off": np.minimum(last, 999), "recent_taxi": W[:, 4], "passed_by": W[:, 5], "back_60": n(back, t) - n(back, t - 60),
         "same_dest_waiting": W[:, 6], "same_dest_off_60": W[:, 7], "same_airline_waiting": W[:, 8], "same_airline_off_30": W[:, 9],
         "out_30": hi - n(out, t - 30), "planned_60": n(plan, t + 60) - n(plan, t), "on_30": n(on, t) - n(on, t - 30), "on_60": n(on, t) - n(on, t - 60),
         "clear": W[:, 1] / (o0 - o30 + 1) * 30}
    r |= {"ahead_at_start": W[:, 10], "ahead_15_ago": W[:, 11], "own_clear": W[:, 1] / (W[:, 10] - W[:, 1] + 1) * m, "same_dest_taxi": W[:, 12], "waiting_90": W[:, 13], **at(weather, t)}
    q = pd.DataFrame(r)[FACTS].astype("float32")
    q.insert(0, "row", i)
    q["t"] = t
    q["left"] = end[i] - t
    q["back"] = ~flew[i]
    for c in ("airport", "airline", "dest", "number", "date"):
        q[c] = a[c].to_numpy()[i]
    return q


def before(ends, start, now):
    """How many flights that left the gate earlier were still in line at the start and 15 minutes ago."""
    return (ends > start).sum(), (ends > now - 15).sum()


def one(args):
    return facts(*args)


def build(folder):
    a, on, plan = (pd.read_parquet(f"{folder}/{n}.parquet") for n in ("attempts", "landings", "plan"))
    w = pd.read_parquet(f"{folder}/weather.parquet")
    pace = usual_pace(a, "2025-01-01")
    jobs = [(order(a[a.airport == p]), np.sort(on.on[on.airport == p].to_numpy(float)), np.sort(plan.sched[plan.airport == p].to_numpy(float)), pace[p], w[w.airport == p]) for p in sorted(pace)]
    del a, on, plan
    with ProcessPoolExecutor(6) as pool:
        q = pd.concat(pool.map(one, jobs), ignore_index=True)
    q.to_parquet(f"{folder}/cases.parquet", index=False)
    return q


if __name__ == "__main__":
    q = build("data/work")
    print(len(q), "cases")
    print(q.groupby("mark").agg(cases=("left", "size"), back=("back", "mean")).round(3))
