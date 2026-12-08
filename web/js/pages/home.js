// Home (#/home): the one Continue button, the pathway as a path of lessons, XP and progress
// (app.py "Home" page and ui/home.py). The AI forecast and teaching strategy are left out.

import { CURRICULUM, LEVEL_META } from "../../data/content.js";
import { h, mount, md, pageHeader, button, pill, progressBar, progressRing } from "../ui.js";
import { navLabel, go } from "../main.js";
import * as store from "../state.js";

const DEFAULT_NAME = "Quantum Explorer";
const MAX_NAME_CHARS = 60; // as in app.py

const STATE_MARK = { done: ["✓", "Done"], started: ["…", "In progress"], next: ["▶", "Up next"], todo: ["", "Not started"] };

// The lesson Continue opens: the first one in progress, else the first not done; null when all are done.
export function continueTarget(lessons) {
  const open = lessons.filter((x) => !store.lessonComplete(x.id));
  return open.find((x) => store.lessonProgress(x.id)[0] > 0) ?? open[0] ?? null;
}

function lessonState(id, targetId) {
  if (store.lessonComplete(id)) return "done";
  if (store.lessonProgress(id)[0] > 0) return "started";
  return id === targetId ? "next" : "todo";
}

function minutesLeft(lesson) {
  const [done, total] = store.lessonProgress(lesson.id);
  return total ? Math.max(1, Math.ceil(lesson.duration * (1 - done / total))) : lesson.duration;
}

function continueCard(lesson, level, goal) {
  if (!lesson) {
    return h("section", { class: "qp-panel qp-home-continue" },
      h("p", { class: "qp-lp-eyebrow" }, `${level} pathway`),
      h("h2", {}, `You've finished every ${level} lesson! 🎉`),
      h("p", {}, "Pick any lesson below to review it, or try the quiz to check what you remember."));
  }
  const [done, total] = store.lessonProgress(lesson.id);
  const meta = done
    ? `${done} of ${total} steps done · about ${minutesLeft(lesson)} min left`
    : `About ${lesson.duration} minutes`;
  return h("section", { class: "qp-panel qp-home-continue" },
    h("p", { class: "qp-lp-eyebrow" }, done ? "Continue where you left off" : "Up next"),
    h("h2", { class: "qp-home-title" }, pill(lesson.id), " ", lesson.title),
    md(lesson.summary),
    done ? progressBar(done / total, `${lesson.title} progress`) : null,
    h("p", { class: "qp-muted" }, `${meta} · Goal: ${goal}`),
    button(done ? "▶ Continue lesson" : "▶ Start lesson", () => go(`lesson/${lesson.id}`), { primary: true, cls: "qp-home-go" }));
}

function pathList(lessons, level, targetId) {
  const items = [];
  let track = null;
  lessons.forEach((lesson, n) => {
    if (lesson.track && lesson.track !== track) {
      track = lesson.track;
      items.push(h("li", { class: "qp-path-track", "aria-hidden": "true" }, track));
    }
    const shown = lessonState(lesson.id, targetId);
    const [mark, word] = STATE_MARK[shown];
    let detail = word;
    if (shown === "started") {
      const [d, t] = store.lessonProgress(lesson.id);
      detail = `${word}: ${d} of ${t} steps`;
    }
    items.push(h("li", { class: `qp-node qp-node-${shown === "next" || shown === "started" ? "current" : shown}` },
      h("span", { class: "qp-node-mark", "aria-hidden": "true" }, mark || n + 1),
      h("a", { class: "qp-node-body qp-home-node", href: `#/lesson/${lesson.id}`,
        title: `Lesson ${n + 1} of ${lessons.length} in the ${level} pathway` },
      h("b", {}, `${lesson.id} · ${lesson.title}`),
      h("span", { class: "qp-muted" }, `${detail} · ${lesson.duration} min`))));
  });
  return h("ol", { class: "qp-path", "aria-label": `${level} lessons` }, items);
}

// The learner's display name and goal (the Python app's sidebar settings), saved with their progress.
// Changes apply when a field is left or a goal picked, so typing isn't interrupted by re-rendering.
function settings(level, rerender) {
  const nameId = "qp-home-name", goalId = "qp-home-goal";
  const name = h("input", { id: nameId, type: "text", maxlength: MAX_NAME_CHARS, autocomplete: "off", "aria-describedby": `${nameId}-hint`,
    value: store.get("name") || DEFAULT_NAME });
  name.addEventListener("change", () => {
    store.set("name", name.value.trim().slice(0, MAX_NAME_CHARS) || null);
    rerender();
  });
  const goal = h("select", { id: goalId }, LEVEL_META[level].goal_options.map((g) =>
    h("option", { value: g, selected: g === (store.get(`goal_${level}`) || LEVEL_META[level].goal_options[0]) }, g)));
  goal.addEventListener("change", () => {
    store.set(`goal_${level}`, goal.value);
    rerender();
  });
  return h("details", { class: "qp-home-settings" }, h("summary", {}, "Your settings"),
    h("div", { class: "qp-field" }, h("label", { for: nameId }, "Your name"), name,
      h("p", { class: "qp-caption", id: `${nameId}-hint` }, "A nickname is fine. It stays on this device.")),
    h("div", { class: "qp-field" }, h("label", { for: goalId }, "Your goal"), goal));
}

function stat(label, value) {
  return h("div", { class: "qp-home-stat" }, h("span", { class: "qp-muted" }, label), h("b", {}, String(value)));
}

export function render(root, params) {
  const { level } = params;
  const lessons = CURRICULUM[level];
  const name = store.get("name") || DEFAULT_NAME;
  const goal = store.get(`goal_${level}`) || LEVEL_META[level].goal_options[0];
  const levelDone = lessons.filter((x) => store.lessonComplete(x.id)).length;
  const target = continueTarget(lessons);

  const explore = [
    ["Recorded Learning", "lessons", "Step-by-step walkthroughs, lesson notes, activities, and official references."],
    ["Quiz & Games", "quiz", "Quick quizzes and mini-games that check what you've learned."],
    ["Quantum Lab", "lab", "Build and simulate quantum circuits with sampled measurements."],
  ];

  mount(root,
    h("div", { class: "qp-home" },
      pageHeader(`Welcome, ${name} 👋`,
        `${LEVEL_META[level].icon} ${level} pathway · ${levelDone} of ${lessons.length} lessons complete`),
      continueCard(target, level, goal),
      h("div", { class: "qp-home-cols" },
        h("section", {}, h("h2", {}, `Your ${level} path`), pathList(lessons, level, target?.id)),
        h("aside", { class: "qp-home-side" }, h("h2", {}, "Your progress"),
          progressRing(levelDone / lessons.length, `${level} pathway`, 96),
          h("div", { class: "qp-home-stats" }, stat("XP", store.get("xp")), stat("Day streak", store.get("streak"))),
          settings(level, () => render(root, params)))),
      h("h2", {}, "Explore the platform"),
      h("div", { class: "qp-grid" }, explore.map(([key, route, text]) =>
        h("div", { class: "qp-home-explore" },
          h("a", { class: "qp-btn", href: `#/${route}` }, navLabel(key)),
          h("p", { class: "qp-muted" }, text))))));
}
