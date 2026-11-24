# Ancillia design & UX audit (Phase 0)

Audit date: 2026-11-23. Codebase as of commit `5173c10` plus the uncommitted "Ancillia" rename.
No code was changed for this audit. Screenshots are in [`audit-screenshots/`](audit-screenshots/).

**Headline:** the teaching content is unusually good and already data-driven. The things hurting
retention are around it: **nothing the learner does survives a page reload**, there is no
one-tap "continue", and a lesson is one long page of navigation, settings and panels rather than a
focused sequence of steps. Fixing persistence and the lesson/dashboard loop would do more than any
visual polish.

---

## 1. Stack & architecture

| Area | What's there |
|---|---|
| Framework | **Streamlit 1.60** (Python). One script, `app.py` (1,350 lines), re-run top to bottom on every click. UI modules in `ui/`. |
| Hosting | `requirements.txt` targets Streamlit Community Cloud. |
| Routing | `st.session_state["page"]`, driven by a sidebar radio **and** a duplicate row of `st.pills` (`ui/navigation.py`). **No URLs**: every page is `/`, so reload → landing page, and nothing can be bookmarked or shared. |
| Styling | Three layers: `.streamlit/config.toml` (Streamlit widget theme, dark only) → `BASE_CSS` in `app.py` (fonts + original *light* page rules + `--qp-*` variables) → `ui/theme.py` `_DARK_CSS` (re-skins the light rules for dark, using a `body` specificity trick). Plus a per-level `inject_level_theme()` (accent + radius). 30 `unsafe_allow_html` blocks, 11 inline `style=` attributes. |
| Content | Python dicts. `CURRICULUM` and `QUIZZES` in `app.py`; `WALKTHROUGHS` (105 steps) in `ui/walkthrough_content.py`; `ACTIVITIES` (20 activities) in `ui/activity_content.py`. Steps have a typed `try` element (`check` / `circuit` / `widget`); activity parts have kinds (`sort` / `order` / `check` / `widget`). |
| Progress | `st.session_state` only: `completed_lessons`, `xp`, `streak`, `quiz_history`, `bookings`, walkthrough step indexes, activity flags. **No database, no accounts, no browser storage.** |
| AI components | All in `app.py`: `train_ai_models()` (random-forest progress forecast + MLP "support risk" classifier, trained on synthetic data at first request, cached per server), `professor_answer()` (TF-IDF retrieval over `KNOWLEDGE_BASE`), and an epsilon-greedy bandit (`choose_teaching_strategy` / `update_bandit`). Treated as **frozen** for this redesign (see open questions). |
| Quantum | Qiskit `Statevector` / `StatevectorSampler`, run live. Circuits drawn as matplotlib images (Lab) or Qiskit text art (walkthroughs). |
| Charts | Plotly (default colors) and matplotlib. |
| Math | Streamlit Markdown's built-in KaTeX (`$...$`). Used in 145 places across Erudite walkthroughs. |
| Tests | 61 `unittest` tests (`python -m unittest discover tests`), **all passing** (186 s). They re-check every circuit result, quiz answer and numeric claim with Qiskit, plus render every page per level through `AppTest`. |

### Brief vs. reality: things that don't match

1. **"Live with real users; accounts, progress, streaks must survive every change."** There are no
   accounts, and no progress survives anything, not even a browser refresh (verified: marked EL1
   complete → 25%, 160 XP; reloaded → 0%, 120 XP). So there's no existing data to migrate. The real
   problem is the reverse: there's no stored data at all.
2. **"QubitPath"** in the brief. The app is now **Ancillia**. I've assumed Ancillia.
3. **The brief assumes a JS front end** (JSX, routes, bundles, Storybook, Lighthouse, code-splitting).
   In Streamlit, the 2.4 MB front-end bundle is fixed, and so are component internals and focus
   handling. What we *can* control is what each rerun does on the server, which widgets render, and
   CSS. Several brief items need Streamlit-specific versions (noted in the plan).
4. **"Students"** in the brief, closer to Brilliant than a children's game. The app has three audiences:
   **7–10, 11–13 and 14–18**. "Brilliant-like" is right for Erudite and wrong for a 7-year-old.
   The design system needs a level-aware layer, which already exists in a small form (per-level
   accent, radius and page names).

