# Open questions for Checkpoint 1

Each one blocks or shapes part of [`redesign-plan.md`](redesign-plan.md). My recommendation comes first.

## Decisions (2026-11-23)

Suman's answers are inline below. The ones given in chat are recorded here:

| Q | Decision |
|---|---|
| Q1 | Not live yet. It will be hosted 24/7 behind a Cloudflare domain once the redesign is done. No existing user data needs protecting. |
| Q2 | Unsure which component is the mentor's model, so **all four stay frozen**. GPT via an OpenAI key is planned for later. **Q2a: no** (forecast/support stay on Home). **Q2b: no** (model loading and sidebar sliders unchanged). **Q2c: yes** (start at 0 XP, no streak). |
| Q3 | Device-local now. Cloudflare-stored data plus Google, Apple and email login later, so the storage layer must be swappable. |
| Q4 | Brand **Ancillia** (named after the helper qubit). **Light is the default**, with dark mode available. |
| Q5 | The tutors are fictional: **hide Live Tutoring**. |
| Q6 | Realistic times as **pathway totals**: Elementary 10–20 min, Proficient ~30 min, Erudite 1.5–2 h. |
| Q7 | Analytics after the Cloudflare launch. |
| Q8 | Yes: Playwright + axe installed as dev-only tools (`requirements-dev.txt`). |
| Q9 | Rename and Elementary trim committed to `main` as separate commits; redesign on branch `design-revision`. |

---

**Q1. Where is the app live, and roughly how many people use it?**
Once this is done, I'm going to buy a cloudflare domain and use that. This will be hosted 24/7 on there.

**Q2. Which parts are your mentor's patent-pending AI model?** Candidates in `app.py`: (a) the progress-forecast random
forest, (b) the support-risk neural network, (c) the Professor Qubit retrieval tutor and its knowledge base and wording,
(d) the teaching-strategy bandit. I'm treating **all four as frozen** until you say otherwise. Three UI-adjacent changes need your OK:
I'm not entirely sure which ones are my model, but later I'm going to use an open ai api key to bake GPT into the models, so that they can actually respond and not just regurgitate.
- **Q2a.** Move the forecast and "support probability" out of the learner's Home (a 7-year-old currently sees an AI risk
  score) into the For Grown-Ups / teacher view. *Recommend: yes.* The models and their outputs stay exactly the same;
  only where they're shown changes.
- **Q2b.** Train the models *after* the landing page draws, or only on pages that use them. The first visit after a
  server restart currently waits about 4 extra seconds. Also, may the sidebar's study-hours and math-comfort sliders
  (model inputs) move into a settings panel? *Recommend: yes to both.* This changes *when* the model is called, not what it does.
- **Q2c.** Start new learners at 0 XP and no streak instead of 120 XP and a "4-day streak". Those numbers feed the forecast,
  so its outputs for a new learner will change. *Recommend: yes.* Showing made-up progress is the kind of fake data the brief rules out.

**Q3. Where should progress live?**
*Recommend: on the learner's own device (browser storage) for now.* It needs no accounts and no personal data leaves the
device, which matters because two of the three pathways are for under-13s (COPPA would require verifiable parental
consent for accounts). The trade-off: progress doesn't follow the learner to another device or browser. Accounts can
come later (Streamlit has built-in login), but they need a database, hosting and a consent flow.

Please put in the chat some ways to get parental consent, but also, the data will be stored by cloudflare. We will integrate google, apple, and email logins later.

**Q4. Brand and theme.** Is the brand **Ancillia** (the brief says QubitPath)? Should **dark stay the default**, with light
added? *Recommend: dark default, keeping the current look's identity, with light as a first-class option.*
The brand is Ancillia, like the helper qubit on physical chips. I think switching to light is better though, but have a dark mode avaiable.

**Q5. Live Tutoring.** The page lists four named tutors with seat counts, but booking only saves a note in the browser
(and grants XP). *Recommend: hide it from learners until real tutoring exists*, or clearly relabel it "Coming soon: request
a tutor" with no names. Are the tutor names real people?
The tutors are fake, please hide it for now.
**Q6. Lesson time estimates.** Lessons say 25–110 minutes, but their walkthrough and activity take roughly 5–15.
Are the longer times meant to include the linked IBM course reading? *Recommend: show the in-app time honestly, and
the external reading as an optional "go deeper" link with its own estimate.*
Please update times, make them realistic. I want the first one to be around 10-20 minutes, then around 30 minutes, and finally around 1.5-2 hours for erudite.
**Q7. Analytics.** Nothing is measured today. *Recommend: defer until after Phase 3*, then consider a small first-party
event log (no third parties, no personal data). Without a backend, though, there's nowhere to send events, so this is
tied to Q3.
This can be done after it is launched to cloudflare.

**Q8. Dev-only tools.** May I install **Playwright + axe-core** for automated accessibility checks and screenshots? They
would be dev-only and never added to `requirements.txt`. My attempt to load axe into the page from a CDN was blocked
in this session, so the accessibility baseline is manual for now.
Yes

**Q9. Git.** The Ancillia rename is still uncommitted on `main`. *Recommend: commit it to `main` as its own commit, then
branch `design-revision` for all redesign work.* OK?
Commit to main, and then make the branches like you said.

---

# Open questions for Checkpoint 2

Write answers under each question, as before. My recommendation comes first.

**Q10. Self-host the fonts?** The three fonts load from Google Fonts, so every learner's browser sends its IP address to
Google, which some EU regulators treat as a privacy problem, and Ancillia's learners are children. *Recommend: yes.* I'd
download the three open-source (OFL) families from Google Fonts' GitHub repository (about 300 KB, only the weights
used) into `static/fonts/` and serve them from the app itself. This needs your OK because it downloads files into the
repository.
Yes (in chat, 2026-12-06). See D31.

**Q11. Pin Streamlit to 1.60.x?** The styling and the browser bridge rely on Streamlit internals (`data-testid`,
`.st-key-*`, `components.v2`), which can change in any release. *Recommend: yes.* Change `requirements.txt` to
`streamlit>=1.60,<1.61`, and upgrade on purpose after checking `?dev=components` and the screenshot run.
Yes, pinning every package to the tested version (in chat, 2026-12-06). See D31.

**Q12. Professor Qubit's live-session text (D11).** The tutor still offers "Tutor session" wording that points to live
sessions, which are hidden. *Recommend: leave it until the GPT integration, and reword it then.* Or may I change that
one string now?

---

# Open questions for Checkpoint 3

Q12 above is still open. My recommendation comes first.

**Q13. Retire the inline lesson on the Guided Lessons page?** Each lesson now opens in the focus-mode player, and the old
inline walkthrough and activity still sit below the new button (D19). *Recommend: yes, once you've tried the player.*
The page would become a lesson library: pathway tabs, each lesson's objectives and notes, and Start / Continue / Review.

**Q14. Opening predictions (content-review.md, C5).** 16 proposed "what do you expect?" questions, one per lesson that
starts with reading. *Recommend: approve the list, or mark the ones to change.* Nothing is built until you do.

**Q15. Feedback for each wrong answer (content-review.md, C6).** *Recommend: if the three examples read right, I draft
all 24 questions for your review.*

**Q16. The "secretly heads or tails" follow-up question (content-review.md, C4).** *Recommend: approve, ideally after
a physicist reads its explanation.* It makes the Elementary quiz 5 questions long.
