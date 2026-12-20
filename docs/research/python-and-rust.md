# When should a completion use a supplied fact?

[Research index](README.md) · [Experiment log](experiments.md) · [Rust releases](../models/rust/README.md)

**Recovering a value and deciding whether it applies are different skills.** In both languages, changing a fact in the prompt helped the 1.5B models follow that change. They still guessed when the value was missing. The Rust model also became more likely to overlook an explicit override.

These are development results. Python has no release from this study. The public Rust weights remain [RS2-B v0.1.0](../models/rust/v0.1.0.md). The B controls below are study-specific.

## Python

An ordinary fill-in-the-middle fit (PY1) made more functions work, but also offered text where the file was complete. PY2 replaced six ordinary examples per update with targeted practice. Its step 80 checkpoint improved the development score from 40.29 for base to 45.41 and 45.40 across the two seeds. By step 160, intact stops had fallen from 263 for base to 226 and 215 out of 288.

PY3 held the warm-up fixed within each seed, reset Adam and stopped at 160 of 320 planned main updates. Each fit used 155,088 supervised positions. Variant A replaced another 480 ordinary examples with complete, partial and continuing edits. B added 800 substitutions contrasting changed facts, missing or contradictory facts, and uncertainty about something irrelevant.

| 1.5B model | Development score | Functions /160 | Supplied facts /576 | Intact stops /288 | Missing or conflicting stops /576 |
|---|---:|---:|---:|---:|---:|
| Base | 40.29 | 105 | 54 | 263 | 0 |
| PY2 | 45.89 / 44.46 | 122 / 118 | 90 / 84 | 226 / 215 | 18 / 16 |
| PY3-A | 46.27 / 46.89 | 113 / 117 | 81 / 81 | 259 / 250 | 4 / 5 |
| PY3-B | **57.48 / 56.52** | **124 / 121** | **270 / 261** | 264 / 259 | 13 / 25 |

The table compares main step 160 with the untouched base. Paired values show seeds 1702 and 702 in that order. The score covers 1,888 authored cases, with 35 points for functions, 25 for facts, 20 for edits and 20 for stopping. It is specific to this Python study. A separate natural screen recovered 91 and 94 of 256 insertions for B, versus 69 for base.

B gained 11.58 points [7.70, 15.70] and 12.07 [8.54, 15.74] over PY2. Yet it solved all four states of just 2 and 4 of 288 linked groups. On Boolean inversion it recovered only 17 and 16 of 96 answers. Matching a visible alternative can mean the model missed a negation, so a wrong-choice flag alone cannot establish copying.

**Why keep B for research?** PY3-C changed 80 prompts on seed 1702 while preserving targets and positions. Wrong-choice flags fell from 33 to 20, but correct inversions fell from 17 to 16, five fewer functions passed and the score dropped 1.81 points [−3.39, −0.45]. We stopped after one C fit. B still needs stronger evidence on unintended silence, functional regressions and unsupported guesses before scaling.

## Rust

The RS3 comparison on Apple silicon used the RS2-B curriculum as A. Variant B replaced ordinary rows with paired examples in which a supplied policy changed. At step 160 it recovered 251 of 864 facts versus 208 for A. The [OQS](../evaluation/oqs.md) gain was +1.17 points [−0.25, 2.66]. C and D increased correct missing-fact stops to 114 and 111 of 432, but supported offers fell to 1,491 and 1,509 of 1,728, versus 1,702 for B. Neither solved more than one complete triple.

RS4 trained fresh, matched B controls on CUDA. E added practice with supported branches. F varied when a decisive setting was unavailable and shifted another cursor to balance supervision. Prompt lengths and targets changed together. Compare each variant to its control on the same backend and seed.

| RS4 at step 160 | OQS | Functions /160 | Facts /864 | Explicit overrides /96 | Missing stops /432 |
|---|---:|---:|---:|---:|---:|
| B, seed 1702 | 53.62 | 130 | 242 | 43 | 18 |
| E, seed 1702 | 53.25 | 122 | 336 | 27 | 5 |
| B, seed 702 | 52.55 | 127 | 234 | 43 | 26 |
| E, seed 702 | 52.85 | 123 | 318 | 27 | 7 |

E gained 94 and 84 supplied facts, yet lost 16 overrides on each seed. Its score changes were −0.37 [−2.17, 1.12] and +0.29 [−0.96, 1.50]. The earlier E80 checkpoints also lost 14 and 21 overrides. OQS-250 matched OQS on these runs. Overrides were a separate diagnostic.

F on seed 1702 gained 43 missing-fact stops over B. It also lost 53 supported offers and nine working functions. Only one of 432 groups had both changed answers correct and a correct stop when the fact disappeared. We kept B160 as the comparison for future studies.

## Reading these results

- The two studies use different cases and scales. Compare changes within a language. The 95% paired cluster intervals describe variation across these development cases within one seed.
- Preserve the text actually shown by the editor. A separate replay checked whether whole-token decoding recovered a lost opening space. Correcting the space can repair syntax while leaving an unwanted suggestion in place.
- Pair a valid default with an explicit override, a genuinely missing fact and an unrelated unknown. Count success on the whole linked group alongside individual matches. Track working functions and supported offers so blanket silence cannot look like progress.

---

[Documentation](../README.md) · [Research](README.md) · [Checkpoint selection](../evaluation/checkpoint-selection.md)
