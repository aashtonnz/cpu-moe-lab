# Tasks

Last updated 2026-12-28 (UTC)
Follows task board v1.14 through changelog entry 44. See [Risks](RISKS.md).

Prioritise reproducible evidence before kernel development.

## Doing

The [research goal](research/goal.md) requires useful intelligence and sustained 100-token/s writing from one laptop CPU system. [Reusing rules](research/policies/README.md) improved both decision quality and total time over short direct answers. The larger model changed three decisions unnecessarily. Test whether memory can be updated selectively without external answers. Original writing speed remains unresolved.

## Waiting on you

Nothing pending. The remote benchmark replaces the request for a local run.

## Next

- T-110 Test learning the change to a rule on fresh policies. Compare updating just the affected cases with rewriting the full rule. Include changed exceptions, missing facts and initially incorrect memory. No reference answers during learning. Count necessary changes, unnecessary changes, missed repairs, time and cases needed to recover setup costs. Stop if protecting the old rule preserves its mistakes or prevents needed changes.

## Later / ideas

- T-86 Paused. Test whether the learner can expose missing facts before trusting a diagram. Hold its known facts fixed and vary ignored ones. Charge these checks against the same budget. Compare new mistakes, corrected answers and withheld answers on fresh cases, especially rare closures.

- T-34 Test whether the retrieved text supports the requested fact for the right entity. Evaluate an abstention rule on fresh, independently annotated answerable and unanswerable questions before optimizing dispatch again.

- T-24 Test eight, six and four active experts on a larger held-out set with room for full answers. Separate correctness, instruction following and truncation. Compare elapsed time per correct answer.

- T-17 Compare full responses across shared instruction lengths and batch boundaries. Check correctness before enabling reuse outside the experiment.

- T-15 Diagnose divergent token IDs across batch sizes before relying on any mismatched timing pairs.

- T-13 Run a larger reasoning test and inspect full answers and stop reasons before choosing a quality floor.
- T-05 Validate the full coding suite in an isolated disposable environment.
- T-20 Measure physical memory reads and writes during IQ3 generation on a machine with memory controller counters. The current cloud VM exposes none.

- Validate laptop-specific forecasts on representative hardware if available. Cloud results cover the assigned VM only.

- Evaluate a Vec-LUT kernel and auto-profiler if Stage 2 passes review.

## Done

- T-109 [Stored rules from a language model](research/policies/README.md). Qwen3 30B A3B answered 93/96 in 166.48 s versus 47/96 in 305.75 s for direct one-letter replies. Only ten of 12 rules were exact. All three live mistakes came from unnecessary changes. Separate simulated feedback reached 92/96 after 120 answers. Keep the interpreter and retire unverified rewrites and this voting method. 2026-12-28.

- T-108 [Removed feed-forward channels](research/channels/README.md). Retaining 25% increased processing to 126 positions/s but matched only 5/128 original choices and passed 0/16 requests. Prompt selection kept 51% of squared activity and touched almost every output block. Retire both selections. 2026-12-28.

- T-107 [Wrote four paragraphs in one CPU batch](research/sections/README.md). Concurrent writing took 36.65 s versus 61.62 s in sequence. All six responses were incomplete. Fixed-history replay saved 37.4% of inference time and reproduced all ten first divergences. Retire independent sections. 2026-12-28.

- T-106 [Trained a recurrent writer](research/guidance/README.md) guided by Qwen every 16 tokens. It passed 0/8 at a median 136.5 tokens/s after first text and 66.3 pooled including the wait. It matched 37/2,968 late predictions with or without the state when using its own preceding text. Retire this design. 2026-12-28.

- T-105 [Tested writing only the changes](research/patches/README.md). Qwen3 4B edits passed 0/8 versus 4/8 direct. Even perfect copying from the input needs 117 and 132 decisions for the two fresh explanations. Retire this editor. 2026-12-28.

- T-104 [Indexed quantity mentions](research/ledger/README.md) and looked up two facts separately. Withheld 8/8 missing answers but also 14/32 complete calculations. Passed 34/48 workplace and 4/62 public requests. Reusing sentence records preserved every decision. Retire strict matching. 2026-12-28.

