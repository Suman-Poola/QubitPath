"""Focus mode for one lesson: its walkthrough steps, then its hands-on activity parts, one screen at a time.

A lesson opens here from Home or the lessons page, or from its own URL
(``?page=lesson&level=elementary&lesson=EL2``, ui/navigation.py). Nothing else is
on screen: no sidebar and no page links, only Close (progress is saved), a thin
progress bar, the step, and a bar pinned to the bottom with Back and the one
main action. On a keyboard, Enter presses the main action and 1-9 pick an answer.

The player reads and writes the same progress flags as the lessons page, so the
two views always agree: ``wt_<id>_step`` and ``wt_<id>_done`` for the walkthrough,
``act_<id>_<i>_done`` and ``act_<id>_done`` for the activity. Everything else it
keeps (``lp_<id>_*``: position, answers, missed questions) lasts for the visit.

Multiple-choice questions use a feedback ladder. A wrong answer says so and lets
the learner try again, with the content's own hint when it has one. A second
wrong answer shows the right one and why, and the question comes back once at
the end of the lesson. A lesson completes (ui/rewards.py) when its walkthrough
and activity are done; a summary screen then offers the next lesson.

The player is a fragment, so moving between steps reruns only the player.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from html import escape
from typing import Any

import streamlit as st

from ui.activities import finish_activity, part_done_key, part_renderer
from ui.activity_content import ACTIVITIES
from ui.components import action_bar, answer_option_md, card, feedback_md, pill_html, progress_bar_html, progress_ring_html
from ui.navigation import OPEN_KEY, PAGE_KEY, PATHWAY_PAGE, select_lesson
from ui.rewards import ACTIVITY_XP, complete_if_mastered
from ui.storage import save_progress
from ui.walkthrough_content import WALKTHROUGHS
from ui.walkthrough_widgets import WIDGETS
from ui.walkthroughs import ANALOGY_NOTE, render_circuit, render_sources

# What the walkthroughs already say after a wrong answer; used when the content has no hint of its own.
NUDGE = "Not quite. Have another look and try a different answer."
WRONG_TRIES_BEFORE_ANSWER = 2
RETURN_KEY = "lesson_return_page"
HOME_PAGE = "Home"

Step = tuple[str, int]  # ("walk", i), ("part", i), ("review", j) or ("end", 0)


def _k(lesson_id: str, name: str) -> str:
    return f"lp_{lesson_id}_{name}"


def _walk(lesson_id: str) -> list[dict[str, Any]]:
    return WALKTHROUGHS.get(lesson_id, [])


def _parts(lesson_id: str) -> list[dict[str, Any]]:
    return ACTIVITIES.get(lesson_id, {}).get("parts", [])


# ---------------------------------------------------------------------------
# Where a learner is (pure functions of the state, tested in tests/test_lesson_player.py)
# ---------------------------------------------------------------------------

def steps(lesson_id: str, state: Mapping[str, Any]) -> list[Step]:
    """The player's screens: walkthrough steps, activity parts, a review of missed questions, then the summary."""
    missed = state.get(_k(lesson_id, "missed"), [])
    return (
        [("walk", i) for i in range(len(_walk(lesson_id)))]
        + [("part", i) for i in range(len(_parts(lesson_id)))]
        + [("review", j) for j in range(len(missed))]
        + [("end", 0)]
    )


def resume_position(lesson_id: str, state: Mapping[str, Any]) -> int:
    """Where opening a lesson starts: the walkthrough step reached, else the first unfinished part.

    A completed lesson starts from the beginning, for review.
    """
    if lesson_id in state.get("completed_lessons", []):
        return 0
    n_walk = len(_walk(lesson_id))
    if n_walk and not state.get(f"wt_{lesson_id}_done"):
        return min(max(int(state.get(f"wt_{lesson_id}_step", 0)), 0), n_walk - 1)
    for i in range(len(_parts(lesson_id))):
        if not state.get(part_done_key(lesson_id, i)):
            return n_walk + i
    return n_walk + len(_parts(lesson_id))


