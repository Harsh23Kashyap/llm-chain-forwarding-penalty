import "./base.css";
import "./style.css";
import { loadData, type Order, type Signed, type StudyData } from "./data";
import { readPrefs, writePrefs } from "./prefs";
import { downloadJson } from "./export";
import { Playback, reducedMotion } from "./playback";

const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const app = document.querySelector<HTMLElement>("#app")!;
const PREFS_KEY = "chain-order-prefs";
// Shared macro F1 axis for the strip, in points; every value shown on it comes from data.json.
const AXIS_MIN = 25;
const AXIS_MAX = 65;
// The outcome-rules axis spans minus 8 to plus 8 points of penalty, the scale of the zones in style.css.
const RULES_MIN = -8;
const RULES_MAX = 8;

let data: StudyData;
let names: Record<string, string> = {};
let selA = "";
let selB = "";
let playback: Playback | undefined;

const el = <K extends keyof HTMLElementTagNameMap>(tag: K, cls = "", text = ""): HTMLElementTagNameMap[K] => {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text) node.textContent = text;
  return node;
};
const pos = (value: string): string => `${((parseFloat(value) - AXIS_MIN) / (AXIS_MAX - AXIS_MIN)) * 100}%`;
const orderOf = (key: string): Order => data.orders.find((o) => o.key === key) ?? data.orders[0];
const orderName = (o: Order): string => o.links.map((k) => names[k]).join(", ");
const claimText = (id: string): string => data.claims.find((c) => c.id === id)?.text ?? "";
// Model names such as Qwen2.5-1.5B may break only after a hyphen, never between two letters.
const breakable = (name: string): HTMLElement => {
  const node = el("span", "name");
  name.split(/(?<=-)/).forEach((part, i) => { if (i) node.append(document.createElement("wbr")); node.append(part); });
  return node;
};

function fillClaims(): void {
  const byId = new Map(data.claims.map((c) => [c.id, c]));
  document.querySelectorAll<HTMLElement>("[data-claim]").forEach((node) => {
    const claim = byId.get(node.dataset.claim!);
    if (!claim) return;
    node.textContent = claim.text + " ";
    node.append(el("span", "ctag", `${claim.id}, ${claim.label}`));
  });
  const list = document.querySelector<HTMLOListElement>("#claims-list")!;
  list.replaceChildren(...data.claims.map((c) => {
    const li = el("li");
    li.append(el("span", "cid", `${c.id}, ${c.label}`), el("p", "", c.text));
    const ptrs = el("ul", "ptrs");
    c.evidence.forEach((e) => { const item = el("li"); item.append(el("code", "", e)); ptrs.append(item); });
    li.append(ptrs);
    return li;
  }));
}

function slip(o: Order, withTag: boolean): HTMLElement {
  const box = el("div", "slip");
  const list = el("ol");
  const total = parseFloat(o.received[0]);
  o.links.forEach((k, i) => {
    const li = el("li");
    li.dataset.step = String(i);
    li.append(el("span", "pos", String(i + 1)), breakable(names[k]));
    const counts = el("span", "counts");
    counts.append("received ", el("b", "", o.received[i]), ", kept ", el("b", "", o.kept[i]));
    const flow = el("span", "flow");
    const reach = el("span", "reach");
    reach.style.width = `${(parseFloat(o.received[i]) / total) * 100}%`;
    const keep = el("span", "keep");
    keep.style.width = `${(parseFloat(o.kept[i]) / total) * 100}%`;
    flow.append(reach, keep);
    flow.setAttribute("aria-hidden", "true");
    li.append(counts, flow);
    list.append(li);
  });
  box.append(list);
  const dl = el("dl");
  const fig = (label: string, value: string, lead = false) => { dl.append(el("dt", "", label), el("dd", lead ? "lead-fig" : "", value)); };
  fig("Forward chain, macro F1", o.forward, true);
  fig("Rank ensemble, macro F1", o.ensemble);
  fig("Random forwarding, same counts", o.random);
  box.append(dl);
  if (withTag && o.key === data.fixed_order) box.querySelector("ol")!.before(el("p", "small", "Fixed in the protocol for the paired tests."));
  return box;
}

