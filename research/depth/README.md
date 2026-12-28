# How early can Qwen stop thinking about the next token?

**Stop this early-exit approach for the tested model.** It usually needed most of its 36 layers before its own vocabulary scoring rule selected the eventual token. Even if we knew exactly where to stop for free, our optimistic calculation raised the cloud CPU rate from 11.89 to just 14.68 tokens/s. A real 24-layer copy ran at 15.62 tokens/s but diverged on every request and frequently repeated nonsense.

[Explore individual tokens offline](lab.html) · [Study plan](plan.md) · [Results](results.json) · [Reproduce](reproduce.md) · [Goal](../goal.md)

## Two experiments, two different questions

We used 12 short requests about writing, code and reasoning. For each decision, we recorded the internal state after every layer and used the model's usual final scoring rule to predict the next token. A token is a piece of text, often part of a word. The probe agreed with the unmodified model on all 484 final decisions and winning scores, including stop signals.

This first comparison preserves the model’s original history. To find out what happens when earlier decisions can change later ones, we also built a separate checkpoint containing only the first 24 layers and the original output weights. It generated replies independently. Both runs were capped at 49 decisions per request. Six replies in each run ended naturally, and six reached the cap.

| Measured on a cloud CPU | Visible tokens | Total seconds including prompts | Tokens/s after first token | Median time to first token |
|---|---:|---:|---:|---:|
| Full model, 36 layers | 478 | 55.01 | 11.89 | 1.33 s |
| Shortened model, 24 layers | 392 | 35.48 | 15.62 | 0.91 s |

The shortened model chose a different first token on eight requests. On the other four, it differed on the second. Across the 16 decisions where the two models still had the same input history, the shortened model matched the layer-24 probe every time. Removing the last 12 layers changed both the length and content of the replies. The difference in total seconds cannot be interpreted as a saving for equivalent work.

## Most choices settled late

We removed the first decision on each request to focus on the 472 single-token steps after reading the prompt. A **first match** occurs when a layer predicts the final token for the first time. A **lasting match** begins when every remaining layer agrees with it. A token can match early, change several times and then return to its original value.

| Task | Steps | Median first match | Median lasting match | Changed after matching |
|---|---:|---:|---:|---:|
| Prose | 172 | 31 | 33 | 55 |
| Code | 146 | 29 | 30 | 32 |
| Reasoning | 154 | 29 | 30 | 44 |
| **All** | **472** | **30** | **31** | **131** |

At layer 24, only 66 of 472 choices matched the final token. Of these 66, 22 changed again. At layer 30, 235 matched. At layer 35, with just one layer left, 47 choices still differed. A high score for a word early in the model cannot guarantee that later layers will keep it.

## Finding the right stopping point has a cost

The model compares 151,936 possible tokens using a 319 MB weight matrix. A standalone check with the original normalisation, quantised matrix and two scans for the best and second-best scores took **10.45 ms at the median**. The full model averaged 83.04 ms per single-token decision. For context, 100 tokens/s leaves an average of 10 ms per visible token. The standalone check includes an extra scan and uses different scheduling from normal inference. This timing is specific to the experiment.

We tested 17 rules in replay. A rule either takes an early choice or continues to the end, based on the gap between the two highest scores. The time projections charge for each attempted check and assume that skipped layers leave all necessary history available for free.

| Rule on recorded positions | Different decisions /472 | Requests with no differences /12 | Projected change in decode time |
|---|---:|---:|---:|
| Always exit at layer 24 | 406 | 0 | 29.1% less |
| Check layer 30, minimum gap 2 | 73 | 0 | 1.6% less |
| Check layer 30, minimum gap 10 | 3 | 9 | 11.9% more |
| Check layers 12, 18, 24 and 30, minimum gap 5 | 39 | 0 | 40.1% more |

None preserved at least 99% of the decisions and all tested positions on ten requests while saving at least 25% of decoding time. Only the fixed 24-layer checkpoint was run as a shortened model. The confidence rules are simulations on complete histories. A dynamic implementation would also need to handle missing attention state when it resumes deeper layers.

## Would a perfect detector change the decision?

The first matching layer averaged 29.15. Scaling every part of ordinary decoding time by 29.15/36 gives **14.68 tokens/s projected**, a factor of 1.23. Reserving time for one vocabulary check per decision gives **14.26 tokens/s projected**. Both assume the stopping point is known in advance. Even spending a 1% error allowance on the most expensive positions raises the optimistic estimate only to 14.83 tokens/s. See the [additional sensitivity calculation](allowance.json).

This experiment tests the existing output weights applied to earlier layers. A network trained for early exits or with a different output mechanism can behave differently. The calculations are favourable scenarios under stated assumptions, not limits on all model architectures.

## What this says about the project

The larger model was better than the small one in the [arithmetic trial](../workpad/README.md). Preserving its predictions can still preserve errors. In this study the cafe doubled its opening hours while orders increased from 300 to 480. Orders per hour therefore fell by 20%. The full model said they rose by 20%. We did not grade the short samples for general intelligence or execute generated code.

Next, investigate an architecture trained to carry a compact recurrent state between words. Compare an existing pretrained recurrent model with the transformer baseline on new corrections, reasoning and writing. Measure whether longer histories cost less and whether earlier facts survive corrections. This gives us a way to assess the design at a meaningful scale before considering training or custom CPU code.

**Scope.** One analyst-written development set, one run of each model in fixed order, no consumer laptop test. AMD EPYC 9V74 cloud VM, four CPU threads, 16 GiB memory limit, no GPU. Qwen3-4B-Instruct-2507 Q4_K_M from Unsloth at revision `a06e946bb6b655725eafa393f4a9745d460374c9`, llama.cpp b8180. Model load and client delivery excluded. All measured rates count short outputs including errors. No sustained speed or quality qualification.
