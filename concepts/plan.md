# T-63 · Cross-subject rule learning on a CPU

Base 233f50afcd62dd21b93ac14fe319ae55e7a022b2. Replace the calendar simulator with an experiment in learning from structured examples. No neural model or free-text reader in the loop. No network or external actions.

## Contract

Each fictional subject has three kinds of directed links. The hidden concept answers a yes/no question about two distinct objects. A candidate rule is an ordered walk of one, two or three links. Each link may be followed forward or backward. Intermediate objects may repeat. A walk is true if at least one path exists in the supplied graph. A graph is declared complete, so missing links are absent. Keep all 6 + 36 + 216 candidate rules until examples eliminate them. Unanimous votes yield yes or no. Disagreement yields unknown. Inconsistent observations yield conflict. Never equate absence of a rule with proof of a negative.

An independent AI reviewer writes six domains with a training graph and a separate test graph per domain. Each uses one of six disclosed structures. The reviewer chooses relation mapping and direction, objects, links and expected labels. The scorer can consult the answers, but each reader sees only training links and the answers to its selected questions before testing. A training question concerns two different objects and is never selected twice. Ties use lexicographic index order.

## Before opening the graphs

Compare learning from scratch with learning from a related source problem. The experimenter supplies the identity of a structurally related source problem. This is a strong assumption. Learn the source rule by asking questions on separate synthetic graphs. Strip away relation names and allow all bijective permutations and direction flips consistent with a single mapping. Transfer only the shape of that learned rule. No target mapping, label or path is passed to the learner. Charge source costs separately.

Ask a training question that splits the remaining candidates as evenly as possible. Compare with seeded random order without replacement using seeds 0 through 19, and a baseline that commits to the shortest first surviving rule instead of withholding judgment. Score checkpoints at 0, 1, 3, 6, 12, 24 and exhaustive supervision. Stop when no training answer can distinguish the remaining rules.

The primary test is the equal-domain mean of (positive recall + negative recall) / 2 at three training answers. Count unknown, conflict and errors as misses. Report actual counts, per-subject results, ordinary accuracy, positive and negative totals, and queries to identify a unique rule. Require an improvement of at least 10 percentage points over active learning from scratch, wins on at least four subjects and no wrong confident transfer decisions. Include a deliberately mismatched prior by pairing each shape with the next in the fixed list. Count silent errors and explicit conflicts. These cases are structured and constructed, with no general intelligence or text generation claim.

## Revision and alternative worlds

Independently check fresh predictions by ordinary graph traversal. For every answerable positive on the fully trained rule, try deleting an edge in a witness and find a minimum set of removals sufficient to break all proofs. Check branch isolation, revised answers, restoration, alternative proofs and minimality. Measure how often the first deletion is insufficient. Record a reproducible example of a conflicting label and its correction. Keep reports out of the verified graph. Check missing, delayed, conflicting and later superseding evidence with explicit event revisions. Treat source verification as supplied by a trusted caller, outside the learner.

Time learning and inference separately using one process on this cloud CPU, including construction of training masks in fit and fresh test masks in batch evaluation. Report medians of 11 repetitions. These are small graphs, so do not project to large knowledge bases or laptop token rates.

## Attribution controls before opening the data

Also compare with being told just the path length, under the same active questioning strategy. The related source is selected by the benchmark designer using the known structural family. Include a control giving the shape explicitly to expose exactly how much supervision this represents. The exhaustive checkpoint uses all labels even if the active learner stopped earlier. At earlier checkpoints the active learner stops when its remaining rules agree everywhere on the training graph. Mismatched transfer can then silently miss contradictions, which full supervision will reveal.
