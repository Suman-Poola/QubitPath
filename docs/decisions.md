# Decision log

Judgment calls made during the redesign, newest last. Each entry says what was decided, why, and where it departs from the brief.

### D1. Persistence and URLs moved into Phase 1 (departs from the brief's phase order)
The brief puts design tokens first. Nothing in the app survives a reload, though, so streaks, "continue", daily goals and
review are all impossible until that's fixed. Persistence and URLs go in Phase 1 alongside tokens.

### D2. All four AI components treated as frozen
Suman isn't sure which component is the patent-pending model. The forecast forest, support-risk network, Professor
Qubit retrieval tutor and bandit stay untouched: code, wording, inputs and call timing. The one approved exception is
Q2c: new learners start at 0 XP with no streak, which changes two of the forecast's inputs for a new learner.

### D3. The bandit's learned values and the chat history are not saved between visits
Saving the bandit's state would change how the model behaves over time (D2), and children's typed questions shouldn't
be stored without a reason. Both stay per-session, exactly as before.

### D4. Internal `qp-` CSS prefix kept
Renaming roughly 250 internal class names to match "Ancillia" would add noise to every diff without any visible
change. They can be renamed in one mechanical commit later if wanted.

### D5. Dev-only tooling lives outside the deployed requirements
Playwright and axe are in `requirements-dev.txt`, and `tools/ux_snapshots.py` drives the installed Chrome, so nothing is
added to what Streamlit Community Cloud (or any later host) installs.

### D6. Theme follows the device, light when there's no preference
Suman chose light as the default. The brief asks to respect `prefers-color-scheme`. Both are honored: light for everyone
whose device doesn't ask for dark, dark for those whose device does, and Streamlit's theme menu as the manual switch.

### D7. Lesson times scaled to the chosen pathway totals
My per-lesson estimates added up to about 30 / 37 / 137 minutes. Suman's targets (Q6) are 10–20 / ~30 / 90–120, so the
estimates were scaled down to 20 / 30 / 119. If testing shows lessons take longer, the content should shrink, or the
totals should be revisited (see content-review.md, C2).

### D8. Progress lives in the browser, written only after a restore
`ui/storage.py` saves a versioned snapshot to `localStorage`. Nothing is stored on the server. A new session saves only
after it has read what's already there, so it can never overwrite saved progress with a blank state. A snapshot from a
newer app version is neither loaded nor overwritten, and malformed values are skipped rather than guessed at. The
"browser bridge" component also reports Back/Forward presses, because Streamlit doesn't rerun when only the URL changes.

### D9. The theme is detected from Streamlit's text color
Streamlit doesn't expose its active theme to CSS. A small script reads the text color Streamlit sets on `<body>` and
marks `<html data-qp-theme>`, which updates instantly when a learner switches themes. Python-drawn diagrams use
`st.context.theme`, which catches up on the next interaction (docs/design-system.md).

### D10. One stronger border color for all Streamlit widgets
Input edges need 3:1 against the page (WCAG 1.4.11). Streamlit has a single `borderColor`, so bordered containers and
tabs get the same mid-gray. Ancillia's own cards keep the lighter decorative border.

### D11. Professor Qubit still mentions live tutor sessions
Live Tutoring is hidden (Q5), but the frozen tutor's "Tutor session" teaching-format text still refers to live sessions.
Changing it would mean editing the AI component (D2), so it waits for Suman's go-ahead.

### D12. The component showcase is reachable but unlisted
`?dev=components` shows tokens and components. It reads and stores nothing and isn't linked anywhere, so it is left on
in production. This lets a designer check a deployed build.
