# Risks

Last updated 2026-12-28 (UTC)
Follows risk list v1.1. See [Tasks](TASKS.md).

## R-1 Generated code can access the runtime

The Python subprocess shares filesystem and network access. Keep execution disabled by default. Verify isolation and absence of credentials and mounted storage before the first coding test (T-05).

## R-2 The forecast may overstate laptop performance

Draft latency, cache traffic and achievable bandwidth can dominate. The old 1.6-bit, 80% acceptance scenario is retired. The revised sensitivity combines a cloud draft cost with a GPU trace and assumed bandwidth. The [CPU benchmark](bench/README.md) records the cost of drafting, verification and rollback. Check paired ratios on the available CPU and keep laptop extrapolations provisional (T-14, T-20).

## R-3 Router traces may misrepresent verification

The trace uses greedy tokens and NF4 weights. Rejected drafts and GGUF weights may route differently. Compare per-domain fan-out and review the effect of the pruning assumption before extrapolating (T-06, T-07).

The [IQ3 CPU trace](bench/traffic.md) now covers accepted and rejected proposals on three prompts. Repeated expert choices may miss the hardware cache. Weight bytes counted in operations cannot establish memory bus traffic (T-20, T-22).

## R-4 Small samples can hide quality loss

A weak Q4 baseline can make relative thresholds easy to meet. Archived previews cannot be fully rescored. The updated notebook retains complete replies and flags weak categories. Inspect absolute scores and failed prompts per category before accepting any bit width (T-13, T-05).

## R-8 Timing and token mismatches can distort comparisons

CPU sharing, power limits and different greedy tokens can change the result. Check exact output IDs, per-prompt spread and paired timings, then repeat on a separate cloud CPU if available (T-12, T-06, T-15).

## R-9 Splitting prompts can change the answer

A cache hit skips work on shared instructions. Splitting instructions from the question can also affect the tokens even with a fresh cache. Compare against both a split prompt and a single batch. Keep the cache inside one session, match the exact instruction tokens and discard prior questions and replies. Measure complete answers and verify behaviour on different prefix lengths before enabling reuse by default (T-16, T-17).

## R-10 Fewer experts can change answer quality and length

Fixed histories give each setting the same input. A live reply can diverge after the first token and take longer to finish. The small [expert comparison](bench/experts.md) checks short answers separately. Keep eight experts as the default until a broader test measures correctness and time to finish (T-23, T-24).

## R-11 The CPU pilot may reward familiar wording

The [next-byte pilot](multirate/README.md) resets every 64 inputs and trains on one author. Simple smoothing beat suffix matches on the Python sample at the same mixing weight. Test fresh domains, matched storage, longer context and actual generation before drawing conclusions about general language ability or laptop performance (T-26).

## R-12 Memory can repeat mistakes and overwrite useful associations

The [local memory test](multirate/gate/README.md) uses true text histories. Generated mistakes could reinforce themselves. All three missed literal keys in the count control were overwritten. Keep document state separate, test generated continuations and include the cost of skipping or resuming the network (T-29).

## R-13 Fast predictions can still produce unusable text

The [conditional experiment](multirate/skip/README.md) found incoherent continuations even from the full blend. Character loss and repetition metrics do not establish coherent answers. Require a separate end-to-end quality test before treating speed as progress toward useful language generation (T-30).

## R-14 A plausible answer can belong to a different subject

In the [reading test](reader/README.md), Qwen borrowed another booking’s detail on every missing-attribute example. The direct CPU extractor always proposes a span. Require independent evidence for abstention and report both missed answers and unsupported guesses (T-34).

## R-15 Separate scores can exaggerate practical ability

A fast laptop run and a strong score on another model build cannot establish the joint target. Public prompts may be familiar. Keep model files, helper policy and decoding fixed across [quality and speed](research/benchmark/README.md), time actual delivery and replicate on fresh, sealed problems before drawing broad conclusions (T-36).

## R-16 Exact answers can hide correct conclusions

On six missing facts, Qwen3 30B recognized the missing information six times and gave zero exact UNKNOWN replies. Record conclusions and format separately on fresh development scenarios, preserve the [original grades](research/screen/summary.csv) and check whether the explanation invents facts (T-37).

## R-17 Familiar phrasing can hide reading failures

The [routing reader](memory/README.md) handled every developer example and only half of the second independent set. Guessing through a model fallback added four wrong answers. Preserve clarification for unsupported syntax. Require fresh independent cases and measure false actions before changing that behavior (T-42).

## R-18 A reader can silently discard a condition

The [neural reader](memory/neural/README.md) treated temporary and conditional instructions as permanent in review. Additional checks caught the examples but also rejected four earlier correct answers. A word from the known vocabulary can still change the meaning. Keep execution disabled. Test fresh changes in meaning and ordinary paraphrases side by side (T-50).

