// "Guided Lessons" (app.py "Recorded Learning" page): the pathway's lessons with their progress. Each opens in the
// focus-mode player at #/lesson/<ID>.

import { CURRICULUM, ERUDITE_TRACKS, LEVEL_META } from "../../data/content.js";
import { h, mount, button, pill, pageHeader, progressBar, radioGroup } from "../ui.js";
import * as store from "../state.js";

const TRACK_KEY = "qp.lessonTrack";
const RETURN_KEY = "qp.lessonReturn";

const savedTrack = () => { try { return sessionStorage.getItem(TRACK_KEY); } catch { return null; } };

function buttonLabel(id) {
  if (store.lessonComplete(id)) return "Review lesson";
  return store.lessonProgress(id)[0] > 0 ? "Continue lesson" : "Start lesson";
}

function open(lesson) {
  try {
    sessionStorage.setItem(RETURN_KEY, "lessons");
    if (lesson.track) sessionStorage.setItem(TRACK_KEY, lesson.track);
  } catch { /* storage unavailable */ }
  location.hash = `#/lesson/${lesson.id}`;
}

function lessonCard(lesson, level) {
  const [done, total] = store.lessonProgress(lesson.id);
  const complete = store.lessonComplete(lesson.id);
  const label = `${lesson.title}: ${done} of ${total} steps done`;
  return h("li", { class: "qp-card qp-lessons-card" },
    h("div", { class: "qp-card-tags" }, pill(lesson.id), complete ? pill("Completed ✓") : null),
    h("h3", {}, lesson.title),
    h("p", { class: "qp-muted" }, `${lesson.duration} minutes · Difficulty ${lesson.difficulty}/3`),
    h("p", {}, lesson.summary),
    h("details", { class: "qp-lessons-more" }, h("summary", {}, "Learning objectives"),
      h("ul", {}, lesson.objectives.map((o) => h("li", {}, o))),
      h("p", {}, h("a", { href: lesson.resource, target: "_blank", rel: "noopener" }, LEVEL_META[level].resource_label))),
    total ? h("div", { class: "qp-lessons-progress" }, progressBar(done / total, label),
      h("span", { class: "qp-muted" }, `${done} of ${total} steps`)) : null,
    h("div", { class: "qp-lessons-actions" }, button(buttonLabel(lesson.id), () => open(lesson), { primary: true, ariaLabel: `${buttonLabel(lesson.id)}: ${lesson.title}` })));
}

export function render(root, { level }) {
  const all = CURRICULUM[level];
  let track = ERUDITE_TRACKS.includes(savedTrack()) ? savedTrack() : ERUDITE_TRACKS[0];
  const list = h("ol", { class: "qp-lessons-list" });
  const draw = () => {
    const lessons = level === "Erudite" ? all.filter((l) => l.track === track) : all;
    mount(list, lessons.map((l) => lessonCard(l, level)));
  };
  draw();
  mount(root, h("div", { class: "qp-lessons" },
    pageHeader("Guided lessons", "Choose a pathway, open a lesson, follow its step-by-step walkthrough, do its hands-on activity, and track your progress."),
    h("h2", {}, `${level} pathway`),
    level === "Erudite"
      ? radioGroup({ legend: "Track", options: ERUDITE_TRACKS.map((t) => ({ label: t, value: t })), horizontal: true, value: track, name: "erudite-track",
        onChange: (v) => { track = v; draw(); } })
      : null,
    list));
}
