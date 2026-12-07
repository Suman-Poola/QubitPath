// Analytics (#/analytics; "My Progress" for Elementary, "My Stats" for Proficient): the learner's own numbers, from
// app.py's "Analytics" page. The AI parts (4-week forecast, support status, the models' feature importance) are left
// out with the models; everything here comes from saved progress.

import { CURRICULUM, LEVELS, LEVEL_META } from "../../data/content.js";
import { h, mount, pageHeader, barChart, button, feedback, escapeXml } from "../ui.js";
import { navLabel } from "../main.js";
import * as store from "../state.js";

const DEFAULT_NAME = "Quantum Explorer";

// Skill coverage: which lessons count towards each skill, and how a skill's score grows (app.py).
const SKILLS = [
  ["Foundations", ["EL1", "EL2", "MS1", "MS2", "HF1", "HF2"], 20, 13],
  ["Circuits & gates", ["EL3", "MS3", "HF3", "HF4"], 20, 20],
  ["Entanglement", ["EL4", "MS4", "HA2", "HA3"], 20, 20],
  ["Algorithms", ["HA4", "HR2", "HR3"], 15, 28],
  ["Quantum math", ["HA1", "HR1", "HR4"], 15, 28],
];

// Quiz-history bars take their pathway's color; a legend and the table name the pathway too.
const LEVEL_COLOR = { Elementary: "var(--qp-brand-bright)", Proficient: "var(--qp-brand-alt)", Erudite: "var(--qp-primary)" };

export function skillScores(completed) {
  const done = new Set(completed);
  return SKILLS.map(([skill, ids, base, step]) => [skill, Math.min(100, base + step * ids.filter((id) => done.has(id)).length)]);
}

// The learner's real quiz average (all attempts), or null before any quiz.
export function quizAverage(history) {
  return history.length ? history.reduce((s, q) => s + q.score_pct, 0) / history.length : null;
}

// The first unfinished lesson in this pathway, else in any pathway (app.py find_recommended_lesson).
export function recommendedLesson(level, completed) {
  for (const lvl of [level, ...LEVELS]) {
    const next = CURRICULUM[lvl].find((l) => !completed.includes(l.id));
    if (next) return next;
  }
  return CURRICULUM.Erudite.at(-1);
}

// A CSV cell that spreadsheet apps show as text, never run as a formula (ui/safety.py spreadsheet_safe).
export function spreadsheetSafe(value) {
  return typeof value === "string" && /^[=+\-@\t\r]/.test(value) ? `'${value}` : value;
}

