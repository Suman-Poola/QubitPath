// The registry of interactive widgets used by the lesson player.
//
// Contract for every widget (walkthrough "try" widgets and activity parts alike):
//
//   render(el, spec, ctx)
//     el    an empty <div> to build the widget in (use ui.js helpers; style with your own CSS file)
//     spec  the widget's data from content.js: a walkthrough step's `try` object, or an activity part
//     ctx   { key,        a string unique to this lesson step, for element ids and remembering choices
//             lessonId,   e.g. "HF2"
//             level,      "Elementary" | "Proficient" | "Erudite"
//             kid,        true for Elementary-style wording (spec.kid or the Elementary level)
//             done(),     ACTIVITY PARTS ONLY: call once the learner has completed the part (as the Python
//                         widget returning True). Calling it more than once is harmless.
//             isDone,     true if this part was already completed on an earlier visit
//           }
//   It may return a cleanup function (stop timers, animations).
//
// Walkthrough widgets are explorations: they never call done().

import { WIDGETS as WALK_A } from "./walkthrough-a.js";
import { WIDGETS as WALK_B } from "./walkthrough-b.js";
import { WIDGETS as ACT_A, KINDS } from "./activity-a.js";
import { WIDGETS as ACT_B } from "./activity-b.js";

export const WALK_WIDGETS = { ...WALK_A, ...WALK_B };
export const ACTIVITY_WIDGETS = { ...ACT_A, ...ACT_B };
export const PART_KINDS = KINDS;

// The renderer for an activity part ({kind: "widget", name} or {kind: "sort" | "order" | "check"}).
export function partRenderer(part) {
  return part.kind === "widget" ? ACTIVITY_WIDGETS[part.name] : PART_KINDS[part.kind];
}