---

## 2. Current design state

Tokens exist but are split three ways, and most values are still literals.

| Kind | Distinct values in `app.py` + `ui/*.py` + `config.toml` |
|---|---|
| Colors | **46** (29 hex + 17 `rgba()`), plus `color-mix()` derivations |
| Font sizes | **19** (`.78rem` … `3rem`, plus one `15px`), no scale |
| Border radii | **8** literals + 3 per-level values (26 / 16 / 10 px) |
| Shadows | 4 |
| Spacing (padding/margin declarations) | 39 distinct, no grid |
| Font families | 3 (IBM Plex Sans, Space Grotesk, IBM Plex Mono), all good choices. They're loaded **twice**: by `config.toml` *and* by an `@import` in `BASE_CSS`. |

Other observations:

- **Dark only.** `config.toml` sets `base = "dark"`; there is no light theme.
- `config.toml` and `PALETTE` in `ui/theme.py` must be kept in sync by hand (a comment says so).
- `BASE_CSS` still contains the original light-page rules, which `_DARK_CSS` overrides one by one.
  Two sources of truth for every surface.
- **Color roles overlap.** Coral `#FF8A65` is the Elementary brand accent *and* the Bloch-sphere state
  color *and* the orbit logo. The brief wants a soft coral for *errors*. Those can't all be the same hue.
- Emoji serve as the icon set (🏠 📘 🧪 🎮 🤖 📊 🛡️, plus ✅/⬜ as checklist state). That's inconsistent
  across platforms, and screen readers read each one aloud.

