# Which rule applies now?

**A small CPU program can keep track of temporary instructions and apply them correctly in a narrow setting. Reading unfamiliar English remains the main obstacle.** The revised reader answered six of twelve independently written questions correctly and asked for clarification on the other six. Asking a language model to decide those six added two correct answers and four mistakes.

## The parcel that went to the wrong city

In [our previous test](../research/screen/README.md), all seven model files chose Picton for a fragile parcel being sent tomorrow. Picton applied today only. We used this as a worked example while designing the program. It now returns Taupo for tomorrow and Rotorua for a return today. We excluded both familiar questions from the scores.

The [reader](english.py) translates a restricted set of English sentences into records. The [memory](engine.py) keeps those records in order. Each decision checks which assignments apply to the requested day, removes withdrawn assignments and uses priority to resolve competing labels. It returns the supporting instruction numbers and a reason for excluding each other instruction. Replaying a shorter history lets us inspect an earlier decision.

The answer UNKNOWN means the program understood the request but has no single supported destination. CLARIFY means it could not interpret the request safely. Neither requires a neural network. The program stores only one session at a time, with today and tomorrow relative to a fixed starting day.

## What happened on new wording?

Two AI reviewers each wrote six pairs before looking at the implementation they reviewed. Both knew the domain and the policy. The rows cover different examples and cannot measure improvement on a common unseen population.

| Reader and test | Correct /12 | Wrong destination | Asked for clarification | Both right /6 |
|---|---:|---:|---:|---:|
| Original reader, [first review](probes.json) | 2 | 0 | 10 | 1 |
| Revised reader, same cases after seeing them | 12 | 0 | 0 | 6 |
| Revised reader, [second review](independent.json) | 6 | 0 | 6 | 3 |
| LFM2.5 alone, second review | 4 | 8 | 0 | 0 |
| Revised reader with LFM2.5 fallback, second review | 8 | 4 | 0 | 3 |

The revised reader understood a temporary switch from Birch to Maple. It rejected phrases including “By default, send everything to Cedar” and “Drills take priority over tools.” In the latter example a relative priority between two labels could be unsafe to generalize to a third label. The program currently supports only one overall preferred category.

The last two rows are exploratory. We supplied the allowed names and UNKNOWN to the model. The model gave the same reply to both questions in every pair. On a cancellation example, it picked Bay even though the default to Bay had been withdrawn. The delivered program asks for clarification when it cannot parse the text. It does not guess through a fallback.

## Is the difficulty reading or applying the rules?

We froze [12 developer scenarios](cases.py) before implementing the engine. Two questions change the day or category in each scenario. We wrote two phrasings of each question and the associated rules, giving 48 text cases for 24 distinct decisions. The developer knew this wording when writing the grammar. These are development results. The independent questions above give a better idea of language coverage.

| Method | Decision /24 | Complete pairs /12 | Valid format /24 | Correct UNKNOWN /4 | Median ms |
|---|---:|---:|---:|---:|---:|
| LFM2.5, plain English | 10 | 0 | 24 | 0 | 986.42 |
| LFM2.5, alternate English | 10 | 0 | 24 | 0 | 1,012.21 |
| LFM2.5, supplied records | 7 | 0 | 18 | 0 | 1,392.21 |
| Latest matching assignment, supplied records | 14 | 3 | 24 | 0 | 0.00017 |
| Rule engine, supplied records | 24 | 12 | 24 | 4 | 0.0066 |
| Reader and engine, plain English | 24 | 12 | 24 | 4 | 0.042 |
| Reader and engine, alternate English | 24 | 12 | 24 | 4 | 0.046 |

Both reader runs reproduced all supplied records, day and category labels. The engine's supporting assignment IDs matched the annotations on every case. The latest-assignment comparison ignores days, cancellation and priority. Only the supplied-record rows omit the cost of reading English. They assume someone has already provided the records.

Giving the model a structured list alone did not improve these decisions. For example, it selected Dune for music after the music rule was withdrawn. Six record replies failed the requested format, including four that named a category outside the answer options. A different model, prompt or representation could change this result. The 24 decisions are far too few to rank architectures.

## What this establishes

For a known decision procedure, explicit state and a few checks can produce a supported answer quickly. The result says little about arbitrary language or learning new rules. The program has no learned parser, persistent cross-session memory, real calendar, general reasoning or text generator. All routing policies are hand-written. The experiment measures choosing a single name on a cloud CPU. It does not establish a laptop generation speed or meet the broader assistant target.

The next useful test is whether a learned reader can turn new wording into the right records. Have it propose a label, destination, time scope and supporting words from the input. Validate the proposal before using it. Measure incorrect actions separately from clarifications, especially on negation, cancellation and conflicting instructions. Keep both reviewer sets for regression tests and use new independently written examples for evaluation.

## Checks and reproduction

The [plan](plan.md), [measured summary](summary.json) and [reproduction notes](reproduce.md) document the inputs, timing and review. All measurements were made on 28 December 2026 on an AMD EPYC 9V74 cloud VM with a four-CPU quota and no GPU. The model was [LiquidAI LFM2.5-1.2B-Instruct Q4_0](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct-GGUF/tree/8ed288026e23958ad9dfa92d53ed773a8eee7125).