def lesson_progress(lesson_id: str, state: Mapping[str, Any]) -> tuple[int, int]:
    """(steps finished, steps in total), walkthrough and activity together."""
    n_walk, parts = len(_walk(lesson_id)), _parts(lesson_id)
    if lesson_id in state.get("completed_lessons", []):
        return n_walk + len(parts), n_walk + len(parts)
    walked = n_walk if state.get(f"wt_{lesson_id}_done") else min(max(int(state.get(f"wt_{lesson_id}_step", 0)), 0), n_walk)
    return walked + sum(bool(state.get(part_done_key(lesson_id, i))) for i in range(len(parts))), n_walk + len(parts)


def next_lesson(lesson_id: str, lessons: Sequence[dict[str, Any]]) -> dict[str, Any] | None:
    ids = [x["id"] for x in lessons]
    i = ids.index(lesson_id)
    return lessons[i + 1] if i + 1 < len(lessons) else None


def hint(spec: Mapping[str, Any], choice: int, wrong_count: int) -> str:
    """What to say after a wrong answer: the content's feedback for that option, else its next hint, else NUDGE.

    Content may add ``feedback`` (one string per option) or ``hints`` (a list, gentlest first) to a check;
    none does yet (docs/content-review.md).
    """
    per_option = spec.get("feedback")
    if isinstance(per_option, list) and choice < len(per_option) and per_option[choice]:
        return per_option[choice]
    hints = spec.get("hints") or []
    if hints:
        return hints[min(wrong_count, len(hints)) - 1]
    return NUDGE


def first_sentence(text: str) -> str:
    match = re.match(r"(.+?[.!?])(\s|$)", text)
    return match.group(1) if match else text


# ---------------------------------------------------------------------------
# Opening and closing (on_click callbacks)
# ---------------------------------------------------------------------------

def open_lesson(lesson_id: str) -> None:
    """Open a lesson in the player where the learner left off. Closing it returns to the current page."""
    state = st.session_state
    if not state.get(OPEN_KEY):
        state[RETURN_KEY] = state.get(PAGE_KEY)
    for name in ("pos", "furthest", "xp_start", "celebrate"):
        state.pop(_k(lesson_id, name), None)
    state[OPEN_KEY] = lesson_id


def close_lesson(level: str, lesson: dict[str, Any]) -> None:
    state = st.session_state
    state.pop(OPEN_KEY, None)
    # The sidebar's page radio isn't drawn in focus mode, so set the page again rather than rely on it.
    state[PAGE_KEY] = state.pop(RETURN_KEY, None) or HOME_PAGE
    if state[PAGE_KEY] == PATHWAY_PAGE:
        select_lesson(level, lesson)


def go_to_dashboard() -> None:
    """Leave the lesson for the learner's dashboard (Home), wherever the lesson was opened from."""
    state = st.session_state
    state.pop(OPEN_KEY, None)
    state.pop(RETURN_KEY, None)
    state[PAGE_KEY] = HOME_PAGE


def _go(lesson_id: str, to: int) -> None:
    state = st.session_state
    n_walk = len(_walk(lesson_id))
    if state.get(_k(lesson_id, "pos")) == n_walk - 1 and to == n_walk:
        state[f"wt_{lesson_id}_done"] = True  # moving on from the last walkthrough step finishes it
    if to < n_walk:
        state[f"wt_{lesson_id}_step"] = to
    state[_k(lesson_id, "pos")] = to
    state[_k(lesson_id, "furthest")] = max(state.get(_k(lesson_id, "furthest"), 0), to)


def _say(lesson_id: str, text: str) -> None:
    """Queue a sentence for screen readers (the lesson's live region)."""
    n = st.session_state.get(_k(lesson_id, "said"), (0, ""))[0]
    st.session_state[_k(lesson_id, "said")] = (n + 1, text)


# ---------------------------------------------------------------------------
# Questions
# ---------------------------------------------------------------------------