## R-19 Strict language checks can hide poor coverage

In the [calendar experiment](memory/meetings/README.md), direct extraction declined 26 of 40 ordinary requests and all 12 unsupported controls. Supplying the right fields still left 26 refusals. Test each restriction against similar valid requests and record both sides. Report latency for accepted decisions as well as the overall median, since early rejection is cheap (T-53).

## R-20 Similar wording can authorize different actions

The [wording study](memory/meaning/README.md) confused “hoping” with “plan”. In 23 of 24 fresh changed pairs, the normalized text seen by the classifier was identical. Use contrasts where the decision depends on the verb and require evidence before applying a change (T-57). Keep experimental readers disconnected from real calendars.

## R-21 A report can be wrong even when its words are clear

In the [intent study](memory/intent/README.md), the reader inferred a completed cancellation from a defeated motion. The final restriction lost eight correct reports. Keep the simulated record separate from any actual booking. Test whether trusted confirmation can protect stored facts regardless of classification errors (T-62).

## R-22 All available explanations can share a mistake

The [rule learner](concepts/README.md) stopped asking questions in twelve cases where no available rule fit all the training facts. It made 954 errors. Check examples outside the chosen questions and measure the cost of blocking correct answers. A benchmark that supplies the related source also gives the learner a strong hint. Keep this separate from automatic transfer (T-63 to T-66).

## R-23 A teacher may be unable to answer a hypothetical question

The [exception study](concepts/revision/README.md) relied on perfect answers about new situations. A real assistant might have no source for that answer. A learner that checks its own guesses against itself could reinforce an error. Track the evidence for each reply and test unavailable answers and unfamiliar rules before depending on this approach (T-67 to T-69).

## R-24 A reliable rejection can still eliminate useful answers

The [targeted check](concepts/design/README.md) exposed missing conditions but left no affirmative decisions on the harder tasks under the cautious fallback. Its retained negatives rely on every solution requiring a common type of path. Track affirmative and negative coverage separately and test cases that violate this assumption before broadening use (T-70 to T-72).

## R-25 More positive answers can hide missed exceptions

The [rule repair study](concepts/repair/README.md) recovered 99.26% of withheld positives on covered tasks while leaving 43 of 70 actual exceptions unresolved at the same budget. On harder tasks it added 522 errors. Measure exceptions and affirmative decisions separately on new problems, including ones the learner cannot express (T-72 to T-75).

## R-26 More teaching can look like a better learning method

In the [rule learning study](concepts/growth/README.md), the combined learner gained 28.15 balanced points on fresh harder problems while using 5.5 times as many follow-ups. Matching actual counts erased the gain. It withheld 40 of 65 familiar exceptions even with the larger budget. Compare matched costs and report rare exceptions separately. Random rules also require rapidly growing amounts of evidence (T-78).

## R-27 Assumptions about the problem can obscure what the learner discovered

The [question selection study](concepts/questions/README.md) gave the new learner the assumption that routes can be blocked by sets of obstacles. On three-route problems it caught two of 20 actual exceptions at 32 attempts. Errors on arbitrary five-fact rules rose from 253 to 420. Compare methods on unfamiliar rules and test whether the learner can reject its own assumptions without seeing the test answers (T-80).

## R-28 A missing contradiction can hide a faulty assumption

The [assumption test](concepts/switch/README.md) missed 11 of 24 route-specific rules across two draws. In the second draw, 93 of 94 errors on the four unfamiliar types came from the seven problems with no detected contradiction. A wrong teacher reply could also force a false switch. Check each type separately and retain the proof for each switch (T-82).

## R-29 Preserving part of an explanation can hide a second mistake

The [partial repair study](concepts/scope/README.md) assumed at most one obstacle per route. It recovered no exact rules when each route needed two simultaneous obstacles. Even on compatible three-route rules, the new questions caught only 6 of 16 and 13 of 22 complete closures. Track rare closures separately and test when to abandon the simpler explanation (T-84).

## R-30 Complete coverage of known facts can hide missing facts

In the [strategy choice study](concepts/select/README.md) one learner saw consistent answers for all eight combinations of its three discovered facts and then made 11 mistakes. The real rule used six facts. Count newly introduced errors separately from corrections. Test unfamiliar combinations of ignored facts before accepting an explanation (T-86).

## R-31 Artificially clear requests can make a hybrid look ready

The [architecture comparison](research/review/README.md) exposed task formats through explicit wording. Helpers handled 19 of 96 cases and the fallback model answered only eight of the other 77 correctly. Ten reading replies with retrieval matched text from the example missing from the current input. Test without format hints, keep examples separate from current evidence and disallow external actions (T-88).

