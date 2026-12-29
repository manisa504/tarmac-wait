import pickle
from pathlib import Path

import pytest

from tarmac_wait.live import Gap, Memory, Service


class Half:
    def chances(self, q):
        return [[0.5]] * len(q)


def small(run="r"):
    flight = lambda k, out: {"key": k, "out": out, "airline": "AA", "dest": "ORD", "sched": out, "distance": 500.0}
    steps = [("open", 0.0, {"airport": "ATL", "pace": 0.5, "plan": [5.0, 90.0]}), ("out", 5.0, flight(1, 5.0)), ("out", 6.0, flight(2, 6.0)), ("off", 20.0, 2), ("clock", 35.0, None), ("clock", 36.0, None), ("off", 40.0, 1), ("clock", 50.0, None)]
    return [{"run": run, "n": n, "kind": k, "minute": m, "what": w} for n, (k, m, w) in enumerate(steps)]


def test_a_repeated_message_changes_nothing():
    once, twice = Memory(), Memory()
    a, b = Service(Half(), once), Service(Half(), twice)
    for m in small():
        assert a.take(m) == "new"
        assert b.take(m) == "new" and b.take(m) == "repeat"
    assert once.runs == twice.runs
    assert [len(r.get("estimates", [])) for r in once.read("r")] == [0, 0, 0, 0, 1, 0, 0, 0]


def test_a_new_instance_continues_from_the_store():
    store = Memory()
    for m in small():
        Service(Half(), store).take(m)
    whole = Memory()
    s = Service(Half(), whole)
    for m in small():
        s.take(m)
    assert store.runs == whole.runs


def test_a_message_that_is_too_early_is_refused():
    store = Memory()
    s = Service(Half(), store)
    m = small()
    s.take(m[0])
    with pytest.raises(Gap):
        s.take(m[2])
    assert s.take(m[1]) == "new" and s.take(m[2]) == "new"


def test_a_failed_store_does_not_change_the_line():
    store = Memory()
    s = Service(Half(), store)
    m = small()
    s.take(m[0])
    put, store.put = store.put, lambda *_: 1 / 0
    with pytest.raises(ZeroDivisionError):
        s.take(m[1])
    store.put = put
    assert s.take(m[1]) == "new" and list(s.line.waiting) == [1]


@pytest.mark.skipif(not Path("data/work/methods.pkl").is_file(), reason="run the pipeline first")
def test_a_whole_day_with_repeats_and_restarts():
    from tarmac_wait.live_day import compare, load, messages, repeats
    day, model, store = load("DEN", "2026-03-06"), pickle.loads(Path("data/work/methods.pkl").read_bytes())["model"], Memory()
    todo = messages("r", "DEN", "2026-03-06", day)
    again, s = repeats(len(todo)), Service(model, store)
    for m in todo:
        if m["n"] in (1500, 3000):
            s = Service(model, store)
        assert s.take(m) == "new"
        if m["n"] in again:
            assert s.take(m) == "repeat"
    r = compare(store.read("r"), model, "DEN", "2026-03-06", day)
    print(len(todo), r)
    assert r["expected"] == 2074 and r["missing"] == 0 and r["largest_difference"] < 0.001


def test_an_expired_sign_in_is_renewed(monkeypatch):
    import io
    import urllib.error
    from types import SimpleNamespace

    from tarmac_wait import live_send
    tokens, seen = iter(["old", "new"]), []

    def answer(r, **_):
        seen.append(r.headers["Authorization"])
        if seen[-1] == "Bearer old":
            raise urllib.error.HTTPError(r.full_url, 401, "Unauthorized", {}, None)
        return io.StringIO("{}")
    monkeypatch.setattr(live_send.subprocess, "run", lambda *_, **__: SimpleNamespace(stdout=next(tokens)))
    monkeypatch.setattr(live_send.urllib.request, "urlopen", answer)
    monkeypatch.setattr(live_send.time, "sleep", lambda _: None)
    assert live_send.Google().call("https://example.com") == {} and seen == ["Bearer old", "Bearer new"]