- T-103 [Trained a reader to choose arithmetic](research/quantities/README.md) from final answers. Passed 33/50 against 9 for extraction and 36 for direct Qwen3 4B. Selected the right operation and numbers on 26/30 calculations. Failed all ten withdrawals. Keep exact execution and retire the standalone decision rule. 2026-12-28.

- T-102 [Tested sentence evidence and selective calls](research/evidence/README.md) on eight changing DROP documents. Passed 25/40 against 23 for MiniLM and 22 for Qwen3 4B. Saved 15.8% of total time. Reuse preserved all checked decisions. Retire the policy after two unassisted errors and six passes each on changes and withdrawals. 2026-12-28.

- T-101 [Trained a reader](research/roles/README.md) to return two source spans in one pass. It passed 24/32 with median latency 28.5 ms, against 28 for Qwen3 4B. Only 18 were right in both question orders. On earlier notes a live fallback system passed 29/32, but agreement missed a swap. Stop standalone use. 2026-12-28.

- T-100 [Tested three readers](research/current/README.md) with the learned writer. Qwen3 4B selection passed 21/32 compared with 26 direct and changed 14 answers under list reversal. MiniLM passed only two. Retire these selection methods. 2026-12-28.

- T-99 [Learned sentence patterns](research/binding/README.md) preserved meaning on 35/36 short records and passed the prose requirement too on 29. Qwen3 4B passed 32. Allowing repetition reduced the advantage over the general form from 19 to four. Retain source references and pause phrase expansion. 2026-12-28.

- T-98 [Compared two tiny writers](research/writers/README.md) with Qwen3 4B on six changed-fact requests. Smol direct reached a median 128.12 visible tokens/s but gave no factually complete messages. Neither small writer passed with correct supplied plans or live planning. Stopped this design. 2026-12-28.

- T-97 [Ran a pretrained block model](research/blocks/README.md) against its serial parent. Filling every position saved 12% of elapsed time and failed all 12 requests. Careful filling committed just 1.20 positions per pass. A longer baseline recovered three answers. Stopped the tested design. 2026-12-28.

- T-96 [Tested RWKV7-G1](research/recurrent/README.md) on 12 short requests and the same requests after 20 unrelated notes. Writing fell from 47.99 to 44.64 tokens/s. Acceptable answers fell from three to zero. Stopped the tested setup. 2026-12-28.

- T-95 [Inspected all 36 layers](research/depth/README.md) at 484 decisions. The median first match after the prompt was layer 30. A real 24-layer model differed on every response. Even perfect hindsight projected just 14.68 tokens/s. Stopped the tested design. 2026-12-28.

- T-94 [Tested automatic evidence](research/workpad/README.md) on 24 requests and a wording check. Automatic calculations raised full answers from eight to ten in both trials and failed on all four unknown outcomes. Retired this design. 2026-12-28.

- T-93 [Tested a learned decision channel](research/transfer/README.md) on 24 requests. Transfer improved the small model from 10 to 13 acceptable answers but the larger model gave 17. Even the supplied correct decision reached only 16. Stopped one-bit transfer. 2026-12-28.

- T-92 [Trained three predictors](research/parallel/README.md) on 48 completions. They preserved all 15 test answers but increased elapsed time by 42%. Stopped this design. A privileged run with seven supplied guesses reached 100.79 tokens/s after the first token. It cannot count towards the goal. 2026-12-28.

- T-91 [Tested sentence selection](research/spans/README.md) on 24 requests. It took 5.2% longer and reduced accepted replies from 17 to four. Retired this approach for general writing. 2026-12-28.

- T-90 Reusing full identical 32-token blocks reduced time by 47% on 30 short questions across six fictional sessions. All outputs matched both controls and no withdrawn or superseded value was returned. This only addresses repeated input. 2026-12-28.

- T-89 Compared two readers at two answer budgets behind fixed helpers. Short Qwen gained seven complete model-only pairs but took 4.6 times as long overall as short LFM. The longer Qwen setting completed 15 of 24 model-only pairs and took 266 seconds overall. 2026-12-28.

- T-88 Compared four strategies on 100 changed-answer pairs without task labels. Helpers first raised complete pairs from 10 to 34 and cut replay time 28%. Five of eight additional changes in meaning elicited wrong helper answers. No independent author panel was available. 2026-12-28.

