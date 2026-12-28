# Answer bias diagnostic

After the 4B model returned no N decisions, check whether a consistent preference for certain labels accounts for some of the apparent gain. For each domain leave both versions and all cases out. Use the reference outcomes and saved direct scores on the other five domains to choose additive offsets for N and U relative to Y. Search from −12 to +12 in half-logit steps. Minimize the count of errors, then squared offset length, then offsets in N, U order. Apply once to the 16 held-out questions. Repeat on the same folds for each model. Record how often restricting the first token changed the most likely choice.

This is supervised, exploratory and specific to these templates. It uses additional labels and does not allow more reasoning time or test other prompts. It cannot measure how well a model would do after explaining itself. Keep the original live scores and criteria intact.
