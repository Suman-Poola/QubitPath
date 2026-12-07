// The landing page: hero, pathways, about, how it works, get started, footer.
import { h, mount } from "../ui.js";
import { startPathway } from "../main.js";
import { LEVELS, LEVEL_META, CURRICULUM, LANDING, ART, QUIZZES } from "../../data/content.js";

// The Python app's copy promises Professor Qubit (the AI tutor), a sidebar and Qiskit itself. This site has no AI
// tutor yet, switches pathways from the top bar, and runs its own simulator (checked against Qiskit), so those
// lines are replaced here. Remove an override once the site does what the original says.
const L = {
  ...LANDING,
  about: `${LANDING.productName} takes students from “what is a bit?” all the way to quantum error correction. `
    + "Pick the pathway that fits your age and experience, work through short lessons with hands-on activities, "
    + "and run real circuits on a quantum simulator right in your browser.",
  heroText: "Lessons, a real quantum lab and quizzes, for explorers from third grade through senior year.",
  steps: [
    LANDING.steps[0] && { ...LANDING.steps[0], text: "Pick {levels}. You can switch pathways any time from the top bar." },
    LANDING.steps[1],
    LANDING.steps[2] && { ...LANDING.steps[2], title: "Practice", text: "Run experiments in the lab and take quick quizzes and games, with the reason behind every answer." },
  ].filter(Boolean),
};

const reduced = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

// Trusted, exported markup (the hero drawing and the Bloch sphere).
function raw(tag, attrs, html) {
  const el = h(tag, attrs);
  el.innerHTML = html;
  return el;
}

function duration(minutes) {
  return minutes < 120 ? `${minutes} min` : `about ${Math.round(minutes / 60)} hrs`;
}

// Scroll to a chapter and move focus there, like the Python page script.
function goToChapter(anchor) {
  const target = document.querySelector(`[data-qp-section="${anchor}"]`);
  if (!target) return;
  target.scrollIntoView({ behavior: reduced() ? "auto" : "smooth", block: "start" });
  target.tabIndex = -1;
  target.focus({ preventScroll: true });
}

function chapter(anchor, title) {
  const number = L.sections.findIndex((s) => s.anchor === anchor);
  return h("div", { class: "qp-chapter", id: anchor, "data-qp-section": anchor },
    h("span", { class: "qp-chapter-num", "aria-hidden": "true" }, String(number).padStart(2, "0")),
    h("h2", {}, title));
}

function hero() {
  const cta = h("button", { type: "button", class: "qp-ring-cta" }, h("span", {}, L.heroCta));
  cta.addEventListener("click", () => goToChapter("qp-paths"));
  return h("section", { class: "qp-cine", id: "qp-top", "data-qp-section": "qp-top" },
    h("p", { class: "qp-wordmark" }, `⚛ ${L.productName}`),
    raw("div", { class: "qp-cine-art" }, ART.fridge),
    h("div", { class: "qp-cine-copy" },
      h("h1", {}, L.heroTitle),
      h("p", { class: "qp-hero-sub" }, L.heroText)),
    cta);
}

// Dots fixed to the right edge, one per chapter.
function dots() {
  return h("nav", { class: "qp-dots", "aria-label": "Page sections" },
    L.sections.map((s, i) => {
      const a = h("a", { href: `#${s.anchor}`, "data-qp-dot": s.anchor, "aria-current": i === 0 ? "true" : null },
        h("span", { class: "qp-sr-only" }, s.label));
      a.addEventListener("click", (e) => { e.preventDefault(); goToChapter(s.anchor); });
      return a;
    }));
}

// Mark the dot of the chapter in view; returns the cleanup.
function watchChapters(nav) {
  let queued = false;
  const mark = () => {
    queued = false;
    const sections = [...document.querySelectorAll("[data-qp-section]")];
    if (!sections.length) return;
    const line = innerHeight * 0.4;
    const current = sections.filter((s) => s.getBoundingClientRect().top <= line).pop() || sections[0];
    nav.querySelectorAll("[data-qp-dot]").forEach((dot) => {
      if (dot.dataset.qpDot === current.dataset.qpSection) dot.setAttribute("aria-current", "true");
      else dot.removeAttribute("aria-current");
    });
  };
  const onScroll = () => { if (!queued) { queued = true; requestAnimationFrame(mark); } };
  addEventListener("scroll", onScroll, { passive: true });
  mark();
  return () => removeEventListener("scroll", onScroll);
}

function pathCard(level, extra, inner) {
  const meta = LEVEL_META[level];
  return h("div", { class: `qp-pathcard qp-band-${level.toLowerCase()} ${extra}` },
    h("span", { class: "qp-path-icon" }, meta.icon),
    h("h3", {}, level),
    h("p", { class: "qp-path-age" }, meta.age_range),
    inner(meta));
}

