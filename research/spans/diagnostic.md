# How far could exact copying go?

This side calculation was added after the run began and before inspecting answers. It has no effect on the predeclared decision. Take each completed direct text as a target, including wrong answers in the all-output view. Also show the accepted subset. Consider any exact contiguous span of reference tokens from a single note, allowing the note to be tokenized with or without a leading space. Do not copy across note boundaries.

Use dynamic programming to find the fewest decisions needed to reconstruct that exact text if one decision can write a literal token or select any matching span. Repeat with a maximum of eight tokens per span, and with a cost of two decisions for a span. This very optimistic comparison knows the desired answer in advance. It ignores search and verification time and it assumes span boundaries can be named that cheaply. The eight-token calculation concerns a mechanism delivering a whole span at once. Smoother delivery can buffer longer spans.

The result bounds compression for those fixed token sequences under those rules. It says nothing about better paraphrases, learning a new vocabulary, parallel decoding or the optimum cost of generating language. All ratios are counts of idealised decisions, not predicted time savings.
