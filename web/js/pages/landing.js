// The landing page: a descent through a quantum computer's dilution refrigerator.
//
// The hero shows the whole cooling stack. Scrolling moves a camera down it, one plate per section, each colder than
// the last, ending on the qubit chip. At each stop the plate tilts up to face you, carrying that section's text,
// then lies flat again before the camera moves on. The drawing (ART.fridge) stays pinned while the page scrolls;
// the camera is the SVG's viewBox, so the drawing stays sharp at every zoom. Each open plate is an HTML surface laid
// exactly over the drawn plate, so the drawing and the text move as one. With reduced motion, each stop appears
// fully open and the page switches between stops without any movement.

import { h, mount } from "../ui.js";
import { startPathway } from "../main.js";
import { setScrollGlide } from "../smooth-scroll.js";
import { LEVELS, LEVEL_META, CURRICULUM, LANDING, ART, QUIZZES, ERUDITE_TRACKS } from "../../data/content.js";

const L = LANDING;
const GEO = ART.fridgeGeometry; // {width, height, plates: [[y, width], ...] top to bottom, chip: [x, y, side]}
const RIM = 9; // a plate's thickness in the drawing (ui/landing_sections.py fridge_svg)
const SPACING = 2.5; // screens of scrolling from one stop to the next: about one to read, one and a half to move
const reduced = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

const IBM_COURSES_URL = "https://quantum.cloud.ibm.com/learning/en/courses";
const QISKIT_DOCS_URL = "https://quantum.cloud.ibm.com/docs/en/guides";

const lessonCount = LEVELS.reduce((n, l) => n + CURRICULUM[l].length, 0);
const quizCount = Object.values(QUIZZES).flatMap((q) => (Array.isArray(q) ? q : Object.values(q).flat())).length;
const minutes = (level) => CURRICULUM[level].reduce((n, l) => n + l.duration, 0);
const duration = (m) => (m < 120 ? `${m} min` : `about ${Math.round(m / 60)} hours`);

// ---------------------------------------------------------------------------
// The stops, top to bottom. `focus` is a plate index, "chip", or "all" (the whole stack, behind the hero).
// The notes describe a real dilution refrigerator; the drawing's plates follow the same order.
// ---------------------------------------------------------------------------

const STOPS = [
  { id: "top", focus: "all", gauge: "Top" },
  {
    id: "about", focus: 0, gauge: "300 K", temp: "300 K", stage: "Top plate",
    fact: "Room temperature. Control cables enter here and run down through every colder plate.",
    body: about,
  },
  {
    id: "elementary", focus: 1, gauge: "50 K", temp: "50 K", stage: "First stage",
    fact: "A pulse-tube cooler holds this plate at −223 °C, colder than anywhere on Earth's surface.",
    body: () => pathway("Elementary"),
  },
  {
    id: "proficient", focus: 2, gauge: "4 K", temp: "4 K", stage: "Second stage",
    fact: "The temperature of liquid helium. The small blocks on each cable soak up heat and noise.",
    body: () => pathway("Proficient"),
  },
  {
    id: "erudite", focus: 3, gauge: "0.8 K", temp: "0.8 K", stage: "The still",
    fact: "Helium-3 evaporates here, the way sweat cools skin, and that drives all the cooling below.",
    body: () => pathway("Erudite"),
  },
  {
    id: "lessons", focus: 4, gauge: "0.1 K", temp: "0.1 K", stage: "The cold plate",
    fact: "The coil above is a heat exchanger: helium on its way down is chilled by colder helium coming back up.",
    body: howLessonsWork,
  },
  {
    id: "practice", focus: 5, gauge: "10 mK", temp: "0.01 K", stage: "The mixing chamber",
    fact: "A hundredth of a degree above absolute zero: about 270 times colder than outer space.",
    body: practice,
  },
  {
    id: "start", focus: "chip", gauge: "Qubits", temp: "Qubits", stage: "The chip",
    fact: "Each dot is a superconducting qubit. This cold and this quiet, it holds a superposition long enough to compute.",
    body: choose,
  },
];

