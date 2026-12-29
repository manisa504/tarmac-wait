// Every frame is drawn from the time t alone, so the film is the same each time it is rendered.
import data from "/site/data.js";
import { line, two, ease, NIGHT, DAY, FONT } from "/site/draw.js";
const c = document.querySelector("#c"), g = c.getContext("2d", { alpha: false }), W = 1920, H = 1080;
const timing = await (await fetch("/video/out/timing.json")).json();
const live = await (await fetch("/reports/live.json")).json();
const S = Object.fromEntries(timing.scenes.map((s) => [s.id, s]));
const image = (src) => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => no(new Error(src)); i.src = src; });
const shots = Object.fromEntries(await Promise.all(["app", "phone"].map(async (n) => [n, await image(`/video/out/shots/${n}.png`)])));
await Promise.all([500, 650, 780].map((w) => document.fonts.load(`${w} 40px ${FONT}`)));
const cache = new Map();
async function clip(name, p) {
  const n = window.counts?.[name]; if (!n) return null;
  const k = Math.min(n, 1 + Math.floor(Math.max(0, p) * (n - 1))), src = `/video/out/frames/${name}/${String(k).padStart(4, "0")}.jpg`;
  if (!cache.has(src)) { if (cache.size > 4) cache.clear(); cache.set(src, await image(src)); }
  return cache.get(src);
}
const say = (text, x, y, size, { weight = 650, color = NIGHT.ink, align = "left", alpha = 1 } = {}) => { g.save(); g.globalAlpha = alpha; g.font = `${weight} ${size}px ${FONT}`; g.fillStyle = color; g.textAlign = align; g.textBaseline = "alphabetic"; g.fillText(text, x, y); g.restore(); };
const box = (x, y, w, h, r, color) => { g.fillStyle = color; g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); };
const picture = (i, x, y, w, alpha = 1) => { const h = w * i.height / i.width; g.save(); g.globalAlpha = alpha; g.shadowColor = "rgba(0,0,0,.5)"; g.shadowBlur = 60; box(x, y, w, h, 18, "#fff"); g.shadowBlur = 0; g.beginPath(); g.roundRect(x, y, w, h, 18); g.clip(); g.drawImage(i, x, y, w, h); g.restore(); };
// The time at which a spoken line starts, found by its first words.
const at = (words) => { const l = timing.captions.find((x) => x[2].startsWith(words)); if (!l) throw new Error(`no caption: ${words}`); return l[0]; };

const note = (x = 60, y = 78) => { g.font = `500 28px ${FONT}`; const text = "AI illustration, not Denver", w = g.measureText(text).width + 36; box(x, y - 34, w, 50, 10, "rgba(4,10,19,.6)"); say(text, x + 18, y, 28, { weight: 500 }); };
const footage = async (name, p) => { const f = await clip(name, p); if (f) g.drawImage(f, 0, 0, W, H); };
const paper = () => { g.fillStyle = "#f5f7fa"; g.fillRect(0, 0, W, H); };

