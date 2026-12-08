// The focus-mode lesson player (ui/lesson_player.py + ui/walkthroughs.py): one screen at a time, nothing else on
// the page. Steps are the walkthrough steps, then the activity parts, then a review of missed questions, then the
// summary. Route: #/lesson/<ID>.

import { CURRICULUM, WALKTHROUGHS, ACTIVITIES, SOURCES, LEVELS, XP } from "../../data/content.js";
import { h, mount, md, button, pill, feedback, progressBar, progressRing, radioGroup, circuitDiagram, circuitCode, tabs,
  codeBlock, countsChart, pct, NUDGE, uniqueId } from "../ui.js";
import { idealProbabilities, sampleCounts, byOutcome } from "../quantum.js";
import * as store from "../state.js";
import { transition } from "../transitions.js";
import { WALK_WIDGETS, partRenderer } from "../widgets/index.js";
import { codePanel } from "../ide.js";

const WRONG_TRIES_BEFORE_ANSWER = 2;
const ANALOGY_NOTE = "\u{1F9E9} Picture idea: a comparison to help you imagine it, not exactly how the real thing works.";
const RETURN_KEY = "qp.lessonReturn"; // set by the lessons page; absent means the lesson was opened from Home
let sideTab = "Code"; // the Erudite side panel the learner last chose (Code or Interactive)
const go = (path) => { location.hash = `#/${path}`; };

// ---------------------------------------------------------------------------
// Where a learner is (as steps(), hint(), next_lesson() in lesson_player.py)
// ---------------------------------------------------------------------------

export function steps(id, missed) {
  return [
    ...(WALKTHROUGHS[id] ?? []).map((_, i) => ["walk", i]),
    ...(ACTIVITIES[id]?.parts ?? []).map((_, i) => ["part", i]),
    ...missed.map((_, j) => ["review", j]),
    ["end", 0],
  ];
}

export function hint(spec, choice, wrongCount) {
  const per = spec.feedback;
  if (Array.isArray(per) && per[choice]) return per[choice];
  const hints = spec.hints || [];
  if (hints.length) return hints[Math.min(wrongCount, hints.length) - 1];
  return NUDGE;
}

export function firstSentence(text) {
  const m = /^(.+?[.!?])(\s|$)/.exec(text);
  return m ? m[1] : text;
}

function findLesson(id) {
  for (const level of LEVELS) {
    const lessons = CURRICULUM[level];
    const lesson = lessons.find((l) => l.id === id);
    if (lesson) return { lesson, level, lessons };
  }
  return null;
}

// ---------------------------------------------------------------------------
// Walkthrough step elements (ui/walkthroughs.py)
// ---------------------------------------------------------------------------

const percent = (v) => pct(v);