// A pathway card with its button underneath.
function pathColumn(card, level, label) {
  const btn = h("button", { type: "button", class: "qp-btn qp-btn-primary qp-block" }, label);
  btn.addEventListener("click", () => startPathway(level, "lessons", card));
  return h("div", { class: "qp-landing-col" }, card, btn);
}

function pathways() {
  return h("div", { class: "qp-landing-cols" }, LEVELS.map((level) =>
    pathColumn(pathCard(level, "", (m) => h("p", {}, m.blurb)), level, `Start ${level}`)));
}

function about() {
  const lessons = LEVELS.reduce((n, l) => n + CURRICULUM[l].length, 0);
  const stats = [[String(LEVELS.length), "learning pathways"], [String(lessons), "lessons"], [String(Object.values(QUIZZES).flatMap((q) => (Array.isArray(q) ? q : Object.values(q).flat())).length), "quiz questions"]];
  return [
    chapter("qp-about", `What is ${L.productName}?`),
    h("div", { class: "qp-about" },
      h("div", {},
        h("p", { class: "qp-section-lead" }, L.about),
        h("div", { class: "qp-stats" }, stats.map(([n, label]) =>
          h("div", { class: "qp-stat" }, h("b", {}, n), h("span", {}, label))))),
      raw("div", { class: "qp-about-figure" }, ART.bloch)),
  ];
}

const HOW = [
  ["📘", "Guided lessons", "Step-by-step walkthroughs and a hands-on activity in every lesson. Finish both to complete the lesson and earn XP."],
  ["🎮", "Quizzes & games", "Check what you've learned with quick quizzes and mini-games, with the reason behind every answer."],
  ["🧪", "A real quantum lab", "Build circuits and run them on an ideal quantum simulator — not just a picture of one."],
];

function how() {
  return [
    chapter("qp-how", `How ${L.productName} works`),
    h("div", { class: "qp-landing-cols" }, HOW.map(([icon, title, text]) =>
      h("div", { class: "qp-howcard" },
        h("div", { class: "qp-how-icon" }, icon), h("h4", {}, title), h("p", { class: "qp-muted" }, text)))),
    h("div", { class: "qp-row qp-landing-links" },
      h("a", { class: "qp-btn", href: "https://quantum.cloud.ibm.com/learning/en/courses", target: "_blank", rel: "noopener noreferrer" }, "IBM Quantum Learning catalog"),
      h("a", { class: "qp-btn", href: "https://quantum.cloud.ibm.com/docs/en/guides", target: "_blank", rel: "noopener noreferrer" }, "Qiskit documentation")),
  ];
}

function getStarted() {
  const levelList = LEVELS.length > 1 ? `${LEVELS.slice(0, -1).join(", ")}, or ${LEVELS.at(-1)}` : LEVELS[0];
  return [
    chapter("qp-start", "Get started in three steps"),
    h("div", { class: "qp-landing-cols" }, L.steps.map((s, i) =>
      h("div", { class: "qp-step" },
        h("span", { class: "qp-step-num" }, String(i + 1)), h("span", { class: "qp-step-icon" }, s.icon),
        h("h4", {}, s.title), h("p", {}, s.text.replace("{levels}", levelList))))),
    h("h3", { class: "qp-landing-sub" }, "Inside each pathway"),
    h("div", { class: "qp-landing-cols" }, LEVELS.map((level) => {
      const lessons = CURRICULUM[level];
      const card = pathCard(level, "qp-inside", (m) => [
        h("p", {}, L.pathwayCovers[level] ?? m.blurb),
        h("p", { class: "qp-inside-meta" }, `${lessons.length} lessons · ${duration(lessons.reduce((n, l) => n + l.duration, 0))}`),
        h("ul", {},
          lessons.slice(0, 3).map((l) => h("li", {}, l.title)),
          lessons.length > 3 ? h("li", { class: "qp-inside-more" }, `+ ${lessons.length - 3} more`) : null),
      ]);
      return pathColumn(card, level, `Begin ${level}`);
    })),
  ];
}

function footer() {
  return h("div", { class: "qp-footer" },
    h("p", { class: "qp-footer-brand" }, `⚛ ${L.productName}`),
    h("p", {}, "Created by ", h("b", {}, L.author), " (author) · Mentored by ", h("b", {}, L.mentor), " (mentor)"),
    h("p", {}, h("a", { href: L.githubUrl, target: "_blank", rel: "noopener noreferrer" }, "View the project on GitHub")),
    h("p", { class: "qp-footer-note" }, L.footerNote));
}

export function render(root) {
  const nav = dots();
  mount(root,
    hero(),
    nav,
    h("div", { class: "qp-landing" },
      chapter("qp-paths", "Choose your path"), pathways(),
      about(), how(), getStarted(), footer()));
  return watchChapters(nav);
}
