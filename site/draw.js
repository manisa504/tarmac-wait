// Drawing code that the story page and the README pictures share. Every shape comes from site/data.js.
export const NIGHT = { fresh: "#8fb4de", late: "#e9b44c", long: "#ff7d45", ink: "#eef3f9", soft: "#9fb2c8", grid: "rgba(159,178,200,.24)" };
export const DAY = { ink: "#17202b", soft: "#566272", area: "#dbe8f7", edge: "#1560b8", taxi: "#7ba7dc", back: "#c8430f", guess: "#e9b44c", off: "#1560b8", grid: "#e1e7ee" };
export const FONT = '"Schibsted Grotesk Variable", "Avenir Next", "Segoe UI", sans-serif';
const clamp = (x) => Math.max(0, Math.min(1, x));
export const ease = (x) => { x = clamp(x); return x * x * (3 - 2 * x); };
export const clock = (m) => { const t = (Math.floor(m) + 180) % 1440, h = Math.floor(t / 60); return `${h % 12 || 12}:${String(t % 60).padStart(2, "0")} ${h < 12 ? "am" : "pm"}`; };

/** The line at minute t. A dot moves right while its flight waits, rises at takeoff and falls when the flight returns to the gate. */
export function line(ctx, data, w, h, t, { left = 0, top = 0 } = {}) {
  const s = Math.max(11, Math.min(17, w / 42)), L = left + s, W = w - 2 * s, head = s * 5.2, foot = s * 2.4, H = h - head - foot, r = Math.max(3, Math.min(8, w / 92));
  const X = (m) => L + (m / 185) * W;
  ctx.save(); ctx.textBaseline = "middle";
  for (const [m, name] of [[0, "gate"], [30, w < 480 ? "30" : "30 min"], [60, "1 hour"], [120, "2 hours"], [180, "3 hours"]]) {
    ctx.strokeStyle = NIGHT.grid; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(X(m), top + head); ctx.lineTo(X(m), top + head + H); ctx.stroke();
    ctx.fillStyle = NIGHT.soft; ctx.font = `500 ${s}px ${FONT}`; ctx.textAlign = m === 0 ? "left" : m === 180 ? "right" : "center"; ctx.fillText(name, X(m), top + head + H + s * 1.3);
  }
  let n = 0;
  data.flights.forEach(([out, end, how], i) => {
    if (out > t || end + 14 < t) return;
    const wait = Math.min(t, end) - out, gone = ease((t - end) / 14), lane = ((i * 0.61803398875) % 1) * 0.86 + 0.07;
    if (t < end) n++;
    ctx.globalAlpha = Math.min(1, (t - out + 1) / 3) * (1 - gone);
    ctx.fillStyle = how === 2 && t >= end ? NIGHT.long : wait >= 120 ? NIGHT.long : wait >= 30 ? NIGHT.late : NIGHT.fresh;
    ctx.beginPath(); ctx.arc(X(wait) + (how === 1 ? gone * W * 0.1 : -gone * W * 0.04), top + head + H * lane + (how === 1 ? -gone * H * 0.34 : gone * H * 0.22), r, 0, 7); ctx.fill();
  });
  ctx.globalAlpha = 1; ctx.textAlign = "left"; ctx.fillStyle = NIGHT.ink; ctx.font = `750 ${s * 2.5}px ${FONT}`; ctx.fillText(clock(t), L, top + s * 1.5);
  ctx.fillStyle = NIGHT.soft; ctx.font = `500 ${s * 1.1}px ${FONT}`; ctx.fillText(`${n} flights between the gate and the runway`, L, top + s * 3.7);
  ctx.restore();
}