## R-32 A correct number can hide the wrong operation

In the [handoff study](research/handoff/README.md) four of seven accepted model proposals used the wrong operation but returned the right answer. Direct rules ignored a change from asking for the value to asking for its type. Use changed inputs that separate plausible operations. Verify the requested operation and its arguments, keep the helpers read-only and score missed intent separately (T-89).

## R-33 Repeated input can exaggerate the value of caching

The [reader study](research/readers/README.md) found 56% of short Qwen input tokens could repeat when pairs stay together. Only 31% came from the introduction shared across all requests. Actual savings depend on the workload, cache overhead and where the first edit occurs. The [earlier trials](bench/prefix.md) also found that changing prompt batches can alter outputs. Compare split and whole prompts and include changed or withdrawn facts before trusting a gain (T-90).

## R-34 Copied words can inflate writing speed

The [session trial](research/reuse/README.md) reduced input processing while generating just 56 output tokens per method. For plan-based writing count original claims, copied spans, planning delay and total useful completion time. Require genuinely new explanations, changed sources and unrelated controls. Reject fluent copying that misses the request or reuses a withdrawn fact (T-91).

## R-35 Correct predictions in isolation can overstate the gain from parallel writing

After an error, later tokens may depend on the wrong context. Measure the usable consecutive prefix and include checking, rejected work and recovery in elapsed time. Separate novel writing from repeated text and compare final answers to the unmodified model (T-92).

## R-36 A writer can ignore a signal from another model

A stronger reader can add cost without improving decisions. Separate whole situations when training and testing. Swap signals within matched pairs and compare the writer alone. Keep the reference answer out of both inputs and account for double processing of the prompt (T-93).

## R-37 An accurate calculation can support the wrong claim

The [decision study](research/transfer/README.md) found no complete numerical pairs in any live method. When testing intermediate evidence, change one input or unit, compare with a plausible wrong relation and include missing facts. Track incorrect acceptance of supplied evidence separately from arithmetic and writing errors (T-94).

## R-38 An early prediction can look correct only in hindsight

A later layer can reverse a confident prediction. Measuring when the final token first appeared overstates the usable savings if finding it requires repeated scoring or completing the model. Measure reversals, detection overhead, effects on subsequent state and the difference between fixed-prefix and free generation (T-95).

## R-39 Fast recurrent memory can lose an important update

A fixed state may preserve the old answer after a correction or forget the original fact as unrelated text intervenes. Include unchanged cases as well as replacements and withdrawals, record distances and grade both parts of a pair. Compare the same model settings and count visible tokens with a common tokenizer (T-96).

## R-40 Parallel words can contradict each other or require repeated work

A model filling blanks together can make mutually inconsistent choices. Counting all guesses as output inflates speed. Record each pass, how many positions it finalises, the first stable text and how often changes to the prompt produce the right new explanation (T-97).

## R-41 A supplied plan can hide the cost and errors of reasoning

Keep the plan structured, with no ready-made prose. Test changed and missing details, and grade original writing, fidelity and repetitions together. Label supplied plans as privileged and time the complete system separately when it must infer the plan (T-98).

## R-42 Correct words can hide a reversed relationship

A writer can include every required name and number while giving the wrong party credit, swapping prices and quantities or reviving an obsolete fact. Test both directions of a relationship, separate unfamiliar subjects from familiar training patterns and score meaning independently of value coverage (T-99).

The [writer](research/binding/README.md) retained all the supplied values but used present tense alongside a historical death date. Check the combined meaning across sentences and record when several failures concern the same individual.

## R-43 A writer can faithfully repeat a reading error

A copied name might refer to a previous owner, a denied claim or a withdrawn plan. Test the reader on fresh passages and record the source of every relationship. Keep supplied records apart from live extraction. Report changes to complete answers alongside reading accuracy, omissions, false additions and elapsed time (T-100).

The [note study](research/current/README.md) saw eight complete reversals among eleven Qwen selection errors. Changing option order alone changed 14 of 32 selections.

## R-44 Word position can stand in for meaning

A learner may rely on where names appear or which properties tend to come first. Compare against a simple position rule. Keep source order fixed while changing who did what and change the order while preserving meaning. Evaluate previously unseen relationships separately and charge the cost of handling unknowns (T-101).

The [one-pass reader](research/roles/README.md) passed ten pairs versus zero for the position rule. Changing question order changed 14 answers. The follow-up caught a wrong answer repeated in both orders.

## R-45 Agreement can hide a shared error