// ---------------------------------------------------------------------------
// What each plate carries
// ---------------------------------------------------------------------------

function hero(onStart) {
  const cta = h("button", { type: "button", class: "qp-ring-cta" }, h("span", {}, L.heroCta));
  cta.addEventListener("click", onStart);
  return h("section", { class: "qp-descent-hero", "aria-labelledby": "qp-descent-title" },
    h("h1", { id: "qp-descent-title" }, L.heroTitle),
    h("p", { class: "qp-descent-lead" }, "Lessons, a real quantum lab and quizzes, for explorers from third grade "
      + "through senior year."),
    h("div", { class: "qp-descent-hero-actions" }, cta,
      h("p", { class: "qp-descent-hint", "aria-hidden": "true" }, "Or scroll down through a quantum computer")));
}

// The bouncing arrow at the bottom of the opening screen.
function scrollCue(onClick) {
  const cue = h("button", { type: "button", class: "qp-descent-cue", "aria-label": "Scroll down to the first plate" },
    h("span", { "aria-hidden": "true" }, "Scroll"));
  cue.insertAdjacentHTML("beforeend", '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
    + '<path d="M5 9l7 7 7-7" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>');
  cue.addEventListener("click", onClick);
  return cue;
}

function about() {
  return [
    h("h2", {}, "Start where you are"),
    h("p", { class: "qp-plate-lead" },
      `${L.productName} takes students from “what is a bit?” all the way to quantum error correction. Each plate `
      + "below is one pathway deeper, the way a quantum computer gets colder toward its qubits."),
    h("dl", { class: "qp-plate-stats" },
      [[LEVELS.length, "pathways"], [lessonCount, "lessons"], [quizCount, "quiz questions"]].map(([n, label]) =>
        h("div", {}, h("dt", {}, label), h("dd", {}, String(n))))),
  ];
}

function pathway(level) {
  const meta = LEVEL_META[level];
  const lessons = CURRICULUM[level];
  const list = level === "Erudite"
    ? h("ul", { class: "qp-plate-list qp-plate-tracks" }, ERUDITE_TRACKS.map((track) =>
      h("li", {}, h("b", {}, track), h("span", {}, `${lessons.filter((l) => l.track === track).length} lessons`))))
    : h("ol", { class: "qp-plate-list" }, lessons.map((l) => h("li", {}, l.title)));
  const start = h("button", { type: "button", class: "qp-plate-btn" }, `Start ${level}`, h("span", { "aria-hidden": "true" }, " →"));
  start.addEventListener("click", () => startPathway(level, "lessons", start.closest(".qp-plate-face")));
  return [
    h("h2", {}, level),
    h("p", { class: "qp-plate-meta" }, `${meta.age_range} · ${lessons.length} lessons · ${duration(minutes(level))}`),
    h("p", { class: "qp-plate-lead" }, L.pathwayCovers[level] ?? meta.blurb),
    list,
    start,
  ];
}

function columns(items) {
  return h("ul", { class: "qp-plate-cols" }, items.map(([title, text]) => h("li", {}, h("b", {}, title), h("span", {}, text))));
}

function howLessonsWork() {
  return [
    h("h2", {}, "How a lesson works"),
    columns([
      ["Walk through it", "Short steps, one idea each, with something to try. Erudite lessons put editable Qiskit "
        + "code beside the text."],
      ["Do the activity", "A hands-on challenge that uses what you just learned: sort, predict, build, measure."],
      ["Keep your progress", "Finish both to complete the lesson and earn XP. Progress stays on your device."],
    ]),
  ];
}

