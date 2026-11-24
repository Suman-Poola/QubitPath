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
