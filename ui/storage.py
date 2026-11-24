"""Saves learning progress in the learner's own browser, so it survives reloads and return visits.

There are no accounts. Progress lives in the browser's ``localStorage`` on this
device; the app server only holds it in memory while the app is open. A later
account-backed store can replace the browser bridge behind ``restore_progress``
and ``save_progress``.

How it works: a small ``st.components.v2`` component (the "bridge") is mounted
twice per run.

* ``restore_progress`` mounts it first, before any widget. On a session's first
  run its JavaScript reads the saved snapshot and reports it, which reruns the
  script; the snapshot is then restored into ``st.session_state`` once. The same
  mount reports Back/Forward presses, because Streamlit doesn't rerun when only
  the query string changes.
* ``save_progress`` mounts it last, with a snapshot of the finished run, and the
  JavaScript writes it to ``localStorage``. Nothing is saved until a restore has
  happened, so a new session can never overwrite saved progress with blank state.

Snapshots carry a schema version. ``migrate`` upgrades old versions; a snapshot
from a newer version of Ancillia is left untouched and never overwritten.

* Version 1: progress values, walkthrough/activity flags, sidebar settings.
* Version 2: adds ``progress.xp_awarded``, the one-off XP rewards already given.
"""

from __future__ import annotations

import copy
import json
import re
from collections.abc import Callable, Mapping, MutableMapping
from typing import Any

import streamlit as st

SCHEMA_VERSION = 2
STORAGE_KEY = "ancillia.progress"

# Plain session-state values that make up a learner's progress, with a check each restored value must pass.
PROGRESS: dict[str, Callable[[Any], bool]] = {
    "completed_lessons": lambda v: isinstance(v, list) and all(isinstance(x, str) for x in v),
    "xp": lambda v: isinstance(v, int) and not isinstance(v, bool) and v >= 0,
    "streak": lambda v: isinstance(v, int) and not isinstance(v, bool) and v >= 0,
    "quiz_history": lambda v: isinstance(v, list) and all(
        isinstance(x, dict) and isinstance(x.get("level"), str) and isinstance(x.get("score_pct"), (int, float)) for x in v
    ),
    # One-off XP rewards already given (ui/rewards.py). Added in version 2.
    "xp_awarded": lambda v: isinstance(v, list) and all(isinstance(x, str) for x in v),
}
# Walkthrough position/finish flags and activity part/finish flags (ui/walkthroughs.py, ui/activities.py).
# Widget keys inside walkthroughs and activities share the prefixes, so match the exact shapes.
FLAG = re.compile(r"^(wt_[A-Z]{2}\d+_(step|done)|act_[A-Z]{2}\d+(_\d+)?_done)$")

_LOADED = "_progress_restored"
_STORAGE_OK = "_progress_storage_ok"
_READ_ONLY = "_progress_read_only"

_JS = """
export default function ({ data, setStateValue, setTriggerValue }) {
  const KEY = "ancillia.progress";
  if (data.role === "load") {
    // The listener outlives this call, so it always uses the newest setter.
    window.__ancilliaSetUrl = setTriggerValue;
    if (!window.__ancilliaListening) {
      window.__ancilliaListening = true;
      window.addEventListener("popstate", () => window.__ancilliaSetUrl("url", window.location.search));
    }
    if (!data.loaded) {
      let saved = { ok: true, blob: null };
      try {
        saved.blob = window.localStorage.getItem(KEY);
      } catch (e) {
        saved = { ok: false, blob: null };  // storage blocked (private mode, site data disabled)
      }
      setStateValue("saved", saved);
    }
  } else if (data.role === "save" && typeof data.blob === "string") {
    try {
      window.localStorage.setItem(KEY, data.blob);
    } catch (e) {
      // Storage blocked or full: progress lasts for this visit only.
    }
  }
}
"""

def _bridge(**mount_args: Any) -> Any:
    """Register and mount the bridge.

    Registering on every mount keeps it available in every Streamlit runtime (a module is imported once per
    process, but each test-runner app gets a fresh registry). Re-registering an identical definition is silent.
    """
    return st.components.v2.component("ancillia_browser_bridge", js=_JS)(**mount_args)


def _ignore() -> None:
    """Callbacks are required to receive component values; the script reads them directly."""


# ---------------------------------------------------------------------------
# Snapshots (pure functions, tested in tests/test_storage.py)
# ---------------------------------------------------------------------------

