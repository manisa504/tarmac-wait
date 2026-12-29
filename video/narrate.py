"""Make the narration, the captions and the scene times with ElevenLabs.

Needs ELEVENLABS_API_KEY. The voice is Matilda, a stock voice. No voice is cloned.
Run: python video/narrate.py          (add --check to print the text and its length without calling the API)
"""
import base64
import json
import math
import os
import re
import ssl
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

import certifi

LEAD, TAIL = 0.5, 0.9  # silence in seconds before and after the voice in each scene
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "video/out"
VOICE = "XrExE9yKIg1WjnnlVkGX"
URL = "https://api.elevenlabs.io/v1/text-to-speech/{}/with-timestamps?output_format=mp3_44100_128"


def texts():
    """Fill the script with measured numbers from the reports and the saved Denver day."""
    test, live = (json.loads((ROOT / f"reports/{n}.json").read_text()) for n in ("results", "live"))
    site = json.loads((ROOT / "site/data.js").read_text().removeprefix("export default ").rstrip(";\n"))
    off, back = (next(f for f in site["two"] if f["how"] == how) for how in (1, 2))
    two, run = test["test"]["groups"]["mark 120"], live["replays"]["restart"]
    started, ready = (datetime.fromisoformat(run[k].replace("Z", "+00:00")) for k in ("new_instance_started", "line_rebuilt"))
    values = {"peak": max(site["waiting"]), "off": off["end"] - off["out"], "back": back["end"] - back["out"], "ready": int((ready - started).total_seconds()),
              "model": f"{two['model']['middle_miss_minutes']:.1f}", "queue": f"{two['queue_rule']['middle_miss_minutes']:.1f}"}
    return [(s["id"], re.sub(r"\{\{(\w+)\}\}", lambda m: str(values[m[1]]), s["text"])) for s in json.loads((ROOT / "video/script.json").read_text())]


def speak(text):
    body = json.dumps({"text": text, "model_id": "eleven_multilingual_v2", "voice_settings": {"stability": 0.5, "similarity_boost": 0.8, "style": 0.1}}).encode()
    request = urllib.request.Request(URL.format(VOICE), body, {"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120, context=ssl.create_default_context(cafile=certifi.where())) as answer:
        return json.load(answer)


def captions(alignment, offset, width=56):
    """Cut the text into short lines. A line never crosses the end of a sentence."""
    text, starts, ends = "".join(alignment["characters"]), alignment["character_start_times_seconds"], alignment["character_end_times_seconds"]
    lines = []
    for sentence in re.finditer(r"\S.*?[.?!](?=\s|$)", text):
        words = list(re.finditer(r"\d[\d.,]* \S+|\S+", sentence.group()))
        parts = math.ceil(len(sentence.group()) / width)
        groups = [[] for _ in range(parts)]
        for w in words:
            groups[min(parts - 1, int((w.start() + w.end()) / 2 / (len(sentence.group()) / parts)))].append(w)
        for g in filter(None, groups):
            a, z = sentence.start() + g[0].start(), sentence.start() + g[-1].end()
            lines.append([round(offset + starts[a], 3), round(offset + ends[z - 1], 3), text[a:z]])
    return lines


def main():
    scenes = texts()
    print(sum(len(t) for _, t in scenes), "characters")
    if "--check" in sys.argv:
        return print("\n".join(t for _, t in scenes))
    OUT.mkdir(parents=True, exist_ok=True)
    clock, timing, lines = 0.0, [], []
    for id, text in scenes:
        saved = OUT / f"voice-{id}.json"
        answer = json.loads(saved.read_text()) if saved.exists() else speak(text)  # a saved take is not paid for twice
        saved.write_text(json.dumps(answer))
        if "".join(answer["alignment"]["characters"]) != text:
            raise SystemExit(f"{saved} holds another text. Delete it to make a new take.")
        (OUT / f"voice-{id}.mp3").write_bytes(base64.b64decode(answer["audio_base64"]))
        length = answer["alignment"]["character_end_times_seconds"][-1]
        lines += captions(answer["alignment"], clock + LEAD)
        timing.append({"id": id, "start": round(clock, 3), "seconds": round(LEAD + length + TAIL, 3), "voice": round(clock + LEAD, 3)})
        clock += LEAD + length + TAIL
    (OUT / "timing.json").write_text(json.dumps({"scenes": timing, "total": round(clock, 3), "captions": lines}, indent=1))
    print(round(clock, 1), "seconds")


if __name__ == "__main__":
    main()
