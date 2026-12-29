"""Turn the monthly BTS files into taxi attempts and landings at the 30 airports.

All times are minutes since 2021-07-01 00:00 in the local time of the airport. One attempt starts when a flight leaves
the gate and ends with a takeoff ("off"), a return to the gate ("back") or an unknown time ("unknown").
"""
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

START = pd.Timestamp("2021-07-01")
TRAIN_END = "2024-12-31"
COLUMNS = ["FlightDate", "Reporting_Airline", "Flight_Number_Reporting_Airline", "Origin", "Dest", "CRSDepTime", "DepTime", "DepDelay", "TaxiOut",
           "Cancelled", "Distance", "CRSArrTime", "CRSElapsedTime", "ArrDelay", "TaxiIn", "FirstDepTime", "TotalAddGTime", "LongestAddGTime"]


def clock(hhmm):
    """1435.0 becomes 875 minutes. BTS writes midnight as 2400."""
    return (hhmm // 100) * 60 + hhmm % 100


def read_month(path):
    with zipfile.ZipFile(path) as z, z.open(next(n for n in z.namelist() if n.endswith(".csv"))) as f:
        return pd.read_csv(f, usecols=COLUMNS, low_memory=False)


def near(minute, anchor, before):
    """The first absolute time at or after anchor - before that shows this clock minute."""
    start = anchor - before
    return start + (minute - start) % 1440


def attempts(d):
    """One row per taxi attempt."""
    day = (pd.to_datetime(d.FlightDate) - START).dt.days
    d = d.assign(date=d.FlightDate.astype(str).str[:10], sched=day * 1440 + clock(d.CRSDepTime))
    keep = {"Origin": "airport", "Dest": "dest", "Reporting_Airline": "airline", "Flight_Number_Reporting_Airline": "number", "Distance": "distance"}
    base = d.rename(columns=keep)[[*keep.values(), "date", "sched"]]
    last_out = d.sched + d.DepDelay
    first_out = near(clock(d.FirstDepTime), d.sched, 180)
    left = d.DepTime.notna() & d.DepDelay.notna()
    flew = left & d.TaxiOut.notna()
    returned = d.TotalAddGTime.fillna(0) > 0
    parts = [base[flew].assign(out=last_out[flew], end=(last_out + d.TaxiOut)[flew], how="off")]
    # A flight that came back and then left again has an earlier attempt. With one return its length is known exactly.
    again = flew & returned & d.FirstDepTime.notna() & (first_out < last_out)
    once = again & (d.TotalAddGTime == d.LongestAddGTime)
    parts.append(base[once].assign(out=first_out[once], end=(first_out + d.TotalAddGTime)[once], how="back"))
    more = again & ~once
    parts.append(base[more].assign(out=first_out[more], end=np.nan, how="unknown"))
    # A flight that left the gate and was then cancelled.
    gone = left & ~flew & (d.Cancelled == 1)
    known = gone & returned & (d.TotalAddGTime == d.LongestAddGTime)
    start = first_out.where(d.FirstDepTime.notna(), last_out)
    parts.append(base[known].assign(out=start[known], end=(start + d.TotalAddGTime)[known], how="back"))
    parts.append(base[gone & ~known].assign(out=start[gone & ~known], end=np.nan, how="unknown"))
    return pd.concat(parts, ignore_index=True)


def landings(d):
    """The landing minute of each arrival, in the local time of the airport where it lands."""
    a = d[d.ArrDelay.notna() & d.TaxiIn.notna()]
    out = (pd.to_datetime(a.FlightDate) - START).dt.days * 1440 + clock(a.CRSDepTime)
    zone = (clock(a.CRSArrTime) - clock(a.CRSDepTime) - a.CRSElapsedTime + 720) % 1440 - 720
    return pd.DataFrame({"airport": a.Dest, "on": out + a.CRSElapsedTime + zone + a.ArrDelay - a.TaxiIn})


def month(args):
    path, airports = args
    d = read_month(path)
    if not len(d) or d.FlightDate.astype(str).str[:7].nunique() != 1:
        raise ValueError(f"{path.name} does not hold exactly one month")
    s = (pd.to_datetime(d.FlightDate) - START).dt.days * 1440 + clock(d.CRSDepTime)
    plan = pd.DataFrame({"airport": d.Origin, "sched": s})
    if airports is None:
        return path.stem, d.Origin.value_counts()
    here = lambda x: x[x.airport.isin(airports)]
    return here(attempts(d)), here(landings(d)), here(plan)


def build(raw, out, last="202609"):
    files = [f for f in sorted(Path(raw).glob("20*.zip")) if f.stem <= last]
    expected = [f"{p:%Y%m}" for p in pd.period_range("2021-07", f"{last[:4]}-{last[4:]}", freq="M").to_timestamp()]
    if [f.stem for f in files] != expected:
        raise ValueError(f"months are missing: {sorted(set(expected) - {f.stem for f in files})}")
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(6) as pool:
        counts = pool.map(month, [(f, None) for f in files if f.stem <= TRAIN_END[:7].replace("-", "")])
        total = pd.concat([c for _, c in counts], axis=1).sum(axis=1).sort_values(ascending=False)
        airports = sorted(total.index[:30])
        parts = list(pool.map(month, [(f, airports) for f in files]))
    for name, k in (("attempts", 0), ("landings", 1), ("plan", 2)):
        t = pd.concat([p[k] for p in parts], ignore_index=True)
        t.to_parquet(out / f"{name}.parquet", index=False)
        print(name, len(t))


if __name__ == "__main__":
    build("data/raw", "data/work", *sys.argv[1:])
