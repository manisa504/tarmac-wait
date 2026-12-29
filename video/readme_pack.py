"""Turn the frames of video/pictures.mjs into animated WebP files and still pictures in docs/readme."""
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/readme"
OUT.mkdir(parents=True, exist_ok=True)
for name in ("hero", "two", "dots", "app"):
    pictures, holds = [], []
    for file in sorted((ROOT / "video/out/readme" / name).glob("*.png")):
        picture = Image.open(file).convert("RGB")
        picture = picture.resize((1100, round(picture.height * 1100 / picture.width)), Image.LANCZOS)
        if pictures and ImageChops.difference(picture, pictures[-1]).getbbox() is None:
            holds[-1] += 100
        else:
            pictures.append(picture)
            holds.append(100)
    holds[-1] += 3500
    pictures[0].save(OUT / f"{name}.webp", save_all=True, append_images=pictures[1:], duration=holds, loop=0, quality=66 if name != "app" else 76, method=6)
    pictures[-1].save(OUT / f"{name}-still.webp", quality=84, method=6)
    print(name, len(pictures), "pictures", round(sum(holds) / 1000, 1), "s", (OUT / f"{name}.webp").stat().st_size // 1024, "KB")