def snapshot(state: Mapping[str, Any], settings: Mapping[str, Callable[[Any], bool]]) -> dict[str, Any]:
    """The saved form of a learner's progress and settings."""
    return {
        "v": SCHEMA_VERSION,
        "progress": {k: state[k] for k in PROGRESS if k in state},
        "flags": {k: v for k, v in state.items() if isinstance(k, str) and FLAG.match(k)},
        "settings": {k: state[k] for k in settings if k in state},
    }


def migrate(data: Any) -> dict[str, Any] | None:
    """Bring a saved snapshot up to SCHEMA_VERSION; None if it can't be used (unknown shape or a newer version)."""
    if not isinstance(data, dict) or not isinstance(data.get("v"), int):
        return None
    if data["v"] > SCHEMA_VERSION:
        return None
    if data["v"] == 1:
        data = _v1_to_v2(data)
    return data


def _v1_to_v2(data: dict[str, Any]) -> dict[str, Any]:
    """Version 2 records which one-off XP rewards were given. Version 1 didn't, so none are recorded yet."""
    progress = data.get("progress")
    progress = dict(progress) if isinstance(progress, dict) else {}
    progress.setdefault("xp_awarded", [])
    return {**data, "v": 2, "progress": progress}


def restored_values(data: Mapping[str, Any], settings: Mapping[str, Callable[[Any], bool]]) -> dict[str, Any]:
    """The session-state values a migrated snapshot restores. Anything malformed is skipped, not guessed at."""
    values: dict[str, Any] = {}
    for section, checks in (("progress", PROGRESS), ("settings", settings)):
        saved = data.get(section)
        if isinstance(saved, dict):
            values |= {k: v for k, v in saved.items() if k in checks and checks[k](v)}
    flags = data.get("flags")
    if isinstance(flags, dict):
        values |= {k: v for k, v in flags.items() if FLAG.match(k) and isinstance(v, (bool, int))}
    return values


# ---------------------------------------------------------------------------
# Streamlit side
# ---------------------------------------------------------------------------

def _apply(saved: Any, state: MutableMapping[str, Any], settings: Mapping[str, Callable[[Any], bool]]) -> None:
    state[_LOADED] = True
    state[_STORAGE_OK] = isinstance(saved, dict) and bool(saved.get("ok"))
    blob = saved.get("blob") if isinstance(saved, dict) else None
    if not blob:
        return
    try:
        data = json.loads(blob)
    except ValueError:
        return  # unreadable: start fresh, and the next save replaces it
    if isinstance(data, dict) and isinstance(data.get("v"), int) and data["v"] > SCHEMA_VERSION:
        state[_READ_ONLY] = True  # saved by a newer Ancillia: don't load it, and never overwrite it
        return
    migrated = migrate(data)
    if migrated is not None:
        state.update(restored_values(migrated, settings))


def restore_progress(settings: Mapping[str, Callable[[Any], bool]]) -> tuple[bool, str | None]:
    """Mount the bridge's loader. Call once per run, before any widget is created.

    ``settings`` maps each saved widget key to a check its restored value must pass.
    Returns ``(just_restored, back_forward_query)``: whether saved progress was
    restored on this run, and the new query string if the learner just pressed
    Back or Forward (else None).
    """
    loaded = bool(st.session_state.get(_LOADED))
    result = _bridge(
        key="browser_load",
        data={"role": "load", "loaded": loaded},
        height=0,
        on_saved_change=_ignore,
        on_url_change=_ignore,
    )
    just_restored = False
    if not loaded and result.saved is not None:
        _apply(result.saved, st.session_state, settings)
        just_restored = True
    return just_restored, result.url


def save_progress(settings: Mapping[str, Callable[[Any], bool]]) -> None:
    """Mount the bridge's saver with this run's progress. Call once per run, after everything else."""
    if not st.session_state.get(_LOADED) or st.session_state.get(_READ_ONLY):
        return
    blob = json.dumps(snapshot(st.session_state, settings), separators=(",", ":"), sort_keys=True)
    _bridge(key="browser_save", data={"role": "save", "blob": blob}, height=0)


def storage_available() -> bool | None:
    """True once progress is known to be saving, False if this browser blocks storage, None while still checking."""
    if not st.session_state.get(_LOADED):
        return None
    return bool(st.session_state.get(_STORAGE_OK)) and not st.session_state.get(_READ_ONLY)


def reset_progress(defaults: Mapping[str, Any], settings: Mapping[str, Callable[[Any], bool]]) -> None:
    """Forget this learner's progress and settings (use as an ``on_click`` callback). The next save stores the reset."""
    for key in [k for k in st.session_state if isinstance(k, str) and (FLAG.match(k) or k in settings)]:
        del st.session_state[key]
    for key, value in defaults.items():
        st.session_state[key] = copy.deepcopy(value)
