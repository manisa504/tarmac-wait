"""The README and the story page must show the numbers of the reports."""
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).parents[1]
README, PAGE = (ROOT / "README.md").read_text(), (ROOT / "site/index.html").read_text()
R, L = (json.loads((ROOT / f"reports/{n}.json").read_text()) for n in ("results", "live"))
T = R["test"]


def test_results():
    m, q, a = (T["methods"][k] for k in ("model", "queue_rule", "airport_record"))
    two = T["groups"]["mark 120"]
    both = [f"{T['attempts']:,}", *(f"{x['brier']:.4f}" for x in (m, q, a)), *(f"{x['middle_miss_minutes']:.1f}" for x in (m, q, a, two["model"], two["queue_rule"])), f"{-T['change_against_queue_rule']:.1%}"]
    for x in both:
        assert x in README and x in PAGE, x
    late, october = T["groups"]["mark 165"], R["october"]["methods"]
    for x in (*(f"{-c:.1%}" for c in T["change_interval"]), f"{two['back_share']:.0%}", f"{m['off_by_most_mark']:.1%}", f"{late['model']['brier'] / late['queue_rule']['brier'] - 1:.1%} worse", f"{1 - october['model']['brier'] / october['queue_rule']['brier']:.1%}"):
        assert x in README, x


def test_cloud_test():
    r = L["replays"]
    assert all(x["missing"] == 0 and x["messages"] == x["expected_messages"] and x["largest_difference"] < 0.001 and x["within_5_seconds"] >= 0.999 for x in r.values())
    longest = max(x["seconds"]["longest"] for x in r.values())
    for x in (f"{r['clean']['expected']:,}", str(r["repeats"]["repeats_recognized"]), f"{r['restart']['messages_read_to_rebuild']:,}", f"{longest:.1f} seconds"):
        assert x in README and x in PAGE, x
    for x in L["usage"].values():
        assert f"{x:,}" in README


def test_the_two_flights():
    day = json.loads((ROOT / "web/data/DEN-2026-03-06.json").read_text())
    clock = lambda m: f"{(m // 60 + 3 - 1) % 12 + 1}:{m % 60:02d}"
    for number, times in ((2154, 1), (1013, 2)):
        rows = [f for f in day["flights"] if f[0] == "UA" and f[1] == number]
        assert len(rows) == times
        for f in rows:
            for x in (clock(f[4]), clock(f[5])):
                assert x in README and x in PAGE, (number, x)


def test_film_captions():
    spoken = " ".join(x for x in (ROOT / "site/media/captions.vtt").read_text().split("\n") if x and "-->" not in x)
    two = T["groups"]["mark 120"]
    ready, started = (datetime.fromisoformat(L["replays"]["restart"][k].replace("Z", "+00:00")) for k in ("line_rebuilt", "new_instance_started"))
    for x in ("94 flights", "130 minutes", "175 minutes", f"{two['model']['middle_miss_minutes']:.1f} minutes", f"missed by {two['queue_rule']['middle_miss_minutes']:.1f}", f"{int((ready - started).total_seconds())} seconds"):
        assert x in spoken, x
