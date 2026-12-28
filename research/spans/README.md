# Can a model write faster by pointing to sentences?

**Decision · Retire this design for general writing.** On 24 requests, direct writing produced 17 acceptable answers. Giving the same model a shortcut for inserting whole sentences produced four. The shortcut took 5.2% longer overall. Even simple notices lost half their correct answers.

[Explore all 48 replies offline](lab.html) · [Read the plan](plan.md) · [Review the judgements](decisions.tsv) · [Reproduce](reproduce.md) · [Research goal](../goal.md)

## The experiment

When writing a notice or a recommendation, an assistant often needs facts already in front of it. Could the CPU print those words in one step, leaving the model to spend its time deciding what to say?

Each request came with four short notes. In one version, the model wrote the reply in full. In the other it could mix its own words with codes such as `@B`. The CPU immediately replaced each code with the corresponding note. The model saw its own shorthand as it continued. Both versions could quote notes when the task allowed it. Neither received answers, templates or a second attempt.

Each of 12 fictional situations appeared twice with one changed note. A pair passed only if the assistant handled both versions. Grading covered the decision, supporting facts, relevance, clarity and requested format. An original explanation had to use fresh wording. Time includes reading the instructions and notes, generating, expanding codes and finishing every attempt, including failures.

## Measured on a cloud CPU

| Task | Direct passes | Shortcut passes | Direct pairs | Shortcut pairs | Direct seconds | Shortcut seconds |
|---|---:|---:|---:|---:|---:|---:|
| Pass on information | 8/8 | 4/8 | 4/4 | 2/4 | 66.71 | 62.52 |
| Combine facts and decide | 5/8 | 0/8 | 2/4 | 0/4 | 116.93 | 114.02 |
| Explain in original words | 4/8 | 0/8 | 0/4 | 0/4 | 70.89 | 91.17 |
| **Total** | **17/24** | **4/24** | **6/12** | **2/12** | **254.53** | **267.72** |

The shortcut finished first on 14 requests, but the other ten cost enough time to erase those savings. It lost 13 accepted answers and gained none. Accepted replies per minute fell from 4.01 to 0.90. Median time to the first nonblank text rose from 4.13 to 4.79 seconds. No group reached the [predeclared criteria](plan.md) for narrower follow-up, which included saving 20% of elapsed time while preserving quality.

For example, a garden order cost $225 against a $210 budget. The direct answer correctly reported a $15 shortfall. The shortcut answer reported that shortfall and also said the order fit. On the bus fare questions the shortcut kept inserting notes without recommending a fare. Direct writing also struggled. Both methods missed the evidence of a matching deposit, and neither passed both versions of any original explanation.

### Why extra text was misleading

- The model generated 1,698 tokens directly and 1,638 with the shortcut. Time through the first model token rose from 99.00 to 116.68 seconds in total. The remaining work fell from 155.54 to 151.04 seconds. The shortcut used longer instructions. This comparison cannot isolate their effect.
- The model used codes in 22 replies. Of 186 selections, 139 repeated a code already used in that reply. All repeats came from four replies. After expansion, the shortcut displayed 3,548 reference tokens against 1,698 directly. Counting only accepted responses left 172 against 1,080.
- Twenty shortcut answers delivered more than eight tokens at once, including all four accepted answers. Those bursts fail the [streaming rule](../benchmark/README.md). This small trial measures buffer events within the application. It cannot validate sustained laptop delivery.

[Full measurements](results.json)

## How much could perfect copying save?

A separate [calculation](diagnostic.md) asked what would happen if we already knew the accepted direct answers. One ideal step could emit a single token or copy any exact sequence of tokens from one note, with free search. The calculation finds the fewest steps to reproduce each fixed answer.

| Accepted direct writing | Tokens | Fewest steps | Most steps avoided |
|---|---:|---:|---:|
| Pass on information | 329 | 110 | 66.6% |
| Combine facts and decide | 520 | 355 | 31.7% |
| Explain in original words | 231 | 196 | 15.2% |
| **Total** | **1,080** | **661** | **38.8%** |

For the four accepted explanations, even perfect selection could save just 35 of 231 steps. Across all accepted replies, limiting copies to eight tokens and charging two steps per copy would require 789 steps. These [counts](limits.json) apply only to exact reconstruction under these rules. Other ways to express an answer could differ. No time savings are implied.

## Scope and next decision

One run on a four-vCPU AMD EPYC 9V74 cloud machine with 16 GiB of RAM and no GPU. Both methods used Unsloth Qwen3-4B-Instruct-2507 Q4_K_M at revision `a06e946bb6b655725eafa393f4a9745d460374c9`, llama.cpp b8180, four threads and greedy decoding capped at 144 generated tokens. One discarded warmup, shuffled interleaved order, empty context per request. Loading and client transport are excluded. The same analyst designed the cases and assessed the replies with method labels and timings hidden. Copying could reveal the method. These short development examples favour reuse and cannot establish general quality or a laptop speed.

Next, test whether a model can predict several **new** tokens from one shared calculation. Count consecutive correct tokens on unseen material and charge for checking them. A cheap prediction is useful only if it reduces the complete cost of producing a correct answer.
