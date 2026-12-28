# CPU MoE Lab

Stage 1 tests whether a sparse language model can preserve quality at low bit widths while reducing memory traffic on a laptop CPU. The notebook measures model behaviour on a GPU and estimates laptop throughput.

## Can a laptop assistant be both fast and capable?

The [active research goal](research/goal.md) requires one CPU-only assistant to demonstrate both useful general-purpose quality and sustained delivery of at least 100 visible tokens per second on representative consumer hardware. Cloud trials guide development. No system has qualified.

[Reusing a policy as a rule](research/policies/README.md) let Qwen3 30B A3B answer 93/96 structured cases in 166 seconds, versus 47 in 306 seconds for direct one-letter answers. Revisions changed three answers that should have stayed the same. [Try changing the facts](research/policies/lab.html).

[Removing three quarters of the feed-forward channels](research/channels/README.md) raised processing speed from 67 to 126 positions/s on identical input. The smaller model then wrote three repetitive messages and one empty reply. [Inspect all 128 replies](research/channels/lab.html).

[Writing four paragraphs together](research/sections/README.md) reduced total time by 40.5% compared with writing the same four parts in sequence. Nearly 70% of generated tokens waited for earlier text and all six concurrent replies were incomplete. [See what reached the reader](research/sections/lab.html).

A [recurrent writer guided by Qwen](research/guidance/README.md) reached a median 136.5 tokens/s after the initial wait but failed all eight requests. Most of its words matched training passages. [Compare the new replies with the training sample](research/guidance/lab.html).

A [sentence editor](research/patches/README.md) let Qwen3 4B skip unchanged text. Across four small revisions it saved 7% of the time but passed none. Direct writing passed three. Both methods chose unsafe delivery times on two fresh explanations. [Replay all 40 attempts](research/patches/lab.html).

A [source index](research/ledger/README.md) correctly declined all eight workplace calculations with missing facts. It also declined 14 of 32 complete calculations. It solved only four of 62 public questions, versus 47 for the earlier learned reader. [Compare the replies and underlying records](research/ledger/lab.html).

A [learned calculator](research/quantities/README.md) found the right inputs and operation in 26 of 30 calculations. It gave a numerical answer all ten times a required number was missing. Median reply time was 69 ms on the cloud CPU. [See which numbers it chose](research/quantities/lab.html).

A [selective reader](research/evidence/README.md) passed 25 of 40 questions on changing documents. MiniLM passed 23 and Qwen3 4B passed 22. Even a perfect choice between their recorded replies would miss 11. Skipping 30% of Qwen calls saved 15.8% of total time. [Inspect the answers and evidence](research/evidence/lab.html).

A [trained reader](research/roles/README.md) found two answers in one pass. It passed 24 of 32 short requests with a median response time of 28.5 ms. Qwen3 4B passed 28 and got all the facts right. Checking both question orders caught some mistakes but missed a job swap in a follow-up. [Inspect the selected words](research/roles/lab.html).

When [reading short notes](research/current/README.md), Qwen3 4B passed 26 of 32 requests directly. Choosing names for the CPU writer saved 20% of elapsed time but passed only 21. Reversing the list of choices changed 14 of its answers. [Compare the replies and both orders](research/current/lab.html).

A [CPU writer that learns sentence patterns](research/binding/README.md) preserved the facts in 35 of 36 descriptions. It also passed the prose check on 29, compared with 32 for Qwen3 4B. Every writer started with structured facts. [Compare the replies](research/binding/lab.html) · [WebNLG+ data terms and credit](research/binding/reproduce.md)

In the [planner and writer trial](research/writers/README.md), SmolLM2 135M exceeded 100 visible tokens/s on all six direct requests. None of its messages had all the facts right. Supplying correct plans to two small writers produced no acceptable messages. [Inspect all 42 replies](research/writers/lab.html).

In the [block generation trial](research/blocks/README.md), filling every blank at once saved 12% of elapsed time but gave no usable replies. The more cautious setting took over six times as long as ordinary generation. [Replay all four methods](research/blocks/lab.html).

In the [recurrent model trial](research/recurrent/README.md), RWKV kept 93% of its writing speed after reading 20 extra notes. It passed 3 of 12 short requests and none of the longer versions. [Compare all three models](research/recurrent/lab.html).

In the [depth study](research/depth/README.md), Qwen3-4B usually first chose its final token at layer 30 of 36 or nearby. Even a free perfect stopping rule projected only 14.68 tokens/s on the cloud CPU. A 24-layer copy diverged on every request. [Inspect each prediction](research/depth/lab.html).