function csvCell(value) {
  const s = value === null || value === undefined ? "" : String(spreadsheetSafe(value));
  return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

function metric(label, value, note = "") {
  return h("div", { class: "qp-an-metric" }, h("span", { class: "qp-muted" }, label), h("b", {}, value),
    note ? h("span", { class: "qp-muted qp-an-note" }, note) : null);
}

// A radar (spider) chart of the skill scores, 0–100, with a text alternative; the table below repeats the numbers.
function radar(scores) {
  const size = 360, c = size / 2, r = 120;
  const n = scores.length;
  const point = (k, value) => {
    const a = -Math.PI / 2 + (2 * Math.PI * k) / n;
    return [c + (r * value / 100) * Math.cos(a), c + (r * value / 100) * Math.sin(a)];
  };
  const ring = (v) => scores.map((_, k) => point(k, v).map((x) => x.toFixed(1)).join(",")).join(" ");
  let svg = [25, 50, 75, 100].map((v) => `<polygon class="qp-an-ring" points="${ring(v)}"/>`).join("");
  svg += scores.map((_, k) => { const [x, y] = point(k, 100); return `<line class="qp-an-spoke" x1="${c}" y1="${c}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}"/>`; }).join("");
  svg += `<polygon class="qp-an-shape" points="${scores.map(([, v], k) => point(k, v).map((x) => x.toFixed(1)).join(",")).join(" ")}"/>`;
  svg += scores.map(([, v], k) => { const [x, y] = point(k, v); return `<circle class="qp-an-dot" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="4"/>`; }).join("");
  svg += scores.map(([skill], k) => {
    const [x, y] = point(k, 118);
    const anchor = Math.abs(x - c) < 4 ? "middle" : x > c ? "start" : "end";
    return `<text class="qp-an-axis" x="${x.toFixed(1)}" y="${(y + (y < c ? -4 : 14)).toFixed(1)}" text-anchor="${anchor}">${escapeXml(skill)}</text>`;
  }).join("");
  const label = `Skill coverage: ${scores.map(([s, v]) => `${s} ${v}`).join(", ")} out of 100`;
  return h("figure", { class: "qp-chart qp-an-radar" }, h("figcaption", {}, "Skill coverage profile (all pathways)"),
    h("div", { role: "img", "aria-label": label, html: `<svg viewBox="-70 0 ${size + 140} ${size}" width="100%">${svg}</svg>` }));
}

function table(head, rows) {
  return h("table", { class: "qp-table" },
    h("thead", {}, h("tr", {}, head.map((x, k) => h("th", { scope: "col", class: k ? "qp-num" : null }, x)))),
    h("tbody", {}, rows.map((row) => h("tr", {}, row.map((x, k) => h(k ? "td" : "th", k ? { class: "qp-num" } : { scope: "row" }, x))))));
}

function quizHistory(history) {
  if (!history.length) return feedback("info", "Complete a quiz to populate the quiz-history chart.");
  const used = LEVELS.filter((l) => history.some((q) => q.level === l));
  return h("div", {},
    barChart(history.map((q, k) => ({ label: String(k + 1), value: q.score_pct, color: LEVEL_COLOR[q.level] })),
      { title: "Quiz history (score % by attempt)", max: 100, format: (v) => `${Math.round(v)}%` }),
    h("p", { class: "qp-an-legend" }, used.map((l) => h("span", {}, h("i", { style: { background: LEVEL_COLOR[l] }, "aria-hidden": "true" }), l))),
    h("details", {}, h("summary", {}, "Show as a table"),
      table(["Attempt", "Pathway", "Score", "Date"], history.map((q, k) => [String(k + 1), q.level, `${Math.round(q.score_pct)}%`,
        q.at ? new Date(q.at).toLocaleString() : "—"]))));
}

function download(name, type, text) {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = h("a", { href: url, download: name });
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// "2026-12-07T09:30:00" in the learner's own time zone, as app.py's datetime.now().isoformat(timespec="seconds").
function localTimestamp(now = new Date()) {
  return new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 19);
}

function report(level) {
  const completed = store.get("completed_lessons");
  return {
    learner: store.get("name") || DEFAULT_NAME,
    pathway: level,
    goal: store.get(`goal_${level}`) || LEVEL_META[level].goal_options[0],
    generated_at: localTimestamp(),
    lessons_completed: completed,
    quiz_average: quizAverage(store.get("quiz_history")),
    xp: store.get("xp"),
    recommended_next_lesson: recommendedLesson(level, completed).id,
  };
}

export function render(root, { level }) {
  const completed = store.get("completed_lessons");
  const history = store.get("quiz_history");
  const levelIds = CURRICULUM[level].map((l) => l.id);
  const levelDone = levelIds.filter((id) => completed.includes(id)).length;
  const allTotal = LEVELS.reduce((n, l) => n + CURRICULUM[l].length, 0);
  const avg = quizAverage(history);
  const scores = skillScores(completed);

  mount(root, h("div", { class: "qp-an" },
    pageHeader(`${navLabel("Analytics")}: learning dashboard`, "Your lessons, quizzes and skills, from the progress saved in this browser."),
    h("div", { class: "qp-an-metrics" },
      metric(`${level} lessons`, `${levelDone}/${levelIds.length}`),
      metric("Quiz average", avg === null ? "—" : `${Math.round(avg)}%`),
      metric("XP", String(store.get("xp"))),
      metric("All pathways", `${completed.length}/${allTotal}`, "lessons completed")),
    h("div", { class: "qp-an-cols" },
      h("section", { class: "qp-panel" }, h("h2", {}, "Weekly activity"),
        feedback("info", "Your weekly study time will show here once Ancillia starts recording it. Nothing is tracked yet.")),
      h("section", { class: "qp-panel" }, h("h2", {}, "Quiz history"), quizHistory(history))),
    h("section", { class: "qp-panel" }, h("h2", {}, "Skills"),
      h("div", { class: "qp-an-cols" },
        radar(scores),
        h("div", {},
          table(["Skill", "Score"], scores.map(([s, v]) => [s, String(v)])),
          h("p", { class: "qp-muted" }, "Each skill grows as you complete the lessons that teach it, in any pathway.")))),
    h("section", { class: "qp-panel" }, h("h2", {}, "Learner report"),
      h("p", { class: "qp-muted" }, "Download your progress to share with a parent or teacher. It's made in your browser; nothing is sent anywhere."),
      h("div", { class: "qp-row" },
        button("Download learner report (JSON)", () => download("ancillia_learner_report.json", "application/json",
          JSON.stringify(report(level), null, 2))),
        button("Download learner report (CSV)", () => {
          const r = report(level);
          const row = { ...r, lessons_completed: r.lessons_completed.join(",") };
          download("ancillia_learner_report.csv", "text/csv",
            `${Object.keys(row).join(",")}\n${Object.values(row).map(csvCell).join(",")}\n`);
        })))));
}