const signed = (s: Signed): number => s.sign * parseFloat(s.value);
const spoken = (s: Signed): string => `${s.sign < 0 ? "minus" : "plus"} ${s.value}`;
const rulesPos = (v: number): string => `${((Math.min(RULES_MAX, Math.max(RULES_MIN, v)) - RULES_MIN) / (RULES_MAX - RULES_MIN)) * 100}%`;

function renderMeasured(): void {
  const p = data.primary;
  const range = document.querySelector<HTMLElement>("#measured-range")!;
  range.style.left = rulesPos(signed(p.lo));
  range.style.width = `calc(${rulesPos(signed(p.hi))} - ${rulesPos(signed(p.lo))})`;
  document.querySelector<HTMLElement>("#measured-dot")!.style.left = rulesPos(signed(p.estimate));
  const text = `measured ${spoken(p.estimate)}, 95% interval ${spoken(p.lo)} to ${spoken(p.hi)}`;
  const label = document.querySelector<HTMLElement>("#measured-label")!;
  label.textContent = text;
  label.style.left = rulesPos(signed(p.estimate));
  document.querySelector<HTMLElement>("#measured-item")!.textContent = `Dark bar and dot: ${text} (${p.claim})`;
}

function renderStrip(): void {
  const strip = document.querySelector<HTMLElement>("#strip")!;
  const body = el("div", "strip-body");
  const refs: [string, string][] = [[data.means.avg_single, `average single link ${data.means.avg_single}`], [data.means.best_single, `best single link ${data.means.best_single}`]];
  const addRefs = (track: HTMLElement, labelled: boolean) => {
    for (const [value, label] of refs) {
      const end = parseFloat(value) > 55 ? " end" : "";
      const line = el("span", "ref-line" + (labelled ? " lead" + end : ""));
      line.style.left = pos(value);
      track.append(line);
      if (labelled) {
        const tag = el("span", "ref-label" + end, label);
        tag.style.left = pos(value);
        track.append(tag);
      }
    }
  };
  const row = (label: string, track: HTMLElement, mean = "") => {
    const r = el("div", "srow");
    const lab = el("span", "srow-label", label);
    if (mean) lab.append(el("span", "srow-mean", `mean ${mean}`));
    r.append(lab, track);
    return r;
  };

  const pins = el("div", "track pins");
  data.singles.slice().reverse().forEach((s, i) => {
    const p = el("span", "pin");
    p.style.left = pos(s.f1);
    p.style.height = `${1 + i * 1.5}rem`;
    const dot = el("span", "pin-dot");
    dot.style.left = pos(s.f1);
    const lab = el("span", "pin-label");
    lab.append(`${s.name} `, el("span", "mono", s.f1));
    lab.style.bottom = `${0.25 + i * 1.5}rem`;
    if (parseFloat(s.f1) > 50) { lab.style.right = `calc(100% - ${pos(s.f1)} + 0.375rem)`; } else { lab.style.left = `calc(${pos(s.f1)} + 0.375rem)`; }
    pins.append(p, dot, lab);
  });
  const tracks: Record<"random" | "forward" | "ensemble", HTMLElement> = { random: el("div", "track"), forward: el("div", "track"), ensemble: el("div", "track") };
  for (const key of ["random", "forward", "ensemble"] as const) {
    const sorted = data.orders.slice().sort((x, y) => Number(x.key === selA) - Number(y.key === selA) || Number(x.key === selB) - Number(y.key === selB));
    for (const o of sorted) {
      const t = el("span", "tick" + (o.key === selA && o.key === selB ? " a ab" : o.key === selA ? " a" : o.key === selB ? " b" : ""));
      t.style.left = pos(o[key]);
      tracks[key].append(t);
    }
  }
  for (const [key, value] of [["random", data.means.random], ["forward", data.means.forward]] as const) {
    const m = el("span", "mean-mark");
    m.style.left = pos(value);
    tracks[key].append(m);
  }
  addRefs(tracks.random, false);
  addRefs(tracks.forward, false);
  addRefs(tracks.ensemble, true);
  body.append(row("Single links", pins), row("Random forwarding", tracks.random, data.means.random), row("Forward chain", tracks.forward, data.means.forward), row("Rank ensemble", tracks.ensemble));
  const notes = el("dl", "strip-notes");
  const group = (title: string, rows: [string, string][]) => {
    notes.append(el("dt", "", title));
    rows.forEach(([label, value]) => { const dd = el("dd"); dd.append(`${label} `, el("span", "mono", value)); notes.append(dd); });
  };
  group("Single-link pins, left to right", data.singles.slice().reverse().map((s) => [s.name, s.f1]));
  group("Dashed lines", [["average single link", data.means.avg_single], ["best single link", data.means.best_single]]);
  strip.replaceChildren(body, notes);
}

