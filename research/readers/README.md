# Can a stronger model earn its extra CPU time?

**Qwen read changed facts more reliably. It was too slow to replace the small reader by default.** In short-answer mode the larger model took 181 seconds for work that took the smaller one 39 seconds. It answered eight more questions correctly. That cost about 18 extra seconds for each additional correct answer on this mix.

[Explore the answers and change the speed assumptions](lab.html) · [Original decision rule](plan.md) · [Measurement guide](reproduce.md)

## The same assistant with two different readers

We left the [previous calendar and calculation rules](../handoff/README.md) in place. The software answered 24 of 72 requests itself. Each language model tackled the other 48. Every pair asks for different answers. A point requires getting both right, including the requested operation if a helper is used. These are fresh development examples. They differ from the previous experiment in difficulty and mix.

| Reader | All pairs /36 | Correct /72 | Total seconds | Correct per minute |
|---|---:|---:|---:|---:|
| LFM 1.2B short | 11 | 37 | 38.9 | 57.0 |
| Qwen 4B short | 18 | 45 | 180.8 | 14.9 |
| LFM 1.2B more room | 10 | 34 | 55.1 | 37.0 |
| Qwen 4B more room | 23 | 55 | 266.3 | 12.4 |

Times cover recorded decisions and the required model calls, including mistakes. Longer replies are allowed to include one supporting fact or calculation. Their grades reflect only the final answer. This compares two prompt and length settings together. A model gets no points for a response cut off at the limit.

## What the stronger model understood

In one fictional office, new claims normally go to Blue. On Monday only, they go to Amber. LFM replied Amber for both Monday and Tuesday. Qwen got both days right. In another example, both models treated an offer of $420 as proof of payment. A stronger reader still needs to tell a proposed event from a completed one.

On the 24 pairs that actually reached the models, short Qwen gained eight and lost one against short LFM. The net gain was seven pairs. A descriptive 95% interval from resampling within groups was two to twelve. Qwen recognised 8 of 12 cases with missing information, compared with 3 for LFM.

| Model requests only | Passages /8 | Notices /8 | Maths /8 | Pairs /24 | Answers /48 |
|---|---:|---:|---:|---:|---:|
| LFM 1.2B short | 2 | 1 | 0 | 3 | 17 |
| Qwen 4B short | 5 | 5 | 0 | 10 | 25 |
| LFM 1.2B more room | 2 | 0 | 0 | 2 | 14 |
| Qwen 4B more room | 5 | 4 | 6 | 15 | 35 |

| Model requests only | Wrong replies | Correct UNKNOWN /12 | Unnecessary UNKNOWN | Incomplete |
|---|---:|---:|---:|---:|
| LFM 1.2B short | 29 | 3 | 2 | 0 |
| Qwen 4B short | 15 | 8 | 0 | 8 |
| LFM 1.2B more room | 17 | 6 | 17 | 0 |
| Qwen 4B more room | 11 | 8 | 0 | 2 |

## What the score can hide

The main grader accepts a bare answer on the last line with light formatting. In short mode, strict whole-reply matching gave LFM 3 and Qwen 9 complete model-only pairs. Even tiny differences can matter. One Qwen reply gave 2400 when the passage listed 2,400. The passage grader requires the source wording.

**Allowing a calculation helped Qwen on maths.** In short mode, eight maths responses were cut off and six ended with a correct number embedded in a calculation. With more room, 13 of 16 questions passed and only two were cut off. A deliberately generous check of the last number in any completed reply raises Qwen from zero to three complete maths pairs in short mode and from six to seven with more room. That check can reward coincidences. It leaves the main scores unchanged.

The longer setting lost one complete Qwen notice pair and added no passage pairs. It also hurt LFM. The smaller model unnecessarily said UNKNOWN 17 times, including 13 of 16 maths questions. A drop in wrong answers on its own would give a misleading impression.

The frozen helpers answered all 20 supported requests correctly. For four deliberately changed requests they still computed the inner expression. For example, a valid median of 9 is the wrong answer to a question asking whether that median exceeds 10. All four errors appeared in every main configuration because the language model was never consulted. These are known failure modes with new numbers. We cannot estimate the frequency of such mistakes from them.

In a separate check we sent those four pairs directly to each reader. No reader completed any pair. Longer Qwen correctly recognised that 9 is not greater than 10 but failed to give the requested bare result on the matching ordinary calculation. Simply bypassing the helper did not solve the problem.

## Most of the delay comes before the first word

Across all 48 reader requests, getting to the first output token took 150.4 seconds for short Qwen and 36.4 for short LFM. These totals include processing the prompt and choosing the first token. Even if the rest of Qwen’s answer took zero time, its 45 correct answers including helpers would yield about 18 correct answers per minute. The current system delivered 57. That makes faster writing alone insufficient on this mix.

We also tried splitting the work by request length in replay. Qwen for short requests of up to 200 characters and LFM for longer ones completed 15 pairs in 113 seconds. Reversing the assignment gave 14 in 106 seconds. On this particular sample the split put every passage on one side and every notice and maths problem on the other. Even assuming free switching, neither approach matched LFM’s rate of correct answers.

We counted [matching input tokens](overlap.json) in a separate diagnostic. The 48 short Qwen prompts used 5,134 tokens. Remembering the common 34-token introduction could avoid reading 1,598 repeated tokens. Keeping that introduction and grouping follow-up questions with their original requests raised the count to 2,870, or 56%. This is potential input reuse. It does not imply a 56% time saving. These pairs deliberately share material, so unrelated conversations may offer much less reuse.

## Decision

Keep short LFM as the speed baseline. **Keep Qwen as a candidate for work where errors are costly.** Neither Qwen setting met the [pre-set condition](plan.md) for replacing LFM because both delivered fewer correct answers per minute. The best accuracy came from longer Qwen, which completed 23 of 36 pairs with the helpers. It still missed 17 individual answers.

The next practical test is to read a document once and reuse only text that has stayed identical. Compare a fresh read with the same text processed in parts, then with the unchanged beginning retained for follow-ups. Include unrelated requests and edits that withdraw a fact. Charge for the first read. Check whether the answers change as well as how quickly they appear. [Earlier timing trials](../../bench/prefix.md) found that even splitting input into parts can change outputs.

This study ran on a four-thread AMD EPYC cloud CPU with no GPU. We used one run with short replies and a mix of public and analyst-written cases. No independent author panel participated. The two four-bit models were LiquidAI LFM2.5-1.2B-Instruct Q4_0 (8ed28802) and Qwen3-4B-Instruct-2507 Q4_K_M via Unsloth (a06e946b). They differ in more than size. Loading and transport are excluded. This is a development result. The [joint target](../benchmark/README.md) still requires useful answers and sustained writing at 100 visible reference tokens per second on an ordinary laptop.

[Measured counts](results.json) · [Timing and grading cross-check](audit.json) · [Secondary comparisons](extra.md)