/** The two United flights above the size of the line, from 11:00 am to 3:00 pm. guess fades in the first estimate. */
export function two(ctx, data, w, h, { now = 720, guess = 1, left = 0, top = 0, size = 14 } = {}) {
  const A = 480, B = 720, s = size, L = left + s * 0.5, W = w - s, X = (m) => L + ((m - A) / (B - A)) * W, row = Math.min(s * 8.2, h * 0.31), base = top + h - s * 2, tall = h - row * 2 - s * 5.2;
  ctx.save(); ctx.textBaseline = "middle"; ctx.font = `500 ${s}px ${FONT}`;
  for (let m = A; m <= B; m += 60) { ctx.strokeStyle = DAY.grid; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(X(m), top); ctx.lineTo(X(m), base); ctx.stroke(); ctx.fillStyle = DAY.soft; ctx.textAlign = m === A ? "left" : m === B ? "right" : "center"; ctx.fillText(clock(m).replace(":00", ""), X(m), base + s * 1.2); }
  data.two.forEach((f, i) => {
    const y = top + row * i + s * 0.9, bar = y + s * 1.3, thick = s * 1.1, stop = Math.min(now, f.end), done = now >= f.end;
    ctx.textAlign = "left"; ctx.fillStyle = DAY.ink; ctx.font = `700 ${s}px ${FONT}`; ctx.fillText(f.name.replace("LAX", "Los Angeles").replace("BUR", "Burbank"), L, y);
    if (stop > f.out) { ctx.fillStyle = DAY.taxi; ctx.beginPath(); ctx.roundRect(X(f.out), bar, X(stop) - X(f.out), thick, 4); ctx.fill(); }
    if (done) { ctx.fillStyle = f.how === 1 ? DAY.off : DAY.back; ctx.beginPath(); ctx.arc(X(f.end), bar + thick / 2, s * 0.62, 0, 7); ctx.fill(); ctx.font = `700 ${s}px ${FONT}`; ctx.textAlign = "right"; ctx.fillText(f.how === 1 ? `took off ${clock(f.end)}` : `back at the gate ${clock(f.end)}`, Math.min(X(f.end) + s * 4, L + W), y); }
    if (guess > 0) {
      const g = bar + thick + s * 0.5; ctx.globalAlpha = guess; ctx.fillStyle = DAY.guess; ctx.beginPath(); ctx.roundRect(X(f.half), g, X(f.most) - X(f.half), s * 0.5, 3); ctx.fill();
      ctx.fillStyle = DAY.soft; ctx.font = `500 ${s * 0.92}px ${FONT}`; ctx.textAlign = "center"; ctx.fillText(`estimate from ${clock(f.out + 30)}: ${clock(f.half).replace(" pm", "")} to ${clock(f.most)}`, Math.max(L + s * 10, Math.min(L + W - s * 10, X((f.half + f.most) / 2))), g + s * 1.45); ctx.globalAlpha = 1;
    }
  });
  const y = (v) => base - (v / 100) * tall; ctx.beginPath(); ctx.moveTo(X(A), base);
  const end = Math.max(A, Math.min(B, now)); for (let m = A; m <= end; m++) ctx.lineTo(X(m), y(data.waiting[Math.floor(m)]));
  ctx.lineTo(X(end), base); ctx.closePath(); ctx.fillStyle = DAY.area; ctx.fill();
  ctx.beginPath(); for (let m = A; m <= end; m++) ctx.lineTo(X(m), y(data.waiting[Math.floor(m)])); ctx.strokeStyle = DAY.edge; ctx.lineWidth = 2; ctx.stroke();
  ctx.fillStyle = DAY.soft; ctx.textAlign = "left"; ctx.font = `500 ${s}px ${FONT}`; ctx.fillText("All flights in the line at that minute", L, y(100) - s * 1.9);
  if (now >= data.peak) { ctx.fillStyle = DAY.edge; ctx.beginPath(); ctx.arc(X(data.peak), y(data.waiting[data.peak]), s * 0.36, 0, 7); ctx.fill(); ctx.font = `700 ${s}px ${FONT}`; ctx.fillText(`${data.waiting[data.peak]}`, X(data.peak) + s * 0.7, y(data.waiting[data.peak]) - s * 0.55); }
  ctx.restore();
}

/** 100 flights that still wait. The first count of them are filled: they went back to the gate. */
export function dots(ctx, w, h, count, { left = 0, top = 0, columns = 20 } = {}) {
  const k = Math.min(w / columns, h / (100 / columns)), r = k * 0.34;
  ctx.save();
  for (let i = 0; i < 100; i++) { const on = clamp(count - i); ctx.beginPath(); ctx.arc(left + (i % columns + 0.5) * k, top + (Math.floor(i / columns) + 0.5) * k, r, 0, 7); ctx.fillStyle = "#c4d6ec"; ctx.fill(); if (on > 0) { ctx.globalAlpha = on; ctx.fillStyle = DAY.back; ctx.fill(); ctx.globalAlpha = 1; } }
  ctx.restore();
}
