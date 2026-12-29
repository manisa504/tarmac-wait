// Renders video/film frame by frame and joins it with the voice and the music.
// Run after footage.py, narrate.py, music.py and shots.mjs:
//   node video/render.mjs             makes site/media/film.mp4, poster.jpg and captions.vtt
//   node video/render.mjs 5 20 35     saves only these seconds as pictures in video/out/looks
import { chromium } from "@playwright/test";
import { createServer } from "node:http";
import { execFileSync, spawn, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { extname, join, normalize } from "node:path";
const FPS = 30, root = new URL("..", import.meta.url).pathname, out = join(root, "video/out"), media = join(root, "site/media");
const timing = JSON.parse(readFileSync(join(out, "timing.json"))), length = Object.fromEntries(timing.scenes.map((s) => [s.id, s.seconds]));
const ffmpeg = (...a) => execFileSync("ffmpeg", ["-v", "error", "-y", ...a]);

const counts = {};
for (const [name, seconds] of [["snow", length.snow], ["window", length.question], ["takeoff", length.end]]) {
  const folder = join(out, "frames", name), source = join(out, `footage/${name}.mp4`);
  if (!existsSync(source)) continue;
  if (!existsSync(folder)) {
    mkdirSync(folder, { recursive: true });
    const stretch = Math.max(1, seconds / 5), smooth = stretch > 1.05 ? `,setpts=${stretch}*PTS,minterpolate=fps=${FPS}:mi_mode=mci:mc_mode=aobmc:vsbmc=1` : `,fps=${FPS}`;
    ffmpeg("-i", source, "-an", "-vf", `scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080${smooth}`, "-q:v", "2", join(folder, "%04d.jpg"));
  }
  counts[name] = readdirSync(folder).length;
}
const types = { ".html": "text/html", ".css": "text/css", ".json": "application/json", ".js": "text/javascript", ".png": "image/png", ".jpg": "image/jpeg", ".woff2": "font/woff2" };
const allowed = ["/video/film/", "/video/out/", "/site/", "/reports/live.json"];
const server = createServer((q, a) => {
  const path = normalize(decodeURIComponent(new URL(q.url, "http://x").pathname));
  if (!allowed.some((x) => path.startsWith(x)) || !existsSync(join(root, path))) return a.writeHead(404).end();
  a.writeHead(200, { "Content-Type": types[extname(path)] ?? "application/octet-stream" }).end(readFileSync(join(root, path)));
}).listen(0, "127.0.0.1");
await new Promise((r) => server.once("listening", r));
const browser = await chromium.launch({ channel: "chrome" }), page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
page.on("pageerror", (e) => { console.error(e); process.exit(1); });
await page.addInitScript((c) => { window.counts = c; }, counts);
await page.goto(`http://127.0.0.1:${server.address().port}/video/film/index.html`);
await page.waitForFunction(() => window.ready);
const frame = async (t) => Buffer.from(await page.evaluate((x) => window.frame(x), t), "base64");
const stills = process.argv.slice(2).map(Number);
if (stills.length) {
  mkdirSync(join(out, "looks"), { recursive: true });
  for (const t of stills) writeFileSync(join(out, `looks/${String(t).padStart(5, "0")}.jpg`), await frame(t));
} else {
  const silent = join(out, "silent.mp4"), n = Math.round(timing.total * FPS);
  const enc = spawn("ffmpeg", ["-v", "error", "-y", "-f", "image2pipe", "-framerate", String(FPS), "-c:v", "mjpeg", "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-pix_fmt", "yuv420p", silent], { stdio: ["pipe", "inherit", "inherit"] });
  for (let i = 0; i < n; i++) { if (!enc.stdin.write(await frame(i / FPS))) await new Promise((r) => enc.stdin.once("drain", r)); if (i % 300 === 0) console.log(`${i} of ${n}`); }
  enc.stdin.end(); await new Promise((r) => enc.once("close", r));
  const S = timing.scenes, k = S.length;
  const graph = S.map((s, i) => `[${i}]aresample=48000,adelay=${Math.round(s.voice * 1000)}:all=1[v${i}]`).join(";") + `;${S.map((_, i) => `[v${i}]`).join("")}amix=${k}:normalize=0,apad=whole_dur=${timing.total},pan=stereo|c0=c0|c1=c0,asplit[voice][key];[${k}]aresample=48000,volume=0.22[m];[m][key]sidechaincompress=threshold=0.03:ratio=5:attack=60:release=500[bed];[voice][bed]amix=2:normalize=0,atrim=0:${timing.total}[a]`;
  const mix = join(out, "mix.wav");
  ffmpeg(...S.flatMap((s) => ["-i", join(out, `voice-${s.id}.mp3`)]), "-i", join(out, "music.wav"), "-filter_complex", graph, "-map", "[a]", mix);
  const probe = spawnSync("ffmpeg", ["-hide_banner", "-i", mix, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"]).stderr.toString(), m = JSON.parse(probe.slice(probe.lastIndexOf("{"), probe.lastIndexOf("}") + 1));
  mkdirSync(media, { recursive: true });
  ffmpeg("-i", silent, "-i", mix, "-c:v", "copy", "-af", `loudnorm=I=-16:TP=-1.5:LRA=11:measured_I=${m.input_i}:measured_TP=${m.input_tp}:measured_LRA=${m.input_lra}:measured_thresh=${m.input_thresh}:offset=${m.target_offset}:linear=true`, "-ar", "48000", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", join(media, "film.mp4"));
  const poster = join(out, "poster.jpg"); writeFileSync(poster, await frame(S[1].start + S[1].seconds - 0.4)); ffmpeg("-i", poster, "-vf", "crop=1920:920:0:0,pad=1920:1080:0:80:0x0b1626", "-q:v", "3", join(media, "poster.jpg"));
  const clock = (x) => { const z = Math.round(x * 1000); return `${String(Math.floor(z / 60000)).padStart(2, "0")}:${String(Math.floor(z / 1000) % 60).padStart(2, "0")}.${String(z % 1000).padStart(3, "0")}`; };
  writeFileSync(join(media, "captions.vtt"), `WEBVTT\n\n${timing.captions.map(([a, b, x]) => `${clock(a)} --> ${clock(b)}\n${x}`).join("\n\n")}\n`);
}
await browser.close(); server.close();