- T-87 Reviewed the architecture and compared eight configurations on 96 short requests. The two helpers corrected 19 model misses and lost none. Extra examples did not earn their additional cost. Neither the quality nor sustained laptop target is established. 2026-12-28.
- T-85 A diagram check recovered all 16 always-open rules, up from one, at 48 attempts. On 244 problems the full system got one more answer right than T-82, with 179 fewer errors and 178 more withheld. Earlier switches added mistakes. 2026-12-28.
- T-84 Tested evidence-based choice of explanations on two draws of 228 problems. Both missed the simultaneous-obstacle and total correct-answer criteria. 2026-12-28.
- T-83 Repeated the early advantage on 228 fresh problems. Keeping verified routes recovered 31 of 48 rules at 32 attempts versus four for rebuilding. The three-route check still failed at 48 attempts. 2026-12-28.
- T-82 Matched comparisons exposed 45 of 48 route-specific rules versus 32 previously. Both repair and rebuilding recovered 41 exactly at 48 attempts. The three-route check failed. 2026-12-28.
- T-81 Replicated 41 of 48 detections on fresh unfamiliar rules. Changing questions after proof recovered 675 more correct decisions and added one error. The separate error criterion failed. 2026-12-28.
- T-80 Detected 41 of 48 unfamiliar rules and made no false switches on 72 compatible problems. Replaying the previous predictor on the active evidence reproduced the answers. 2026-12-28.

- T-79 Tested a missing-route check with the fixed solver when consistent. The new approach cut errors from 129 to 70 on fresh harder problems but missed the familiar exception threshold. Ranking tied random shortlist selection on harder errors. 2026-12-28.
- T-78 Compared six question policies and replayed the previous evidence on the new predictor. Both ranked and random shortlist selection resolved 75 of 115 structured exceptions at 32 attempts. 2026-12-28.

- T-77 Tested a switch to learned diagrams when the old explanations fail. Fresh harder problems had 40 errors against 398, with 3,072 follow-ups against 563. At matched spending the balanced scores nearly tied. 2026-12-28.
- T-76 Replayed both solvers on the same answers. New questions disproved every old explanation on the 24 harder problems by 128 attempts. 2026-12-28.
- T-75 Learned decision branches from contrasting examples. The diagram passed the harder test and failed both familiar task checks. 2026-12-28.

- T-74 Tested additional checks on the same subjects. Random checks prevented 490 of 526 errors and withheld 4,306 correct decisions. 2026-12-28.
- T-73 Fixed stalled question search by charging a check and moving to a fresh batch. Replayed all original traces. 2026-12-28.
- T-72 Tested positive recovery on 72 fresh problems including alternative routes, unavailable replies and unfamiliar rules. Recovered 2,826 of 2,847 withheld positives within the supported rule family. 2026-12-28.
- T-71 Reconciled the overwritten decline count from raw evidence. Tested narrower abstention after contradiction or silence. All 9,200 correct answers retained on harder tasks were negative. 2026-12-28.
- T-70 Tested a targeted challenge to the learner’s own rule. With a reliable reply it caught all 42 explanations with errors and also blocked six that passed the test by coincidence. 2026-12-28.
- T-69 Compared selecting and editing small experiments with questions on existing graphs. Editing missed the target. Both small-example methods solved every covered test pair by 48 attempts. 2026-12-28.
- T-68 Separated link density from number of examples in a paired follow-up. More links helped on covered subjects and exposed conflicts on harder ones. 2026-12-28.
- T-67 Compared questions about one or five situations under a 64-question cap. Additional situations resolved all 54 covered exceptions but led to 12 errors on harder tasks. 2026-12-28.
- T-66 Tested learning after a contradiction. Repair gave more correct answers but missed the criterion because it also produced more errors than starting wide. 2026-12-28.
- T-65 Tested twelve missing rules. Independent checks on unused examples can expose mistakes but can also block correct answers. 2026-12-28.
- T-64 Learned six rules without related-source hints. Favouring familiar rules missed the improvement criterion. 2026-12-28.
- T-63 Tested rule learning, supplied analogies and alternative explanations on six fictional subjects. 2026-12-28.
- T-62 Tested verified updates, disputed evidence, late reports and isolated edits in a generic fact journal across 145 cases. Real calendar integration remains untested. 2026-12-28.
- T-61 Rejected defeated motions and abandoned intentions after review. This lost eight correct reports on the known cases. 2026-12-28.
- T-60 Added source checks to avoid incidental evidence such as “off” in “signed off”. Preserved the original scores. 2026-12-28.
- T-59 Tested explicit evidence for the speaker’s commitment after an information request was mistaken for cancellation. The check retained 82 of 114 correct readings and missed its target. 2026-12-28.
- T-58 Checked the scope of negation in “do not move” and “no longer on the calendar” before opening the test. 2026-12-28.
- T-57 Compared intent and action predictions on [matched sentences](memory/intent/README.md). Separate predictions handled more pairs but accepted more unsupported cases in the first test. 2026-12-28.

