# Content & copy review list

Every proposed change to what the teaching content *says* goes here first for an accuracy review. Nothing in this list
has been changed in the code. Status: **proposed** / **approved** / **rejected**.

## Found during the Phase 0 audit

### C1. Magic Coin Machine result message: proposed
`app.py:1054`, shown after every spin no matter what the counts are:
> About half heads, about half tails — that's superposition!

**Concern:** a 50/50 split isn't evidence of superposition, because an ordinary coin does that too. This feeds the
misconception "it was secretly heads or tails and we just didn't know." It also says "about half" even after a 14–6 spin.
**Proposed:** "About half and half. A normal coin does that too! The quantum part is what happened *before* you looked:
the magic coin wasn't secretly heads or tails yet. In *Partner Coins* you'll see a trick a normal coin can't do."
(Wording for review. Should it also say "a bit uneven this time" when the split is lopsided?)

### C2. Lesson durations: proposed (see Q6)
`CURRICULUM` lists 25–110 minutes for Proficient and Erudite lessons. The in-app material is roughly 5–15 minutes.

### C3. Ket notation: proposed (cosmetic, meaning unchanged)
Erudite quizzes and the gate-matching game write `|0>`; lessons write `|0⟩` or LaTeX. Proposed: use `|0⟩` everywhere.

### C4. "Spinning coin = mix of heads and tails" (Elementary quiz Q2): for discussion
The walkthrough labels this as an analogy, but the quiz treats it literally. A misconception-targeted follow-up could
help later: "Is the spinning coin *secretly* heads or tails?" I'll propose wording in Phase 2.
