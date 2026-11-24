# Ancillia design system

Ancillia has a light theme, which is the default, and a dark theme. Both are built from one set of tokens. Open the app
with `?dev=components` to see every token and component in whichever theme is active, with a switch for each pathway's
accent.

## Where things live

| File | What it holds |
|---|---|
| `ui/tokens.py` | Every color, size, radius, shadow and timing. The only place a hex value is defined. |
| `.streamlit/config.toml` | Streamlit's own widget theme (`[theme.light]`, `[theme.dark]`), copied from `STREAMLIT_THEME` in tokens. |
| `ui/theme.py` | The stylesheet. It uses tokens only, through `--qp-*` CSS variables. `token()` gives Python-drawn graphics their colors. |
| `ui/components.py` | Helpers for the components below. Use these instead of writing new HTML blocks. |
| `ui/showcase.py` | The `?dev=components` page. |
| `tests/test_tokens.py` | Fails if config.toml and the tokens disagree, if any text/background pair drops below WCAG AA in either theme, or if the stylesheet uses a raw color or an undefined variable. |

**To change a color:** edit `ui/tokens.py`, copy the changed values into `config.toml`, and run
`python -m unittest tests.test_tokens`.

## How the theme is chosen

Streamlit picks the theme. It follows the device's light/dark setting (light when there isn't one), and a learner can
override it in the ⋮ menu under Settings. The custom styling follows that choice in two steps:

1. On first paint, `@media (prefers-color-scheme: dark)` chooses the token set.
2. A tiny component in `ui/theme.py` reads the text color Streamlit puts on `<body>` and sets
   `<html data-qp-theme="light|dark">`. It runs again whenever Streamlit's theme changes, so choosing a theme in
   Settings takes effect immediately.

Graphics drawn in Python can't use CSS variables. That covers Graphviz diagrams and Plotly marker colors, which call
`token("state0")` and similar. They follow the theme that Streamlit reports with each rerun, so after a learner switches
themes, they update on the next interaction. The landing hero is an ink band in both themes and uses the `on-ink*` tokens.

## Color roles

| Role | Light | Dark | Use for |
|---|---|---|---|
| `bg` / `surface` / `surface-2` | #F6F6FA / #FFFFFF / #EEEEF5 | #0E1330 / #151A3F / #1A2050 | Page, cards, inputs and wells |
| `border` / `border-strong` | #DEDEEA / #848599 | #2A3060 / #676CA1 | Card edges (decorative) / input edges and dividers that must be seen (3:1) |
| `text` / `text-soft` / `text-muted` | #1F2133 / #3B3E5C / #5D6080 | #F4F3FF / #C9C8F0 / #A6A9D6 | Body text / secondary text / captions and metadata. All ≥ 4.5:1 on every surface. |
| `primary` | #5B4BE0 | #8B7FF5 | Brand violet: Streamlit's primary color, selected states, links in UI chrome |
| `brand-alt` | #0A7067 | #3DD6C9 | The wordmark's teal, as text (ages, stats, footer brand) |
| `success` / `error` / `warning` / `info` (+ `-bg`) | | | Feedback only. `error` is a soft rose, deliberately far from Elementary's coral, and is paired with a retry arrow. |
| `state0` / `state1` | #2F6FDB / #B35A00 | #6EA0F5 / #F5A04A | The colors of \|0⟩ and \|1⟩ in every chart and diagram. Blue and orange stay distinct with common color-blindness. |
| `reward` | #A86F00 | #F2C14E | XP and celebrations only |
| `ink`, `on-ink*` | same in both themes | | The landing hero band |
| `brand-violet/teal/coral` | same in both themes | | Logo hues for decoration (orbit, Bloch sphere). Never text, never meaning. |

Each pathway has an **accent** (`LEVEL_ACCENTS`). Its `fill` colors buttons, card edges and progress. `on-fill` is the
label color on top of it. `text-light` and `text-dark` are versions that read as text, and `soft-*` are tints for
headers and pills. Rounder corners suit younger learners:

| Pathway | Fill | Label on fill | Card radius |
|---|---|---|---|
| Elementary | coral #FF8A65 | ink | 24px |
| Proficient | teal #1FBFB2 | ink | 16px |
| Erudite | violet #6F4BF2 | white | 12px |
| Landing (brand) | violet #5B4BE0 | white | 16px |

## Type, space, shape, motion

