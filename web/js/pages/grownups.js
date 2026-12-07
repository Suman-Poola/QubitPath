// "For Grown-Ups" (Python: the Responsible AI page). Privacy, accessibility, oversight and the production roadmap.
// This static version runs no AI models, forecasts or server, so the page describes what the earlier prototype did.

import { button, card, feedback, h, md, mount, pageHeader } from "../ui.js";
import { navLabel } from "../main.js";
import * as store from "../state.js";

const IBM_COURSES_URL = "https://quantum.cloud.ibm.com/learning/en/courses";
const QISKIT_DOCS_URL = "https://quantum.cloud.ibm.com/docs/en/guides";

const ROADMAP = [
  ["Identity and roles", "Student, tutor, parent/guardian, instructor, and administrator permissions", "High"],
  ["Persistent database", "Encrypted learner profiles, progress events, content, and audit logs", "High"],
  ["Live-session APIs", "OAuth integration for Zoom, Teams, or Google Meet", "High"],
  ["Content management", "Instructor upload, captioning, transcripts, versioning, and moderation", "High"],
  ["Model evaluation", "Real holdout data, subgroup analysis, calibration, drift monitoring, and tutor review", "High"],
  ["Accessibility", "Keyboard navigation, captions, transcripts, readable contrast, and screen-reader testing", "High"],
  ["Security", "Secret management, least privilege, rate limiting, backups, and incident response", "High"],
  ["Age-appropriate controls", "Parental consent, content filtering per pathway, and COPPA-aware data handling for younger learners", "High"],
  ["Optional LLM tutor", "Grounded generation, citation checks, refusal behavior, and age-appropriate controls", "Medium"],
  ["Real quantum hardware", "IBM Quantum credentials, job limits, cost controls, and queue feedback", "Medium"],
];

const GUARDRAILS = [
  { icon: "🔒", title: "Privacy", text: "Minimize data collection, encrypt records, define retention limits, and obtain consent for recordings and, for younger learners, parental consent." },
  { icon: "🧑‍🏫", title: "Human oversight", text: "Never use a risk score as an automatic grade or penalty. Let tutors review context and learner preferences." },
  { icon: "📐", title: "Evaluation", text: "Measure learning gains, calibration, false alerts, accessibility, and performance across every age pathway." },
];

const WHAT_IT_DOES = `
- The earlier Python prototype used **synthetic data** to demonstrate progress forecasting and learner-support risk prediction. This version does not run forecasts or risk predictions.
- The planned tutor uses a **curated retrieval tutor** rather than pretending that a generic language model is always correct. This version does not run a tutor yet.
- The earlier prototype used a small **epsilon-greedy bandit** to learn which teaching format receives positive feedback. This version does not learn from feedback.
- Saves learning progress (finished lessons, XP, quiz scores, and your chosen pathway) **in this browser on this device**, not in an account. Professor Qubit chats and teaching-strategy feedback, when they are added, will last for this visit only.
`;

const link = (label, href) =>
  h("a", { class: "qp-btn", href, target: "_blank", rel: "noopener", "aria-label": `${label} (opens in a new tab)` }, label);

function roadmapTable() {
  return h("div", {},
    h("table", { class: "qp-table" },
      h("thead", {}, h("tr", {}, ["Capability", "Production requirement", "Priority"].map((t) => h("th", { scope: "col" }, t)))),
      h("tbody", {}, ROADMAP.map(([capability, requirement, priority]) =>
        h("tr", {}, h("th", { scope: "row" }, capability), h("td", {}, requirement), h("td", {}, priority))))));
}

export function render(root, { level } = {}) {
  const saving = store.storageAvailable();
  const status = h("p", { class: "qp-muted", "aria-live": "polite" });

  const reset = () => {
    store.reset();
    status.textContent = "Progress on this device has been reset.";
  };

  const subtitle = level === "Erudite"
    ? "Build learner trust through transparency, privacy, accessibility, evaluation, and human oversight."
    : "What this prototype does with your family's data, and what a real product still needs to add.";

  mount(root, h("div", { class: "qp-narrow" },
    pageHeader(navLabel("Responsible AI"), subtitle),
    card({ text: "This version of Ancillia keeps your progress only in this browser. It has no accounts, sends nothing to a server, and doesn't run the AI tutor yet." }),

    h("h2", {}, "What this prototype does"),
    md(WHAT_IT_DOES),

    h("h2", {}, "Progress saved on this device"),
    saving === false
      ? feedback("warning", "This browser is blocking site storage, so progress only lasts until the page is closed.")
      : h("p", {}, "Clearing this browser's site data also clears it. Resetting starts every pathway from the beginning."),
    h("div", { class: "qp-row" }, button("Reset progress on this device", reset)),
    status,

    h("h2", {}, "What a production platform still needs"),
    roadmapTable(),

    h("h2", {}, "Guardrails"),
    h("div", { class: "qp-grid" }, GUARDRAILS.map((g) => card({ icon: g.icon, title: g.title, text: g.text }))),

    h("h2", {}, "Official learning references"),
    h("div", { class: "qp-row" },
      link("IBM Quantum Learning catalog", IBM_COURSES_URL),
      link("Qiskit documentation", QISKIT_DOCS_URL)),
  ));
}
