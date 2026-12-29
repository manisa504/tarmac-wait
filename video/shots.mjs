// Takes the pictures of the app for the story page and the README. Needs web/data. Run: node video/shots.mjs
import { chromium } from "@playwright/test";
import { execFileSync, spawn } from "node:child_process";
import { mkdirSync } from "node:fs";
const root = new URL("..", import.meta.url).pathname, out = `${root}video/out/shots`;
mkdirSync(out, { recursive: true });
const server = spawn("python3", ["-m", "http.server", "8786", "--bind", "127.0.0.1", "--directory", `${root}web`], { stdio: "ignore" });
await new Promise((r) => setTimeout(r, 900));
const browser = await chromium.launch({ channel: "chrome" });
const shot = async (name, hash, width, height, { minute, scroll = 0, truth = false } = {}) => {
  const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: 2, colorScheme: "light" });
  await page.goto(`http://127.0.0.1:8786/#${hash}`); await page.waitForTimeout(1000);
  if (minute) await page.locator("#minute").fill(String(minute));
  if (truth) await page.getByRole("button", { name: "Show what happened" }).click();
  await page.evaluate((y) => { document.activeElement.blur(); scrollTo(0, y); }, scroll); await page.waitForTimeout(300);
  await page.screenshot({ path: `${out}/${name}.png` }); await page.close();
};
await shot("app", "/day/DEN-2026-03-06", 1200, 800, { minute: 541, scroll: 372 });
await shot("phone", "/day/DEN-2026-03-06", 390, 800, { minute: 541, scroll: 1024, truth: true });
await shot("record", "/record", 1200, 800);
await browser.close(); server.kill();
execFileSync("python3", ["-c", `
from PIL import Image
for n, w in (("app", 1200), ("phone", 390), ("record", 1200)):
    i = Image.open("${out}/" + n + ".png").convert("RGB"); i.resize((w, i.height * w // i.width)).save("${root}site/media/" + n + ".webp", quality=88, method=6)`]);