**Contrast (computed with the app's own `contrast_ratio`):** every text pair passes WCAG AA,
including primary-button labels on all three level accents (5.3–7.9:1) and white page-header titles
(5.6–9.7:1). That's solid prior work. Card borders are 1.3:1, but cards aren't interactive, so that's
decorative and acceptable.

---

## 3. Page & flow inventory

| Page (internal key) | Shown as | Purpose |
|---|---|---|
| Welcome | landing | Hero, 3 path cards with Start buttons, about + Bloch sphere, how it works, 3 steps, pathway overview with Begin buttons, footer |
| Home | Home | Marketing-style page header, 4 metrics (pathway, 4-week AI forecast, AI "support status", XP), "next best action" card, adaptive-strategy card, 4 explore cards, AI explainer |
| Recorded Learning | Guided Lessons | Level tabs → lesson dropdown → objectives → notes → walkthrough → activity → resource link; right column: checkpoint + "Mark lesson complete" + keep exploring |
| Live Tutoring | Live Tutoring | Table of 4 fictional tutors, booking form (saved to session only) |
| Quantum Lab | Magic Coin Machine / Circuit Playground / Quantum Lab | Per-level lab: coin spinner (Elementary) or experiment + prediction + run (others) |
| Quiz & Games | Quiz & Games | One 4-question form per level (per track for Erudite) + a mini-game |
| AI Professor | Ask Professor Qubit | Chat with the retrieval tutor + helpful/not-helpful bandit feedback |
| Analytics | My Progress / My Stats | Metrics, charts (weekly activity, forecast, skill radar, quiz history), feature importance, report download |
| Responsible AI | For Grown-Ups / For Parents & Teachers | What the prototype does with data; production roadmap |

Every course page also has: a sidebar (name, pathway, *study hours slider*, *math comfort slider*,
goal, 8-item radio nav, pathway %, streak/XP), and a top bar (Back to landing, pathway pill, 8 nav pills).

### Main journeys (walked in the running app)

- **First visit → first lesson:** landing → scroll to path cards (on a 375 px phone the first Start
  button is **962 px down**, below the first screen) → "Start Elementary" → *lesson library*, not
  the lesson. Lesson 1 is preselected in a dropdown, and its first walkthrough step is **1,266 px down**
  on a phone, past 8 nav pills, a page header, level tabs, the dropdown, objectives and notes.
  No signup (there are no accounts), which is good for value-before-commitment.
- **Returning user → continue:** not possible. All progress is gone. Even within one session,
  Home's "Your next best action" card **has no button or link**. The learner has to find the
  lesson in Guided Lessons themselves.
- **Finishing a lesson:** "Finish ✓" on the walkthrough's last step → message says do the activity
  below → activity → scroll to the right-hand (on mobile: bottom) checkpoint → "Mark lesson complete"
  → `+40 XP` banner and rerun. No recap, no "next lesson" button, no preview. **"Mark lesson complete"
  works without doing the walkthrough or activity** (verified).
- **Finishing a unit/pathway:** nothing happens. The sidebar bar reaches 100%.

---

## 4. Problems, ranked by likely damage to retention

| # | Problem | Evidence | Principle |
|---|---|---|---|
| 1 | **Nothing persists.** Reload, closed tab or tomorrow's visit means starting over. Streaks, "continue", daily goals and spaced review are all impossible until this is fixed. | Verified in browser. `init_state()` only seeds `st.session_state`. | Zeigarnik / goal-gradient, Fogg (ability) |
| 2 | **No URLs.** Refresh always lands on the marketing page; no lesson can be bookmarked or shared. | `PAGE_KEYS` routed via session state | Fogg (ability) |
| 3 | **No "continue" action.** Home's next-action card isn't clickable; Home leads with a marketing header and AI metrics; there are 8 equal-weight destinations, shown twice (sidebar + pills). | `app.py:869–922` | One primary action, path not catalog |
| 4 | **Lessons aren't focus mode.** Global nav, sidebar with sliders, header, tabs, dropdown, objectives, notes, walkthrough, activity, checkpoint and "keep exploring" all on one long page. Walkthrough *and* activity are visible at once. "Next" isn't pinned; it moves with step length. | Screenshots `mobile-375-lesson-*` | Cognitive load, density by context |
| 5 | **Completion and XP reward clicking, not learning.** "Mark complete" needs nothing. Coin spins (+10 each, unlimited), tutor booking requests (+15 each), quiz resubmits (+10 per correct) and lab predictions at new angles (+25) are farmable. | `xp +=` at `app.py:966,1016,1046,1121,1153` | Overjustification, mastery-based progression |
| 6 | **Feedback is thin where it matters most.** Walkthrough checks (19) and activity checks answer a wrong pick with "Not quite. Have another look", with no why, no per-option feedback and no hints. Quizzes are a separate page at the end, all questions in one form, with red/green results after submit. | `ui/walkthroughs.py:_render_check`, `ui/activity_widgets.py:check` | Immediate explanatory feedback, retrieval practice |
| 7 | **Explain-before-do.** Only 3 of 20 lessons open with an interaction, and each lesson page leads with objectives and notes. | content stats | Do before you explain |
| 8 | **No lesson-complete moment, no next step.** No recap, no next-lesson button, no cliffhanger. | `app.py:962–968` | Goal-gradient, endings |
| 9 | **Made-up numbers shown as the learner's own.** A first-time visitor already has a "4-day streak" and 120 XP. "Weekly activity" is a hard-coded 8-week chart. Home shows a 7-year-old an AI "support probability". | `init_state()` defaults | No fake data; no guilt; trust |
| 10 | **Phone experience.** CTA below the fold; lesson content two screens down; buttons 40 px tall (target ≥ 44); 8 nav pills take a whole screen. | iframe test at 375 px | Mobile-first habits |
| 11 | **Slow first load and heavy reruns.** First request after a server start: LCP **5.8 s** on localhost, because the AI models train before the landing page draws. Every click reruns the whole script and renders all three level tabs' lessons (hidden ones included). | measured; `app.py:794`, `app.py:927` | Speed inside lessons |
| 12 | **Inconsistent quantum language.** No consistent |0⟩/|1⟩ colors (Plotly default blue everywhere). Notation mixes `|0>` (Erudite quizzes, gate game), `|0⟩` and LaTeX. Two circuit styles (matplotlib image in Lab, text art in walkthroughs). | grep / screenshots | Consistent visual language |
| 13 | **Lab grading bug.** "Custom Ry rotation" grades with a hard threshold at θ = π/2. At θ = 1.55, P(1) = 49%, yet "Balanced" is marked wrong and "Mostly 0" right; at 1.60 (51.5%) only "Mostly 1" counts. | `app.py:1117`, checked numerically | Accurate feedback |
| 14 | **Live Tutoring books nothing.** Four named tutors with seat counts, and a "Book" button that stores a request in the session and gives XP. Labeled "prototype", but a child could reasonably think they booked a real person. | `app.py:984–1026` | No fake social proof / trust |

---

## 5. Accessibility baseline

I couldn't run axe-core: injecting it into the page from a CDN was blocked by a permission check in
this session. These findings come from the browser's accessibility tree, DOM inspection and computed
contrast. **An automated axe pass is still owed** (see open questions).

- ✅ Contrast: all text pairs ≥ 4.5:1, UI components ≥ 3:1 (table in §2).
- ✅ `lang="en"`, page `<title>`, no unnamed buttons, the animated orbit and Bloch sphere respect
  `prefers-reduced-motion`, and the Bloch sphere has an `aria-label`.
- ❌ **Focus is lost after "Next →"**: `document.activeElement` is `<body>`, so keyboard and
  screen-reader users start again from the top of the page on every step.
- ❌ **No live regions** (`aria-live` count 0 during the walkthrough), so answer feedback is probably
  not announced. Needs an axe and screen-reader check; Streamlit's alert markup may differ by version.
- ❌ Heading order on the landing page: `h1` → `h3` (no `h2`); course pages use h4/h5 for structure.
- ❌ Emoji as meaning: ✅/⬜ checklist state and 🔥/⭐ are read aloud as emoji names; nav labels start with emoji.
- ⚠️ Targets: Streamlit buttons are 40 px tall; "Link to heading" anchors are 16×16 (hidden until hover).
- ⚠️ Keyboard: Streamlit widgets are reachable, but there are no shortcuts (Enter = check/continue,
  1–4 = choose). Streamlit 1.60's `st.button(shortcut=...)` makes these possible.
- ⚠️ Correct/incorrect cues: quiz results carry text ("✓ …" / "Review: …") as well as color, which is good.
  Lab and activity feedback mostly use `st.success`/`st.warning` color plus wording, also OK.

## 6. Performance baseline (localhost, desktop, no throttling)

| Metric | Value |
|---|---|
| LCP, first request after server start | **5.8 s** (blocked by `train_ai_models()`) |
| LCP / FCP, warm | 1.9 s |
| DOMContentLoaded (warm) | 1.3 s |
| CLS | 0 |
| JS transferred | ~2.4 MB (Streamlit's own bundle; largest: protobuf 745 KB, index 440 KB) |
| Requests | 126, including 4 font requests (fonts double-loaded) |
| SEO | Title ✅; no meta description, no Open Graph tags |

A real phone on a real network will be noticeably slower. Lighthouse isn't available here (no Node).

## 7. What's already good, and worth keeping

- **Content rigor.** Every walkthrough step cites an official source (IBM Quantum Learning, Qiskit docs,
  nobelprize.org), analogies are labeled as analogies, and tests re-verify every circuit result and
  answer with Qiskit. Rare, and a real credibility asset.
- **A data-driven lesson format already exists.** Steps with typed `try` elements, activity parts with
  kinds, and a widget registry. The brief's "highest-leverage, riskiest" change is roughly 70% done;
  what's left is merging walkthrough + activity into one step sequence and adding feedback fields.
- **Lots of genuine interactivity**: 19 walkthrough widgets and 13 activity widgets, all computing live
  with Qiskit (Bell statistics, Grover trace, noise detective, repetition-code breaker, QAOA Max-Cut…).
- **Steps are already short** (median 37 words, max 67). Content doesn't need rewriting for length.
- **Per-level personality**: accent, corner radius and kid-friendly page names ("Magic Coin Machine").
- **Contrast discipline**, plus a `contrast_ratio` / `readable_text_on` helper.
- **Honest AI framing** ("synthetic data", "not autonomous self-evolution") and the Responsible AI page.
- **The landing page** is clear and good-looking, and the walkthrough's step bar + Back/Next is the
  seed of a focus mode.
