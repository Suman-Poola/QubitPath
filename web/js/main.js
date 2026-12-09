// Ancillia's app shell: the top bar and a hash router (#/, #/home, #/lessons, #/lesson/EL1, #/lab, #/quiz,
// #/analytics, #/privacy, #/terms, #/accessibility, #/dev/widgets). Each page module exports render(root, params) and may return a cleanup function.

import { APP_TITLE, LEVELS, LEVEL_META, NAV_LABELS } from "../data/content.js";
import { h, mount } from "./ui.js";
import * as store from "./state.js";
import { startSmoothScroll } from "./smooth-scroll.js";
import { transition } from "./transitions.js";

const PAGES = {
  "": () => import("./pages/landing.js"),
  home: () => import("./pages/home.js"),
  lessons: () => import("./pages/lessons.js"),
  lesson: () => import("./pages/lesson.js"),
  lab: () => import("./pages/lab.js"),
  quiz: () => import("./pages/quiz.js"),
  analytics: () => import("./pages/analytics.js"),
  privacy: () => import("./pages/legal.js").then((m) => m.page("privacy")),
  terms: () => import("./pages/legal.js").then((m) => m.page("terms")),
  accessibility: () => import("./pages/legal.js").then((m) => m.page("accessibility")),
  dev: () => import("./pages/dev.js"),
};

// Pages that use the whole screen without the top bar.
const NO_SHELL = new Set(["", "lesson"]);

// Pages that work without choosing a pathway first.
const OPEN_PAGES = new Set(["", "dev", "privacy", "terms", "accessibility"]);

// Old addresses that moved.
const MOVED = { "grown-ups": "privacy" };

// [route, Python page key] for the top bar. Labels change per level (LEVEL_META nav_overrides).
const NAV = [
  ["home", "Home"],
  ["lessons", "Recorded Learning"],
  ["lab", "Quantum Lab"],
  ["quiz", "Quiz & Games"],
  ["analytics", "Analytics"],
];

const LEGAL_TITLES = { privacy: "Privacy Policy", terms: "Terms of Use", accessibility: "Accessibility" };

export function navLabel(pageKey, level = store.get("level")) {
  return LEVEL_META[level]?.nav_overrides?.[pageKey] ?? NAV_LABELS[pageKey] ?? pageKey;
}

export function go(path) {
  location.hash = `#/${path}`;
}

// The next route's transition: {kind, from} (from = an element that grows into the new page's header).
let next = null;

// Choose a pathway (from the landing page) and open its first page. `from` is the pathway card that was picked.
export function startPathway(level, page = "lessons", from = null) {
  next = { kind: "pathway", from };
  lastLevel = level; // the hashchange below renders the new pathway; don't render it twice
  store.set("level", level);
  go(page);
}

