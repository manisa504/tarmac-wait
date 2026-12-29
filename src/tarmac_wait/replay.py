"""Stream version: the departure line of one airport, built from events in the order in which they happen.

The class never sees an event from after the minute it is asked about. tests/test_line.py checks that it gives the same
facts as the batch version in line.py.
"""
import math
from bisect import bisect_left, bisect_right
from collections import deque
from dataclasses import dataclass, field

import pandas as pd

from .line import FACTS, LONGEST
from .weather import WEATHER

RANK = {"off": 0, "back": 0, "on": 0, "weather": 0, "out": 1}


@dataclass
class Flight:
    key: int
    out: float
    airline: str
    dest: str
    sched: float
    distance: float
    earlier: list = field(default_factory=list)
    end: float = math.inf


class Line:
    def __init__(self, pace, plan):
        self.pace, self.plan = pace, sorted(plan)
        self.now = -math.inf
        self.waiting, self.off, self.back, self.on, self.reports = {}, deque(), deque(), deque(), deque()
        self.last_off = None

    def add(self, minute, kind, what=None):
        """Take one event. Events must arrive in time order, and at the same minute departures from the gate come last."""
        if minute < self.now:
            raise ValueError(f"an event at {minute} arrived after minute {self.now}")
        self.now = minute
        if kind == "out":
            what.earlier = [f for f in self.waiting.values() if f.out < what.out]
            self.waiting[what.key] = what
        elif kind in ("off", "back"):
            f = self.waiting.pop(what, None)
            if f is None:
                return  # a repeated event, or a flight that was dropped after five hours
            f.end = minute
            (self.off if kind == "off" else self.back).append(f)
            if kind == "off":
                self.last_off = minute
        elif kind == "on":
            self.on.append(minute)
        elif kind == "weather":
            self.reports.append((minute, what))
        self.trim()

    def trim(self):
        for q, keep, when in ((self.off, 60, lambda f: f.end), (self.back, 60, lambda f: f.end), (self.on, 60, lambda m: m), (self.reports, 180, lambda r: r[0])):
            while q and when(q[0]) <= self.now - keep:
                q.popleft()
        for k in [k for k, f in self.waiting.items() if f.out < self.now - LONGEST]:
            del self.waiting[k]

    def facts(self, key, now):
        """The facts about one waiting flight at minute `now`, which must not lie before the newest event."""
        if now < self.now:
            raise ValueError("this minute has already passed")
        self.now = now
        self.trim()
        me = self.waiting[key]
        rest = [f for f in self.waiting.values() if f is not me]
        off30 = [f for f in self.off if f.end > now - 30]
        same = [f.end - f.out for f in self.off if f.dest == me.dest]
        n30, ahead, mark = len(off30), sum(f.out < me.out for f in rest), now - me.out
        recent = [f for f in me.earlier if f.out >= now - LONGEST]
        date = pd.Timestamp("2021-07-01") + pd.Timedelta(days=math.floor(now / 1440))
        report = next((r for m, r in reversed(self.reports) if m <= now - 10), None)
        old = next((m for m, r in reversed(self.reports) if m <= now - 10), -math.inf) < now - 130
        x = {"mark": mark, "minute_of_day": now % 1440, "weekday": date.dayofweek, "month": date.month, "delay": me.out - me.sched, "distance": me.distance,
             "waiting": len(rest), "ahead": ahead, "waiting_45": sum(f.out <= now - 45 for f in rest), "longest_wait": now - min((f.out for f in rest), default=now),
             "off_10": sum(f.end > now - 10 for f in off30), "off_30": n30, "off_60": len(self.off), "pace": n30 / (30 * self.pace),
             "since_last_off": 999 if self.last_off is None else min(now - self.last_off, 999), "recent_taxi": sum(f.end - f.out for f in off30) / n30 if n30 else -1,
             "passed_by": sum(f.out > me.out for f in off30), "back_60": len(self.back), "same_dest_waiting": sum(f.dest == me.dest for f in rest), "same_dest_off_60": len(same),
             "same_airline_waiting": sum(f.airline == me.airline for f in rest), "same_airline_off_30": sum(f.airline == me.airline for f in off30),
             "out_30": sum(f.out > now - 30 for f in self.everyone(30)), "planned_60": bisect_right(self.plan, now + 60) - bisect_right(self.plan, now),
             "on_30": sum(m > now - 30 for m in self.on), "on_60": len(self.on), "clear": ahead / (n30 + 1) * 30,
             "ahead_at_start": len(recent), "ahead_15_ago": sum(f.end > now - 15 for f in recent), "own_clear": ahead / (len(recent) - ahead + 1) * mark,
             "same_dest_taxi": sum(same) / len(same) if same else -1, "waiting_90": sum(f.out <= now - 90 for f in rest)}
        x |= {c: math.nan if report is None or old else report[c] for c in WEATHER}
        return {k: x[k] for k in FACTS}

    def everyone(self, minutes):
        """Every flight that may have left the gate in the last minutes, whether it still waits or not."""
        return [*self.waiting.values(), *self.off, *self.back]


def events(a, on, weather, start, stop):
    """Every event of one airport from start to stop, in the order in which it would arrive. a: ordered attempts."""
    e = []
    for k, r in zip(a.index, a.itertuples(index=False)):
        if start <= r.out <= stop:
            e.append((r.out, RANK["out"], "out", Flight(k, r.out, r.airline, r.dest, r.sched, r.distance)))
            if r.how != "unknown" and r.end <= stop:
                e.append((r.end, RANK[r.how], r.how, k))
    e += [(m, 0, "on", None) for m in on[bisect_left(on, start):bisect_right(on, stop)]]
    w = weather[(weather["at"] >= start) & (weather["at"] <= stop)]
    e += [(r["at"], 0, "weather", r) for r in w.to_dict("records")]
    return [(m, kind, what) for m, _, kind, what in sorted(e, key=lambda x: x[:2])]
