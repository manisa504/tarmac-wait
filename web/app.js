// Tarmac Wait. Replays saved days. All text is set with textContent, never as HTML.
const main = document.querySelector("#main"), cache = new Map();
const load = (path) => {
  if (!cache.has(path)) cache.set(path, fetch(`data/${path}`).then((r) => { if (!r.ok) throw new Error(path); return r.json(); }));
  return cache.get(path);
};
const pct = (x, d = 0) => `${(x * 100).toFixed(d)}%`, num = (x) => x.toLocaleString("en-US"), some = (n, one, many = `${one}s`) => `${num(n)} ${n === 1 ? one : many}`;
const nice = (d) => new Date(`${d}T12:00:00`).toLocaleDateString("en-US", { weekday: "long", month: "long", day: "numeric", year: "numeric" });
const DAY0 = 180; // a replay day runs from 03:00 to 03:00
const clock = (m) => { const t = (m + DAY0 + 2880) % 1440, h = Math.floor(t / 60); return `${h % 12 || 12}:${String(t % 60).padStart(2, "0")} ${h < 12 ? "am" : "pm"}`; };
const CITY = { ATL: "Atlanta", AUS: "Austin", BNA: "Nashville", BOS: "Boston", BWI: "Baltimore", CLT: "Charlotte", DAL: "Dallas Love Field", DCA: "Washington National", DEN: "Denver", DFW: "Dallas Fort Worth", DTW: "Detroit", EWR: "Newark", FLL: "Fort Lauderdale", IAH: "Houston Intercontinental", JFK: "New York JFK", LAS: "Las Vegas", LAX: "Los Angeles", LGA: "New York LaGuardia", MCO: "Orlando", MDW: "Chicago Midway", MIA: "Miami", MSP: "Minneapolis", ORD: "Chicago O'Hare", PHL: "Philadelphia", PHX: "Phoenix", SAN: "San Diego", SEA: "Seattle", SFO: "San Francisco", SLC: "Salt Lake City", TPA: "Tampa" };
let timer = null;

function el(tag, attrs = {}, ...children) {
  const svg = ["svg", "path", "line", "rect", "text", "circle", "g", "title"].includes(tag);
  const node = svg ? document.createElementNS("http://www.w3.org/2000/svg", tag) : document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else if (v !== null && v !== undefined && v !== false) node.setAttribute(k, v === true ? "" : v);
  }
  node.append(...children.flat().filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}
function table(caption, heads, rows) {
  return el("div", { class: "scroll", tabindex: "0", role: "region", "aria-label": caption }, el("table", {}, el("caption", {}, caption),
    el("thead", {}, el("tr", {}, heads.map((h, i) => el("th", { scope: "col", class: i ? "n" : null }, h)))),
    el("tbody", {}, rows.map((r) => el("tr", {}, r.map((c, i) => el(i ? "td" : "th", { class: i ? "n" : null, scope: i ? null : "row" }, c)))))));
}

