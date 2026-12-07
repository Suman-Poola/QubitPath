// Developer gallery (not linked from the site): every widget with its real content, for checking each one.
//   #/dev/widgets                     everything on one page
//   #/dev/walk/<name>                 every walkthrough step that uses widget <name>
//   #/dev/act/<name>                  every activity part of kind/widget <name> (sort, order, check, coin_race…)
// A completed activity part logs "[dev] done <lesson> <part>" to the console.

import { ACTIVITIES, CURRICULUM, WALKTHROUGHS } from "../../data/content.js";
import { WALK_WIDGETS, partRenderer } from "../widgets/index.js";
import { h, mount, md } from "../ui.js";

const LEVEL_OF = Object.fromEntries(Object.entries(CURRICULUM).flatMap(([lvl, ls]) => ls.map((l) => [l.id, lvl])));

function walkUses(name) {
  return Object.entries(WALKTHROUGHS).flatMap(([id, steps]) =>
    steps.flatMap((s, i) => (s.try?.kind === "widget" && (!name || s.try.name === name) ? [{ id, i, spec: s.try, name: s.try.name }] : [])));
}

function actUses(name) {
  return Object.entries(ACTIVITIES).flatMap(([id, a]) =>
    a.parts.flatMap((p, i) => {
      const n = p.kind === "widget" ? p.name : p.kind;
      return !name || n === name ? [{ id, i, spec: p, name: n }] : [];
    }));
}

function frame(title, renderFn, spec, ctx) {
  const el = h("div", { class: "qp-dev-widget" });
  const box = h("section", { class: "qp-panel", style: { marginBottom: "24px" }, "data-widget": title },
    h("h2", { style: { fontSize: "1rem", fontFamily: "var(--qp-font-mono)" } }, title), el);
  if (!renderFn) {
    el.append(h("p", { class: "qp-caption" }, "Not built yet."));
    return box;
  }
  try {
    renderFn(el, spec, ctx);
  } catch (err) {
    console.error(`[dev] ${title} failed`, err);
    el.append(h("pre", { class: "qp-code" }, String(err?.stack || err)));
  }
  return box;
}

function ctxFor(id, i, kindLabel) {
  const level = LEVEL_OF[id];
  return {
    key: `dev-${kindLabel}-${id}-${i}`, lessonId: id, level, kid: level === "Elementary", isDone: false,
    done: () => console.log(`[dev] done ${id} ${i}`),
  };
}

export function render(root, { rest }) {
  const [what = "widgets", name] = rest;
  const sections = [];
  if (what === "widgets" || what === "walk") {
    for (const u of walkUses(what === "walk" ? name : null)) {
      sections.push(frame(`walk ${u.name} · ${u.id} step ${u.i + 1}`, WALK_WIDGETS[u.name], u.spec, { ...ctxFor(u.id, u.i, "walk"), kid: u.spec.kid ?? LEVEL_OF[u.id] === "Elementary" }));
    }
  }
  if (what === "widgets" || what === "act") {
    for (const u of actUses(what === "act" ? name : null)) {
      const title = `act ${u.name} · ${u.id} part ${u.i + 1}`;
      const intro = h("div", {}, u.spec.title ? h("h3", {}, u.spec.title) : null, u.spec.prompt ? md(u.spec.prompt) : null);
      const box = frame(title, partRenderer(u.spec), u.spec, ctxFor(u.id, u.i, "act"));
      box.querySelector(".qp-dev-widget").prepend(intro);
      sections.push(box);
    }
  }
  mount(root, h("div", {}, h("h1", {}, `Widget gallery: ${what}${name ? ` / ${name}` : ""}`),
    h("p", { class: "qp-caption" }, `${sections.length} widget(s)`), sections));
}
