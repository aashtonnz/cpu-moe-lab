# T-50 · Meeting schedules

Base 9e6fdd82a6cd4359dc070bab4934d78cddaa0ccd. Use the delivered routing weights from the previous experiment. CPU only. No external calendar or real actions.

## What transfers?

Measure three distinct questions. Can the unchanged routing product answer calendar questions? Can its trained network do so given only a new input and output adapter? After training the same architecture on scheduling text, do the previous weights help compared with random initialization? Keep a simple meeting grammar as a cost and quality baseline. A new deterministic calendar evaluator handles time arithmetic. It knows nothing about the phrasing.

All times use the same clock, today or tomorrow, HH:MM, and 30-minute intervals ending by midnight. One alphabetic word per event name. Each instruction sets a named start, moves it by replacing its start even across days, or cancels it by name. Each set includes both time and day. Cancellations are global and require an existing event. Overlap is permitted. Questions ask for the start of an event on a specified day or whether a specified half hour is free. A meeting ending when the proposed slot begins is compatible. UNKNOWN means no matching meeting. Unsupported conditions, alternatives, vague references, negations, unclear scope and other durations require CLARIFY. One sentence per instruction.

## Comparison fixed before opening the cases

An independent AI reviewer writes 20 pairs with different answers, half for start times and half for availability, plus 12 separate pairs in which an ordinary request gains an unsupported restriction. Keep controls out of the main accuracy score. Freeze code and models before opening. No tuning on those examples.

Use the same 2,048 generated training clauses per seed for both initializations. Use seeds 42, 43 and 44, five epochs, AdamW, learning rate 0.003, batch size 128. Use all seeds and designate 42 for the primary comparison before scoring. Reuse the routing network, including both heads. Reinterpret the destination role as a start time. Replace HH:MM by a capitalized unknown token for the network and copy the original clock from its source span. The question fields distinguish the two query types. Preserve operation and word thresholds 0.72 and 0.65. Compare minimal shape and confidence checks with stricter checks on the same predictions. The strict reader requires explicit days and clocks to be accounted for and restricts the remaining language to known calendar wording. Measure incorrect decisions and additional refusals.

Report complete pairs and individual answers with exact records and evidence, including matched or blocking event IDs. A correct answer with the wrong records is a separate outcome. Count CLARIFY as a miss on ordinary cases. Check that supplied records reproduce all expected decisions. Report control rejections, paired success on the ordinary and unsupported versions, and incorrect FREE decisions. Time the median of 31 warm repetitions per request, then the median across the 40 ordinary cases on one CPU thread. No claims about generation speed.

A promising adapted reader should verify more complete pairs than the grammar, give no wrong decision, reject all unsupported controls and take under 5 ms median. Call previous weights helpful only if they beat random initialization on verified pairs for at least two seeds without more incorrect answers or accepted unsupported controls on those seeds. Report failures as measured. Treat synthetic paired cases as exploratory evidence only.

## Additional comparison before opening the cases

The small runs sometimes reject even “Schedule Atlas at 09:00 today” in a development check. Add a separate higher-data comparison for seed 42 only, 16,384 examples and ten epochs for both initializations using the same generator, before opening any reviewer examples. This explores whether the small runs were undertrained. It cannot replace the primary test. The small training sets are prefixes of the larger set for the same seed. Timing for the primary comparison uses all 31 repetitions. Also report the larger comparison separately.
