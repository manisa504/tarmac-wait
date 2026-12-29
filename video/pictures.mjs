// Makes the moving pictures of the README in docs/readme. Needs web/data and site/data.js. Run: node video/pictures.mjs
import { chromium } from "@playwright/test";
import { execFileSync, spawn } from "node:child_process";
import { mkdirSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
const root = new URL("..", import.meta.url).pathname, out = join(root, "video/out/readme");
const server = spawn("python3", ["-m", "http.server", "8789", "--bind", "127.0.0.1", "--directory", root], { stdio: "ignore" });
await new Promise((r) => setTimeout(r, 900));
const browser = await chromium.launch({ channel: "chrome" }), page = await browser.newPage();
const folder = (name) => { const f = join(out, name); rmSync(f, { recursive: true, force: true }); mkdirSync(f, { recursive: true }); return f; };
await page.goto("http://127.0.0.1:8789/video/pictures.html"); await page.waitForFunction(() => window.ready);
for (const [name, frames] of [["hero", 120], ["two", 80], ["dots", 72]]) {
  const f = folder(name);
  for (let i = 0; i <= frames; i++) writeFileSync(join(f, `${String(i).padStart(4, "0")}.png`), Buffer.from(await page.evaluate(([a, b]) => window.scene(a, b), [name, i / frames]), "base64"));
}
const f = folder("app"), app = await browser.newPage({ viewport: { width: 1100, height: 700 }, colorScheme: "light" }); let k = 0;
const snap = async (times = 1) => { const b = await app.screenshot(); for (let i = 0; i < times; i++) writeFileSync(join(f, `${String(k++).padStart(4, "0")}.png`), b); };
const minute = (m) => app.locator("#minute").evaluate((e, v) => { e.value = v; e.dispatchEvent(new Event("input")); }, m);
await app.goto("http://127.0.0.1:8789/web/#/day/DEN-2026-03-06"); await app.waitForTimeout(1000); await minute(300); await app.evaluate(() => scrollTo(0, 330)); await snap(5);
for (let m = 305; m <= 541; m += 6) { await minute(m); await snap(); }
await minute(541); await snap(8);
for (let i = 1; i <= 12; i++) { await app.evaluate((y) => scrollTo({ top: y, behavior: "instant" }), 330 + 380 * (i / 12) ** 2 * (3 - 2 * i / 12)); await snap(); }
await snap(6); await app.getByRole("button", { name: "Show what happened" }).evaluate((e) => e.click()); await app.waitForTimeout(200); await snap(10);
await browser.close(); server.kill();
execFileSync("python3", [join(root, "video/readme_pack.py")], { stdio: "inherit" });
