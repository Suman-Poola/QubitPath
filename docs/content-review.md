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

### C2. Lesson durations: approved (Q6), done in Phase 1
`CURRICULUM` listed 25–110 minutes for Proficient and Erudite lessons. The in-app material is roughly 5–15 minutes.
Times now add up to the pathway totals you chose (docs/decisions.md, D7).

### C3. Ket notation: proposed (cosmetic, meaning unchanged)
Erudite quizzes and the gate-matching game write `|0>`; lessons write `|0⟩` or LaTeX. Proposed: use `|0⟩` everywhere.

### C4. "Spinning coin = mix of heads and tails" (Elementary quiz Q2): proposed
The walkthrough labels this as an analogy, but the quiz treats it literally. Proposed: add one follow-up question to
the Elementary quiz, right after Q2, that targets the "secretly heads or tails" misconception:
> **Is the spinning magic coin secretly heads or tails before you look?**
> - Yes, it already is one of them, we just don't know which
> - **No, the answer is made when you look** (correct)
> - It is both at once, and stays both after you look
>
> *Why:* In quantum physics there's no hidden answer waiting inside the coin: the result is decided when you measure.
> Experiments that won the 2022 Nobel Prize in Physics ruled out the kind of hidden answers Einstein hoped for.

The "why" is the part to check most carefully. The Nobel experiments rule out *local* hidden variables; "no hidden
answer waiting" is the standard simplification for this age, but a physicist reviewer may prefer softer wording.
A new question would also change the Elementary quiz from 4 to 5 questions.

## Proposed in Phase 2

### C5. Opening predictions for lessons that start with reading: proposed
16 lessons open with a reading step (the plan said 17; one has since gained an experiment). Asking for a guess first
makes learners curious about the answer and helps them remember it. Each opener below is a single question with
**no wrong answer**: the player says "Let's find out" and, at the step named, reminds the learner of their guess.
The **bold** option is what that step shows.

| Lesson | Opening question | Options | Shown in |
|---|---|---|---|
| EL1 | How do you think a computer stores a photo? | As tiny printed pictures · **As lots of 0s and 1s** · As drops of colored ink | Step 1 |
| EL2 | You spin a magic coin and look at it 100 times. What will you see? | Heads every time · **About half heads, half tails** · Something in between heads and tails | Step 3 (run it) |
| EL3 | The Maybe switch makes a spinning coin. If you look at it 10 times, will it land the same way every time? | Yes, the same every time · **No, it changes** | Step 3 (Maybe switch) |
| EL4 | Two partner coins are spun and you look at both. Yours shows heads. What does your friend's show? | **Heads too** · Tails · It could be either | Step 2 (make partner coins) |
| MS1 | You put a qubit in superposition with an H gate and measure it 1,000 times. About how many 1s? | 0 · **About 500** · 1,000 | Step 3 (Superposition) |
| MS2 | A qubit's amplitude for 1 is 0.6. What's the chance of measuring 1? | 60% · **36%** · 6% | Step 1 |
| HF1 | A fair coin flip, written as a probability vector, is… | **(1/2, 1/2)** · (1/√2, 1/√2) · (1, 1) | Step 1 |
| HF2 | $\tfrac{1}{\sqrt2}(\|0⟩+\|1⟩)$ and $\tfrac{1}{\sqrt2}(\|0⟩-\|1⟩)$: measured in the standard basis, do their statistics differ? | Yes · **No, both are 50/50** | Step 3 (same statistics, different states) |
| HF3 | Every gate can be undone. What undoes a Hadamard? | **Another Hadamard** · An X gate · Only a measurement | Step 4 (the "H, H" recipe) |
| HA2 | Two qubits always give matching results, 00 or 11. Must they be entangled? | Yes · **No** | Step 3 (correlation is not entanglement) |
| HA3 | To teleport a qubit's state, what must Alice send Bob? | Nothing, the shared e-bit is enough · **Two classical bits** · The qubit itself | Step 2 (the protocol) |
| HA4 | Searching N unsorted items for one marked item: how many questions does a classical search need? | **On the order of N** · On the order of √N · Just 1 | Step 3 (unstructured search) |
| HR1 | A coin decides between $\|0⟩$ and $\|1⟩$, 50% each. Is that the same state as $\|+⟩$? | Yes, both are 50/50 · **No** | Step 1 (density matrices) |
| HR2 | Can a VQE trial state ever give an energy *below* the true ground-state energy? | Yes, sometimes · **No, never** | Step 1 (the variational theorem) |
| HR3 | A ring of 4 nodes has 4 edges. At most how many can one cut cross? | 2 · 3 · **4** | Step 4 (p = 1 on a 4-node ring) |
| HR4 | A 3-bit repetition code stores 0 as 000. One bit flips by mistake: 010. Can you still tell it was 0? | **Yes, by majority vote** · No, it's lost | Step 3 (try the repetition code) |

Building this needs a small addition to the walkthrough schema (an optional `opener`) and the player. Nothing is
built until you approve the questions.

### C6. Feedback written for each wrong answer: proposed (examples first)
The player shows a gentle nudge after a first wrong answer ("Not quite. Have another look and try a different
answer.", the walkthroughs' existing wording), then the right answer with its explanation after a second. The schema
now accepts feedback written for each option, which is better teaching: it explains *why* that choice is tempting and
wrong. None exists yet. Three examples, to see whether the style is right before I draft all 24 questions:

- **EL1 · Which one works like a bit?** "A volume knob": *It has lots of levels, not just two. A bit has exactly two.*
  "A box of 24 crayons": *That's 24 choices. A bit only ever has two.*
- **EL2 · About how many times will you get 0?** "About 0 times": *The magic coin isn't stuck on 1. Each look has an
  equal chance of 0 or 1.* "Exactly 100 times": *It isn't stuck on 0 either. And "exactly" is a clue: random results
  wiggle.*
- **MS1 · Which statement is true?** "You can see a qubit's whole state by measuring it once": *One measurement gives
  only a 0 or a 1. You'd need many runs to estimate the chances, and even then not the full state.* "A classical bit
  can be 0 and 1 at the same time": *That's what a qubit's superposition is like; a classical bit is always one or the
  other.*
