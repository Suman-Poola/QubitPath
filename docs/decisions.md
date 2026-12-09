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

### D13. Content starts below Streamlit's header (fixes a bug from the original app)
Streamlit's header is a transparent 60px bar over every page, and content began 18px from the top, so "Back to
landing" on every course page sat under it and couldn't be clicked. Pages now start at 64px, and the header's empty
area lets clicks through. This costs about 46px of height at the top of each page.

### D14. Wrong answers: a nudge first, then the answer and why (departs from the plan's wording)
The plan said to show the explanation after a wrong answer. Every existing explanation describes the *right* answer,
so showing it after the first miss gives the answer away. The player gives a nudge first (the walkthroughs' own "Not
quite. Have another look…", or content-written feedback once C6 is approved), then after a second miss marks the right
answer and shows the explanation. That question comes back once at the end of the lesson.

### D15. A lesson completes itself; XP is paid once per thing learned
"Mark lesson complete" paid 40 XP for pressing it. A lesson now completes when its walkthrough and activity are both
done. The XP amounts are unchanged (lesson 40, activity 20, quiz question 10, lab prediction 25, first coin spin 10),
but each is paid once (ui/rewards.py). Booking a tutor session paid 15 XP and now pays nothing. Lessons already marked
complete keep that status. The record of paid rewards is saved, so saved-progress schema version 2 has a tested
migration from version 1.

### D16. No locked lessons
The plan listed a "locked" state on the path. Today every lesson is open, and locking them would take that freedom
away before the skip-ahead check (3.5) exists to let confident learners jump. All lessons stay open; the path shows
Done, In progress, Up next and Not started. "Needs review" arrives with spaced review (3.3).

### D17. Activity parts are finished or skipped; questions are answered
An unfinished activity part keeps Continue disabled but offers "Skip for now", and the summary lists what's left with
a button to each. A question has no skip, because the feedback ladder always lets the learner move on after two tries.

### D18. The lesson summary shows pathway progress, not a daily goal
Daily goals arrive in Phase 3 (3.1–3.2). Until then the summary shows XP earned in this lesson and the pathway ring.
The celebration is a small animated star badge that stops under reduced motion, not `st.balloons`, which ignores it.

### D19. The lessons page keeps its full inline lesson for now
Each lesson on the Guided Lessons page now has a Start / Continue / Review button that opens the player. The old
inline walkthrough and activity stay below it until you've tried the player (Q13).

### D20. "Balanced" in the lab means 40–60%
The Ry experiment only accepted "Balanced" at exactly π/2, which the 0.05-step slider can't reach. Balanced now means
each outcome's ideal chance is between 40% and 60%; the prediction picker says so in its help text.

### D21. Interface wording changed in Phase 2 (not teaching content)
Removed "mark it complete to earn XP" from the landing copy, checklist and walkthrough/activity messages. New player
wording: "Close" (with "Your progress is saved on this device."), "Check", "Continue", "Skip for now", "Here's the right
answer.", "This question comes back once at the end of the lesson.", "One more look", "Lesson complete!", "What you
practised", "Up next", "Almost there", "Done for now". Home: "Continue where you left off", "Up next". None of it
changes what a lesson teaches.

### D22. Security hardening (2026-12-06)
- **Launcher (`run.ps1` / `run.bat`) listens on this computer only.** Streamlit listens on every network interface by
  default, so anyone on the same Wi-Fi could open a running copy. `-Lan` opts back in, for testing on a phone.
- **Server settings pinned in `.streamlit/config.toml`:** XSRF and CORS protection on, no static-file serving, a 1 MB
  upload limit (there are no uploads), learners see a generic message instead of a traceback (`showErrorDetails =
  "none"`; `run.ps1 -Dev` shows full errors), and the toolbar hides developer items (`toolbarMode = "viewer"`).
- **Learners' chat messages are shown as typed** (`ui/safety.py`): Markdown in a question no longer renders, so a pasted
  image can't make the browser contact a third-party site.
- **Typing limits:** questions 500 characters, display name 60 (matching the saved-settings check), tutoring topics
  1,000; the chat keeps its 40 newest messages. Professor Qubit itself is unchanged (D2): only a question longer than
  500 characters reaches it shortened.
- **The CSV learner report can't run formulas** (CSV injection): a cell starting with `= + - @` gets a leading `'`.
- **Dependency floors** from a `pip-audit` run: `pillow>=13.0`, `urllib3>=2.8`. Streamlit 1.60 caps pillow below 13,
  so this moves the app to Streamlit 1.68 (supersedes Q11's suggested 1.60 pin).
- Checked and already sound: every custom HTML string escapes learner text, saved progress is validated key by key
  before it's restored (ui/storage.py), URL parameters only select from known pages and lessons, and no secrets are
  in the repository.

### D23. Palette: five blues (2026-12-06)
Suman chose `#3D52A0 #7091E6 #8697C4 #ADBBDA #EDE8F5` (`PALETTE` in ui/tokens.py): lavender pages, indigo actions and
blocks, mist borders. The three pathways take indigo (Erudite), cornflower (Elementary) and periwinkle (Proficient)
instead of violet, coral and teal, and still differ by card radius. Feedback colors and the |0⟩/|1⟩ chart colors keep
distinct hues (|0⟩ is now indigo), because they carry meaning and must stay distinct with color-blindness. The paler
blues fail text contrast on lavender, so body text is a near-black navy (#161C3D).

### D24. A cinematic landing, after cornrevolution.resn.global (2026-12-06)
Taken from the reference: a full-screen opening scene, huge uppercase headlines (Rajdhani replaces Space Grotesk), a
particle illustration, a ring-shaped call to action, numbered chapters, and dot navigation on the right. The artwork is
Ancillia's own: two entangled strands of particles. Page banners became small versions of the hero. Since D26 these
are solid indigo, not the reference's dark glowing scene. Not taken: scroll-jacking and WebGL, which Streamlit can't host well and which hurt accessibility.
Animations stop under `prefers-reduced-motion`.

### D25. Lessons leave through a Dashboard button (2026-12-06)
The lesson player keeps the whole page (no sidebar) and replaces the Close button with **Dashboard**, pinned to the
top-right corner, which always opens Home. "Done" at the end of a lesson still returns to the page the lesson was
opened from.

### D26. One light look, in solid colors (2026-12-06; supersedes D6)
Suman asked for more solid colors from the palette. The five blues include no dark color, so Suman chose a light look
on every device: Ancillia no longer follows a device's dark mode (`base = "light"` in config.toml, and the dark tokens
and theme detection are gone). Everything is flat: no gradients, glows, blur, see-through tints or shadows. The landing
hero and page banners are solid indigo; the helix shows depth with palette colors instead of transparency; pathway
cards carry a solid band of their blue, and the landing's Start buttons are solid indigo. tests/test_tokens.py keeps
it that way.

### D27. The lessons page has no sidebar either (2026-12-06)
Suman wanted lessons to take up most of the screen with only a way back to the dashboard. The Guided Lessons page now
drops the sidebar and the page links, like the lesson player, and shows the same top-right **Dashboard** button. The
sidebar's settings keep their values while it's hidden. The lesson player widens from 46rem to 76rem, and on screens
900px and wider its text grows a size; text lines stay at most 80 characters so they remain easy to read.

### D28. The hero shows a quantum computer, not a helix (2026-12-06)
Suman asked for a quantum computer instead of the DNA-like helix. The hero now draws the dilution refrigerator (the
"chandelier" in lab photos): six plates narrowing toward the bottom, support rods, a central pipe with its
heat-exchanger coil, cables bending down through every plate, and a 3×3 qubit chip at the base. It keeps D26's solid
palette colors; white pulses travel down the cables, the qubits blink and the whole drawing floats gently. Reduced
motion turns all of that off (`ui/landing_sections.py` `fridge_svg`, styles in `ui/theme.py`).

### D29. Optional sign-in through Auth0 (2026-12-06)
Accounts use Streamlit's built-in sign-in (`st.login`) with Auth0, which hosts the sign-in screen and handles email and
password, Google, and later Apple. Ancillia never sees passwords. The settings live in `.streamlit/secrets.toml`,
which git ignores; without an `[auth]` section the app runs guests-only, exactly as before. Guests can always keep
learning without an account. Sign in / Sign out sits in the landing page's top-right corner and at the top of the
sidebar (`ui/account.py`). Signing in doesn't save progress to the account yet; that needs the progress database, and
accounts for children under 13 need parent consent (COPPA) before launch. `requirements.txt` now asks for
`streamlit[auth]`, which adds Authlib and httpx.

### D30. Hosted on Render, guests only (2026-12-06)
Suman chose Render: a Python web service deployed from the GitHub repo, with ancillia.org pointed at it through
Cloudflare. It needs at least 1 GB of memory (the app peaks around 300 MB with one visitor). The first launch is
guests-only: no secrets file on Render, so there's no Sign in button until accounts save progress and parent consent
is in place. Settings are in README.md.

### D31. Fonts served by Ancillia, package versions pinned (2026-12-06)
Before launch Suman agreed to Q10 and Q11. The three fonts (IBM Plex Sans, Rajdhani, IBM Plex Mono) now come from
`static/fonts/` instead of Google Fonts, so learners' browsers contact no one but ancillia.org. They are Fontsource's
woff2 files of the same OFL fonts: Latin and Latin Extended for each family and Greek for Plex Sans, 320 KB with the
licences. `enableStaticServing` is on to serve them; `tests/test_safety.py` checks that `static/` holds only fonts and
licences and that the theme names no outside URL. Every package in `requirements.txt` is pinned to the version the
tests passed with, so a Render rebuild can't pick up an untested Streamlit (a fresh install would already have taken
newer qiskit and pandas). Upgrades happen on purpose, after the tests and the screenshot run.

