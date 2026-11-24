# Ancillia redesign plan

Based on [`design-audit.md`](design-audit.md). Open questions are in [`open-questions.md`](open-questions.md);
items that depend on an answer are marked **(Q#)**. Effort: **S** ≈ under half a day, **M** ≈ 1–2 days,
**L** ≈ 3–5 days. Risk is the chance of breaking something learners rely on.

## The bet

Most of the retention gain sits in four changes, in this order:

1. **Progress that survives** (reload, closed tab, tomorrow). Without it, streaks, "continue", daily goals and review can't exist.
2. **A lesson focus mode**: one step on screen, one pinned action, feedback that explains.
3. **A Home that is one big "Continue" button** plus a visible path.
4. **Rewards that track learning**, plus an honest lesson-complete moment with a next step.

Visual tokens matter, but they come second to these. So I've **moved persistence and URLs into Phase 1**
alongside the design tokens (a departure from the brief's order; logged in `decisions.md` once work starts).

## How the brief maps onto Streamlit

| Brief asks for | Streamlit 1.60 way (no framework swap, no new pip packages) |
|---|---|
| Routes / deep links | `st.navigation` + `st.Page`, with `?lesson=EL1` via `st.query_params` |
| Saved progress, no accounts | A small `st.components.v2` component that reads/writes a versioned JSON blob in the browser's `localStorage` |
| Design tokens in one place | `ui/tokens.py` generates the CSS custom properties; a test checks `config.toml` agrees with it (ends the hand-sync) |
| Light + dark themes | `[theme.light]` / `[theme.dark]` in `config.toml`, plus matching CSS token sets |
| Pinned "Check / Continue" bar | `st.container(key=...)` → stable `.st-key-…` class → `position: sticky` bottom bar |
| Enter / number-key shortcuts | `st.button(shortcut="Enter")`, `shortcut="1"` … `"4"` |
| No lag between steps | `@st.fragment` around the lesson player so a step change doesn't rerun the whole app |
| Focus management, live regions | A tiny component that moves focus to the new step heading; feedback rendered inside an `aria-live="polite"` region |
| Component showcase | A hidden `/dev/components` page (Storybook doesn't apply) |
| Lighthouse / bundle splitting | Not controllable (Streamlit's bundle is fixed). We control server rerun cost, cold start and what renders |

---

## Phase 1: Foundation → ⏸ Checkpoint 2

**Status: done** (branch `design-revision`). Differences from the plan:
- The URL holds page, pathway and lesson (`?page=lessons&level=erudite&lesson=HA3`). A lesson's step is restored from
  saved progress rather than from the URL.
- Streaks are still a plain number. Streak dates come with the streak rules in Phase 3.
- The showcase is at `?dev=components`, not `/dev/components`. The app is one Streamlit script, and a separate path
  would mean restructuring it around `st.navigation`.
- Accessibility (axe, 7 screens × 2 themes, `docs/screenshots/*/axe.json`): no color-contrast failures before or after.
  The remaining findings are the same before and after and come from Streamlit's own markup: content outside
  landmarks (`region`, 308 nodes), one heading-level skip per page, and one disallowed ARIA attribute per course page.
  They're scheduled for Phase 5.

| # | Change | Why (principle) | Effort | Risk |
|---|---|---|---|---|
| 1.0 | **Decided quick fixes**: hide Live Tutoring and its mentions (Q5); realistic lesson times that add up to the pathway totals you chose (Q6). | Trust; honest time estimates | S | Low |
| 1.1 | **URL routing**: each page gets a real URL; lessons at `?lesson=EL1&step=3`. Refresh keeps you where you were. Keep the internal page keys so tests and the sidebar logic carry over. | Fogg: ability | M | Med: rewires navigation; update `test_app.py` |
| 1.2 | **Device-local progress (schema v1)**: completed lessons, step position, activity parts, XP, streak dates, quiz history, settings, saved on every change and restored on load. Versioned from day one so later changes get a tested migration. No personal data leaves the device. "Reset my progress" on the For Grown-Ups page. Storage sits behind a small interface so a Cloudflare-backed store with Google/Apple/email login can replace it later **(Q3)**. | Zeigarnik, goal-gradient | M–L | Med: new API (`components.v2`); fixture-tested |
| 1.3 | **Honest starting values** (approved, Q2c): 0 XP, no streak, and no made-up weekly-activity chart or 65% quiz average on screen (show real data or an empty state). The model's own inputs are unchanged apart from XP and streak. | Trust; no fake data | S | Low |
| 1.4 | **Tokens**: one `ui/tokens.py` with roles (neutrals ×9 tinted toward indigo, brand ×3, success / soft-coral error / warning / info, level accents, **|0⟩ and |1⟩ state colors**, reward gold), a 4 px spacing grid, type scale (ratio 1.25, 17 px lesson body), radii, 4 elevations, motion durations and easings. Merge `BASE_CSS` + `_DARK_CSS` into one stylesheet built from tokens; load fonts once. Move Elementary's brand coral off the error hue. | Consistency; one meaning per color | M | Low–Med: visual regressions, checked with before/after screenshots |
| 1.5 | **Light theme as the default** (Q4), with the current dark look kept as dark mode. Streamlit's built-in theme menu is the manual toggle. Re-check every contrast pair in both. | Both themes first-class; math reads better on light | M | Low–Med: every surface changes |
| 1.6 | **Core components** as Python helpers: page header, card, pill, feedback banner (icon + text + live region), progress bar/ring, answer option, sticky action bar, path node. Showcase page. | Fewer one-off HTML blocks (30 today) | M | Low |

## Phase 2: Core learning loop (most important) → ⏸ Checkpoint 3

**Status: done** (branch `design-revision`), apart from 2.6, whose questions await approval (content-review.md, C5).
Differences from the plan:
- Feedback gives a nudge first and the answer with its explanation after a second miss (decisions.md, D14).
- No lesson is locked (D16), and the summary shows pathway progress until daily goals exist (D18).
- The lesson's step isn't in its URL; the player resumes from saved progress, as in Phase 1.
- Also fixed: "Back to landing" sat under Streamlit's header and couldn't be clicked (D13).
- Accessibility (axe, 7 screens plus two lessons in the player, × 2 themes; `docs/screenshots/after-phase2/`): no
  color-contrast failures. The first run found 4 on the player's "Enter" hint (3.55:1 and 2.9:1), now fixed. The
  player itself has only `region` findings (3 nodes). Across the 7 screens measured in Phase 1, findings went from 332
  to 324 nodes (heading-order 12 → 10, region 308 → 302); the rest is Streamlit's own markup, still scheduled for Phase 5.
- Checked in Chrome at 375 and 1280 px, light and dark: keyboard-only lesson (Enter, 1–9), focus on each new step's
  heading, spoken feedback, Back/Forward and reload, saved progress resuming from Home, no horizontal scroll, no console
  errors. Tests: 122 pass (61 at the start).

| # | Change | Why | Effort | Risk |
|---|---|---|---|---|
| 2.1 | **Lesson player (focus mode)**: walkthrough steps, then activity parts, as **one step sequence** at the lesson's URL. Hide sidebar and nav; show only ✕ ("progress saved") and a thin progress bar. Content column ≤ 70ch. Pinned **Check → Continue** with Enter; full-width answer options with 1–4 keys. Runs inside a fragment; focus moves to each new step. Uses the existing `WALKTHROUGHS`/`ACTIVITIES` data unchanged. | Cognitive load; density by context | L | Med–High: biggest UI change; the old page stays reachable until Checkpoint 3 |
| 2.2 | **Feedback system**: after a wrong answer, always show the *why* and allow a retry. Optional per-option `feedback` and a `hints` ladder in the step schema, with a fallback to today's `why`. Missed questions come back at the end of the lesson. New wording goes to `content-review.md` first. | Explanatory feedback; mistakes are normal | M | Low (schema is additive) |
| 2.3 | **Mastery-based completion and fair XP**: a lesson completes when its steps and activity are done (no bare "Mark complete" button). XP only for first-time learning actions; none for booking requests or repeat coin spins; quiz XP once per question. | Reward learning, not clicking | S | Low |
| 2.4 | **Lesson-complete screen**: 2–3 takeaways (from the lesson's existing objectives), XP and daily-goal progress, a medium celebration, a big **Next lesson** button with a one-line preview, and a quiet "Done for now". | Goal-gradient; cliffhanger | M | Low |
| 2.5 | **Home = Continue**: a hero that resumes the exact step; the level's path with 5 node states (locked, next, in progress, done, needs review), each with an icon *and* color; streak and daily ring. Fewer equal-weight cards; the Explore cards become real links. The AI forecast/support cards stay on Home (Q2a: no), restyled and placed below the Continue hero. | One primary action; path, not catalog | M | Low–Med |
| 2.6 | **Open lessons with a prediction**: for the 17 lessons that start with reading, propose a short "what do you expect?" opening question. Proposals go to `content-review.md`; nothing ships without approval. | Do before you explain | S code + review | Low |
| 2.7 | **Fix the Ry lab grading bug** (accept "Balanced" within a tolerance band around 50%). | Accurate feedback | S | Low |

## Phase 3: Motivation & onboarding

| # | Change | Why | Effort |
|---|---|---|---|
| 3.1 | **First run**: "Start" → at most two taps (confirm age band, pick a 5/10/15-minute daily goal) → straight into step 1 of lesson 1, with a first correct interaction within ~60 s. "Step 1 done: you picked your path." The sidebar sliders (study hours, math comfort) stay where they are (Q2b: no). | Fogg; endowed progress | M |
| 3.2 | **Daily goal ring + streak with earned freezes** (e.g. one freeze per 7-day run, max 2). Warm **welcome back** after a break of 3+ days, with a 2-question refresher. Copy never guilt-trips. | Habit without shame | M |
| 3.3 | **Spaced review**: questions from finished lessons come back at roughly 1 / 3 / 7 / 16 days, plus one review item mixed into each new lesson. Reuses existing check and quiz items. "Reviews due" shown on Home. Replaces quizzes-only-at-the-end. | Retrieval practice, interleaving | M |
| 3.4 | **6–8 meaningful achievements** (first Bell pair, unit done, 7-day streak, topic mastered…) and XP levels tied to mastery. | Competence | S–M |
| 3.5 | **Skip-ahead check** per level (reuses quiz items). | Autonomy | S |

## Phase 4: Polish & breadth

| # | Change | Effort |
|---|---|---|
| 4.1 | **Quantum visual consistency**: |0⟩/|1⟩ colors in every chart and diagram; one ket notation (`⟩`); one circuit style; a legend introduced once. Later proposal: an interactive Bloch sphere (inline SVG component). | M |
| 4.2 | Empty, loading, error and offline states; Professor Qubit "slow/unavailable" state with retry (UI only); a friendly page for unknown lesson URLs. | M |
| 4.3 | **Landing**: one CTA that starts the first lesson, visible on the first phone screen; meta description and Open Graph tags if Streamlit allows; stats stay factual. | S–M |
| 4.4 | **Lab layout**: instructions | circuit | live output side by side, stacked on phones. | M |
| 4.6 | Microinteractions with reduced-motion variants; an SVG icon set to replace emoji-as-icons. | M |

## Phase 5: Hardening → ⏸ Checkpoint 4

- Accessibility: automated axe checks on key flows **(Q8)**, keyboard-only lesson walkthrough, screen-reader spot check, 200% zoom, color-blind simulation.
- Performance: render only the selected level's lesson and scope reruns with fragments; measure before/after (cold LCP 5.8 s, warm 1.9 s today). Model loading stays as it is (Q2b: no).
- Tests for the persistence schema and migrations, streaks, XP rules and step evaluation. Keep the 61 existing tests green throughout.
- Analytics: after the Cloudflare launch (Q7).

## Hosting note (Q1)

Cloudflare Pages/Workers can't run this app: Streamlit needs a long-running Python server with a websocket, plus Qiskit
and scikit-learn. The usual setup is the domain and DNS on Cloudflare (with its proxy in front), the app on Cloudflare
Containers, Render, Fly.io or a small VPS, and data in Cloudflare D1/KV through their APIs once accounts exist.
- Final docs: `design-system.md`, `decisions.md`, `content-review.md`.

## Deliberately not doing (unless you say otherwise)

Leaderboards, sounds, email or push reminders (no backend and no accounts, and many users are under 13), social login,
Storybook, any new pip dependency in `requirements.txt`, and any change to the AI model code, prompts or knowledge base.

## Working method

- Work on branch `design-revision` **(Q9)**, with small commits, one concern each, so each can be reverted alone.
- At every phase: run the tests, then screenshot at 375 / 768 / 1280 px in light and dark.
- Streamlit CSS hooks (`data-testid`, `.st-key-*`) can change between releases. I'll keep them in one stylesheet and recommend pinning `streamlit>=1.60,<1.61` with a visual check before each upgrade.