In the [arithmetic trial](research/workpad/README.md), the small model passed 8 of 24 requests alone, 10 with automatic calculations and 15 with hand-written evidence. The large model passed 21. The automatic system failed all four requests with missing facts. [Inspect the calculations](research/workpad/lab.html).

In the [decision transfer trial](research/transfer/README.md), a large reader passed one yes-or-no decision to a smaller writer. Correct decisions rose from 16 to 20 of 24, but just 13 answers also had sound explanations. Even a perfect starting choice left eight unacceptable explanations. [Compare both versions](research/transfer/lab.html).

In the [parallel prediction trial](research/parallel/README.md), a small model guessed up to three tokens ahead. Checking those guesses preserved all 15 replies but took 42% longer overall. The only run above 100 tokens/s after the first token used answers supplied in advance. [Inspect each guess](research/parallel/lab.html).

In the [writing trial](research/spans/README.md), letting the model insert entire source sentences reduced acceptable replies from 17 to four out of 24 and took 5.2% longer. Even perfect copying could remove only 35 of 231 generation steps from the accepted original explanations. [Inspect the replies](research/spans/lab.html).

In the [document session prototype](research/reuse/README.md), keeping only unchanged input blocks cut 30 short answers from 85 to 45 seconds with identical output tokens. It correctly handled all six corrections and all six withdrawals. Sustained generation remains open. [Inspect each change](research/reuse/lab.html).

The [architecture review](research/README.md) compares laptop measurements, our cloud results and three ways to reduce the work per answer. The proposed [372-case benchmark](research/benchmark/README.md) requires the same assistant to pass quality checks and sustain 100 visible reference tokens per second. In a [60-question screen](research/screen/README.md), none of seven configurations cleared the minimum for changed instructions and facts. All seven applied an expired address. A separate review found that the large Qwen model often got the conclusion right while missing the requested format. No model has taken the full test.

The [second architecture review](research/review/README.md) compares three directions on 96 short development questions. A small model got eight answers right. Using calendar and numerical helpers first raised that to 27 and cut replay time from 93 to 75 seconds. The helpers relied on recognisable input formats. [Compare the results](research/review/lab.html).

In the [handoff experiment](research/handoff/README.md), the same model answered both questions correctly on 10 of 100 pairs. Trying the helpers first raised that to 34 and cut replay time by 28%. All the gains came from Python and simulated calendars. Five deliberately tricky changes in meaning drew wrong helper answers. [Inspect the examples](research/handoff/lab.html).

The [reader comparison](research/readers/README.md) kept the helpers fixed. On 24 new pairs that reached the language model, LFM 1.2B completed 3, Qwen 4B completed 10 and Qwen with room for a calculation completed 15. The whole assistant took 39, 181 and 266 seconds respectively. Short Qwen spent 150 seconds getting to its first token across the 48 requests. [Explore how much faster writing could help](research/readers/lab.html).

## Can a CPU learn rules across subjects?

The [concept study](concepts/README.md) learned six rules without a source hint in 14–17 questions each. It answered all 1,018 cases on new objects correctly. The test used complete fictional graphs and deliberately covered the rules required. With the right explanation missing, the same learner made 954 errors on 2,036 decisions. The offline demo shows why removing one piece of evidence may leave a conclusion intact.

In the [exception study](concepts/revision/README.md), a CPU learner challenged its rules and built more complex explanations after a contradiction. With the same 64-question budget, access to five simulated situations raised correct exception decisions from 8 of 54 to 54 of 54 on problems the learner could express. On 12 harder problems it made 12 errors and blocked half the cases.

In the [experiment design study](concepts/design/README.md), the learner built small situations to challenge an explanation. One targeted question exposed all 42 rules with test errors when the simulated teacher answered. The ordinary next question caught five. Withholding every answer on a failed check also lost 11,408 correct decisions. The [interactive example](concepts/design/lab.html) shows how the learner chooses a question.

In the [rule repair study](concepts/repair/README.md), the learner reconsidered its evidence and asked targeted follow-ups. On 18 problems where a direct check disproved its rule, it recovered 803 of 804 withheld positive answers and made no mistakes within 32 follow-ups. On 24 problems beyond its rule language, it made 526 errors. Try the [garden example](concepts/repair/lab.html) to see how it revises an explanation.

In the [rule learning study](concepts/growth/README.md), the CPU learner built new decision branches when it found a fact that changed the answer. On 24 fresh problems beyond the original rules, combining the two approaches cut errors from 398 to 40. It used 5.5 times as many follow-up questions. At equal spending the balanced scores were almost tied. Try [teaching it a rule](concepts/growth/lab.html).