### D32. A static JavaScript version for Cloudflare Pages (2026-12-06)
Suman asked whether Ancillia could run on Cloudflare directly. Streamlit needs a Python server, so `web/` rebuilds the
site as plain HTML, CSS and JavaScript modules with no build step, hosted free on Cloudflare Pages. The lesson content
isn't copied by hand: `tools/export_web.py` exports it from the Python app. Qiskit is replaced by a small statevector
simulator (`web/js/quantum.js`) that tests/test_web.py checks against Qiskit, and SciPy's COBYLA by Nelder–Mead. The
AI parts are left out until their future is decided with the mentor (Q2), so the site's copy no longer promises
Professor Qubit. Fonts, KaTeX and marked are served from the site itself. The Python app stays the reference.

### D33. An editable Qiskit code panel for Erudite lessons (2026-12-07)
Suman asked for Erudite walkthroughs to show the text on the left and an editor on the right, preloaded with the
step's Qiskit code, that learners can change and run, reusing what coding-tutorial sites use if possible. The site
uses CodeMirror 6 (the editor) and Pyodide (CPython compiled to WebAssembly, with NumPy), both served from
versioned folders in `web/vendor/` by `tools/vendor_ide.py`. Real Qiskit can't run in the browser (parts are compiled Rust, and Pyodide has
no Qiskit or rustworkx package), so `web/py/qiskit/` is a Qiskit-compatible subset in Python + NumPy: circuits,
Statevector, DensityMatrix, Operator, SparsePauliOp, Kraus, partial_trace, the Statevector sampler and estimator, and
plot_histogram. `tests/test_ide.py` runs every starter cell (`web/py/lessons/<id>.py`) and random circuits under both
real Qiskit and the subset and requires the same results. Python starts only when an Erudite learner first presses
Run (about 17 MB, then cached) and runs in a Web Worker, so Stop can end any program. Each step's existing
simulation moved to an "Interactive" tab beside the "Code" tab. The CSP adds `'wasm-unsafe-eval'`, which allows
compiling WebAssembly but not JavaScript eval.