function practice() {
  return [
    h("h2", {}, "Practice until it clicks"),
    columns([
      ["Quantum Lab", "Build a circuit, predict what you'll measure, then run it on the simulator and compare."],
      ["Quizzes & games", `${quizCount} questions across the pathways, with the reason behind every answer.`],
      ["Code editor", "Run and change real Qiskit code in your browser. Nothing to install."],
    ]),
  ];
}

function choose() {
  return [
    h("h2", {}, "Choose your path"),
    h("p", { class: "qp-plate-lead" }, "Start anywhere. You can switch pathways at any time from the top bar."),
    h("div", { class: "qp-plate-choices" }, LEVELS.map((level) => {
      const btn = h("button", { type: "button", class: "qp-plate-choice" },
        h("b", {}, level), h("span", {}, LEVEL_META[level].age_range));
      btn.addEventListener("click", () => startPathway(level, "lessons", btn));
      return btn;
    })),
    h("p", { class: "qp-plate-links" }, "Going further? ",
      h("a", { href: IBM_COURSES_URL, target: "_blank", rel: "noopener noreferrer" }, "IBM Quantum Learning"), " and the ",
      h("a", { href: QISKIT_DOCS_URL, target: "_blank", rel: "noopener noreferrer" }, "Qiskit documentation"), "."),
  ];
}

function plate(stop) {
  const titleId = `qp-plate-${stop.id}-title`;
  const content = h("div", { class: "qp-plate-content" },
    h("p", { class: "qp-plate-tag" }, h("b", {}, stop.temp), h("span", {}, stop.stage)),
    stop.body(),
    h("p", { class: "qp-plate-fact" }, stop.fact));
  content.querySelector("h2").id = titleId;
  const face = h("div", { class: "qp-plate-face" }, content);
  return h("section", { class: `qp-plate qp-plate-${stop.id}`, "aria-labelledby": titleId, tabindex: "-1" },
    h("div", { class: "qp-plate-rim", "aria-hidden": "true" }), face);
}

// ---------------------------------------------------------------------------
// Layout and the camera
// ---------------------------------------------------------------------------

const smoother = (t) => t * t * t * (t * (t * 6 - 15) + 10);
const clamp01 = (t) => Math.min(1, Math.max(0, t));
const mix = (a, b, t) => a + (b - a) * t;

// How open (0 flat … 1 facing you) a stop is, `d` stops away from where the page has scrolled to.
const openness = (d, still) => (still ? (d < 0.5 ? 1 : 0) : 1 - smoother(clamp01((d - 0.16) / 0.24)));
// How far the camera has moved from stop i to i + 1, `u` of the way through the scroll between them.
const travel = (u, still) => (still ? Math.round(u) : smoother(clamp01((u - 0.35) / 0.3)));
const FOLLOW = 9; // how quickly the scene catches up with the scroll position, per second
const GLIDE = 4; // the mouse wheel's easing inside the descent (smooth-scroll.js uses 10 elsewhere): about a second

let descentEl = null;
let anchorEls = [];
let plateEls = [];

function goTo(k, focus = true) {
  if (!descentEl) return;
  scrollTo({ top: descentEl.offsetTop + anchorEls[k].offsetTop, behavior: reduced() ? "auto" : "smooth" });
  if (focus) (plateEls[k] ?? descentEl.querySelector(".qp-descent-hero"))?.focus({ preventScroll: true });
}

