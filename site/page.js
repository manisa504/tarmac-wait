import data from "./data.js";
import { line, two, dots, FONT } from "./draw.js";

const $ = (s) => document.querySelector(s), $$ = (s) => [...document.querySelectorAll(s)];
const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
function fit(canvas) {
  const ratio = Math.min(2, devicePixelRatio || 1), w = canvas.clientWidth, h = canvas.clientHeight;
  if (canvas.width !== Math.round(w * ratio) || canvas.height !== Math.round(h * ratio)) { canvas.width = Math.round(w * ratio); canvas.height = Math.round(h * ratio); }
  const ctx = canvas.getContext("2d"); ctx.setTransform(ratio, 0, 0, ratio, 0, 0); ctx.clearRect(0, 0, w, h);
  return [ctx, w, h];
}
function run(ms, draw) {
  if (still) return draw(1);
  const start = performance.now(); let live = true;
  (function tick(now) { if (!live) return; const t = Math.min(1, Math.max(0, now - start) / ms); draw(t); if (t < 1) requestAnimationFrame(tick); })(start);
  return () => { live = false; };
}

// Opening: the morning in Denver, from 7:00 am to the largest line of the day
const sky = $("#line");
let minute = data.peak, stopLine = null;
const paintLine = () => { const [c, w, h] = fit(sky); line(c, data, w, h, minute); };
const morning = () => { stopLine?.(); stopLine = run(14000, (t) => { minute = 240 + (data.peak - 240) * (1 - (1 - t) ** 1.6); paintLine(); }); };
$("#again").addEventListener("click", morning);
if (still) $("#again").hidden = true;

// Two flights
const views = [{ now: 513, guess: 0 }, { now: 541, guess: 1 }, { now: 640, guess: 1 }, { now: 720, guess: 1 }], chart = $("#two");
let now = { now: 480, guess: 0 }, stop = null, step = -1;
const paintChart = () => { const [c, w, h] = fit(chart); two(c, data, w, h, { ...now, size: w < 480 ? 10.5 : 14 }); };
function go(i) {
  if (i === step) return;
  step = i; stop?.(); const from = { ...now }, to = views[i];
  $$(".step").forEach((s, k) => s.classList.toggle("on", k === i));
  stop = run(1100, (t) => { now = { now: from.now + (to.now - from.now) * t, guess: from.guess + (to.guess - from.guess) * t }; paintChart(); });
}

// One hundred waiting flights
const field = $("#dots"), names = { 30: "30 minutes", 60: "1 hour", 90: "90 minutes", 120: "2 hours" };
let count = 0, touched = false, stopDots = null;
const paintDots = () => { const [c, w, h] = fit(field); dots(c, w, h, count, { columns: w < 480 ? 10 : 20 }); };
const words = (m) => { const v = data.marks[m]; return [`Of 100 flights that had waited ${names[m]}, about ${Math.round(v.back * 100)} went back to the gate.`, `For those that took off, half of the model's estimates missed by ${v.model.toFixed(1)} minutes or less. The queue rule missed by ${v.queue.toFixed(1)} minutes.`]; };
function choose(m) {
  touched = true; stopDots?.(); const from = count, to = Math.round(data.marks[m].back * 100), text = words(m);
  $$("#marks button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.mark === m)));
  $("#dots-text").textContent = text.join(" "); field.setAttribute("aria-label", text[0]);
  stopDots = run(600, (t) => { count = from + (to - from) * t; paintDots(); });
}
$("#marks").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) choose(b.dataset.mark); });
$("#dots-text").textContent = words("120").join(" ");

// Diagram tabs
const tabs = $$('[role="tab"]');
function open(tab, focus) {
  for (const t of tabs) { const on = t === tab; t.setAttribute("aria-selected", String(on)); t.tabIndex = on ? 0 : -1; $(`#${t.getAttribute("aria-controls")}`).hidden = !on; }
  if (focus) tab.focus();
}
tabs.forEach((t, i) => {
  t.addEventListener("click", () => open(t));
  t.addEventListener("keydown", (e) => { const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (d) { e.preventDefault(); open(tabs[(i + d + tabs.length) % tabs.length], true); } });
});
const large = $("#large");
$$(".enlarge").forEach((b) => b.addEventListener("click", () => { const image = b.querySelector("img"); $("#large img").src = image.src; $("#large img").alt = image.alt; large.showModal(); }));
$("#close").addEventListener("click", () => large.close());

document.fonts.load(`500 14px ${FONT}`).finally(() => {
  morning();
  const watch = new IntersectionObserver((items) => items.forEach((i) => { if (i.isIntersecting) go(+i.target.dataset.step); }), { rootMargin: innerWidth <= 800 ? "-70% 0px -20% 0px" : "-40% 0px -40% 0px" });
  if (still) go(3); else { $$(".step").forEach((s) => watch.observe(s)); paintChart(); }
  const seen = new IntersectionObserver((items) => { if (items.some((i) => i.isIntersecting)) { if (!touched) choose("120"); seen.disconnect(); } }, { threshold: 0.3 });
  seen.observe(field); paintDots();
});
addEventListener("resize", () => { paintLine(); paintChart(); paintDots(); });
document.documentElement.dataset.ready = "yes";