// A "circuit" step: pick a recipe, see the circuit, predict, run it and compare with theory.
function renderCircuit(spec) {
  const { qubits, recipes } = spec;
  const kid = Boolean(spec.kid);
  const names = Object.keys(recipes);
  let name = names[0];
  let shots = (spec.shots ?? [100])[0];
  let result = null; // {name, shots, counts}
  const predictions = {}; // per recipe
  const root = h("div", { class: "qp-lesson-circuit" });
  const diagramBox = h("div");
  const codeBox = h("div");
  const predictBox = h("div");
  const resultBox = h("div", { "aria-live": "polite", class: "qp-lesson-result" });
  const ops = () => recipes[name];

  const drawDiagram = () => mount(diagramBox,
    h("p", { class: "qp-muted" }, kid ? "Circuit picture (qubit 0 is the top line):" : "Circuit:"),
    circuitDiagram(qubits, ops(), { measure: spec.measure ?? true }));
  const drawCode = () => mount(codeBox, spec.show_code ? codeBlock(circuitCode(qubits, ops(), shots)) : null);
  const drawPredict = () => mount(predictBox, spec.predict
    ? radioGroup({ legend: "Your prediction", options: spec.predict.map((p, k) => ({ label: p, value: k })), horizontal: true, value: predictions[name] ?? null,
      name: uniqueId("predict"), onChange: (v) => { predictions[name] = v; drawResult(); } })
    : null);
  const drawResult = () => {
    if (!result || result.name !== name) return mount(resultBox);
    const probs = idealProbabilities(qubits, ops());
    const seen = byOutcome(result.counts).filter(([, c]) => c).map(([o, c]) => `${o} → ${c} (${percent(c / result.shots)})`).join(", ");
    const theory = byOutcome(probs).filter(([, p]) => p > 1e-9).map(([o, p]) => `${o} → ${percent(p)}`).join(", ");
    const out = [
      countsChart(result.counts, { title: `Results from ${result.shots} ${kid ? "tries" : "shots"}` }),
      md(`**You got:** ${seen}  \n**Theory predicts:** ${theory}`),
    ];
    const guess = predictions[name];
    if (spec.predict && guess != null) {
      const expected = probs["0"] > 0.999 ? 0 : probs["1"] > 0.999 ? 1 : 2;
      out.push(guess === expected
        ? feedback("success", "Your prediction matches what theory says!")
        : feedback("info", `Theory says: **${spec.predict[expected]}**. Compare that with your results.`));
    }
    mount(resultBox, ...out);
  };

  if (names.length > 1) {
    root.append(radioGroup({ legend: kid ? "Recipe" : "Circuit", options: names.map((n) => ({ label: n, value: n })), horizontal: true, value: name,
      name: uniqueId("recipe"), onChange: (v) => { name = v; drawDiagram(); drawCode(); drawPredict(); drawResult(); } }));
  }
  root.append(diagramBox);
  drawDiagram();
  if (spec.diagram_only) return root;

  const shotOptions = spec.shots ?? [100];
  if (shotOptions.length > 1) {
    root.append(radioGroup({ legend: kid ? "How many times?" : "Shots",
      options: shotOptions.map((s) => ({ label: kid ? `${s} times` : String(s), value: s })), horizontal: true, value: shots,
      name: uniqueId("shots"), onChange: (v) => { shots = v; drawCode(); } }));
  }
  root.append(codeBox, predictBox, button(kid ? "Run it!" : "Run on the simulator", () => {
    result = { name, shots, counts: sampleCounts(qubits, ops(), shots) };
    drawResult();
  }, { primary: true }), resultBox);
  drawCode();
  drawPredict();
  return root;
}

function sourcesLine(step) {
  const links = (step.sources ?? []).filter((k) => SOURCES[k]).map((k) => `[${SOURCES[k].title}](${SOURCES[k].url})`);
  const lines = [];
  if (links.length) lines.push(`\u{1F4DA} **Source:** ${links.join(" · ")}`);
  if (step.checked) lines.push(`✅ **Checked:** ${step.checked}`);
  return lines.length ? md(lines.join("  \n"), { cls: "qp-md qp-lesson-sources" }) : null;
}

// A widget (walkthrough or activity part), guarded so one broken widget can't break the player.
// Returns {node, cleanup, missing}.
function mountWidget(renderer, spec, ctx) {
  const el = h("div", { class: "qp-lesson-widget" });
  if (typeof renderer !== "function") {
    el.append(h("p", { class: "qp-lesson-soon", role: "note" }, "This activity is coming soon."));
    return { node: el, missing: true };
  }
  try {
    const cleanup = renderer(el, spec, ctx);
    return { node: el, cleanup: typeof cleanup === "function" ? cleanup : null };
  } catch (err) {
    console.error("Widget failed", spec, err); // reported by tools/web_check.py
    mount(el, h("p", { class: "qp-lesson-soon", role: "note" }, "This part couldn't load. You can carry on with the lesson."));
    return { node: el, missing: true };
  }
}

// ---------------------------------------------------------------------------
// The player
// ---------------------------------------------------------------------------