@dataclass
class _Action:
    """The main button: its label, what it does and whether it can be pressed yet."""

    label: str
    on_click: Callable[..., None]
    args: tuple[Any, ...] = ()
    disabled: bool = False
    skip: bool = False  # also offer "Skip for now"


def _check(qkey: str, spec: dict[str, Any], lesson_id: str, origin: Step, review: bool) -> None:
    state = st.session_state
    choice = state.get(f"{qkey}_choice")
    if choice is None:
        return
    if choice == spec["answer"]:
        state[f"{qkey}_status"], state[f"{qkey}_picked"] = "correct", choice
        if origin[0] == "part":
            state[part_done_key(lesson_id, origin[1])] = True
        _say(lesson_id, "Correct!")
        return
    wrong = state.setdefault(f"{qkey}_wrong", [])
    wrong.append(choice)
    if len(wrong) < WRONG_TRIES_BEFORE_ANSWER:
        _say(lesson_id, "Not quite. Try a different answer.")
        return
    state[f"{qkey}_status"], state[f"{qkey}_picked"] = "revealed", choice
    if not review:
        missed = state.setdefault(_k(lesson_id, "missed"), [])
        if list(origin) not in missed:
            missed.append(list(origin))
    _say(lesson_id, "Here's the right answer, and why.")


def _question(qkey: str, spec: dict[str, Any], *, lesson_id: str, origin: Step, review: bool, required: bool) -> _Action | None:
    """A multiple-choice question. Returns the Check action while it's open; None once answered (Continue)."""
    state = st.session_state
    options, answer = spec["options"], spec["answer"]
    status = state.get(f"{qkey}_status")
    if status in ("correct", "revealed"):
        picked = state.get(f"{qkey}_picked")
        st.markdown(spec["question"])
        for i, option in enumerate(options):
            if i == answer:
                shown = "correct" if status == "correct" else "missed"
            else:
                shown = "incorrect" if i == picked else "neutral"
            answer_option_md(option, shown, key=f"{qkey}_{i}")
        if status == "correct":
            feedback_md("success", spec["why"], key=qkey)
        else:
            feedback_md("info", spec["why"], key=qkey, title="Here's the right answer.")
            if not review:
                st.caption("This question comes back once at the end of the lesson.")
        return None

    with st.container(key="lp_answer"):
        choice = st.radio(spec["question"], range(len(options)), format_func=lambda i: options[i], index=None,
                          key=f"{qkey}_choice")
    wrong = state.get(f"{qkey}_wrong", [])
    if choice is not None and choice in wrong:
        feedback_md("error", hint(spec, choice, len(wrong)), key=qkey)
    st.markdown(f'<p class="qp-kbd-hint">Keyboard: press 1–{len(options)} to choose, Enter to check.</p>',
                unsafe_allow_html=True)
    if choice is None and not required:
        return None
    return _Action("Check", _check, (qkey, spec, lesson_id, origin, review), disabled=choice is None or choice in wrong)


# ---------------------------------------------------------------------------
# Screens
# ---------------------------------------------------------------------------

def _heading(text: str, eyebrow: str, step_id: str) -> None:
    # The marker tells the focus script which step this heading belongs to (see _KEYS_JS).
    st.markdown(f'<span class="qp-step-marker" data-step="{escape(step_id)}"></span>'
                f'<p class="qp-lp-eyebrow">{escape(eyebrow)}</p>', unsafe_allow_html=True)
    st.header(text, anchor=False)