const scene = {
  async snow(t, p) { await footage("snow", p); note(); },
  async line(t) {
    const k = 1.8; g.save(); g.scale(k, k); line(g, data, 1700 / k, 870 / k, 240 + (data.peak - 240) * ease(t / (S.line.seconds - 1.2)), { left: 110 / k, top: 40 / k }); g.restore();
  },
  async question(t, p) { await footage("window", p); note(); },
  async how(t) {
    const a = ease(t / .8), b = ease((t - 3.6) / .9);
    picture(shots.app, 110 - 50 * b, 110 + 40 * (1 - a), 1130, a); picture(shots.phone, 1370, 70 + 60 * (1 - b), 400, b);
  },
  async two(t, p, now) {
    const one = at("One took off"), other = at("The other went back"), short = at("The first estimates");
    paper(); say("United 2154 and United 1013, Denver, March 6, 2026", 160, 118, 46, { weight: 750, color: DAY.ink });
    const minute = 480 + 40 * ease((t - .2) / 2) + 130 * ease((now - one) / 1.8) + 70 * ease((now - other) / 1.8);
    two(g, data, 1600, 740, { now: minute, guess: ease((now - short) / .8), left: 160, top: 180, size: 29 });
  },
  async score(t, p, now) {
    const m = data.marks["120"], second = at("A simple queue rule"), short = at("For short waits"), x = 560, w = 960 / m.queue;
    paper(); say("Half of the estimates missed by this much or less", 160, 170, 62, { weight: 780, color: DAY.ink }); say("Flights that took off after waiting two hours, July 2025 to September 2026", 160, 228, 36, { weight: 500, color: DAY.soft });
    const bar = (y, name, v, k, color) => { say(name, 160, y + 72, 44, { color: DAY.ink, alpha: k }); if (k > 0) box(x, y, v * w * k, 116, 8, color); say(`${(v * k).toFixed(1)} min`, x + v * w * k + 24, y + 76, 52, { weight: 750, color: DAY.ink, alpha: k }); };
    bar(310, "This project", m.model, ease((now - S.score.voice - 2.2) / 1.4), DAY.edge); bar(480, "Queue rule", m.queue, ease((now - second) / 1.4), "#8a97a8");
    const s = ease((now - short) / .6), h = data.marks["30"]; if (s > 0) { g.save(); g.globalAlpha = s; box(160, 700, 1600, 150, 14, "#e6ecf4"); g.restore(); say("After a 30 minute wait", 204, 790, 42, { color: DAY.ink, alpha: s }); say(`This project ${h.model.toFixed(1)} min, queue rule ${h.queue.toFixed(1)} min`, 1716, 790, 42, { weight: 750, align: "right", color: DAY.ink, alpha: s }); }
  },
  async live(t, p, now) {
    const run = live.replays, swap = at("In one run"), ready = at("The new one"), x = 660, w = 1100, half = run.restart.messages_read_to_rebuild / run.restart.messages;
    say("The Denver day on Google Cloud", 160, 170, 62, { weight: 780 });
    const rows = [["Normal day", 1.2], [`${run.repeats.repeats_sent} sent twice`, 1.8], ["Service replaced", 2.4]];
    rows.forEach(([name, after], i) => {
      const y = 260 + i * 140, k = i < 2 ? ease((t - after + 1) / 2.6) : half * Math.min(1, Math.max(0, (now - S.live.start - after + 1) / (swap - S.live.start - after + 1))) + (1 - half) * Math.min(1, Math.max(0, (now - swap) / 3.4));
      say(name, 160, y + 50, 42, { weight: 600 }); box(x, y, w, 72, 8, "#15273d"); if (k > .004) box(x, y, w * k, 72, 8, NIGHT.fresh);
      say(`${run.clean.messages.toLocaleString("en-US")} messages`, x + 24, y + 49, 36, { color: "#0b1626", alpha: ease((k - .35) * 6) });
    });
    const c = ease((now - swap) / .6), X = x + w * half; g.save(); g.globalAlpha = c; g.fillStyle = NIGHT.long; g.fillRect(X - 3, 526, 6, 100); g.restore(); say("replaced here", X, 664, 34, { align: "center", color: NIGHT.long, alpha: c });
    const d = ease((now - ready) / .6), e = ease((now - ready - 2) / .6);
    if (d > 0) { g.save(); g.globalAlpha = d; box(160, 720, 1600, 160, 14, "#15273d"); g.restore(); say(`New service ready in ${Math.floor((Date.parse(run.restart.line_rebuilt) - Date.parse(run.restart.new_instance_started)) / 1000)} seconds`, 204, 814, 44, { color: NIGHT.late, alpha: d }); say(`${run.clean.expected.toLocaleString("en-US")} of ${run.clean.expected.toLocaleString("en-US")} estimates matched`, 1716, 814, 44, { align: "right", alpha: e }); }
  },
  async end(t, p) {
    await footage("takeoff", p); g.fillStyle = "rgba(6,14,26,.3)"; g.fillRect(0, 0, W, H); note();
    const a = ease(t / .9); say("Tarmac Wait", W / 2, 400, 140, { weight: 780, align: "center", alpha: a }); say("How much longer will a flight wait after it has left the gate?", W / 2, 486, 46, { weight: 500, align: "center", alpha: a });
  },
};
function caption(now) {
  const l = timing.captions.find((x, i) => now >= x[0] - .05 && now < Math.min(x[1] + .35, timing.captions[i + 1]?.[0] - .05 || 1e9)); if (!l) return;
  g.font = `650 42px ${FONT}`; const w = g.measureText(l[2]).width + 56; box(W / 2 - w / 2, 946, w, 76, 12, "rgba(4,10,19,.86)"); say(l[2], W / 2, 999, 42, { align: "center" });
}
window.seek = async (now) => {
  const list = timing.scenes, i = Math.max(0, list.findLastIndex((s) => now >= s.start)), s = list[i], t = now - s.start;
  g.globalAlpha = 1; g.fillStyle = "#0b1626"; g.fillRect(0, 0, W, H);
  await scene[s.id](t, t / s.seconds, now);
  const left = s.seconds - t, veil = Math.max(1 - ease(t / .35), i === list.length - 1 ? 1 - ease(left / .7) : 1 - ease(left / .3));
  if (veil > 0) { g.save(); g.globalAlpha = veil; g.fillStyle = "#060d17"; g.fillRect(0, 0, W, H); g.restore(); }
  caption(now);
};
window.frame = async (now) => { await window.seek(now); return c.toDataURL("image/jpeg", .94).slice(23); };
window.total = timing.total; window.ready = true;
