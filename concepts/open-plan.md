# T-64 · Remove the hint and challenge the rule family

The first six subjects have been scored. A related source was selected by the evaluator. A mismatched shape produced errors. In this follow-up a second independent set from the same author covers six new subjects. No source selection, type, target path, relation mapping or path length goes to the learners. Two targets reuse a familiar structure, two are new single structures, and two accept either of two paths. All follow the graph contract in the first plan.

Freeze the following CPU learners before reading the new cases. They receive the same initial graph and choose their own training questions. Use the same budgets, metric and timing as the first study.

- Memory only uses all 114 distinct signed paths consistent with any previously learned shape.
- Single uses the original 258 walks. It can be overconfident if two paths are needed.
- Expanded keeps all 258 singles plus the 33,153 unordered pairs of distinct paths joined by OR. No source preference.
- Guided has the same full library as expanded but uses source memory to choose questions. First split paths consistent with familiar shapes, then all single paths, then the whole library. If a preferred subset cannot split, fall through to the next tier. Require consensus of the full library to answer. A single surviving simple explanation must not silently eliminate a compatible complex alternative.

Compare guided with expanded at 12 answers. Call the preference useful only if it improves mean balanced accuracy by at least five percentage points with no extra wrong answers. Report all methods, counts, unresolved cases, and exhaustive scores. Independently check whether full supervision on a single training graph actually determines all the held-out answers. The expanded family is deliberately chosen to include every intended target. It can fail on more complex logic. Do not present it as unrestricted discovery.