// Every waiting flight as one dot, placed by its minutes off the gate and stacked in steps of five minutes.
function lineChart(waiting, t) {
  const small = innerWidth < 620, W = small ? 400 : 960, L = 8, step = (W - 2 * L) / 36, stacks = new Map();
  waiting.forEach((f) => { const b = Math.min(35, Math.floor((t - f.out) / 5)); stacks.set(b, [...(stacks.get(b) ?? []), f]); });
  const tall = Math.max(4, ...[...stacks.values()].map((s) => s.length)), r = Math.min(10, step / 2 - (small ? 0.6 : 1.5), 150 / tall / 2), H = Math.max(80, tall * r * 2.1 + 34);
  const label = `${some(waiting.length, "flight")} in the line at ${clock(t)}. ${some(waiting.filter((f) => t - f.out >= 30).length, "flight has", "flights have")} been off the gate for 30 minutes or more.`;
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": label });
  svg.append(el("line", { class: "grid", x1: L, x2: W - L, y1: H - 24, y2: H - 24 }));
  for (let m = 0; m <= 180; m += small ? 60 : 30) svg.append(el("text", { x: L + (m / 5) * step, y: H - 6, "text-anchor": m === 0 ? "start" : m === 180 ? "end" : "middle", "font-size": 13 }, m === 180 ? "3 hours" : `${m} min`));
  for (const [b, s] of stacks) s.sort((x, y) => x.out - y.out).forEach((f, i) => svg.append(el("circle", { class: t - f.out >= 30 ? "late" : "early", cx: L + (b + 0.5) * step, cy: H - 26 - r - i * r * 2.1, r }, el("title", {}, `${f.name}, ${t - f.out} minutes`))));
  return el("figure", { class: "chart dots" }, el("figcaption", {}, "Flights in the line, by minutes since they left the gate"),
    el("div", { class: "legend" }, el("span", {}, el("i", { class: "key", style: null }), "under 30 minutes"), el("span", {}, el("i", { class: "key late" }), "30 minutes or more, with an estimate")), svg);
}

const flightsOf = (day, airlines) => day.flights.map(([a, n, dest, sched, out, end, how, guesses]) => ({ name: `${airlines[a] ?? a} ${n}`, dest, sched, out, end, how, guesses }));
const inLine = (f, t) => f.out <= t && (f.end === null ? t - f.out <= 300 : f.end > t);

function card(f, t, truth) {
  const g = f.guesses.filter((x) => x[0] <= t).at(-1);
  if (!g) return null;
  const [at, half, most, , p30, , ahead, off30] = g;
  const end = f.how === 1 ? `It took off at ${clock(f.end)}, ${f.end - f.out} minutes after it left the gate.` : f.how === 2 ? `It went back to the gate at ${clock(f.end)}, after ${f.end - f.out} minutes.` : "The source does not say when this attempt ended.";
  return el("li", {}, el("div", {}, el("b", {}, `${f.name} to ${f.dest}`), el("span", {}, `${t - f.out} minutes off the gate`)),
    el("div", {}, el("b", {}, half === null ? "Over 2 hours" : clock(at + half)), el("span", {}, half !== null && at + half < t ? "half had taken off by then" : "half take off by then")),
    el("div", {}, el("b", {}, most === null ? "Over 2 hours" : clock(at + most)), el("span", {}, most !== null && at + most < t ? "8 of 10 had taken off by then" : "8 of 10 take off by then")),
    el("div", {}, el("b", {}, `${p30}%`), el("span", {}, `take off by ${clock(at + 30)}`)),
    el("p", { class: "fact muted" }, `Estimate from ${clock(at)}. ${some(ahead, "flight")} that left the gate earlier ${ahead === 1 ? "was" : "were"} still waiting, and ${some(off30, "flight")} took off in the 30 minutes before.`),
    truth ? el("p", { class: "truth" }, end) : null);
}