function startDescent(descent, stage, svg, plates, heroEl, gaugeLinks, anchors) {
  const plateShapes = [...svg.querySelectorAll(".qp-fridge-plate")];
  const chipShape = svg.querySelector(".qp-fridge-chip");
  const cue = stage.querySelector(".qp-descent-cue");
  // The drifting dust repaints the whole drawing every frame, which makes the zoom stutter, and close up the specks
  // turn into blobs: it belongs to the hero only, so it fades with the hero and then stops drawing.
  const dust = svg.querySelector(".qp-dust-field");
  // The drawn pieces an open plate replaces (its two rim shapes and its top), hidden while the HTML one stands in.
  const rims = [...svg.querySelectorAll(".qp-fridge-rim")];
  const drawn = (focus) => (focus === "chip" ? [chipShape] : [rims[2 * focus], rims[2 * focus + 1], plateShapes[focus]]);
  let W = 1, H = 1, wide = true, layouts = [], queued = false, lastNearest = -1;
  let f = null, then = 0; // where the scene is along the stops; it trails the scroll position a little

  let stopped = false;
  const request = () => { if (!queued && !stopped) { queued = true; requestAnimationFrame(frame); } };

  // Each plate's open size, from its content. Wide screens use the plate's own oval when the content fits inside
  // it; otherwise the plate opens into a rounded panel.
  const measure = () => {
    W = stage.clientWidth;
    H = stage.clientHeight;
    wide = W >= 760 && W / H > 1; // matches the narrow layout in landing.css
    const room = H - (wide ? 72 : 32);
    layouts = plates.map((el, k) => {
      if (!el) return null;
      const chip = STOPS[k].focus === "chip";
      const content = el.querySelector(".qp-plate-content");
      const width = chip ? Math.min(W - 32, 600) : Math.min(wide ? W * 0.84 : W - 32, 1060);
      const fit = (cw) => { content.style.width = `${cw}px`; return content.offsetHeight; };
      if (wide && !chip) {
        // The oval that holds the text, for a few widths of text; the first that fits the screen wins. If none does,
        // the shortest one is used and the text shrinks a little to fit it.
        const tries = [0.62, 0.67, 0.72].map((r) => {
          const cw = Math.min(width * r, 760);
          return 2 * (fit(cw) / 2 / Math.sqrt(1 - (cw / width) ** 2) + 18);
        });
        let best = tries.findIndex((hgt) => hgt <= room);
        if (best < 0) best = tries.indexOf(Math.min(...tries));
        fit(Math.min(width * [0.62, 0.67, 0.72][best], 760));
        const scale = Math.min(1, room / tries[best]);
        return { oval: true, w: width, h: Math.max(Math.min(tries[best], room), width * 0.4), scale };
      }
      const pad = wide ? 48 : 20;
      const ch = fit(width - 2 * pad);
      const hgt = Math.min(Math.max(ch + 2 * pad, chip ? width : 0), room); // the chip stays at least square
      return { oval: false, w: width, h: hgt, scroll: ch + 2 * pad > room };
    });
    plates.forEach((el, k) => {
      if (!el) return;
      // A plate too small for its text scrolls, so keyboard users need to be able to focus it.
      el.classList.toggle("is-scroll", !!layouts[k].scroll);
      if (layouts[k].scroll) el.lastElementChild.setAttribute("tabindex", "0"); else el.lastElementChild.removeAttribute("tabindex");
    });
    request();
  };

  // The view (centre and scale in pixels per drawing unit) the camera rests at for a stop.
  const restingView = (k) => {
    const focus = STOPS[k].focus;
    if (focus === "all") {
      if (wide) { const s = H / (GEO.height * 1.08); return { x: GEO.width / 2 - (0.73 - 0.5) * W / s, y: GEO.height / 2, s }; }
      const s = Math.min((H * 0.5) / GEO.height, W / (GEO.width * 1.1));
      return { x: GEO.width / 2, y: GEO.height / 2 + (0.5 - 0.27) * H / s, s };
    }
    if (focus === "chip") { const [x, y, side] = GEO.chip; return { x, y, s: layouts[k].w / side }; }
    const [y, w] = GEO.plates[focus];
    return { x: GEO.width / 2, y: y + RIM / 2, s: layouts[k].w / w };
  };

  function frame(now = performance.now()) {
    queued = false;
    const still = reduced();
    const spacing = anchors[1].offsetTop || 1;
    const target = Math.min(STOPS.length - 1, Math.max(0, (scrollY - descent.offsetTop) / spacing));
    const dt = Math.min((now - (then || now)) / 1000, 0.05);
    then = now;
    if (f === null || still) f = target;
    else f += (target - f) * (1 - Math.exp(-FOLLOW * dt));
    const settling = Math.abs(target - f) >= 0.0005;
    if (settling) request(); else { f = target; then = 0; }
    const i = Math.min(Math.floor(f), STOPS.length - 2);
    const t = travel(f - i, still);
    const a = restingView(i);
    const b = restingView(i + 1);
    const s = Math.exp(mix(Math.log(a.s), Math.log(b.s), t));
    const x = mix(a.x, b.x, t);
    const y = mix(a.y, b.y, t);
    svg.setAttribute("viewBox", `${(x - W / s / 2).toFixed(2)} ${(y - H / s / 2).toFixed(2)} ${(W / s).toFixed(2)} ${(H / s).toFixed(2)}`);
    // The cable pulses repaint the drawing too, so they pause while the scene moves and resume when it rests.
    svg.classList.toggle("is-moving", settling);
    const px = (ux, uy) => [W / 2 + (ux - x) * s, H / 2 + (uy - y) * s]; // where a drawing point lands on screen

    const heroShown = still ? (f < 0.5 ? "" : "0") : String(1 - smoother(clamp01((f - 0.1) / 0.22)));
    heroEl.style.opacity = heroShown;
    if (dust) { dust.style.opacity = heroShown; dust.style.display = f >= 0.32 ? "none" : ""; }
    heroEl.classList.toggle("is-faded", f >= 0.5);
    if (cue) { cue.style.opacity = still ? (f < 0.1 ? "" : "0") : String(1 - smoother(clamp01(f / 0.12))); cue.classList.toggle("is-faded", f >= 0.1); }

    plates.forEach((el, k) => {
      if (!el) return;
      const o = openness(Math.abs(f - k), still);
      el.classList.toggle("is-open", o > 0.5);
      el.classList.toggle("is-closed", o <= 0);
      const focus = STOPS[k].focus;
      drawn(focus).forEach((shape) => shape?.classList.toggle("is-replaced", o > 0));
      if (o <= 0) return;
      const lay = layouts[k];
      // The flat plate (or chip) as drawn right now, and the open surface, both centred on the same point.
      let flat, rim0, r0 = 0;
      if (focus === "chip") {
        const [cx, cy, side] = GEO.chip;
        const [sx, sy] = px(cx, cy);
        flat = { x: sx, y: sy, w: side * s, h: side * s };
        rim0 = 0; r0 = 4 * s;
      } else {
        const [py, pw] = GEO.plates[focus];
        const [sx, sy] = px(GEO.width / 2, py);
        flat = { x: sx, y: sy, w: pw * s, h: pw * 0.14 * s };
        rim0 = RIM * s;
      }
      const rim = mix(rim0, focus === "chip" ? 0 : 14, o);
      const w = mix(flat.w, lay.w, o);
      const hgt = mix(flat.h, lay.h, o);
      const cx = mix(flat.x, W / 2, o);
      const cy = mix(flat.y, H / 2 - rim / 2, o);
      const radius = focus === "chip" ? `${mix(r0, 26, o)}px`
        : lay.oval ? `${w / 2}px / ${hgt / 2}px`
          : `${mix(w / 2, 28, o)}px / ${mix(hgt / 2, 28, o)}px`;
      const [rimEl, face] = el.children;
      Object.assign(face.style, { left: `${cx - w / 2}px`, top: `${cy - hgt / 2}px`, width: `${w}px`, height: `${hgt}px`, borderRadius: radius });
      Object.assign(rimEl.style, { left: `${cx - w / 2}px`, top: `${cy - hgt / 2}px`, width: `${w}px`, height: `${hgt + rim}px`, borderRadius: radius });
      const content = face.firstElementChild;
      const shown = still ? 1 : smoother(clamp01((o - 0.6) / 0.4));
      content.style.opacity = String(shown);
      const lift = still ? "" : `translateY(${((1 - shown) * 18).toFixed(1)}px)`;
      content.style.transform = `${lift} ${lay.scale < 1 ? `scale(${lay.scale.toFixed(3)})` : ""}`.trim();
    });

    const nearest = Math.round(f);
    if (nearest !== lastNearest) {
      lastNearest = nearest;
      gaugeLinks.forEach((g, k) => (k === nearest ? g.setAttribute("aria-current", "step") : g.removeAttribute("aria-current")));
      plateShapes.forEach((p, k) => p.classList.toggle("is-focus", STOPS[nearest].focus === k));
      chipShape?.classList.toggle("is-focus", STOPS[nearest].focus === "chip");
    }
  }

  // Tabbing into a plate that isn't open, or back to the hero, scrolls to it.
  const onFocus = (e) => {
    const k = plates.findIndex((p) => p?.contains(e.target));
    if (k > 0 && !plates[k].classList.contains("is-open")) goTo(k, false);
    if (heroEl.contains(e.target) && heroEl.classList.contains("is-faded")) goTo(0, false);
  };
  // Inside the stack, each wheel notch glides slowly; above or below it, the page scrolls as usual.
  setScrollGlide((y) => {
    const top = descent.offsetTop;
    return y >= top && y < top + descent.offsetHeight - innerHeight ? GLIDE : null;
  });
  const observer = new ResizeObserver(measure);
  observer.observe(stage);
  addEventListener("scroll", request, { passive: true });
  stage.addEventListener("focusin", onFocus);
  document.fonts?.ready.then(measure);
  measure();
  frame();
  return () => {
    stopped = true;
    setScrollGlide(null);
    observer.disconnect();
    removeEventListener("scroll", request);
    stage.removeEventListener("focusin", onFocus);
  };
}

