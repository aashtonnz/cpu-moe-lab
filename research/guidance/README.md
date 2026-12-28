# How long does guidance last?

**Retire this writer.** We trained a small recurrent network to write 15 tokens at a time between calls to Qwen. It exceeded 100 visible tokens/s after the initial wait on seven of eight new requests. It failed all eight. Asked to choose a rehearsal room for 34 people, it began with a notice about a bakery closing early.

[Explore every reply and prediction distance](lab.html) · [Study plan](plan.md) · [Live results](results.json) · [Reproduce](reproduce.md) · [Research goal](../goal.md)

## Why this design?

A CPU can spend much of its time reading model weights. Reading those weights once to process a block of earlier words could be cheaper than reading them for every new word. The open question was whether a small writer could carry the meaning far enough between those expensive updates.

Qwen3 0.6B chooses the first token of each block. It also shares a vector of 1,024 numbers describing its internal state at that point. A recurrent network with 464,187 parameters uses those numbers, the first token and then its own previous predictions. At the next update Qwen reads the entire block and selects the next starting token. Earlier text is final. We also tested removing that vector, substituting a vector from unrelated training material, and giving the writer a new vector every two tokens. Qwen still chooses every starting token in all three controls.

## The time budget

One token every 10 milliseconds would deliver 100 tokens/s. We reserved 2 ms per token for the writer and overhead. The first interval to fit the other 8 ms was **16 tokens**.

| Earlier tokens processed together | 1 | 2 | 4 | 8 | 16 | 32 |
|---|---:|---:|---:|---:|---:|---:|
| Median guide cost per token, ms | 24.67 | 17.94 | 11.43 | 9.07 | 7.78 | 7.03 |

[Measured separately](recorded/sweep.json) on a shared four-thread AMD EPYC 9V74 cloud VM. Each number takes the median of three passes through 128 fixed training tokens. Includes the local round trip, choosing the next token and returning the state. Excludes reading the original request and writing a reply. The budget uses model tokens. The live measurements below use a shared reference tokenizer.

## What the reader received

| Method | Passed /8 | Median first text, s | Median stream, tokens/s | Including wait, tokens/s | Hit 96-token cap /8 |
|---|---:|---:|---:|---:|---:|
| Direct Qwen | 2 | 0.47 | 38.1 | 29.6 | 1 |
| Guided every 16 | 0 | 0.62 | 136.5 | 66.3 | 8 |
| No state | 0 | 0.62 | 134.3 | 72.1 | 8 |
| Unrelated state | 0 | 0.62 | 135.8 | 69.5 | 7 |
| Guided every 2 | 0 | 0.62 | 49.1 | 33.8 | 4 |

The stream rate starts after the first visible delivery. The rate including the wait divides all visible tokens by total elapsed time. Both include failures. Seven guided streams met the delivery rules, and one had a 272 ms pause. All eight missed the content test even before applying the length and stop rules. Every method earned zero at the tenth percentile after applying the quality and delivery checks.

**Why 136.5 overstates sustained speed.** The last 15 guesses cost very little because no further update was due. In a [second calculation](cycles.json) we measured only complete intervals from one Qwen token to the next. The 40 intervals yielded 110.0 tokens/s pooled, 115.7 at the median across requests and 79.9 on the slowest request. These short measurements provide no evidence of long-session performance. This writer can stop naturally only at a Qwen call.

**What it said.** Of 552 words from the guided writer, 536 were in runs of four or more words also present in its 48 training continuations. None were in four-word matches to the corresponding request. Direct Qwen had zero training matches out of 388 words. A phrase match alone cannot prove copying. Entire unrelated passages and the comparison below indicate severe memorization.

Direct Qwen passed the larger room and both-guests-approved cases. It chose a room with only 30 places for 34 people on the revised request and recommended publication even after recognizing that one guest had withheld approval. No method handled both versions of any scenario. The [ratings](review.tsv) include the reasons. Direct Qwen here is the small guide operating alone. Its quality is too low to serve as the project's final benchmark.

## Does the state help?

We separately replayed Qwen's own answers, starting at every possible 16-token window. After giving the writer Qwen's first token, we measured exact agreement with Qwen at positions 8 through 15 after that token. Each state came only from the preceding context. All 491 starting token checks agreed with the direct pass. No replay contributes to the speed measurements.

| Earlier tokens fed to writer | Correct state | No state | Unrelated state |
|---|---:|---:|---:|
| Correct earlier tokens, new requests | 203 / 2,968 | 198 / 2,968 | 205 / 2,968 |
| Own predictions, new requests | 37 / 2,968 | 37 / 2,968 | 18 / 2,968 |
| Own predictions, training sample | 3,352 / 4,144 | 873 / 4,144 | 266 / 4,144 |

The real state helped select familiar continuations. With its own feedback, the writer reproduced all 15 following tokens in 396 of 518 sampled training windows and zero of 371 unfamiliar windows. On new requests the small writer matched 9.2% of first guesses and 2.4% of second guesses. By the second half of each block it matched only 1.25%, exactly the same as removing the state. With correct preceding tokens it also missed the required five percentage point advantage over both controls.

The restricted vocabulary covered only 2,079 of 2,968 late targets on new requests. Even among these reachable targets it matched just 203 with correct earlier text. The [diagnostic](probe.json) uses overlapping windows and compares exact wording, so alternative valid answers could score poorly. The live reviews also found no usable guided answers. The same AI designed the four fictional scenarios and reviewed the messages with method names hidden. One run cannot resolve differences between training volume, vocabulary, architecture and optimization.

## Research decision

Stop training this small writer on a handful of example replies. The useful result is the measured saving from processing many positions at once. Next, test a pretrained model writing separate parts of **one** response in a single batch. Compare serial and simultaneous generation from identical instructions, and direct writing. Include planning, waiting for earlier sections, contradictory claims, repeated ideas and the actual order of text delivery. Count only what a single reader can use. The [joint benchmark](../benchmark/README.md) still requires capable quality and sustained speed from the same system on an ordinary laptop.