async function replay(index, arg) {
  const entry = index.days.find((d) => `${d.airport}-${d.date}` === arg) ?? index.days.filter((d) => d.kind === "worst").sort((a, b) => b.over_45 - a.over_45)[0];
  const day = await load(`${entry.airport}-${entry.date}.json`), flights = flightsOf(day, index.airlines), late = (t) => flights.filter((f) => inLine(f, t) && t - f.out >= 30).length;
  let t = 0, best = -1;
  for (let m = 60; m < 1440; m += 5) { const n = late(m); if (n > best) { best = n; t = m; } }
  let truth = false, all = false;
  const last = Math.max(1440, ...flights.filter((f) => f.end !== null).map((f) => f.end));
  const go = (e) => { location.hash = `#/day/${e.airport}-${e.date}`; };
  const airport = el("select", { onchange: (e) => go(index.days.find((d) => d.airport === e.target.value && d.kind === entry.kind)) }, Object.keys(CITY).filter((a) => index.days.some((d) => d.airport === a)).sort((a, b) => CITY[a].localeCompare(CITY[b])).map((a) => el("option", { value: a, selected: a === entry.airport }, `${CITY[a]} (${a})`)));
  const date = el("select", { onchange: (e) => go(index.days.find((d) => d.airport === entry.airport && d.kind === e.target.value)) }, index.days.filter((d) => d.airport === entry.airport).map((d) => el("option", { value: d.kind, selected: d === entry }, `${d.kind === "worst" ? "Worst day" : "Typical day"}: ${nice(d.date).split(", ").slice(1).join(", ")}`)));
  const out = el("output", { for: "minute" }), range = el("input", { id: "minute", type: "range", min: 0, max: last, step: 1, value: t, "aria-label": "Time of day", oninput: (e) => { t = +e.target.value; draw(); } });
  const play = el("button", { type: "button", class: "primary", onclick: () => { if (timer) stop(); else { play.textContent = "Pause"; timer = setInterval(() => { if (t >= last) return stop(); t += 1; range.value = t; draw(); }, 220); } } }, "Play");
  const stop = () => { clearInterval(timer); timer = null; play.textContent = "Play"; };
  const line = el("p"), chart = el("div"), list = el("ul", { class: "flights" }), heading = el("h2"), more = el("button", { type: "button", onclick: () => { all = !all; draw(); } });
  const show = el("button", { type: "button", "aria-pressed": "false", onclick: () => { truth = !truth; show.setAttribute("aria-pressed", String(truth)); show.textContent = truth ? "Hide what happened" : "Show what happened"; draw(); } }, "Show what happened");
  const draw = () => {
    const waiting = flights.filter((f) => inLine(f, t)), old = waiting.filter((f) => t - f.out >= 30).sort((a, b) => a.out - b.out), w = day.weather.filter((x) => x[0] <= t - 10).at(-1);
    const gone = flights.filter((f) => f.how === 1 && f.end > t - 30 && f.end <= t).length, sky = w ? [w[1].includes("T") && "thunderstorm", w[1].includes("S") && "snow", w[1].includes("I") && "freezing rain or fog", w[1].includes("R") && "rain"].filter(Boolean) : [];
    out.textContent = clock(t); range.setAttribute("aria-valuetext", clock(t));
    line.textContent = `${some(waiting.length, "flight")} in the line. ${some(gone, "takeoff")} in the last 30 minutes.${sky.length ? ` The airport reported ${sky.join(" and ")}.` : ""}`;
    chart.replaceChildren(lineChart(waiting, t));
    heading.textContent = old.length ? `${some(old.length, "flight has", "flights have")} waited 30 minutes or more` : "No flight has waited 30 minutes at this time";
    const cards = old.map((f) => card(f, t, truth)).filter(Boolean);
    list.replaceChildren(...(all ? cards : cards.slice(0, 8)));
    more.hidden = cards.length <= 8; more.textContent = all ? "Show the 8 longest waits" : `Show all ${cards.length} flights`;
  };
  draw();
  return [
    el("h1", {}, "How much longer will this flight wait for takeoff?"),
    el("p", { class: "lead" }, "Pick a past day and move the clock. For each flight that has been off the gate for 30 minutes, the page estimates the takeoff time from what was known at that minute."),
    el("div", { class: "filters" }, el("label", {}, "Airport", airport), el("label", {}, "Day", date)),
    el("p", { class: "muted" }, `${nice(entry.date)}. ${num(entry.departures)} departures. ${some(entry.over_45, "flight")} spent more than 45 minutes between the gate and the runway, and ${some(entry.back, "flight")} went back to the gate. The longest took ${entry.longest} minutes.`),
    el("div", { class: "clock" }, out, range, play, line), el("div", { class: "panel" }, chart),
    heading, el("div", { class: "filters" }, show), list, more,
  ];
}

