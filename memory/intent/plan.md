# T-57 · Can the words alone change the consequence?

Base bbcde536c1050bc4841faf906e3d408c2e78bb58. The prior calendar study usually changed a date or a name. Here the words must carry the decision. A fresh AI reviewer supplies 24 groups before seeing the code. Each has one existing named meeting and six unambiguous sentences, plus one case requiring clarification. The first two dimensions are crossed.

- A fact reports an established decision. A request asks for an action. A possibility describes a tentative idea.
- In half the groups the action is cancel or keep. In the rest it is move to an explicit day and time or keep by declining that same move. The six cases in a group share the same name, day and time fields. Nothing contacts a real calendar.

Only the prior event and a single utterance reach each model. The reader copies a proposed date and clock from the text. Each prediction must cite wording for the operation. The interpreter updates a simulated confirmed record only for a reported fact. It holds a requested change separately, or shows a possible outcome without changing the record. A refusal makes no change. Compare the complete record including the requested or hypothetical outcome. Keeping is an explicit decision in all three states.

## Freeze before opening the test

Train on generated clauses only. Use a fixed sentence encoder with linear classifiers. Compare a single joint prediction of intent and operation with two separate predictions on the same features and examples. Use a simpler word and phrase classifier and an explicit rule baseline. Also compare a reader that treats all recognized actions as facts, and an agreement mode requiring the separate neural predictions and rule reader to agree. Each learned mode can abstain. Use a 0.65 score threshold per predicted label. Require lexical action evidence and consistent time fields. Keep the mapping from intent to consequences identical across readers. No threshold search on the test set.

Primary comparison is separate neural predictions versus joint neural prediction. Include both intentional refusals and incorrect guesses in the ordinary denominator. Report verified records out of 144, both sides correct for each of 72 action contrasts, all three intents correct for each of 48 fixed actions, complete groups including the control, incorrect answers, unsupported acceptances and erroneous changes to confirmed state. A false change is a different confirmed state from the reference after the reader actively rewrites the original. Also report requests or possibilities promoted to facts even if they leave the prior time intact.

Prefer separate predictions only if they solve more full action pairs than the joint reader without more wrong answers or accepted controls. Require zero incorrect confirmed changes, zero unsupported acceptances and a median below 5 ms to recommend a reader for further use. Time seven warm repetitions per item on one CPU thread without caching predictions. Report median across ordinary inputs and accepted ordinary inputs. This is exploratory evidence about narrow synthetic scheduling language.