function evidence(target: string, o: Order): void {
  const box = document.querySelector<HTMLElement>(`${target} .evidence-body`)!;
  const claim = data.claims.find((c) => c.id === o.claim)!;
  const ptrs = el("ul", "ptrs");
  claim.evidence.forEach((e) => { const li = el("li"); li.append(el("code", "", e)); ptrs.append(li); });
  box.replaceChildren(el("p", "claim-text", claim.text), el("p", "small", `${claim.id}, label: ${claim.label}. Source of the values:`), ptrs);
}

function renderTable(): void {
  const body = document.querySelector<HTMLTableSectionElement>("#orders-table tbody")!;
  body.replaceChildren(...data.orders.map((o) => {
    const tr = el("tr", o.key === selA ? "is-a" : o.key === selB ? "is-b" : "");
    const cell = el("td");
    o.links.forEach((k, i) => { if (i) cell.append(", "); cell.append(el("span", "nm", names[k])); });
    tr.append(cell, el("td", "num", o.forward), el("td", "num", o.ensemble), el("td", "num", o.random), el("td", "mono", o.claim));
    return tr;
  }));
}

function caption(step: number): void {
  const o = orderOf(selA);
  const last = step === o.links.length - 1;
  const text = last
    ? `Link ${step + 1}, ${names[o.links[step]]}, receives the last ${o.received[step]} tweets and keeps all of them.`
    : `Link ${step + 1}, ${names[o.links[step]]}, receives ${o.received[step]} tweets, keeps the ${o.kept[step]} it is most confident about and forwards the rest to ${names[o.links[step + 1]]}.`;
  document.querySelector<HTMLElement>("#relay-caption")!.textContent = text;
  document.querySelectorAll<HTMLElement>("#slip-a li").forEach((li) => li.classList.toggle("on", Number(li.dataset.step) === step));
}

function setPlayState(state: "ready" | "playing" | "paused" | "done"): void {
  document.querySelector<HTMLElement>("#playstate")!.textContent = state;
  document.querySelector<HTMLButtonElement>("#play")!.textContent = state === "playing" ? "Pause" : state === "done" ? "Play again" : "Play the relay";
}

function renderSelection(): void {
  const a = orderOf(selA);
  const b = orderOf(selB);
  document.querySelector("#slip-a")!.replaceChildren(slip(a, true));
  document.querySelector("#slip-b")!.replaceChildren(slip(b, true));
  evidence("#evidence-a", a);
  evidence("#evidence-b", b);
  renderStrip();
  renderTable();
  (document.querySelector("#order-a") as HTMLSelectElement).value = selA;
  (document.querySelector("#order-b") as HTMLSelectElement).value = selB;
  writePrefs(PREFS_KEY, { a: selA, b: selB });
  playback?.reset();
  document.querySelector<HTMLElement>("#relay-caption")!.textContent = reducedMotion.matches
    ? `${a.links.length} links in this order; the slip lists what each one received and kept.`
    : "Play the relay to step through what each link received and kept.";
  document.querySelectorAll<HTMLElement>("#slip-a li").forEach((li) => li.classList.remove("on"));
  setPlayState("ready");
}