- T-56 Corrected one reference answer before scoring. Moving Flora to tomorrow removed today's start. Preserved the original and verified the sole difference. 2026-12-28.
- T-55 Checked unfamiliar words in context. That recovered five ordinary answers and accepted two unsupported requests on a fresh test. 2026-12-28.
- T-54 Compared field extraction alone with learned and explicit checks. Fields alone answered all 72 ordinary cases and accepted 19 of 24 unsupported cases. 2026-12-28.
- T-53 Tested whether [wording changes](memory/meaning/README.md) preserve meaning. A sentence classifier accepted three unsupported cases and missed its latency target. 2026-12-28.

- T-52 Replayed the shared language checks with the correct fields. They blocked 26 of 40 ordinary questions on the second set. 2026-12-28.
- T-51 Tested a distinct clock token after observing name and time confusion. It helped all three seeds but direct extraction won on the fresh set. 2026-12-28.
- T-50 Ran [two scheduling comparisons](memory/meetings/README.md) with an independent reviewer. Reusing weights helped small runs on the first set. The frozen model answered none. 2026-12-28.

- T-49 Added checks for unknown words outside copied fields and unsupported phrases such as “for now”. Recorded the loss of coverage on earlier examples. 2026-12-28.
- T-48 Allowed explicit “if no rule matches” defaults through the negative instruction check. 2026-12-28.
- T-47 Asked for clarification on unresolved references such as “the latter”. 2026-12-28.
- T-46 Rejected “as well as” after the reader dropped a category. 2026-12-28.
- T-45 Rejected unsupported time limits and request conditions found in review. 2026-12-28.
- T-44 Kept return and returns distinct in the neural reader. 2026-12-28.
- T-43 Rejected approval conditions that the first reader ignored. 2026-12-28.
- T-42 Trained two [neural readers](memory/neural/README.md) and compared them with the fixed grammar. The first missed its target. The second verified 22 of 32 fresh decisions. 2026-12-28.

- T-41 Rejected ambiguous destination pronouns after the second review and rechecked all decisions. 2026-12-28.
- T-40 Tightened option grading to reject negated or ambiguous mentions. All 72 model decisions were unchanged. 2026-12-28.
- T-39 Rejected vague withdrawals and unknown withdrawal labels. Added regressions. 2026-12-28.
- T-38 Corrected default cancellation and verified that the stale destination disappears. 2026-12-28.
- T-37 Compared English, supplied records and explicit evaluation with [two independent reviews](memory/reproduce.md). The revised reader handled six of twelve fresh questions. 2026-12-28.

- T-36 Completed the [60-case remote screen](research/screen/README.md) across seven files. All missed necessary conditions. The other 312 cases and laptop verification remain unrun. 2026-12-28.

- T-35 Reviewed [CPU architectures and alternative designs](research/README.md) and froze the [quality and timing protocol](research/benchmark/README.md). Checked 300 source rows, 36 original pairs and 12 timing fixtures. No new inference results. 2026-12-28.

- T-33 Added a fixed-passage diagnostic to distinguish changed facts from a positional shortcut. Both readers still made mistakes when a requested detail was missing. 2026-12-28.
- T-32 Corrected copy scoring to use the passage shown to the model and added a regression. 2026-12-28.
- T-31 Corrected evidence coverage to check annotated source positions after review identified a partial word match. Added a regression. 2026-12-28.
- T-30 Established a [reading quality baseline](reader/README.md) on 96 SQuAD questions, 24 controlled fact checks and 24 additional question changes. The confidence rule failed its planned comparison. 2026-12-28.