def _walk_screen(lesson: dict[str, Any], i: int, step_id: str, at_frontier: bool) -> _Action | None:
    lesson_id = lesson["id"]
    walk = _walk(lesson_id)
    step = walk[i]
    _heading(step["title"], f"Guided walkthrough · Step {i + 1} of {len(walk)}", step_id)
    if step.get("analogy"):
        st.caption(ANALOGY_NOTE)
    st.markdown(step["body"])
    action = None
    spec = step.get("try")
    if spec:
        key = f"wt_{lesson_id}_{i}"  # the lessons page's keys, so experiment results carry over
        if spec["kind"] == "check":
            required = at_frontier and not st.session_state.get(f"wt_{lesson_id}_done")
            action = _question(_k(lesson_id, f"walk{i}"), spec, lesson_id=lesson_id, origin=("walk", i),
                               review=False, required=required)
        elif spec["kind"] == "circuit":
            render_circuit(key, spec)
        else:
            WIDGETS[spec["name"]](key, spec)
    render_sources(step)
    return action


def _part_screen(lesson: dict[str, Any], i: int, step_id: str, pos: int) -> _Action | None:
    lesson_id = lesson["id"]
    activity = ACTIVITIES[lesson_id]
    parts = activity["parts"]
    part = parts[i]
    count = f" · Part {i + 1} of {len(parts)}" if len(parts) > 1 else ""
    _heading(part["title"], f"Hands-on activity: {activity['title']}{count}", step_id)
    if i == 0 and lesson.get("activity"):
        st.caption(lesson["activity"])
    if part.get("prompt"):
        st.markdown(part["prompt"])
    done_key = part_done_key(lesson_id, i)
    if part["kind"] == "check":
        action = _question(_k(lesson_id, f"part{i}"), part, lesson_id=lesson_id, origin=("part", i),
                           review=False, required=not st.session_state.get(done_key))
    else:
        if part_renderer(part)(f"act_{lesson_id}_{i}", part):
            st.session_state[done_key] = True
        action = None if st.session_state.get(done_key) else _Action("Continue", _go, (lesson_id, pos + 1), True, True)
    if finish_activity(lesson_id):
        st.toast(f"Activity complete! +{ACTIVITY_XP} XP", icon="\U0001F389")
    return action


def _review_screen(lesson: dict[str, Any], j: int, step_id: str) -> _Action | None:
    lesson_id = lesson["id"]
    missed = st.session_state.get(_k(lesson_id, "missed"), [])
    kind, index = missed[j]
    spec = _walk(lesson_id)[index]["try"] if kind == "walk" else _parts(lesson_id)[index]
    _heading("One more look", f"Quick review · {j + 1} of {len(missed)}", step_id)
    st.caption("You saw the answer to this one earlier. Try it again now.")
    return _question(_k(lesson_id, f"review_{kind}{index}"), spec, lesson_id=lesson_id, origin=(kind, index),
                     review=True, required=True)


def _end_screen(lesson: dict[str, Any], level: str, lessons: Sequence[dict[str, Any]], step_id: str) -> dict[str, Any] | None:
    """The summary. Returns the next lesson to offer, if the lesson is complete and one follows."""
    state = st.session_state
    lesson_id = lesson["id"]
    completed = state.get("completed_lessons", [])
    if lesson_id not in completed:
        _heading("Almost there", "Lesson summary", step_id)
        st.markdown("Finish these to complete the lesson:")
        n_walk = len(_walk(lesson_id))
        if n_walk and not state.get(f"wt_{lesson_id}_done"):
            st.button("Guided walkthrough", key="lp_goto_walk", icon=":material/arrow_forward:",
                      on_click=_go, args=(lesson_id, resume_position(lesson_id, state)))
        for i, part in enumerate(_parts(lesson_id)):
            if not state.get(part_done_key(lesson_id, i)):
                st.button(f"Part {i + 1}: {part['title']}", key=f"lp_goto_part{i}", icon=":material/arrow_forward:",
                          on_click=_go, args=(lesson_id, n_walk + i))
        return None

    celebrate = bool(state.get(_k(lesson_id, "celebrate")))
    earned = state.get("xp", 0) - state.get(_k(lesson_id, "xp_start"), state.get("xp", 0))
    st.markdown(f'<div class="qp-lp-badge{" qp-celebrate" if celebrate else ""}" aria-hidden="true">★</div>',
                unsafe_allow_html=True)
    _heading("Lesson complete!", "Lesson summary", step_id)
    st.markdown(f"You finished **{lesson['title']}**" + (f" and earned **{earned} XP**." if earned > 0 else "."))
    left, right = st.columns([2, 1], vertical_alignment="center")
    with left:
        st.markdown("**What you practised**\n\n" + "\n".join(f"- {o}" for o in lesson["objectives"][:3]))
    with right:
        level_ids = {x["id"] for x in lessons}
        st.markdown(progress_ring_html(len(level_ids & set(completed)) / len(level_ids), f"{level} pathway"),
                    unsafe_allow_html=True)
    upcoming = next_lesson(lesson_id, lessons)
    if upcoming:
        card(f"Up next: {upcoming['title']}", first_sentence(upcoming["summary"]), tags=[upcoming["id"]],
             meta=f"About {upcoming['duration']} minutes")
    else:
        st.markdown(f"That was the last lesson in the **{level}** pathway. \U0001F389")
    return upcoming