A reader can give the same obsolete answer twice. Measure incorrect agreements, failures of the stronger model, how often fallback is needed and the elapsed time of slow requests. Compare all methods on the same fresh inputs. A historical cost comparison on previously seen examples is exploratory (T-102).

The [changing documents trial](research/evidence/README.md) found 11 requests that both models missed. With all previous context cleared, Qwen gave the same eight answers on withdrawn evidence. Score errors and absent evidence separately from failures of memory.

## R-46 A correct result may come from the wrong calculation

Several combinations of operations and quantities can yield the same number. Record the selected inputs, edit a relevant quantity and perturb an unrelated one. Measure whether the answer tracks the right evidence. Remove a required input and require an honest unknown. Also test ordinary reading to detect overuse of calculations (T-103).

The [calculation reader](research/quantities/README.md) used the intended values on all 26 successful calculations. Some training and supplementary references can be reproduced by unrelated operations, including a count of names that equals the difference between two years.

## R-47 A missing fact can be replaced by a nearby value

In T-103 every withdrawal triggered a calculation. For example, a staff total silently included visitors. Require separate evidence for each requested value. Check entity, attribute, units and time, change the query while keeping the text fixed and delete facts without leaving obvious markers. Report false answers and unnecessary abstentions separately (T-104).

The [source index](research/ledger/README.md) declined all eight on withdrawal but only four had passed originally. Check the whole sequence. On independent public questions, strict matching declined 58/62.

## R-48 Reusing wording can inflate apparent writing speed

A fast edit can copy most of its source or preserve a statement the user asked to change. Count retained spans, novel wording and corrections separately. Charge for building the plan and record start and completion times. Compare with a plain copy and include tasks requiring genuine synthesis (T-105).

The [editing trial](research/patches/README.md) retained 16 sentences automatically. A final burst made raw rates misleading. Even a correct calculation could lose essential text when a script failed. Keep the delivery limits and audit partial output.

## R-49 A fast writer can ignore the larger model

A small recurrent writer might rely on common phrases or the last few words. Compare a correct internal state with no state and an unrelated one. Never extract a state using future text. Measure errors after the writer feeds back its own predictions. Include every update and the cost of processing the generated history (T-106).

The [guided writer](research/guidance/README.md) matched 80.9% of late training targets but just 1.25% on new requests when using its own predictions. At the end of each short reply, skipping the next state update inflated the apparent rate. Report complete intervals separately.

## R-50 Work done out of order may never help a reader

A CPU batch can finish a later section before the opening paragraph. Hidden words, conflicting recommendations and repeated introductions can inflate the apparent speed. Count only visible deliveries in reading order, including every delay, and grade the assembled answer. Compare direct writing, serial sections and simultaneous sections from a single request (T-107).

In [Trial 107](research/sections/README.md), 1,114 of 1,600 generated tokens waited for an earlier section. The longest wait was 4.83 seconds. The same preceding text produced different choices at ten positions under the two schedules. Verify text alongside timing.

## R-51 Important channels may be expensive to identify

Choosing the largest activations after computing them can overstate how much work is avoidable. Compare with selections available before the next prediction and include selection, indexing, unavoidable matrix reads and poor cache locality. Track decision errors over a full reply. A reduction in estimated bytes does not establish actual speed (T-108).

In [Trial 108](research/channels/README.md), the strongest quarter of channels captured 91.23% of squared activity. Choosing in advance from the request captured 50.78% and touched 99.996% of packed down-projection groups. Stop this approach for LFM2 700M.

## R-52 Reusing a wrong rule can repeat the same mistake

A model could omit an exception, convert missing evidence into a negative answer or reuse an old rule after the policy changes. Limit model output to a small data format evaluated by a fixed interpreter. Reject invalid rules, bind them to exact policy content and count every error per policy and per case. Include the cost of building and replacing rules, even when only one case is asked (T-109).

In [Trial 109](research/policies/README.md) the larger model made three errors on two revised policies despite applying all required changes. Both model sizes agreed on those mistakes. A syntactically valid rule and agreement across models are insufficient checks.

## R-53 Preserving existing decisions can preserve errors

A selective update can look safe by making very few changes. Score against the correct original and revised policies separately. Include changes that must reverse old decisions, cases where the initial rule was already wrong and evidence that remains insufficient. Charge time spent comparing versions. Keep the reference inaccessible during inference (T-110).

## Settled

- R-5 The L4 completed the preliminary target load and draft probe with the revised loader. 2026-12-28.

- R-7 Colab port 8080 was unavailable. An occupied-port test confirmed automatic fallback and a successful health check on 2026-12-28.

- R-6 The Pro router and GGUF profiles named different models. Both now use Instruct 2507 and the forecast rejects mismatched cached model IDs. 2026-12-28.
