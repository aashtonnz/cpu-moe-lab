# Secondary diagnostics

Added after launch, before inspecting any reply. Keep the main decision fixed. Compare strict whole replies on the short setting to check how much the common final-line scorer matters. Count correct non-UNKNOWN replies separately. Recalculate the comparison on the 48 fallback questions alone to see whether shared, near-instant helper successes change the rate ranking.

Explore a length-based policy. When a helper does not answer, choose Qwen short if the raw request is at most 200 characters, otherwise LFM short. This is a simple way to limit the cost of reading long inputs. Also show the reverse assignment. Use only the current text length. Replay from already measured model calls with both models assumed resident and no switching costs. Include the rates and time per extra correct answer. Do not use a length-based result to pick a default. The split can be a proxy for these data sources. Treat any such result as a hypothesis for an independent test.