In the [question selection study](concepts/questions/README.md), a new learner used assumptions about routes and obstacles to choose experiments. At 32 attempts per problem, errors fell from 129 to 70 on a fresh harder set. Choosing randomly from the same shortlist also gave 70 errors. The learner caught only two of 20 exceptions on problems with three routes. Try the [sensor puzzle and results explorer](concepts/questions/lab.html).

In the [assumption test](concepts/switch/README.md), the learner looked for contradictions before switching to a different question strategy. In two fresh draws it caught 41 of 48 unfamiliar rules each time. No compatible rule triggered a switch. Route-specific obstacles accounted for 11 of the 14 misses. The earlier predictor gave identical answers on the new evidence. Try the [lamp experiment](concepts/switch/lab.html).

In the [partial repair study](concepts/scope/README.md), the learner compared routes under the same conditions. In a repeat test, keeping verified routes recovered 31 of 48 complete rules after 32 follow-ups. Rebuilding the explanation recovered four. At 48 follow-ups the gap narrowed to 41 versus 36. Both studies missed the target for rare exceptions with three routes. Try the [two-road demo](concepts/scope/lab.html).

In the [strategy choice study](concepts/select/README.md), the learner used evidence to keep, revise or abandon route explanations. In a fresh follow-up, checking a decision diagram recovered 16 of 16 rules with an always-open route. Across all 244 problems it gave one more correct answer than previous repair, made 179 fewer mistakes and withheld 178 more answers. [Replay two cases](concepts/select/lab.html) to see why a complete-looking rule can fail.

## Is explicit memory useful?

The [routing prototype](memory/README.md) applies changes, expiry, withdrawal and priority in a single session. It chose the correct destination on all 24 developer decisions. On 12 fresh questions from an independent reviewer, its revised English reader got six right and asked for clarification on six. Using LFM2.5 to fill those gaps produced two correct choices and four errors.

A [small neural reader](memory/neural/README.md) learned to copy instructions into that memory. On 32 questions in 16 fresh pairs, it answered 22 correctly, including five where the rules gave no single destination. It asked for clarification on the other ten. The original grammar got 14 right. Review found misread conditions outside the test. The demo remains an experiment.

In a [meeting calendar test](memory/meetings/README.md), the unchanged reader answered none of 40 questions. After retraining, the larger versions each got 22 right. On a fresh set, a direct search for names and times got 14 of 40 right, ahead of the best neural result of eight. Even with the correct fields supplied, the language checks blocked 26 questions.

In the [wording study](memory/meaning/README.md), checking unfamiliar words with a pretrained encoder recovered five ordinary requests. It also treated a hope as a plan and answered a question about order with a start time. The known-word reader verified 55 of 72 ordinary requests and declined all 24 unsupported ones on the fresh test. Neither learned reader met its target.

The [intent experiment](memory/intent/README.md) separates reports, requests and possibilities. The separate classifiers read 114 of 144 fresh statements correctly but led to four wrong changes in the simulated schedule, including one control. After review a stricter reader got 70 right and declined 74 on the same examples.

## Designing a model for CPUs

The [reading test](reader/README.md) used 96 real questions. A small CPU extractor matched 28 human reference answers. Qwen3-0.6B matched 30 after sentence retrieval and 26 with the full text. The confidence rule for choosing between them missed its target. Neither reader handled missing facts reliably.

[Skipping half the neural network calls](multirate/skip/README.md) saved 46% of CPU time on books and 43% on code. The learned schedule missed the prediction target in both groups. A simple rule that spent the same budget early predicted the book samples better. Even full computation produced incoherent continuations.

In the [local memory experiment](multirate/gate/README.md), a learned blend of local memory and a recurrent network improved next-byte prediction on all six book and code samples compared with a fixed blend. The memory-only rule ran over six times as fast as the learned blend and lost some prediction quality.

We [trained four small language models from scratch](multirate/README.md) and measured them on one cloud CPU thread. Adding a table of familiar sequences helped a small model predict two English texts. On Python code, a simpler blend with overall character frequencies worked better. This pilot measures next-byte prediction. The Qwen benchmark below measures full model generation.

## Stage 2 · CPU benchmark