function bars({ caption, rows, percent }) {
  const W = 640, row = 30, L = 118, H = rows.length * row + 6, top = Math.max(...rows.map((r) => r[1])), svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": `${caption}. ${rows.map((r) => `${r[0]}: ${percent ? pct(r[1]) : r[1]}`).join(", ")}` });
  rows.forEach(([name, v], i) => svg.append(el("text", { x: L - 10, y: i * row + 20, "text-anchor": "end" }, name), el("rect", { x: L, y: i * row + 6, width: Math.max(2, (v / top) * (W - L - 60)), height: 20, rx: 3, fill: "var(--series-1)" }), el("text", { x: L + (v / top) * (W - L - 60) + 8, y: i * row + 20 }, percent ? pct(v) : String(v))));
  return el("figure", { class: "chart bars" }, el("figcaption", {}, caption), svg);
}

async function record(index) {
  const r = index.results.test, m = r.methods.model, q = r.methods.queue_rule, a = r.methods.airport_record, better = -r.change_against_queue_rule, marks = Object.entries(r.groups).filter(([k]) => k.startsWith("mark")).map(([k, v]) => [+k.slice(5), v]);
  const airports = Object.entries(r.groups).filter(([k]) => k.startsWith("airport")).map(([k, v]) => [k.slice(8), v]).sort((x, y) => y[1].cases - x[1].cases), change = (v) => { const d = v.model.brier / v.queue_rule.brier - 1; return `${pct(Math.abs(d), 1)} ${d <= 0 ? "lower" : "higher"}`; };
  const two = marks.find(([k]) => k === 120)[1], o = index.results.october;
  return [
    el("h1", {}, "How good are the estimates?"),
    el("p", { class: "lead" }, `The test used ${num(r.attempts)} waiting flights from ${nice(r.first_date).split(", ").slice(1).join(", ")} to ${nice(r.last_date).split(", ").slice(1).join(", ")}. The model had not seen this period, and the test ran once.`),
    el("ul", { class: "big" },
      el("li", {}, el("strong", {}, `${m.middle_miss_minutes.toFixed(1)} minutes`), `Half of the takeoff estimates missed by this much or less. The queue rule missed by ${q.middle_miss_minutes.toFixed(1)} minutes.`),
      el("li", {}, el("strong", {}, `${pct(better, 1)} lower error`), "This compares the model with a simple queue rule. The error covers takeoff within 15, 30 and 60 minutes."),
      el("li", {}, el("strong", {}, pct(two.back_share)), "This share of the flights still waiting at two hours went back to the gate.")),
    el("p", {}, `The queue rule divides the flights ahead by the takeoffs in the last 30 minutes and corrects the result with past data. The project needed an improvement of at least 5% over it, and this rule was written down before the test. ${r.passed ? "The model passed." : "The model did not pass."} The 95% interval of the improvement runs from ${pct(-r.change_interval[1], 1)} to ${pct(-r.change_interval[0], 1)}.`),
    table("The three methods on the test period", ["Method", "Error score", "Middle miss", "Average miss"], [["This project", m], ["Queue rule", q], ["Airport's past record", a]].map(([n, x]) => [n, x.brier.toFixed(4), `${x.middle_miss_minutes.toFixed(1)} min`, `${x.mean_miss_minutes.toFixed(1)} min`])),
    el("p", { class: "muted" }, "The error score is the Brier score. Zero is perfect, and lower is better. The two columns in minutes count only flights that took off."),
    o ? el("p", {}, `October 2026 was kept apart as a final month. The model's error there was ${change({ model: o.methods.model, queue_rule: o.methods.queue_rule })} than the queue rule's.`) : null,
    el("h2", {}, "The longer the wait, the more flights go back"),
    el("div", { class: "panel" }, bars({ caption: "Share of waiting flights that ended at the gate, by minutes already waited", percent: true, rows: marks.map(([k, v]) => [`${k} minutes`, v.back_share]) })),
    el("h2", {}, "Results by minutes already waited"),
    table("Error of the model against the queue rule, by minutes waited", ["Already waited", "Cases", "Model's error", "Middle miss, model", "Middle miss, queue rule"], marks.map(([k, v]) => [`${k} minutes`, num(v.cases), change(v), `${v.model.middle_miss_minutes.toFixed(1)} min`, `${v.queue_rule.middle_miss_minutes.toFixed(1)} min`])),
    el("p", { class: "muted" }, "In minutes, the two methods are about equal for waits under an hour. The model helps more after that. At 165 minutes it is slightly worse than the queue rule."),
    el("h2", {}, "Results by airport"),
    table("Error of the model against the queue rule, by airport", ["Airport", "Cases", "Model's error", "Middle miss, model", "Middle miss, queue rule"], airports.map(([k, v]) => [`${CITY[k]} (${k})`, num(v.cases), change(v), `${v.model.middle_miss_minutes.toFixed(1)} min`, `${v.queue_rule.middle_miss_minutes.toFixed(1)} min`])),
  ];
}

