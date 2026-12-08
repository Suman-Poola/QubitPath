// The learner's progress, saved in this browser (as ui/storage.py and ui/rewards.py do in the Python app).
//
// Keys match the Python app: completed_lessons, xp, streak, quiz_history, xp_awarded, plus flags
// wt_<lesson>_step, wt_<lesson>_done, act_<lesson>_<part>_done, act_<lesson>_done, and settings (level, name, goal).

import { ACTIVITIES, WALKTHROUGHS, XP, LEVELS } from "../data/content.js";

const STORAGE_KEY = "ancillia.progress";
const SCHEMA_VERSION = 2;

const DEFAULTS = () => ({ completed_lessons: [], xp: 0, streak: 0, quiz_history: [], xp_awarded: [], level: null });

let state = load();
const listeners = new Set();

function load() {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULTS();
    const saved = JSON.parse(raw);
    if (!saved || typeof saved !== "object" || (saved.version ?? 0) > SCHEMA_VERSION) return DEFAULTS();
    const data = { ...DEFAULTS(), ...(saved.data ?? saved) };
    if (!LEVELS.includes(data.level)) data.level = null;
    return data;
  } catch {
    return DEFAULTS(); // private window, blocked storage or a damaged value: start fresh
  }
}

function save() {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify({ version: SCHEMA_VERSION, data: state }));
  } catch {
    // Storage unavailable: progress lasts for this visit only.
  }
}

export function storageAvailable() {
  try {
    const k = "__ancillia_test__";
    window.localStorage.setItem(k, "1");
    window.localStorage.removeItem(k);
    return true;
  } catch {
    return false;
  }
}

export const get = (key) => state[key];
export const all = () => state;

export function set(key, value) {
  state[key] = value;
  changed();
}

export function update(fn) {
  fn(state);
  changed();
}

function changed() {
  save();
  for (const fn of listeners) fn(state);
}

// fn(state) runs after every change. Returns an unsubscribe function.
export function subscribe(fn) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

export function reset() {
  const level = state.level;
  state = { ...DEFAULTS(), level };
  changed();
}

// Deletes everything Ancillia keeps in this browser (progress, settings, code edits, open-tab notes) and starts
// fresh, back at the landing page's pathway choice.
export function clearAll() {
  try {
    for (const area of [window.localStorage, window.sessionStorage]) {
      for (const key of Object.keys(area)) if (key.startsWith("ancillia.") || key.startsWith("qp.")) area.removeItem(key);
    }
  } catch { /* storage blocked: nothing was saved */ }
  state = DEFAULTS();
  for (const fn of listeners) fn(state);
}

// ---------------------------------------------------------------------------
// XP: once for each thing learned (ui/rewards.py)
// ---------------------------------------------------------------------------

// Add `amount` XP the first time `token` is rewarded. Returns the XP actually added (0 if already given).
export function awardOnce(token, amount) {
  if (state.xp_awarded.includes(token)) return 0;
  state.xp_awarded.push(token);
  state.xp += amount;
  changed();
  return amount;
}

// ---------------------------------------------------------------------------
// Lessons: walkthrough steps, activity parts and completion
// ---------------------------------------------------------------------------

export const walkStep = (id) => Number(state[`wt_${id}_step`] ?? 0);
export const walkDone = (id) => Boolean(state[`wt_${id}_done`]);
export const partDone = (id, i) => Boolean(state[`act_${id}_${i}_done`]);
export const activityDone = (id) => Boolean(state[`act_${id}_done`]);
export const lessonComplete = (id) => state.completed_lessons.includes(id);

export function setWalkStep(id, i) {
  state[`wt_${id}_step`] = i;
  changed();
}

export function finishWalk(id) {
  state[`wt_${id}_done`] = true;
  completeIfMastered(id);
  changed();
}

// Mark part i of a lesson's activity done; finishes the activity (ACTIVITY_XP) when every part is.
// Returns {activityFinished, lessonCompleted}.
export function finishPart(id, i) {
  state[`act_${id}_${i}_done`] = true;
  let activityFinished = false;
  const parts = ACTIVITIES[id]?.parts ?? [];
  if (!activityDone(id) && parts.every((_, k) => partDone(id, k))) {
    state[`act_${id}_done`] = true;
    state.xp += XP.activity;
    activityFinished = true;
  }
  const lessonCompleted = completeIfMastered(id);
  changed();
  return { activityFinished, lessonCompleted };
}

function mastered(id) {
  const walk = !(id in WALKTHROUGHS) || walkDone(id);
  const act = !(id in ACTIVITIES) || activityDone(id);
  return walk && act;
}

// Complete the lesson (and give LESSON_XP) once it's mastered. True only on the call that completes it.
function completeIfMastered(id) {
  if (lessonComplete(id) || !mastered(id)) return false;
  state.completed_lessons.push(id);
  state.xp += XP.lesson;
  return true;
}

// (steps finished, steps in total), walkthrough and activity together (ui/lesson_player.py lesson_progress).
export function lessonProgress(id) {
  const nWalk = (WALKTHROUGHS[id] ?? []).length;
  const parts = ACTIVITIES[id]?.parts ?? [];
  const total = nWalk + parts.length;
  if (lessonComplete(id)) return [total, total];
  const walked = walkDone(id) ? nWalk : Math.min(Math.max(walkStep(id), 0), nWalk);
  return [walked + parts.filter((_, i) => partDone(id, i)).length, total];
}

// Where opening a lesson starts: the walkthrough step reached, else the first unfinished part. A completed lesson
// starts from the beginning, for review.
export function resumePosition(id) {
  if (lessonComplete(id)) return 0;
  const nWalk = (WALKTHROUGHS[id] ?? []).length;
  if (nWalk && !walkDone(id)) return Math.min(Math.max(walkStep(id), 0), nWalk - 1);
  const parts = ACTIVITIES[id]?.parts ?? [];
  for (let i = 0; i < parts.length; i++) if (!partDone(id, i)) return nWalk + i;
  return nWalk + parts.length;
}

// Quiz answers: [{level, question, correct, score_pct}] (Analytics in the Python app reads these).
export function recordQuiz(entry) {
  state.quiz_history.push({ ...entry, at: new Date().toISOString() });
  changed();
}