export function render(root, { rest }) {
  const id = rest[0];
  const found = findLesson(id);
  if (!found) { go(""); return null; }
  const { lesson, level, lessons } = found;
  if (store.get("level") !== level) { store.set("level", level); return null; } // the page re-renders for that pathway

  const returnTo = (() => { try { const v = sessionStorage.getItem(RETURN_KEY); sessionStorage.removeItem(RETURN_KEY); return v; } catch { return null; } })();
  const walk = WALKTHROUGHS[id] ?? [];
  const activity = ACTIVITIES[id];
  const parts = activity?.parts ?? [];
  const nWalk = walk.length;

  // Per-visit state (Python's lp_<id>_* keys)
  const missed = []; // [kind, index]
  const questions = {}; // qkey -> {choice, wrong: [], status, picked}
  let pos = store.resumePosition(id);
  let furthest = pos;
  const xpStart = store.get("xp");
  let celebrate = false;
  let stepCleanup = null;
  let widgetDone = false;
  let said = "";

  const live = h("div", { class: "qp-sr-only", "aria-live": "polite" });
  const toast = h("div", { class: "qp-lesson-toast", role: "status" });
  const topbar = h("div", { class: "qp-lesson-top" });
  const stepBox = h("div", { class: "qp-lesson-step", id: "qp-lesson-step" }); // inside <main id="qp-main">
  const bar = h("div", { class: "qp-lesson-bar" });
  let primary = null; // the main button, for keyboard Enter

  const say = (text) => { live.textContent = ""; setTimeout(() => { live.textContent = text; }, 60); said = text; };
  const showToast = (text) => {
    mount(toast, h("span", {}, text));
    toast.classList.add("qp-lesson-toast-on");
    setTimeout(() => toast.classList.remove("qp-lesson-toast-on"), 3500);
  };
  const sequence = () => steps(id, missed);
  const current = () => sequence()[Math.min(pos, sequence().length - 1)];

  function checkLesson(before) {
    if (!before && store.lessonComplete(id)) celebrate = true;
  }

  function goTo(to) {
    const before = store.lessonComplete(id);
    if (pos === nWalk - 1 && to === nWalk) store.finishWalk(id); // moving on from the last walkthrough step finishes it
    if (to < nWalk) store.setWalkStep(id, to);
    checkLesson(before);
    const kind = to >= pos ? "step-forward" : "step-back";
    pos = to;
    furthest = Math.max(furthest, to);
    transition(() => draw(true), kind);
  }

  // ---- questions ---------------------------------------------------------

  const qstate = (qkey) => (questions[qkey] ??= { choice: null, wrong: [], status: null, picked: null });

  function checkAnswer(qkey, spec, origin, review) {
    const q = qstate(qkey);
    if (q.choice === null) return;
    if (q.choice === spec.answer) {
      q.status = "correct";
      q.picked = q.choice;
      if (origin[0] === "part") partFinished(origin[1]);
      say("Correct!");
    } else {
      q.wrong.push(q.choice);
      if (q.wrong.length < WRONG_TRIES_BEFORE_ANSWER) say("Not quite. Try a different answer.");
      else {
        q.status = "revealed";
        q.picked = q.choice;
        if (!review && !missed.some(([k, i]) => k === origin[0] && i === origin[1])) missed.push([...origin]);
        say("Here's the right answer, and why.");
      }
    }
    draw(false);
  }

  // Returns {content, action} for a multiple-choice question.
  function question(qkey, spec, origin, review, required) {
    const q = qstate(qkey);
    const box = h("div", { class: "qp-lesson-question" });
    if (q.status) {
      box.append(md(spec.question));
      spec.options.forEach((option, i) => {
        const shown = i === spec.answer ? (q.status === "correct" ? "correct" : "missed") : i === q.picked ? "incorrect" : "neutral";
        const icon = { correct: "✔", missed: "✔", incorrect: "✕", neutral: "" }[shown];
        const spoken = { correct: "Correct answer: ", missed: "The right answer: ", incorrect: "Your answer: ", neutral: "" }[shown];
        box.append(h("div", { class: `qp-answer qp-answer-${shown}` },
          h("span", { class: "qp-answer-icon", "aria-hidden": "true" }, icon),
          h("div", {}, spoken ? h("span", { class: "qp-sr-only" }, spoken) : null, md(option, { tag: "span", inline: true }))));
      });
      if (q.status === "correct") box.append(feedback("success", spec.why));
      else {
        box.append(feedback("info", spec.why, { title: "Here's the right answer." }));
        if (!review) box.append(h("p", { class: "qp-muted" }, "This question comes back once at the end of the lesson."));
      }
      return { content: box, action: null };
    }
    const group = radioGroup({ legend: spec.question, options: spec.options.map((label, k) => ({ label, value: k })),
      value: q.choice, name: uniqueId("answer"), onChange: (v) => { q.choice = v; drawBar(); } });
    group.classList.add("qp-lesson-answer");
    box.append(group);
    if (q.choice !== null && q.wrong.includes(q.choice)) box.append(feedback("error", hint(spec, q.choice, q.wrong.length)));
    box.append(h("p", { class: "qp-kbd-hint" }, `Keyboard: press 1–${spec.options.length} to choose, Enter to check.`));
    if (q.choice === null && !required) return { content: box, action: null };
    return { content: box, action: { label: "Check", disabled: () => q.choice === null || q.wrong.includes(q.choice),
      run: () => checkAnswer(qkey, spec, origin, review) } };
  }

  // ---- screens -----------------------------------------------------------

  const heading = (text, eyebrow) => [h("p", { class: "qp-lp-eyebrow" }, eyebrow), h("h2", { tabindex: "-1", class: "qp-lesson-heading" }, text)];

  const addCleanup = (fn) => {
    const before = stepCleanup;
    stepCleanup = before ? () => { before(); fn(); } : fn;
  };

  // Erudite walkthroughs put the text on the left and code on the right: a Code tab (an editor with the step's
  // Qiskit code) and, when the step has one, an Interactive tab with its simulation.
  const sideBySide = level === "Erudite";

  function walkScreen(i) {
    const step = walk[i];
    const out = [...heading(step.title, `Guided walkthrough · Step ${i + 1} of ${nWalk}`)];
    if (step.analogy) out.push(h("p", { class: "qp-muted" }, ANALOGY_NOTE));
    out.push(md(step.body, { cls: "qp-md qp-lesson-body" }));
    let action = null;
    let interactive = null;
    const spec = step.try;
    if (spec) {
      if (spec.kind === "check") {
        const required = pos >= furthest && !store.walkDone(id);
        const q = question(`walk${i}`, spec, ["walk", i], false, required);
        out.push(q.content);
        action = q.action;
      } else if (spec.kind === "circuit") {
        interactive = guard(() => renderCircuit(spec));
      } else {
        const w = mountWidget(WALK_WIDGETS[spec.name], spec, { key: `wt_${id}_${i}`, lessonId: id, level, kid: Boolean(spec.kid) || level === "Elementary" });
        if (w.cleanup) addCleanup(w.cleanup);
        interactive = w.node;
      }
    }
    const src = sourcesLine(step);
    if (!sideBySide) {
      if (interactive) out.push(interactive);
      if (src) out.push(src);
      return { out, action };
    }
    const ide = codePanel({ lessonId: id, step: i + 1 });
    addCleanup(ide.cleanup);
    const panels = [["Code", ide.node]];
    if (interactive) {
      panels.push(["Interactive", interactive]);
      out.push(h("p", { class: "qp-muted qp-split-hint" }, "Try it: the Interactive tab has this step's simulation, and the Code tab the same idea in Qiskit."));
    }
    if (src) out.push(src);
    const side = tabs(panels, { label: "Code and interactive views", selected: sideTab, onChange: (name) => { sideTab = name; } });
    return { out: [h("div", { class: "qp-split" }, h("div", { class: "qp-split-text" }, out), h("div", { class: "qp-split-side" }, side))], action, wide: true };
  }

  function guard(fn) {
    try { return fn(); } catch (err) {
      console.error("Step failed", err); // reported by tools/web_check.py
      return h("p", { class: "qp-lesson-soon", role: "note" }, "This part couldn't load. You can carry on with the lesson.");
    }
  }

  function partFinished(i) {
    if (store.partDone(id, i)) return;
    const before = store.lessonComplete(id);
    const r = store.finishPart(id, i);
    checkLesson(before);
    if (r.activityFinished) showToast(`\u{1F389} Activity complete! +${XP.activity} XP`);
  }

  function partScreen(i) {
    const part = parts[i];
    const count = parts.length > 1 ? ` · Part ${i + 1} of ${parts.length}` : "";
    const out = [...heading(part.title, `Hands-on activity: ${activity.title}${count}`)];
    if (i === 0 && lesson.activity) out.push(h("p", { class: "qp-muted" }, lesson.activity));
    if (part.prompt) out.push(md(part.prompt, { cls: "qp-md qp-lesson-body" }));
    let action = null;
    if (part.kind === "check") {
      const q = question(`part${i}`, part, ["part", i], false, !store.partDone(id, i));
      out.push(q.content);
      action = q.action;
    } else {
      const ctx = { key: `act_${id}_${i}`, lessonId: id, level, kid: Boolean(activity.kid) || level === "Elementary",
        isDone: store.partDone(id, i), done: () => { partFinished(i); drawBar(); } };
      const w = mountWidget(partRenderer(part), part, ctx);
      if (w.cleanup) stepCleanup = w.cleanup;
      out.push(w.node);
      if (w.missing && !store.partDone(id, i)) partFinished(i); // not built yet: count it as done so the lesson can finish
      // Continue unlocks once the part is done (drawBar re-reads this when ctx.done() fires); until then the
      // learner can skip ahead.
      action = { label: "Continue", disabled: () => !store.partDone(id, i), run: () => goTo(pos + 1),
        get skip() { return !store.partDone(id, i); } };
    }
    return { out, action };
  }

  function reviewScreen(j) {
    const [kind, index] = missed[j];
    const spec = kind === "walk" ? walk[index].try : parts[index];
    const out = [...heading("One more look", `Quick review · ${j + 1} of ${missed.length}`),
      h("p", { class: "qp-muted" }, "You saw the answer to this one earlier. Try it again now.")];
    const q = question(`review_${kind}${index}`, spec, [kind, index], true, true);
    out.push(q.content);
    return { out, action: q.action };
  }

  function endScreen() {
    const completed = store.get("completed_lessons");
    const out = [];
    if (!completed.includes(id)) {
      out.push(...heading("Almost there", "Lesson summary"), md("Finish these to complete the lesson:"));
      if (nWalk && !store.walkDone(id)) {
        out.push(h("p", {}, button("Guided walkthrough →", () => goTo(store.resumePosition(id)))));
      }
      parts.forEach((part, i) => {
        if (!store.partDone(id, i)) out.push(h("p", {}, button(`Part ${i + 1}: ${part.title} →`, () => goTo(nWalk + i))));
      });
      return { out, upcoming: null };
    }
    const earned = store.get("xp") - xpStart;
    out.push(h("div", { class: `qp-lp-badge${celebrate ? " qp-celebrate" : ""}`, "aria-hidden": "true" }, "★"),
      ...heading("Lesson complete!", "Lesson summary"),
      md(`You finished **${lesson.title}**` + (earned > 0 ? ` and earned **${earned} XP**.` : ".")));
    const ids = new Set(lessons.map((x) => x.id));
    const done = completed.filter((c) => ids.has(c)).length;
    out.push(h("div", { class: "qp-lesson-summary" },
      md("**What you practised**\n\n" + lesson.objectives.slice(0, 3).map((o) => `- ${o}`).join("\n")),
      progressRing(done / ids.size, `${level} pathway`)));
    const k = lessons.findIndex((x) => x.id === id);
    const upcoming = lessons[k + 1] ?? null;
    if (upcoming) {
      out.push(h("div", { class: "qp-card" }, h("div", { class: "qp-card-tags" }, pill(upcoming.id)),
        h("h3", {}, `Up next: ${upcoming.title}`), h("p", {}, firstSentence(upcoming.summary)),
        h("p", { class: "qp-muted" }, `About ${upcoming.duration} minutes`)));
    } else {
      out.push(md(`That was the last lesson in the **${level}** pathway. \u{1F389}`));
    }
    return { out, upcoming };
  }

  // ---- drawing -----------------------------------------------------------

  let action = null;
  let upcoming = null;

  function drawBar() {
    const [kind] = current();
    const items = [];
    items.push(button("← Back", () => goTo(pos - 1), { disabled: pos === 0, cls: "qp-lesson-back" }));
    primary = null;
    if (kind === "end") {
      if (upcoming) {
        items.push(button("Done for now", close, { cls: "qp-lesson-quiet" }));
        primary = button("Next lesson →", () => openLesson(upcoming.id), { primary: true, cls: "qp-lesson-main" });
      } else primary = button("Done", close, { primary: true, cls: "qp-lesson-main" });
    } else {
      const a = action ?? { label: "Continue", disabled: () => false, run: () => goTo(pos + 1) };
      if (a.skip) items.push(button("Skip for now", () => goTo(pos + 1), { cls: "qp-lesson-quiet" }));
      primary = button(a.label, a.run, { primary: true, disabled: a.disabled(), cls: "qp-lesson-main" });
    }
    items.push(primary);
    mount(bar, h("div", { class: "qp-lesson-actions" }, items));
  }

  function openLesson(nextId) {
    try { if (returnTo) sessionStorage.setItem(RETURN_KEY, returnTo); } catch { /* ignore */ }
    go(`lesson/${nextId}`);
  }

  function close() { go(returnTo === "lessons" ? "lessons" : "home"); }

  function draw(newStep) {
    if (typeof stepCleanup === "function") { try { stepCleanup(); } catch { /* ignore */ } }
    stepCleanup = null;
    const seq = sequence();
    pos = Math.min(pos, seq.length - 1);
    const [kind, index] = seq[pos];
    let screen;
    try {
      screen = kind === "walk" ? walkScreen(index) : kind === "part" ? partScreen(index) : kind === "review" ? reviewScreen(index) : endScreen();
    } catch (err) {
      console.error(err);
      screen = { out: [h("p", { class: "qp-lesson-soon" }, "This step couldn't load. You can go on to the next one.")], action: null };
    }
    action = screen.action ?? null;
    upcoming = screen.upcoming ?? null;
    stepBox.closest(".qp-lesson")?.classList.toggle("qp-lesson-wide", Boolean(screen.wide));
    mount(stepBox, ...screen.out);
    mount(topbar,
      progressBar(seq.length > 1 ? pos / (seq.length - 1) : 1, "Lesson progress"),
      h("a", { class: "qp-btn qp-btn-small qp-lesson-dash", href: "#/home", title: "Your progress is saved on this device." }, "Dashboard"));
    drawBar();
    if (newStep) {
      window.scrollTo({ top: 0, behavior: "instant" }); // a new step starts at the top, without gliding
      stepBox.querySelector("h2")?.focus({ preventScroll: true });
    }
  }

  // Number keys pick an answer; Enter presses the main button.
  const onKey = (e) => {
    if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
    const t = e.target;
    const isRadio = t?.matches?.('input[type="radio"]');
    if (e.key === "Enter") {
      if (!(isRadio || t === document.body) || !primary || primary.disabled) return;
      e.preventDefault();
      primary.click();
      return;
    }
    if (!/^[1-9]$/.test(e.key)) return;
    const typing = t && (t.isContentEditable || ["TEXTAREA", "SELECT"].includes(t.tagName) ||
      (t.tagName === "INPUT" && !["radio", "checkbox"].includes(t.type)));
    if (typing) return;
    const option = stepBox.querySelectorAll(".qp-lesson-answer .qp-radio-option")[Number(e.key) - 1];
    if (option) {
      e.preventDefault();
      option.click();
      option.querySelector("input")?.focus();
    }
  };
  document.addEventListener("keydown", onKey, true);

  mount(root, h("div", { class: "qp-lesson" },
    topbar,
    h("h1", { class: "qp-lesson-title" }, pill(id), " ", lesson.title),
    stepBox, bar, live, toast));
  // A lesson already mastered shows its summary with a celebration only the first time it completes.
  draw(false);

  return () => {
    document.removeEventListener("keydown", onKey, true);
    if (typeof stepCleanup === "function") { try { stepCleanup(); } catch { /* ignore */ } }
  };
}