- **Fonts:** IBM Plex Sans (body), Space Grotesk (headings), IBM Plex Mono (code, kets). config.toml loads each one
  once, with only the weights used (400, 600, 700).
- **Type scale:** ratio 1.25 from 16px: `text-xs` 12.8px, `text-sm` 14px, `text-base` 16px, `text-md` 17px (lesson
  prose), `text-lg` 20px, `text-xl` 25px, `text-2xl` 31px, `text-3xl` 39px. Body line height is 1.6.
- **Spacing:** a 4px grid: `space-1` (4px) to `space-8` (64px).
- **Radii:** `radius-sm` 8, `md` 12, `lg` 16, `xl` 24, `pill` 999. `--qp-radius` is the current pathway's card radius.
- **Elevation:** flat, `shadow-1` (resting cards), `shadow-2` (raised cards and headers), `shadow-3` (sticky bars). In
  dark mode, lighter surfaces show depth, so the shadows are faint.
- **Motion:** `duration-fast` 150ms, `base` 220ms, `slow` 300ms, `celebrate` 600ms, with `ease-out`. Every animation
  stops under `prefers-reduced-motion`.

## Components (`ui/components.py`)

| Component | Call | When |
|---|---|---|
| Page header | `page_header(title, subtitle)` | The top of every course page. It's tinted with the pathway accent. |
| Card | `card(title, text, icon=, tags=, meta=)` | A self-contained item such as a lesson suggestion or a strategy. |
| Pill | `pill_html(text)` | Tags inside other markup: lesson id, track, level. |
| Feedback | `feedback(kind, message, title=)` | Responding to something the learner just did. It has an icon, a spoken label ("Correct:", "Not quite:") and `role="status"`, so it never relies on color alone. For system messages, use Streamlit's `st.info`/`st.warning`, which share the same colors. |
| Feedback (lesson content) | `feedback_md(kind, message_md, key=, title=)` | The same banner for Markdown content (math, code). Drawn in a keyed container, so it isn't a live region; the lesson player announces outcomes itself. |
| Progress ring | `progress_ring(fraction, label)` | Pathway or lesson completion at a glance. The number is always shown. |
| Progress bar | `progress_bar_html(fraction, label)` | Progress through one lesson (the player's top bar, Home's Continue). |
| Answer option | `answer_option(text, state)` | Quiz choices after checking: `correct`, `incorrect` (the learner's pick), `missed` (a correct one not picked), `neutral`. `answer_option_md(text_md, state, key=)` takes Markdown. |
| Pathway map | `path_map([(label, detail, state), ...])` | Lessons in order, as `done`, `current` (`aria-current="step"`) or `todo`. |
| Sticky action bar | `with action_bar(name):` | A section's main action on phones, such as Check or Next. |

Text passed to these helpers is escaped. They don't take HTML. The `_md` versions take trusted Markdown from the
lesson content files only.

## Screens built from them

**Lesson player** (`ui/lesson_player.py`): focus mode for one lesson, at `?page=lesson&level=…&lesson=…`. One column
of at most 46rem (prose at most 70ch), no sidebar or page links. From top to bottom: Close, the progress bar, the lesson
title (small; it's the page's `h1`), an eyebrow ("Guided walkthrough · Step 2 of 4"), the step heading (`h2`, which
receives focus on every new step), the step, and the sticky action bar: Back, then the one main action (Check →
Continue; Enter). Answer choices are full-width cards; 1–9 pick one. Feedback follows D14. The summary uses a reward
badge, the lesson's objectives, the pathway ring and an "Up next" card.

**Home** (`ui/home.py`): a Continue hero (eyebrow, lesson title, summary, progress bar, one primary button), then the
path: each lesson is a full-width button with a state icon and the state in words (Done, In progress, Up next, Not
started). The current one has an accent border and halo.

## Rules

- No raw colors in `ui/theme.py` and no new one-off HTML blocks. Add a token or a component instead.
- Color never carries meaning alone. Pair it with an icon, a label or a pattern (the dashed border on a missed answer).
- Text needs 4.5:1, and graphics and input edges need 3:1, in **both** themes. The tests check every pair listed above.
- `--qp-*` names keep the old `qp` prefix (docs/decisions.md, D4).
- Streamlit's CSS hooks (`data-testid`, `.st-key-*`) can change between releases. They all live in `ui/theme.py`, so
  after a Streamlit upgrade, check `?dev=components` and run `tools/ux_snapshots.py`.
