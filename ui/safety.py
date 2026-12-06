"""Making learner-typed text safe to show on a page or put in a downloaded file.

Ancillia has no accounts, so these protect each learner from their own (or a pasted) input, and protect the
parents and teachers who open the reports: see docs/decisions.md, "Security hardening".
"""

from __future__ import annotations

import re
from typing import Any

_MARKDOWN_SPECIALS = re.compile(r"([\\`*_{}\[\]()#+\-.!|<>~$:])")
_FORMULA_STARTS = ("=", "+", "-", "@", "\t", "\r")


def as_plain_text(text: str) -> str:
    """Markdown that shows ``text`` exactly as typed.

    Learners' own words are shown this way, so a pasted link, image or formula stays text: an image would make the
    browser fetch it from a third-party site, which Ancillia promises not to do.
    """
    return _MARKDOWN_SPECIALS.sub(r"\\\1", text)


def spreadsheet_safe(value: Any) -> Any:
    """A CSV cell that spreadsheet apps show as text, never run as a formula (CSV injection).

    Excel and Sheets treat a cell that starts with = + - @ (or a tab/return before one) as a formula, so a learner
    name like ``=HYPERLINK(...)`` would run when a parent or teacher opens the report.
    """
    if isinstance(value, str) and value.startswith(_FORMULA_STARTS):
        return "'" + value
    return value
