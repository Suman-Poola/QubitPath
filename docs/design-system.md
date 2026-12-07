# Ancillia design system

Ancillia has one look on every device: flat, solid colors from Suman's five-blue palette on a lavender page (D23, D26).
Devices set to dark mode get the same light look. Open the app with `?dev=components` to see every token and
component, with a switch for each pathway's accent.

## Where things live

| File | What it holds |
|---|---|
| `ui/tokens.py` | Every color, size, radius, shadow and timing. The only place a hex value is defined. |
| `.streamlit/config.toml` | Streamlit's own widget theme (`[theme]`, `base = "light"`), copied from `STREAMLIT_THEME` in tokens. |
| `ui/theme.py` | The stylesheet. It uses tokens only, through `--qp-*` CSS variables. `token()` gives Python-drawn graphics their colors. |
| `ui/components.py` | Helpers for the components below. Use these instead of writing new HTML blocks. |
| `ui/showcase.py` | The `?dev=components` page. |
| `tests/test_tokens.py` | Fails if config.toml and the tokens disagree, if any text/background pair drops below WCAG AA, if the palette or a surface strays from the five blues, if the stylesheet uses a gradient, blur or see-through blend, or if it uses a raw color or an undefined variable. |

**To change a color:** edit `ui/tokens.py`, copy the changed values into `config.toml`, and run
`python -m unittest tests.test_tokens`.

## The palette

| Name | Hex | Used for |
|---|---|---|
| indigo | #3D52A0 | Primary buttons, links, the landing hero, page banners, Erudite's accent |
| cornflower | #7091E6 | Banner stripes, the quantum computer's cables, Elementary's accent |
| periwinkle | #8697C4 | Proficient's accent |
| mist | #ADBBDA | Card and divider borders, illustration |
| lavender | #EDE8F5 | The page, inputs, text on indigo, the ring button |

White is used for cards and inputs. Other values appear only where none of the five is readable enough: body text
(#161C3D), input edges (#6E7BA6, 3:1), and colors that carry meaning (feedback, |0⟩/|1⟩, rewards).

## Color roles

| Role | Color | Use for |
|---|---|---|
| `bg` / `surface` / `surface-2` | #EDE8F5 / #FFFFFF / #EDE8F5 | Page, cards, inputs and wells |
| `border` / `border-strong` | #ADBBDA / #6E7BA6 | Card edges (decorative) / input edges and dividers that must be seen (3:1) |
| `text` / `text-soft` / `text-muted` | #161C3D / #3D52A0 / #4A5480 | Body text / secondary text / captions and metadata. All ≥ 4.5:1 on every surface. |
| `primary` | #3D52A0 | Streamlit's primary color, selected states, links in UI chrome |
| `brand-alt` | #3D52A0 | Brand text (ages, stats, chapter numbers, footer brand) |
| `success` / `error` / `warning` (+ `-bg`) | | Feedback only. `error` is a soft rose and is paired with a retry arrow. |
| `info` / `info-bg` | #3D52A0 / #FFFFFF | Notes. White, because Streamlit's `st.info` has no border and lavender would vanish into the page. |
| `state0` / `state1` | #3D52A0 / #B35A00 | The colors of \|0⟩ and \|1⟩ in every chart and diagram. Indigo and orange stay distinct with common color-blindness. |
| `reward` | #A86F00 | XP and celebrations only |
| `ink`, `on-ink`, `on-ink-soft` | #3D52A0, #FFFFFF, #EDE8F5 | Solid indigo blocks (landing hero, page banners, dot navigation) and their text |
| `on-ink-accent` | #ADBBDA | Outlines and marks on indigo (3:1); never text |
| `brand-deep/bright/soft/mist` | the palette | Illustration (the hero's quantum computer, Bloch sphere, pathway card bands). Never text, never meaning. |

Each pathway has an **accent** (`LEVEL_ACCENTS`). Its `fill` colors buttons, card edges and progress, and `on-fill` is
the label color on top of it. `text` is the accent as readable text and `soft` the background behind it (lavender for
every pathway). Rounder corners suit younger learners:

| Pathway | Fill | Label on fill | Card radius |
|---|---|---|---|
| Elementary | cornflower #7091E6 | #161C3D | 24px |
| Proficient | periwinkle #8697C4 | #161C3D | 16px |
| Erudite | indigo #3D52A0 | white | 12px |
| Landing (brand) | indigo #3D52A0 | white | 16px |

## Type, space, shape, motion

- **Fonts:** IBM Plex Sans (body), Rajdhani (headings; page banners, the hero and landing chapters in capitals), IBM Plex Mono (code, kets). config.toml loads each one
  once, with only the weights used (400, 600, 700).
- **Type scale:** ratio 1.25 from 16px: `text-xs` 12.8px, `text-sm` 14px, `text-base` 16px, `text-md` 17px (lesson
  prose), `text-lg` 20px, `text-xl` 25px, `text-2xl` 31px, `text-3xl` 39px. Body line height is 1.6.
- **Spacing:** a 4px grid: `space-1` (4px) to `space-8` (64px).
- **Radii:** `radius-sm` 8, `md` 12, `lg` 16, `xl` 24, `pill` 999. `--qp-radius` is the current pathway's card radius.
- **Elevation:** none. The look is flat: cards are set apart by mist borders, and the `shadow-*` tokens are `none`.
- **Motion:** `duration-fast` 150ms, `base` 220ms, `slow` 300ms, `celebrate` 600ms, with `ease-out`. Every animation
  stops under `prefers-reduced-motion`.

## Components (`ui/components.py`)

| Component | Call | When |
|---|---|---|
| Page header | `page_header(title, subtitle)` | The top of every course page: a solid indigo band with a cornflower stripe. |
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