- T-29 Tested [decisions before neural computation](multirate/skip/README.md) across eight new files and 384 generated continuations. The learned half schedule missed the planned quality threshold on books and code. Independent review confirmed both results. 2026-12-28.

- T-28 Added a full byte check of the saved artificial inputs after review, with a modified filler byte regression. 2026-12-28.
- T-27 Added four competing keys to remove the single-delimiter shortcut. A second reviewer independently reproduced the 253/256 count result and checked the three evictions. 2026-12-28.
- T-26 Compared [adaptive memory](multirate/gate/README.md) with fixed blends and count models across six fresh files. The learned blend improved loss within the 10% timing allowance in both domains. 2026-12-28.

- T-25 Trained [four small models](multirate/README.md) with two seeds each, checked CPU inference, measured 44 paired timings per comparison and tested transfer to prose and source code. 2026-12-28.

- T-23 Compared [eight, six and four active experts](bench/experts.md) across 27 timing trials and 27 short answers. Both smaller settings improved replay speed in all nine pairs. Answer quality remains unresolved. 2026-12-28.

- T-22 [Traced IQ3 CPU calls](bench/traffic.md) on three prompts. The six-position windows used 13% fewer distinct experts than expected after shuffling. Verified the draft inputs, expert selections and IQ3 row counts. 2026-12-28.

- T-21 Addressed follow-up review findings on incomplete answers, balanced formatting, the draft timing sample and the fan-out axis. Added scoring regressions. 2026-12-28.

- T-19 Ran [12 worker trials and five compiler configurations](bench/workers.md). All six generation pairs matched. Keep current defaults. 2026-12-28.
- T-18 Corrected final-answer scoring, retained full responses and stop reasons and added category warnings to the [notebook](stage1_cpu_llm_validation.ipynb). Added regression tests. 2026-12-28.
- T-14 Recomputed the [IQ3 projection](bench/workers.md#corrected-projection-for-the-archived-run) using tensor sizes and a separate cloud draft sensitivity. Laptop speed remains unverified. 2026-12-28.
- T-07 and T-08 Completed an [independent review](bench/workers.md#independent-review-and-decision) and deferred a custom kernel pending stronger evidence. 2026-12-28.

- T-16 Ran 27 [shared instruction trials](bench/prefix.md) on the cloud CPU. Reuse matched all nine two-part reference outputs and reduced median paired session time by 31.8%. Only three outputs matched the single-batch method. 2026-12-28.

- T-06 Completed 27 longer [CPU trials](bench/cloud.md#longer-cloud-run--64-tokens) and added a [Colab CPU runner](stage2_cpu_colab.ipynb). Ordinary decoding won all nine exact pairs. 2026-12-28.

- T-12 Ran 27 [cloud CPU trials](bench/cloud.md). All token sequences matched and ordinary decoding won 17 of 18 paired comparisons. 2026-12-28.

- T-04 Checked the Stage 1 archive for prompt coverage, model formats, routing and draft yield. The [CPU comparison](bench/README.md) uses IQ3 as the candidate. 2026-12-28.
- T-03 Completed the preliminary [Colab validation](stage1_cpu_llm_validation.ipynb) on an L4. The full coding test remains open. 2026-12-28.

- T-11 Updated [Cell 6](stage1_cpu_llm_validation.ipynb) to reduce CUDA fragmentation after an L4 load failed. Eleven [offline checks](test_stage1.py) and a miniature CPU run passed. 2026-12-28.

- T-10 Isolated the Test 2 loader, checked 4-bit expert conversion and tested a small CPU Qwen MoE with a drafter. Nine [offline tests](test_stage1.py) passed on 2026-12-28.

- T-09 Fixed busy-port startup and preserved downloads after failures. Seven [offline tests](test_stage1.py) passed on 2026-12-28.

- T-02 Corrected the [forecast](stage1_cpu_llm_validation.ipynb) and passed five [offline checks](test_stage1.py) on 2026-12-28.
- T-01 Set up [project instructions](AGENTS.md), this board and the [risk list](RISKS.md) on 2026-12-28.