// ---------------------------------------------------------------------------

export function render(root) {
  const art = h("div", { class: "qp-descent-art" });
  art.innerHTML = ART.fridge; // trusted, exported markup
  const svg = art.querySelector("svg");
  svg.setAttribute("preserveAspectRatio", "xMidYMid slice");

  const last = STOPS.length - 1;
  const heroEl = hero(() => goTo(last));
  heroEl.setAttribute("tabindex", "-1");
  plateEls = STOPS.map((stop) => (stop.body ? plate(stop) : null));
  anchorEls = STOPS.map((stop, k) => h("div", { class: "qp-descent-anchor", id: `qp-stop-${stop.id}`, style: `top: calc(${k} * ${SPACING * 100}svh)` }));

  const gaugeLinks = STOPS.map((stop, k) => {
    const a = h("a", { href: `#qp-stop-${stop.id}` }, h("span", {}, stop.gauge));
    a.addEventListener("click", (e) => { e.preventDefault(); goTo(k); });
    return a;
  });
  const gauge = h("nav", { class: "qp-gauge", "aria-label": "Temperature stages" }, h("ol", {}, gaugeLinks.map((a) => h("li", {}, a))));
  const wordmark = h("a", { class: "qp-wordmark", href: "#qp-stop-top" }, `⚛ ${L.productName}`);
  wordmark.addEventListener("click", (e) => { e.preventDefault(); goTo(0); });

  const stage = h("div", { class: "qp-descent-stage" }, art, heroEl, scrollCue(() => goTo(1)), plateEls, wordmark, gauge);
  descentEl = h("div", { class: "qp-descent", style: `--qp-stops: ${last}; --qp-spacing: ${SPACING * 100}svh` }, anchorEls, stage);
  mount(root, descentEl);
  const stopDescent = startDescent(descentEl, stage, svg, plateEls, heroEl, gaugeLinks, anchorEls);
  return () => { stopDescent(); descentEl = null; anchorEls = []; plateEls = []; };
}