# ---------------------------------------------------------------------------
# The player
# ---------------------------------------------------------------------------

_KEYS_JS = """
export default function ({ data }) {
  // A polite live region, so screen readers hear how an answer went.
  let live = document.getElementById("qp-lesson-live");
  if (!live) {
    live = document.createElement("div");
    live.id = "qp-lesson-live";
    live.className = "qp-sr-only";
    live.setAttribute("aria-live", "polite");
    document.body.appendChild(live);
  }
  if (data.said && window.__qpLessonSaid !== data.said) {
    window.__qpLessonSaid = data.said;
    live.textContent = "";
    setTimeout(() => { live.textContent = data.say; }, 60);
  }
  // A new step starts at the top, with focus on its heading.
  if (window.__qpLessonStep !== data.step) {
    window.__qpLessonStep = data.step;
    let tries = 0;
    const focus = () => {
      const marker = document.querySelector('.st-key-lp_step [data-step="' + data.step + '"]');
      const heading = document.querySelector(".st-key-lp_step h2");
      if (marker && heading) {
        document.querySelector(".st-key-lp_shell")?.scrollIntoView({ block: "start" });
        heading.tabIndex = -1;
        heading.focus({ preventScroll: true });
      } else if (tries++ < 40) {
        setTimeout(focus, 50);
      }
    };
    focus();
  }
  // Number keys pick an answer (not while typing). Streamlit ignores its Enter shortcut while an input has
  // focus, radio buttons included, so Enter on a picked answer presses the main button here.
  if (!window.__qpLessonKeys) {
    window.__qpLessonKeys = true;
    document.addEventListener("keydown", (e) => {
      if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
      const t = e.target;
      if (e.key === "Enter" && t && t.matches && t.matches('.st-key-lp_answer input[type="radio"]')) {
        const main = document.querySelector(".st-key-lp_primary button");
        if (main && !main.disabled) {
          e.preventDefault();
          main.click();
        }
        return;
      }
      if (!/^[1-9]$/.test(e.key)) return;
      const typing = t && (t.isContentEditable || t.tagName === "TEXTAREA" || t.tagName === "SELECT" ||
        (t.tagName === "INPUT" && !["radio", "checkbox"].includes(t.type)));
      if (typing) return;
      const option = document.querySelectorAll('.st-key-lp_answer [role="radiogroup"] label')[Number(e.key) - 1];
      if (option) {
        e.preventDefault();
        option.click();
        option.querySelector("input")?.focus();
      }
    }, true);  // capture: the radio buttons handle Enter themselves and stop it from bubbling
  }
}
"""


def _keys(**data: Any) -> None:
    # Registered on every mount, as in ui/storage.py, so it exists in every runtime (tests included). A running
    # server keeps the JavaScript it first registered: restart it after editing _KEYS_JS.
    st.components.v2.component("ancillia_lesson_keys", js=_KEYS_JS)(key="lesson_keys", data=data, height=0)


