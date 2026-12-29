"""The live service: it takes numbered messages about one airport, keeps the departure line and stores its estimates.

Pub/Sub pushes one message at a time. A message is stored before it changes the line, so a new instance can read the
stored messages and continue. Message 0 opens a run, and each clock message asks for the estimates that are due.
"""
import base64
import json
import math
import os
import pickle
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pandas as pd

from .line import MARKS
from .replay import Flight, Line


class Gap(Exception):
    """A message arrived before the one that belongs in front of it."""


class Memory:
    """Stands in for Firestore in the tests."""

    def __init__(self):
        self.runs = {}

    def put(self, run, n, record):
        self.runs.setdefault(run, {})[n] = json.loads(json.dumps(record))

    def read(self, run):
        return [r for _, r in sorted(self.runs.get(run, {}).items())]


class Firestore:
    def __init__(self):
        from google.cloud import firestore
        self.db = firestore.Client(database=os.environ["DATABASE"])

    def messages(self, run):
        return self.db.collection("runs").document(run).collection("messages")

    def put(self, run, n, record):
        self.messages(run).document(f"{n:06d}").set(record)

    def read(self, run):
        return [d.to_dict() for d in self.messages(run).order_by("n").stream()]


class Service:
    def __init__(self, model, store):
        self.model, self.store = model, store
        self.run, self.next, self.lock = None, 0, threading.Lock()

    def apply(self, m):
        kind, minute, what = m["kind"], m["minute"], m.get("what")
        if kind == "open":
            self.airport, self.line = what["airport"], Line(what["pace"], what["plan"])
        elif kind == "out":
            self.line.add(minute, kind, Flight(**what))
        elif kind == "weather":
            self.line.add(minute, kind, {k: math.nan if v is None else v for k, v in what.items()})
        elif kind != "clock":
            self.line.add(minute, kind, what)
        self.next = m["n"] + 1

    def estimates(self, now):
        """One estimate for each flight that has waited exactly 30, 45, 60 or more minutes, in steps of 15."""
        due = [f for f in self.line.waiting.values() if now - f.out in MARKS]
        if not due:
            return []
        rows = pd.DataFrame([{"airline": f.airline, "airport": self.airport, **self.line.facts(f.key, now)} for f in due])
        return [{"flight": f.key, "mark": int(now - f.out), "chances": [float(x) for x in p]} for f, p in zip(due, self.model.chances(rows))]

    def recover(self, run):
        self.run, self.next = run, 0
        for m in self.store.read(run):
            if m["n"] != self.next:
                raise Gap(f"the store has no message {self.next}")
            self.apply(m)
        print(json.dumps({"event": "recovered", "run": run, "next": self.next}), flush=True)

    def take(self, m, sent=None):
        """Returns "new" or "repeat". Raises Gap when an earlier message is missing, so that Pub/Sub sends this one again."""
        with self.lock:
            try:
                if m["run"] != self.run or m["n"] > self.next:
                    self.recover(m["run"])
                if m["n"] < self.next:
                    return "repeat"
                if m["n"] > self.next:
                    raise Gap(f"message {m['n']} arrived, and {self.next} is missing")
                record = m | ({"sent": sent} if sent else {})
                if m["kind"] == "clock":
                    record["estimates"] = self.estimates(m["minute"])
                self.store.put(m["run"], m["n"], record)
                self.apply(m)
                return "new"
            except Exception:
                self.run = None  # the next message starts from the store again
                raise


def handler(service):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            try:
                envelope = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["message"]
                m = json.loads(base64.b64decode(envelope["data"]))
                result, code = service.take(m, envelope.get("publishTime")), 200
                if result == "repeat":
                    print(json.dumps({"event": "repeat", "run": m["run"], "n": m["n"]}), flush=True)
            except Gap as e:
                result, code = str(e), 503
                print(json.dumps({"event": "gap", "what": result}), flush=True)
            except Exception as e:
                result, code = "error", 500
                print(json.dumps({"event": "error", "severity": "ERROR", "what": repr(e)[:300]}), flush=True)
            self.send_response(code)
            self.end_headers()
            self.wfile.write(result.encode())

        def log_message(self, *_):
            pass

    return Handler


def main():
    service = Service(pickle.loads(Path(os.environ.get("MODEL", "model.pkl")).read_bytes()), Firestore())
    print(json.dumps({"event": "started", "at": datetime.now(timezone.utc).isoformat()}), flush=True)
    ThreadingHTTPServer(("", int(os.environ.get("PORT", 8080))), handler(service)).serve_forever()


if __name__ == "__main__":
    main()
