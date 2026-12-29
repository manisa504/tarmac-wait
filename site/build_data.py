"""Write site/data.js from the saved Denver day and the test results, so the story page types no number twice."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
day = json.loads((ROOT / "web/data/DEN-2026-03-06.json").read_text())
test = json.loads((ROOT / "reports/results.json").read_text())["test"]
flights = [[f[4], f[5] if f[5] is not None else f[4] + 300, f[6]] for f in day["flights"]]
waiting = [sum(a <= t < b for a, b, _ in flights) for t in range(1440)]
two = [{"name": f"United {f[1]} to {f[2]}", "out": f[4], "end": f[5], "how": f[6], "half": f[7][0][0] + f[7][0][1], "most": f[7][0][0] + f[7][0][2], "last": f[7][-1]} for f in day["flights"] if f[0] == "UA" and f[1] in (2154, 1013) and f[4] < 600]
marks = {k[5:]: {"back": v["back_share"], "model": v["model"]["middle_miss_minutes"], "queue": v["queue_rule"]["middle_miss_minutes"], "cases": v["cases"]} for k, v in test["groups"].items() if k.startswith("mark")}
out = {"flights": flights, "waiting": waiting, "peak": waiting.index(max(waiting)), "two": two, "marks": marks}
(ROOT / "site/data.js").write_text("export default " + json.dumps(out, separators=(",", ":")) + ";\n")
print({k: out[k] for k in ("peak", "two")}, max(waiting))