def render_player(lesson: dict[str, Any], level: str, lessons: Sequence[dict[str, Any]],
                  settings: Mapping[str, Callable[[Any], bool]]) -> None:
    """Draw the open lesson full screen, in place of a page (no sidebar, no page links).

    ``lessons`` is the lesson's pathway in order, ``settings`` the saved sidebar settings (ui/storage.py):
    the player saves progress itself, because its reruns don't reach the end of app.py.
    """
    _player(lesson, level, lessons, settings)


@st.fragment
def _player(lesson: dict[str, Any], level: str, lessons: Sequence[dict[str, Any]],
            settings: Mapping[str, Callable[[Any], bool]]) -> None:
    state = st.session_state
    lesson_id = lesson["id"]
    if state.get(OPEN_KEY) != lesson_id:
        st.rerun()  # closed, or switched to another lesson: the whole page changes
    if _k(lesson_id, "pos") not in state:
        state[_k(lesson_id, "pos")] = state[_k(lesson_id, "furthest")] = resume_position(lesson_id, state)
        state[_k(lesson_id, "xp_start")] = state.get("xp", 0)
    if complete_if_mastered(lesson_id, state):
        state[_k(lesson_id, "celebrate")] = True

    sequence = steps(lesson_id, state)
    pos = min(state[_k(lesson_id, "pos")], len(sequence) - 1)
    kind, index = sequence[pos]
    step_id = f"{lesson_id}:{kind}{index}"
    action: _Action | None = None
    upcoming = None

    with st.container(key="lp_shell"):
        with st.container(horizontal=True, vertical_alignment="center", key="lp_top"):
            # Pinned to the page's top-right corner by ui/theme.py.
            st.button("Dashboard", key="lp_dashboard", icon=":material/space_dashboard:",
                      help="Your progress is saved on this device.", on_click=go_to_dashboard)
            st.markdown(progress_bar_html(pos / (len(sequence) - 1), "Lesson progress"), unsafe_allow_html=True,
                        width="stretch")
        st.markdown(f'<h1 class="qp-lp-lesson">{pill_html(lesson_id)} {escape(lesson["title"])}</h1>',
                    unsafe_allow_html=True)

        with st.container(key="lp_step"):
            if kind == "walk":
                action = _walk_screen(lesson, index, step_id, at_frontier=pos >= state[_k(lesson_id, "furthest")])
            elif kind == "part":
                action = _part_screen(lesson, index, step_id, pos)
            elif kind == "review":
                action = _review_screen(lesson, index, step_id)
            else:
                upcoming = _end_screen(lesson, level, lessons, step_id)

        with action_bar("lesson"):
            with st.container(horizontal=True, vertical_alignment="center", key="lp_actions"):
                st.button("Back", key="lp_back", icon=":material/arrow_back:", on_click=_go, args=(lesson_id, pos - 1),
                          disabled=pos == 0)
                if kind == "end":
                    if upcoming:
                        st.button("Done for now", key="lp_done", type="tertiary", on_click=close_lesson, args=(level, lesson))
                        st.button("Next lesson", key="lp_primary", type="primary", icon=":material/arrow_forward:",
                                  icon_position="right", on_click=open_lesson, args=(upcoming["id"],), shortcut="Enter",
                                  width="stretch")
                    else:
                        st.button("Done", key="lp_primary", type="primary", on_click=close_lesson, args=(level, lesson),
                                  shortcut="Enter", width="stretch")
                else:
                    action = action or _Action("Continue", _go, (lesson_id, pos + 1))
                    if action.skip:
                        st.button("Skip for now", key="lp_skip", type="tertiary", on_click=_go, args=(lesson_id, pos + 1))
                    st.button(action.label, key="lp_primary", type="primary", on_click=action.on_click, args=action.args,
                              disabled=action.disabled, shortcut="Enter", width="stretch")

    said, say = state.get(_k(lesson_id, "said"), (0, ""))
    _keys(step=step_id, said=said, say=say)
    save_progress(settings)