async function method(index) {
  const r = index.results.test, steps = [
    ["Rebuild the line.", "The public record gives the minute when each flight left the gate and the minute when it took off. From these times, the project knows which flights were waiting at each minute."],
    ["Keep the flights that came back.", "Some flights return to the gate. The record says how long they were away, so they stay in the line and in the test."],
    ["Describe the situation.", "At 30 minutes, and then every 15 minutes, code collects facts such as the flights ahead, the recent takeoffs and landings, the flight's own progress and the last weather report."],
    ["Estimate the wait.", "Tree models give the chance of takeoff within nine time spans, from 5 minutes to 2 hours. The page reads the two takeoff times from these chances."],
    ["Check for hindsight.", "A second program replays the day event by event and never sees a later event. It must produce the same facts as the first program."]];
  return [
    el("h1", {}, "How the estimates are made"),
    el("ol", {}, steps.map(([a, b]) => el("li", {}, el("p", {}, el("b", {}, a), ` ${b}`)))),
    el("h2", {}, "How to read an estimate"),
    el("p", {}, `"Half take off by then" describes many flights in the same situation. In the test, ${pct(r.methods.model.off_by_half_mark)} took off by the first time and ${pct(r.methods.model.off_by_most_mark)} by the second. A return to the gate counts as no takeoff.`),
    el("h2", {}, "How the days were chosen"),
    el("p", {}, "A fixed rule chose two days per airport from the test period. One is the day with the most long waits. The other is in the middle of the same ranking."),
    el("h2", {}, "What this cannot tell you"),
    el("ul", {}, ["It gives no advice to turn back. No test shows that turning back gets people to their destination sooner.", "The record holds no cargo flights, private flights, foreign airlines or small airlines, so the real line is longer.", "It does not see runway changes, deicing or air traffic control programs.", "It does not know why a flight waits.", "The public record arrives weeks later. A live version would need the same events as they happen."].map((x) => el("li", {}, el("p", {}, x)))),
  ];
}

async function show() {
  if (timer) { clearInterval(timer); timer = null; }
  const [, page = "", arg] = location.hash.split("/");
  try {
    const index = await load("index.json"), view = await (page === "record" ? record(index) : page === "method" ? method(index) : replay(index, decodeURIComponent(arg ?? "")));
    main.replaceChildren(...view.filter(Boolean));
    document.title = `${main.querySelector("h1").textContent} | Tarmac Wait`;
  } catch (error) {
    console.error(error);
    main.replaceChildren(el("h1", {}, "The replay could not be loaded"), el("p", {}, "Check your connection and reload the page."));
  }
  const now = page === "record" || page === "method" ? `#/${page}` : "#/";
  document.querySelectorAll("nav a").forEach((a) => (a.getAttribute("href") === now ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current")));
}
window.addEventListener("hashchange", async (e) => { const same = e.oldURL.includes("#/day/") || !e.oldURL.includes("#/") || e.oldURL.endsWith("#/"); await show(); if (!(same && location.hash.startsWith("#/day/"))) { window.scrollTo(0, 0); main.focus({ preventScroll: true }); } });
show();