function setupControls(): void {
  for (const id of ["#order-a", "#order-b"]) {
    const select = document.querySelector<HTMLSelectElement>(id)!;
    select.replaceChildren(...data.orders.map((o) => { const opt = el("option", "", orderName(o)); opt.value = o.key; return opt; }));
    select.addEventListener("change", () => {
      if (id === "#order-a") selA = select.value; else selB = select.value;
      renderSelection();
    });
  }
  playback = new Playback(4, 1200, (i) => caption(i), (s) => setPlayState(s));
  document.querySelector("#play")!.addEventListener("click", () => {
    const state = document.querySelector<HTMLElement>("#playstate")!.textContent;
    if (state === "playing") { playback!.pause(); return; }
    if (state === "done" || state === "ready") { playback!.jump(0); }
    playback!.play();
  });
  document.querySelector("#reset")!.addEventListener("click", () => { playback!.reset(); document.querySelectorAll<HTMLElement>("#slip-a li").forEach((li) => li.classList.remove("on")); setPlayState("ready"); });
  document.querySelector("#export")!.addEventListener("click", () => {
    const pack = (o: Order) => ({ ...o, names: o.links.map((k) => names[k]), claim_text: claimText(o.claim) });
    const a = orderOf(selA);
    const b = orderOf(selB);
    downloadJson("order-comparison.json", {
      kind: "order-comparison",
      scope: `Development slice of ${data.n_slice} tweets, exploratory; the result on the evaluation tweets is claim C11.`,
      orders: { a: pack(a), b: pack(b) },
      reference: { ...data.means, singles: data.singles },
    }, data, [...new Set([a.claim, b.claim, "C11", "C13", "C15", "C17", "C18", "C19", "C25"])]);
  });
}

function openApplication(): void {
  document.querySelector<HTMLDetailsElement>("#application")!.open = true;
}

// Below 32em of column (phones, large text) the application starts closed and the hero action opens it.
// Set while #app is hidden, so the chevron does not turn on load.
function setDefaultOpen(): void {
  const column = document.querySelector<HTMLElement>("#main")!;
  const em = parseFloat(getComputedStyle(column).fontSize) || 16;
  if (column.clientWidth / em < 32 && location.hash !== "#application") {
    document.querySelector<HTMLDetailsElement>("#application")!.open = false;
  }
}

function render(d: StudyData): void {
  data = d;
  names = Object.fromEntries(d.models.map((m) => [m.key, m.name]));
  const keys = new Set(d.orders.map((o) => o.key));
  const reverse = d.fixed_order.split(",").reverse().join(",");
  const prefs = readPrefs(PREFS_KEY, { a: d.fixed_order, b: keys.has(reverse) ? reverse : d.orders[0].key });
  selA = keys.has(String(prefs.a)) ? String(prefs.a) : d.fixed_order;
  selB = keys.has(String(prefs.b)) ? String(prefs.b) : reverse;
  fillClaims();
  renderMeasured();
  document.querySelector("#example-slip")!.replaceChildren(slip(orderOf(d.fixed_order), false));
  if (!playback) setupControls();
  renderSelection();
}

async function start(): Promise<void> {
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  try {
    const d = await loadData();
    if (!playback) setDefaultOpen();
    app.hidden = false;
    render(d);
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
  } catch {
    app.hidden = true;
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    errorBox.hidden = false;
  }
}

document.querySelector("#retry")!.addEventListener("click", () => void start());
document.querySelector("#open-app")!.addEventListener("click", openApplication);
window.addEventListener("hashchange", () => { if (location.hash === "#application") openApplication(); });
void start();
