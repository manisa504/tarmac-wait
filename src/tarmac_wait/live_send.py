"""Send a past day to the live service, or read what it stored. The account that is signed in to gcloud does both.

python -m tarmac_wait.live_send send <project> <run> [repeat]    60 times faster than real time
python -m tarmac_wait.live_send check <project> <run>            compares the stored estimates with the local replay
"""
import base64
import json
import pickle
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

import certifi
import numpy as np

from .live_day import compare, load, messages, repeats

AIRPORT, DATE, SPEED = "DEN", "2026-03-06", 60
PUBSUB, STORE = "https://us-central1-pubsub.googleapis.com/v1", "https://firestore.googleapis.com/v1"
TLS = ssl.create_default_context(cafile=certifi.where())


class Google:
    def __init__(self):
        self.until = 0

    def call(self, url, body=None):
        for wait in (1, 2, 4, 8, None):
            if time.time() > self.until:
                self.token, self.until = subprocess.run(["gcloud", "auth", "print-access-token"], capture_output=True, text=True, check=True, stdin=subprocess.DEVNULL).stdout.strip(), time.time() + 1200
            r = urllib.request.Request(url, None if body is None else json.dumps(body).encode(), {"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"})
            try:
                return json.load(urllib.request.urlopen(r, timeout=20, context=TLS))
            except (urllib.error.URLError, TimeoutError) as e:
                if wait is None or getattr(e, "code", 500) in (400, 403, 404):
                    raise
                if getattr(e, "code", 500) == 401:
                    self.until = 0  # the sign-in has expired, so the next try asks for a new one
                time.sleep(wait)


def send(project, run, again):
    todo, g = messages(run, AIRPORT, DATE, load(AIRPORT, DATE)), Google()
    later = {}
    for n, k in (repeats(len(todo)) if again else {}).items():
        later.setdefault(min(n + k, len(todo) - 1), []).append(n)
    first, begin, k = todo[0]["minute"], time.time(), 0
    while k < len(todo):
        now, batch = first + (time.time() - begin) * SPEED / 60, []
        while k < len(todo) and todo[k]["minute"] <= now and len(batch) < 200:
            batch += [todo[k], *(todo[n] for n in later.get(k, []))]
            k += 1
        if batch:
            g.call(f"{PUBSUB}/projects/{project}/topics/tarmac-live:publish", {"messages": [{"data": base64.b64encode(json.dumps(m).encode()).decode(), "orderingKey": run} for m in batch]})
        time.sleep(0.2)
    print(run, "sent", len(todo), "messages and", sum(map(len, later.values())), "repeats in", round((time.time() - begin) / 60, 1), "minutes")


def value(v):
    (kind, x), = v.items()
    if kind == "mapValue":
        return {k: value(y) for k, y in x.get("fields", {}).items()}
    if kind == "arrayValue":
        return [value(y) for y in x.get("values", [])]
    return {"integerValue": int, "doubleValue": float}.get(kind, lambda y: y)(x)


def read(project, run):
    g, page, out = Google(), "", []
    while page is not None:
        r = g.call(f"{STORE}/projects/{project}/databases/tarmac-live/documents/runs/{run}/messages?pageSize=300&pageToken={page}")
        out += [value({"mapValue": d}) | {"stored": d["updateTime"], "created": d["createTime"]} for d in r.get("documents", [])]
        page = r.get("nextPageToken")
    return out


def check(project, run):
    day, model = load(AIRPORT, DATE), pickle.loads(Path("data/work/methods.pkl").read_bytes())["model"]
    records, at = read(project, run), lambda s: datetime.fromisoformat(s[:26].rstrip("Z") + "+00:00").timestamp()
    delay = np.array([at(r["stored"]) - at(r["sent"]) for r in records if r.get("estimates") for _ in r["estimates"]])
    return {"run": run, "messages": len(records), "expected_messages": len(messages(run, AIRPORT, DATE, day)), **compare(records, model, AIRPORT, DATE, day),
            "written_twice": sum(r["stored"] != r["created"] for r in records),
            "seconds": {"middle": float(np.median(delay)), "95%": float(np.quantile(delay, 0.95)), "longest": float(delay.max())}, "within_5_seconds": float((delay <= 5).mean())}


if __name__ == "__main__":
    if sys.argv[1] == "send":
        send(sys.argv[2], sys.argv[3], "repeat" in sys.argv)
    else:
        print(json.dumps(check(sys.argv[2], sys.argv[3]), indent=1))
