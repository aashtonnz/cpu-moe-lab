# Can a tiny network turn wording into usable instructions?

T-42 · CPU-only development study. Base revision 144e4c16ae118b3a65d9de68e00287d29c1ebf1c. Keep the original memory evaluator and English grammar unchanged.

## Domain

One instruction per sentence, in chronological order. Single English words for categories and named destinations. Preserve category spelling across mentions, ignoring case. One label per assignment. A standing assignment applies both today and tomorrow. A temporary assignment applies to the day explicitly named, including that day only. No calendar arithmetic. The latest applicable assignment for a label wins. A default applies when no category has an active rule. A cancellation removes all earlier assignments for that category. The most recent overall priority declaration wins. Tied categories that disagree or lack of a destination yield UNKNOWN. A question names today or tomorrow and one or two categories. Negated query labels may explicitly exclude a second category. Do not silently convert a prohibition into a cancellation. Unclear references, unsupported conditions, negated commands or ambiguous instructions require CLARIFY.

Use records ["set", label, Place, day], ["withdraw", label] and ["prefer", label]. Lowercase labels, use "*" for the default and "any" for standing assignments. Questions specify a day and positive labels. Keep the source spans for extracted names, time qualifiers and labels. No real-world action.

## Comparison fixed before independent testing

Train a small neural sequence tagger on synthetic instructions only. Copy spans from the input and validate the whole message before any decision. Compare the fixed English grammar, the neural reader alone and a grammar-first fallback to the neural reader on grammar rejection. A grammar decision of UNKNOWN is a decision. Run every accepted record through the same evaluator. Report a control that receives verified records. Prior reviewer inputs and the original developer examples are regression data only.

The primary comparison is the neural reader alone against the grammar. Require more complete correct pairs, no wrong named destination, no action on explicit rejection controls, and median warm time below 5 ms including reading and decision for a promising result. Count CLARIFY as a miss on ordinary requests. Check both answer accuracy and exact records. A right choice from a wrong record must remain visible. Also report failures to act, answerable and UNKNOWN cases, and latency for all requests. A useful pattern on these small samples warrants replication.

Freeze model, decoding checks and thresholds before opening the fresh test. The reviewer writes independent paired cases and rejection controls before reading code. Keep original results if review catches a bug. Do not tune against the independent set. Report any later changes separately.

Use one seeded run with ten epochs. Freeze it before testing and do not tune on the test. Require softmax at least 0.72 for the operation and 0.65 for every token role. Confidence is a heuristic. Enforce slot count, explicit places, matching day evidence, source alignment and restrictions on unsupported conditions. Record correctness means exact ordered events, day and the same set of positive query labels. Verified means a correct answer, correct record, supporting assignment indices and priority ID. Controls require CLARIFY. Time the median of 31 warm repetitions per case with traces, then take the median across main cases. Report control timings separately.