### D34. Launch without accounts; legal pages replace the Responsible AI page (2026-12-08)
Suman asked to finish the Responsible AI page's "What a production platform still needs" list, remove the page,
and add the legal pages. Suman chose to launch with no accounts, so the site still collects no personal
information. Done for launch:
- **Accessibility:** an axe-core scan of all 163 screens (every page, walkthrough step and activity part) found
  four kinds of problems, and they are fixed:
  - the lesson player had a second `<main>`
  - the code editor had a scrollable area that keyboards couldn't reach
  - some headings skipped levels (landing page, Lab)
  - multiple-choice answers that are only maths had no label
- **Security:** `/.well-known/security.txt` (RFC 9116), HSTS and COOP headers.
- **Age-appropriate design:** no data collected, no chat or posting, and a hint that a nickname is fine for the
  display name.
- **Legal pages:** `#/privacy`, `#/terms` and `#/accessibility` (`web/js/pages/legal.js`), linked from a footer
  on every page except the lesson player. They follow:
  - the FTC's COPPA FAQ (COPPA applies only when personal information is collected, but the FTC recommends a
    privacy policy on every child-directed site)
  - CalOPPA (effective date, Do Not Track and third-party tracking statements)
  - W3C's guide to accessibility statements
  - Cloudflare's privacy policy (Cloudflare processes visitor IP addresses as our service provider)

  The contact address is privacy@ancillia.org, forwarded by Cloudflare Email Routing. `tests/test_web.py` fails
  if cookies, analytics, beacons or another site in the CSP appear: the privacy policy must change first.
  `#/grown-ups` now redirects to `#/privacy`.

