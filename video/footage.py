"""Make the illustration shots with the Higgsfield API. Needs HIGGSFIELD_API_KEY (key id and secret joined by a colon).

python video/footage.py --estimate    prints the price of every shot and creates nothing
python video/footage.py NAME...       makes the named shots, or all shots without a name

Every shot is an AI generated illustration. No shot shows a real airport, airline, person or event.
"""
import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

import certifi

OUT = Path(__file__).resolve().parent / "out" / "footage"
API = "https://api.higgsfield.ai"
STILL, MOVE = "meta/muse-image-2.0/text-to-image", "kling-video/v3.0-turbo/image-to-video"
STYLE = (" Photorealistic cinematic film still, deep blue and warm orange palette, fine grain, anamorphic lens. "
         "No text, no letters, no numbers, no logos, no recognizable airline or airport, no faces.")
SHOTS = {
    "snow": ("A long line of plain white unmarked passenger jets waits nose to tail on a snow covered taxiway in falling snow, gray winter daylight at midday, amber taxiway lights and blinking beacons glow in the haze, low telephoto view from the side. No people.",
             "Snow falls steadily and drifts across the taxiway. The lights glow and blink. The jets stay parked in line. The camera moves slowly sideways. Calm and smooth."),
    "window": ("View from an empty seat inside a dim passenger jet cabin through one oval window. Snow falls outside over a taxiway, and another plain white unmarked jet waits in the distance. Water drops and frost on the glass, a warm reading light above the seat. No people.",
               "Snow falls outside the window and a water drop runs down the glass. The jet outside stays where it is. The camera pushes in very slowly. Calm and smooth."),
    "takeoff": ("A plain white unmarked passenger jet lifts off from a plowed runway between snow covered fields late in the day, seen from the side at a distance, a cloud of loose snow behind it, deep blue clouds with a thin orange line of light at the horizon.",
                "The jet climbs away to the right and becomes smaller. Loose snow settles over the runway. The camera stays low and steady."),
}
TRUST = ssl.create_default_context(cafile=certifi.where())


def call(url, body=None, method=None):
    headers = {"Authorization": f"Key {os.environ['HIGGSFIELD_API_KEY']}", "Content-Type": "application/json",
               "User-Agent": "curl/8", "Idempotency-Key": str(uuid.uuid4())}
    request = urllib.request.Request(url if url.startswith("http") else f"{API}/{url}", json.dumps(body).encode() if body else None, headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=60, context=TRUST) as answer:
            return json.load(answer)
    except urllib.error.HTTPError as error:
        raise SystemExit(f"{url.split('/requests')[0]}: {error.code} {error.read()[:400].decode()}") from None


def still(prompt):
    return {"prompt": prompt + STYLE, "resolution": "2k", "aspect_ratio": "16:9"}


def move(prompt, image):
    return {"prompt": prompt, "image_url": image, "duration": 5, "resolution": "1080p"}


def finish(model, body):
    job = call(model, body)
    while job["status"] in ("queued", "in_progress"):
        time.sleep(6)
        try:
            job = {**job, **call(job["status_url"])}
        except (TimeoutError, urllib.error.URLError):
            continue  # Only the status check is repeated, so no shot is paid for twice.
    if job["status"] != "completed":
        raise SystemExit(f"{model}: {job['status']}")
    return (job.get("video") or job["images"][0])["url"]


def save(url, path):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "curl/8"}), timeout=120, context=TRUST) as answer:
        path.write_bytes(answer.read())


def main():
    if "--estimate" in sys.argv:
        for model, body in ((STILL, still(SHOTS["snow"][0])), (MOVE, move(SHOTS["snow"][1], "https://example.com/a.jpg"))):
            print(model, call(f"estimate/{model}", body))
        return
    OUT.mkdir(parents=True, exist_ok=True)
    for name in [a for a in sys.argv[1:] if a in SHOTS] or SHOTS:
        source = OUT / f"{name}.url"
        if not source.exists():
            url = finish(STILL, still(SHOTS[name][0]))
            save(url, OUT / f"{name}.jpg")
            source.write_text(url)
        if "--stills" not in sys.argv and not (OUT / f"{name}.mp4").exists():
            save(finish(MOVE, move(SHOTS[name][1], source.read_text())), OUT / f"{name}.mp4")
        print("saved", name)


if __name__ == "__main__":
    main()
