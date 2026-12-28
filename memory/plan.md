# Does explicit memory help with changing instructions?

Development protocol · 28 December 2026 · Base 73efa06

Use the two prior M2 delivery questions as known examples only. Freeze twelve new scenarios, each with two decisions that require a different answer. Include expired and future overrides, cancellation, defaults, precedence, a tie, a missing destination and unrelated changes. Write plain and paraphrased wording for each. Both share a manually written event record and answer key. They are synthetic examples by the developer. Treat them as 12 scenarios, with no claim of independent generalization. Hash the fixture before writing the engine and keep scored inputs fixed.

Compare the following on the same decisions.

1. LFM2.5-1.2B-Instruct Q4_0 reads the original text.
2. The same model reads the supplied event record. No decision or selected evidence is included. Reuse the single identical record response for both wordings.
3. A deterministic evaluator applies the supplied record. These are idealized inputs with no reading cost. They isolate rule application.
4. A limited English reader constructs a record, then the evaluator applies it. Time both steps. Unknown syntax must stop the decision and request clarification. Never count a parse rejection as a correct UNKNOWN.
5. A simple comparison uses the most recently mentioned matching assignment from the supplied record, ignoring time, withdrawals and priority.

A label is one category, a request can carry several labels. Locations are single names. The default is a fallback. For each category the newest active instruction wins. Withdrawal removes earlier assignments for that category. A priority declaration chooses one category over other categories. Different destinations at equal top priority produce UNKNOWN. A day-specific instruction is valid only on the named day. UNKNOWN means no supported unique destination. Use the same policy and answer options in both model conditions. Unknown phrases count as failures for the reader.

Use the existing four-thread single-sequence llama.cpp b8180 CPU driver, one unrelated warmup, greedy decoding, a 32-native-token cap for a single name and an empty memory between requests. Interleave conditions deterministically. Report exact output compliance separately from choice accuracy. For choice accuracy accept a completed response mentioning exactly one distinct allowed option, case insensitive, with no other destination in the reply. Keep raw responses to inspect ambiguity. Report both correct per pair, coverage, errors on UNKNOWN, answerable cases and time. Check the evaluator's supporting event IDs against manual annotations. Do not credit model citations that were never requested.

The evaluator passes this development milestone if all 24 supplied decisions and supporting event sets agree. The end-to-end target is at least 10/12 complete pairs in each wording, no specific wrong destination, and warm median below 5 ms per text decision including reading. Treat other results as diagnostic. Never infer general reasoning, generation throughput or laptop performance from these cases.

Support IDs are the surviving top assignment numbers, all of them on agreement or conflict and none if no assignment applies. Record a priority decision separately. A new priority replaces the previous priority. Assignment changes update one category. No expired or withdrawn assignment may supply the answer. Shuffle allowed destination names and UNKNOWN by scenario with the same order for each version. Give a model the policy and all allowed names to make concise replies easier. Treat the developer's paraphrases as known examples. Hold the parser fixed for an independent review with new language.