[Run Stage 2 in Colab](https://colab.research.google.com/github/aashtonnz/cpu-moe-lab/blob/stage2-cpu-benchmark/stage2_cpu_colab.ipynb) with a high-RAM CPU runtime. The notebook verifies the benchmark source, downloads the weights, builds the CPU backend, runs 27 trials and downloads the results ZIP. No local installation or Stage 1 outputs are required. A high-memory runtime may use Colab compute units.

### Optional local run

[Run the IQ3 benchmark](bench/README.md) on a laptop with Python 3.10+, CMake 3.20+ and a C++17 toolchain. The first run downloads about 12.46 GiB of model weights and builds the pinned llama.cpp CPU backend.

```sh
python stage2.py --download --threads 4 --tokens 64 --repeats 3
```

The benchmark measures ordinary decoding and two speculative draft lengths, checks token IDs and saves per-trial timings. For a short comparison use 16 tokens. Each run saves a `stage2_results.zip` under `stage2-runs/`. Check the paired speed ratios and token matches before choosing a mode.

Ordinary decoding won all nine exact-output pairs in the [64-token cloud CPU trial](bench/cloud.md#longer-cloud-run--64-tokens). These results describe a Linux cloud VM.

A [separate CPU experiment](bench/prefix.md) checks whether the model can start answering sooner when several questions share the same instructions. It tests output changes from splitting the prompt as well as the time saved by reuse.

The [worker and compiler comparison](bench/workers.md) found no consistent generation gain on the cloud CPU. The revised Stage 1 forecast uses the pinned IQ3 reference and leaves laptop speed unverified.

The [IQ3 weight trace](bench/traffic.md) counted 1.555 GB of distinct weights per ordinary decode step. The cloud VM lacks memory controller counters, so physical RAM traffic remains unknown.

A [separate expert-count experiment](bench/experts.md) compared eight, six and four active experts. Six increased median paired replay speed by 21% on the cloud CPU. The short answer check left quality unresolved. Eight remains the default.

## Stage 1 · Run on Colab Pro

[Open the Pro validation branch in Colab](https://colab.research.google.com/github/aashtonnz/cpu-moe-lab/blob/stage2-cpu-benchmark/stage1_cpu_llm_validation.ipynb) or [open main](https://colab.research.google.com/github/aashtonnz/cpu-moe-lab/blob/main/stage1_cpu_llm_validation.ipynb). Prefer an A100 for memory headroom. An L4 also selects the Pro profile. Check the hardware summary for Qwen3-30B-A3B-Instruct-2507 and Qwen3-0.6B. A T4 selects the smaller OLMoE profile without a neural drafter.

Use a fresh runtime and run all cells. Keep the downloaded `stage1_results.zip` with the commit ID and GPU name. The archive contains compression and routing data, a forecast CSV, a dashboard and a verdict.

**Generated Python is off by default.** The preliminary run uses 15 prompts. The full 20-prompt run executes generated code with access to the runtime. Only enable `ALLOW_GENERATED_PYTHON` in a disposable, isolated environment without secrets or mounted storage. The subprocess timeout does not provide security isolation.

## Resume after a Test 2 loading failure

Keep the original runtime connected. Copy the updated Cell 6 into the existing notebook and run it, followed by Cells 7 and 8. This reuses Test 1 and the Hugging Face cache. If the kernel restarted but the files survived, set `RUN_TEST_1 = False` in Cell 2, run it, then run Cells 5–8. Check that Cell 5 reports cached results.

Cell 6 runs Transformers 4.57.6 in a separate process. This version exposes Qwen's expert projections as individual linear layers that bitsandbytes can quantise. The worker uses the runtime's PyTorch and bitsandbytes. It checks free GPU memory before loading and verifies the expert projections before tracing. The Pro estimate of 18 GiB free is a starting point. Peak usage depends on the runtime. If only the drafter runs out of GPU memory, the notebook keeps the traces and labels the forecast's acceptance rate as assumed.

On an L4, a load can run out of memory even when PyTorch reports several GiB reserved but unused. The worker now enables expandable CUDA segments, loads shards serially and skips the target loader’s initial bulk reservation. Look for `Target loaded` followed by `Verified 18432 four-bit expert projections` on the Pro profile. Wait for the Test 2 JSON to be saved before running Cell 7. If loading still fails, save the Test 1 JSON before changing runtimes.

## Interpret the results

- Compare each quantisation with Q4. A candidate must retain at least 85% of the Q4 pass rate with at most 10% loops. Check absolute scores too.
- The router trace counts distinct expert selections over five and seven positions for four and six draft tokens respectively. Actual speculative branches can differ.
- The Qwen projection uses the pinned IQ3_XS inventory independently of the quality screen. Ordinary and four-draft estimates assume 82% bandwidth utilisation and 256 MB of context traffic. A separate sensitivity column includes the cloud draft cost. The T4 profile uses approximate sizes.
- The notebook saves complete model replies and stop reasons for review. Check the archive before sharing. An aggregate pass can hide a weak category. A category below 85% of the Q4 rate triggers review for an otherwise green result.

## Offline checks

With Python 3.10+, pandas, NumPy and Matplotlib installed, run `MPLBACKEND=Agg python -m unittest -v`. Synthetic traces exercise the forecast and export path without downloading models.

See the [task board](TASKS.md) and [risks](RISKS.md).