Left for later, because each needs a server, accounts or keys:
- identity and roles, a database, Google/Apple/email login and verifiable parental consent (Q3)
- live-session APIs (live tutoring is hidden, Q5)
- instructor content uploads
- the AI tutor and its evaluation (Q2)
- real IBM quantum hardware

Any of these that collects personal information needs the privacy policy rewritten first, including COPPA
parental consent. The FTC's amended COPPA Rule has applied in full since April 22, 2026.

### D35. Cloudflare Web Analytics, and Illinois law (2026-12-08)
Suman asked for the privacy policy to allow analytics (Q7 deferred analytics until launch) and said Suman is in
Illinois. The analytics is **Cloudflare Web Analytics**, turned on in the Pages project. Cloudflare's docs say it:
- uses no cookies or localStorage and doesn't fingerprint
- records the page (without its query string), the referring site, country, browser, operating system, device
  type and load timings
- keeps unsampled data for 7 days, then summaries; the dashboard shows the last six months

So it collects no personal information from learners and needs no consent banner. The privacy policy has a new
Analytics section, and its Do Not Track, children's and security sections now mention it. The CSP allows only the
beacon (`https://static.cloudflareinsights.com/beacon.min.js`) and its report address (`'self'` for
`/cdn-cgi/rum`, plus `https://cloudflareinsights.com`). A test fails if any other site appears, or if the policy
stops describing Cloudflare Web Analytics.

Illinois:
- The Terms now say Illinois law governs.
- Illinois still has no comprehensive consumer privacy law: SB-340 passed the Senate in May 2026 but stalled in
  the House.
- SOPPA (105 ILCS 85) covers operators that hold students' personally identifiable information. Ancillia holds none,
  and the policy says so.
- The Children's Online Social Media Safety Act (HB 5511, signed July 31, 2026) takes effect January 1, 2028.
  Reports differ on whether it covers sites other than social media, so check its final text before then.

### D36. The public site names no people and doesn't link to GitHub (2026-12-08)
At the author's request, ancillia.org no longer shows the author's or mentor's names or links to the GitHub repository.
`tools/export_web.py` leaves the author, mentor and GitHub URL out of `web/data/content.js`. The landing footer keeps
only the product name and the preview note. The legal pages say "an independent project based in Illinois" and
(no copyright notice since D38), and contact goes through privacy@ancillia.org. `tests/test_web.py` checks the site stays that
way. The Streamlit app (`ui/landing_sections.py`) keeps its credits.


### D37. The landing page is a descent through the cooling stack (2026-12-08)
The landing page (`web/js/pages/landing.js`, `web/css/landing.css`) replaces its stacked card sections with one
pinned scene: scrolling moves a camera down the hero's dilution refrigerator, stopping at each plate (300 K → 10 mK)
and then the qubit chip. At each stop the plate tilts up to face the reader and carries that section's text, then
lies flat again before the camera moves on. The camera is the SVG's viewBox, so the drawing stays sharp at any zoom.
Each open plate is an HTML surface placed over the drawn plate (whose geometry `tools/export_web.py` exports as
`ART.fridgeGeometry`), so text stays real, selectable and readable by screen readers. The page never takes over the
scroll: native scrolling drives the scene, which trails it slightly for smoothness. With reduced motion, the plates
switch between open and flat without animating. Tabbing into a plate scrolls to it.
Inside the stack the mouse wheel glides more slowly (`setScrollGlide` in `web/js/smooth-scroll.js`) and returns
to the site's usual glide above and below it. To keep the zoom at 60 fps, the hero's drifting dust fades out as the
descent begins and the cable pulses pause while the scene moves: both repaint the whole drawing on every frame.

### D38. No copyright notice on the site (2026-12-08)
At the owner's request, the site makes no copyright claim: the footer's "© 2026 Ancillia" and the Terms' "are
© 2026 Ancillia" are gone. The Terms still welcome personal and classroom use and ask people to get in touch about
republishing or commercial use. The open-source licences under `web/vendor/` and `web/fonts/` keep their own
copyright lines, which their licences require. `tests/test_web.py` checks for a © or "copyright" anywhere else.

