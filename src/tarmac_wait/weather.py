"""Past airport weather reports (METAR) from the Iowa Environmental Mesonet, in the local time of each airport."""
import io
import ssl
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import certifi
import numpy as np
import pandas as pd

ZONES = {"America/New_York": "ATL BOS BWI CLT DCA DTW EWR FLL JFK LGA MCO MIA PHL TPA", "America/Chicago": "AUS BNA DAL DFW IAH MDW MSP ORD",
         "America/Denver": "DEN SLC", "America/Phoenix": "PHX", "America/Los_Angeles": "LAS LAX SAN SEA SFO"}
START = pd.Timestamp("2021-07-01")
WEATHER = ["storm", "snow", "ice", "rain", "visibility", "gust", "temperature"]


def fetch(zone, folder, end="2026-11-01"):
    """One file per time zone and half year, kept on disk and never asked for twice. The pauses respect the limits of the site."""
    context = ssl.create_default_context(cafile=certifi.where())
    for a in pd.date_range("2021-07-01", end, freq="6MS", inclusive="left"):
        b = min(a + pd.DateOffset(months=6), pd.Timestamp(end))
        path = Path(folder) / f"{zone.replace('/', '-')}-{a:%Y-%m}.csv"
        if path.is_file():
            continue
        ask = [("station", n) for n in ZONES[zone].split()] + [("sts", f"{a:%Y-%m-%d}T00:00Z"), ("ets", f"{b:%Y-%m-%d}T12:00Z"), ("tz", zone), ("format", "onlycomma"), ("missing", "empty"),
               ("trace", "0.0001"), ("report_type", "3"), ("report_type", "4")] + [("data", v) for v in ("tmpf", "vsby", "sknt", "gust", "wxcodes")]
        url = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?" + urllib.parse.urlencode(ask)
        for attempt in range(8):
            try:
                body = urllib.request.urlopen(url, context=context, timeout=300).read()
                if not body.startswith(b"station,valid"):
                    raise ValueError(body[:120])
                break
            except Exception as problem:
                if attempt == 7:
                    raise
                print(path.name, "try again:", problem, flush=True)
                time.sleep(60 * (attempt + 1) if "429" in str(problem) else 30)
        path.write_bytes(body)
        print(path.name, len(body) // 1024, "KB", flush=True)
        time.sleep(15)


def clean(text):
    d = pd.read_csv(io.StringIO(text), low_memory=False)
    code = d.wxcodes.fillna("").astype(str)
    return pd.DataFrame({"airport": d.station, "at": (pd.to_datetime(d.valid) - START).dt.total_seconds() / 60, "storm": code.str.contains("TS").astype(float),
                         "snow": code.str.contains("SN|SG|PL").astype(float), "ice": code.str.contains("FZ").astype(float), "rain": code.str.contains("RA|DZ").astype(float),
                         "visibility": pd.to_numeric(d.vsby, errors="coerce"), "gust": pd.to_numeric(d.gust, errors="coerce").fillna(pd.to_numeric(d.sknt, errors="coerce")),
                         "temperature": pd.to_numeric(d.tmpf, errors="coerce")})


def build(folder, out):
    w = pd.concat([clean(p.read_text()) for p in sorted(Path(folder).glob("*.csv"))], ignore_index=True).drop_duplicates(["airport", "at"]).sort_values(["airport", "at"], kind="stable")
    w["temperature"] = w.groupby("airport").temperature.ffill()
    w.to_parquet(out, index=False)
    return w


def at(w, t, delay=10):
    """The newest report that is at least `delay` minutes old at each minute t, or NaN when it is older than two hours."""
    when = w["at"].to_numpy()
    k = np.searchsorted(when, t - delay, "right") - 1
    fresh = (k >= 0) & (t - when[np.maximum(k, 0)] <= 120 + delay)
    return {c: np.where(fresh, w[c].to_numpy()[np.maximum(k, 0)], np.nan) for c in WEATHER}


if __name__ == "__main__":
    Path("data/weather").mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:] or ZONES:
        fetch(name, "data/weather")
    print(len(build("data/weather", "data/work/weather.parquet")), "reports")
