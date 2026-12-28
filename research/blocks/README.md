# Can a model write in parallel on a CPU?

**Stop this 32-position design.** Filling every blank immediately saved four seconds across 12 requests. All 12 replies had already repeated a token at least four times in a row within the first 32 positions. Waiting for confident predictions largely restored readable prose but made the run over six times slower than ordinary decoding. Neither approach came close to sustained useful output at 100 tokens per second.

[Replay all 48 replies offline](lab.html) · [Plan](plan.md) · [Measurements](results.json) · [Reviews](review.tsv) · [Reproduce](reproduce.md) · [Goal](../goal.md)

## Why try it?

An ordinary language model writes from left to right. Our [earlier trial](../parallel/README.md) used extra predictors to guess several tokens ahead. Checking those guesses cost more than they saved. This time we used a checkpoint trained to choose words with gaps between them. It can commit several predictions in one pass and then use those words to fill the remaining gaps. The reader has to wait until the beginning makes sense in order.

We built a CPU decoder for Fast-dLLM v2 1.5B and compared it with its parent, Qwen2.5-1.5B-Instruct. Both use the same weight precision, the same tokenised prompts and the same 64-token output limit. The wording varies across six pairs of tasks involving a venue, warranty evidence, van capacity, a bus cutoff, a visitor invitation and a recommendation to a client.

## Measurements

| Policy | Total seconds for 12 | Median first text, seconds | Overall tokens/s | After first text, tokens/s | Passed /12 | Hit limit /12 |
|---|---:|---:|---:|---:|---:|---:|
| Serial parent | 32.27 | 0.71 | 21.16 | 28.32 | 1 | 9 |
| Careful | 205.63 | 0.90 | 3.48 | 3.61 | 1 | 7 |
| Wide | 86.28 | 0.93 | 8.28 | 8.51 | 0 | 9 |
| Fill all | 28.30 | 0.98 | 24.49 | 29.72 | 0 | 11 |

One four-thread AMD EPYC 9V74 cloud VM run. Overall rates include prompt reading, communication with the inference process and all decoding. The other rates remove the first readable burst and the wait for it. Rates pool all replies using a shared tokenizer, including mistakes and repetitions. No policy passed both variants of any pair. This short, strict screen cannot estimate general intelligence.

### Where the time went

The block model processes 32 positions at a time. Careful follows the publisher's example by considering eight positions at a time and accepting predictions above 90% confidence. Wide considers the whole block at 20%. Both always take the most confident blank. Fill all accepts everything. A finished block must be read again to store its final contents if generation continues. The model weights also differ from the parent, so changes against the serial baseline include training effects.

| Block policy | Filling passes | Positions filled per pass | Extra passes to save history | Positions discarded past stop or limit |
|---|---:|---:|---:|---:|
| Careful | 596 | 1.20 | 22 | 14 |
| Wide | 205 | 3.56 | 21 | 34 |
| Fill all | 34 | 26.12 | 23 | 148 |

The careful version processed 20,480 input positions in 640 model calls including prompt reading. The parent processed just 1,556 positions in 687 calls. Reducing the number of calls meant little when each call processed so much more text.

In a [separate timing probe](budget.json), a forward pass scoring all 32 positions took a median 411.65 ms, and refreshing a block with one output took 331.83 ms. At 100 tokens/s a block of 32 has a budget of 320 ms. Under the optimistic assumption of 32 useful tokens per pass and no other costs, these measurements imply 77.74 native tokens/s for one pass or 43.04 for a pass plus refresh. Those projections use fixed shapes on this CPU. They are neither measured generation rates nor universal limits.

The [delivery check](delivery.json) also found at least one pause above 250 ms after writing began in all 36 block replies and none of the 12 serial ones. The fastest setting produced bursts of up to 31 reference tokens. The [repetition check](repetition.json) found a longest run of 44 identical native tokens in one reply. Neither the serial nor careful model produced even two identical consecutive IDs. These additional checks use internal times and token IDs.

### Did the limit distort the comparison?

Yes. In the original trial, an unfinished reply failed even when the correct information was already visible. For example, the careful version correctly identified that Jo would miss the bus cutoff by a minute and then stopped in the middle of the sentence. The parent also failed a warranty question for incorrectly attributing the supplied records to the shop. The [review notes](review.tsv) make these judgement calls explicit.

We reran the nine capped serial cases with up to 256 tokens. Every original 64-token prefix matched exactly and all nine replies reached a natural end. The longer outputs recovered a rehearsal reminder and both van calculations. This brings the parent to 4/12 and two complete pairs if we substitute the extended replies. We accepted the two correct van explanations despite their length. In both print-shop emails the parent said $70 was cheaper than $55. [Extended judgements](extended.tsv) are separate from the original trial. We did not rerun the block versions at this length, so the longer result cannot establish a comparative quality gap.

## Checks and decision

On a separate capital-city question the block decoder matched 62 of 64 top predictions of a dense NumPy implementation. The serial model matched 44 of 44. Both chose the same first answer token as their own reference and named Ottawa. The block check also replaced and restored a speculative block without changing its winners. These controls check our CPU implementation on this example. They do not verify the publisher's full-precision behaviour.

One reviewer graded the 48 original replies with method names hidden. Errors sometimes made a method apparent. Six analyst-written pairs, a short limit, matched quantisation and one cloud run leave substantial uncertainty. The most aggressive policy did reduce time by 12.3%, but with no accepted answers, long pauses and immediate repetition. The careful version missed the speed requirement by a wide margin even counting failed text. We are stopping both as candidates for the [laptop benchmark](../benchmark/README.md).

For the next experiment, test the cost of fluent writing separately from reasoning. Give a much smaller writer a compact factual plan and change one crucial detail at a time. Test whether it can sustain fast, faithful prose even when given a correct plan. Keep those supplied plans out of any system claim. A complete assistant must produce its own plan, bear the cost and pass with the same settings.

[Model revisions, commands, limitations and timing definitions](reproduce.md)