export function parseRoute(hash = location.hash) {
  const [path, query = ""] = hash.replace(/^#\/?/, "").split("?");
  const [page = "", ...rest] = path.split("/").filter(Boolean);
  return { page, rest, query: Object.fromEntries(new URLSearchParams(query)) };
}

function renderTopbar(page) {
  const level = store.get("level");
  const bar = document.getElementById("qp-topbar");
  const levelSelect = h("select", { class: "qp-level-select", "aria-label": "Pathway" },
    LEVELS.map((l) => h("option", { value: l, selected: l === level }, `${LEVEL_META[l].icon} ${l}`)));
  levelSelect.addEventListener("change", () => store.set("level", levelSelect.value));
  mount(bar,
    h("a", { class: "qp-brand", href: "#/" }, "⚛ ", APP_TITLE),
    h("nav", { class: "qp-nav", "aria-label": "Main" },
      NAV.map(([route, key]) => h("a", { href: `#/${route}`, "aria-current": route === page ? "page" : null }, navLabel(key)))),
    h("div", { class: "qp-topbar-end" },
      level ? levelSelect : null,
      h("span", { class: "qp-xp", "aria-label": `${store.get("xp")} XP earned` }, `⭐ ${store.get("xp")} XP`)));
}

let cleanup = null;
let renderId = 0;
let firstRender = true;

async function route() {
  const id = ++renderId;
  const { page, rest, query } = parseRoute();
  if (MOVED[page]) { location.replace(`#/${MOVED[page]}`); return; }
  const load = PAGES[page];
  const root = document.getElementById("qp-main");
  const { kind = page === "lesson" ? "lesson" : "page", from = null } = next ?? {};
  next = null;

  // Course pages need a pathway; without one, start on the landing page.
  const level = store.get("level");
  if (!load || (!level && !OPEN_PAGES.has(page))) {
    go("");
    return;
  }

  // Load the page's code first, so the old page stays on screen (and animates out) only while the new one draws.
  let mod = null, failed = null;
  try { mod = await load(); } catch (err) { failed = err; }
  if (id !== renderId) return; // a newer navigation started meanwhile

  if (from) from.style.viewTransitionName = "qp-pathway";
  let header = null;
  const done = transition(async () => {
    if (typeof cleanup === "function") cleanup();
    cleanup = null;
    document.body.classList.toggle("qp-no-shell", NO_SHELL.has(page));
    document.body.classList.toggle("qp-focus-mode", page === "lesson"); // lessons hide the site footer
    document.body.classList.toggle("qp-landing-page", page === ""); // the footer joins the landing's dark descent
    root.classList.toggle("qp-full", NO_SHELL.has(page));
    document.documentElement.dataset.level = level ?? "";
    if (!NO_SHELL.has(page)) renderTopbar(page);
    try {
      if (failed) throw failed;
      mount(root);
      cleanup = await mod.render(root, { rest, query, level });
    } catch (err) {
      console.error(err);
      mount(root, h("div", { class: "qp-narrow qp-panel" },
        h("h1", {}, "Something went wrong"),
        h("p", {}, "This page couldn't load. Try going back to the start."),
        h("a", { class: "qp-btn qp-btn-primary", href: "#/" }, "Back to the start")));
    }
    document.title = page ? `${titleFor(page)} · ${APP_TITLE}` : `${APP_TITLE} | Quantum Learning`;
    if (page !== "") window.scrollTo({ top: 0, behavior: "instant" }); // a new page starts at the top, without gliding
    header = from ? root.querySelector(".qp-pagehead") : null;
    if (header) header.style.viewTransitionName = "qp-pathway";
  }, firstRender ? null : kind);
  firstRender = false;
  await done;
  if (header) header.style.viewTransitionName = "";
}

function titleFor(page) {
  const entry = NAV.find(([r]) => r === page);
  if (LEGAL_TITLES[page]) return LEGAL_TITLES[page];
  return entry ? navLabel(entry[1]) : page === "lesson" ? "Lesson" : page.charAt(0).toUpperCase() + page.slice(1);
}

// The top bar's XP and pathway follow the learner's progress.
store.subscribe(() => {
  const { page } = parseRoute();
  document.documentElement.dataset.level = store.get("level") ?? "";
  if (!NO_SHELL.has(page)) renderTopbar(page);
});

let lastLevel = store.get("level");
store.subscribe(() => {
  if (store.get("level") !== lastLevel) {
    lastLevel = store.get("level");
    route(); // a new pathway re-renders the page for it
  }
});

// "Skip to content" points at #qp-main, which the hash router would read as a page: move focus there instead.
document.querySelector(".qp-skip")?.addEventListener("click", (e) => {
  e.preventDefault();
  document.getElementById("qp-main").focus();
});

// Inline formulas stay on one line (base.css) unless one is wider than its column; that one may wrap.
function fitMath() {
  for (const k of document.querySelectorAll("#qp-main .katex")) {
    if (k.closest(".katex-display")) continue;
    k.classList.remove("qp-math-wrap");
    const column = k.parentElement.closest("p, li, td, th, label, div");
    if (column && k.getBoundingClientRect().width > column.clientWidth) k.classList.add("qp-math-wrap");
  }
}
let fitQueued = false;
const queueFit = () => {
  if (fitQueued) return;
  fitQueued = true;
  requestAnimationFrame(() => { fitQueued = false; fitMath(); });
};
new MutationObserver(queueFit).observe(document.getElementById("qp-main"), { childList: true, subtree: true });
window.addEventListener("resize", queueFit);

window.addEventListener("hashchange", route);
startSmoothScroll();
// KaTeX loads with `defer`; wait for it so the first page's math renders.
if (window.katex) route();
else window.addEventListener("DOMContentLoaded", route, { once: true });
