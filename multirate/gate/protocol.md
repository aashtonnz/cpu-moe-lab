# CPU memory test protocol

We use the Small networks from a4da792 (seeds 17 and 41). Fit mixing weights only on the first 32,768 targets of the earlier Alice and argparse transfer samples. Use Shakespeare training text for the original frozen lookup. After fitting, test 32,768 targets each from Pride and Prejudice, Sherlock Holmes, Frankenstein, requests, Flask and NumPy at the byte offsets in sources.json. Start each stream cold. No training or tuning on those six samples.

For each observed byte, count what followed earlier contexts in this document, then predict the next byte. Use a smoothed character frequency model, successive backoffs for suffix lengths 1, 2, 3, 4, 6 and 7, and the frozen network. The network resets every 64 inputs. Test six modes.

- Neural alone
- Neural plus the original fixed Shakespeare lookup at half weight
- The longest available smoothed count predictor
- A constant mixture fitted on the two calibration samples
- A linear softmax mixture that sees only past and current evidence
- The same learned rule fitted without access to the network

Primary comparison is learned versus fixed, using the same components. Require lower average bits per byte separately for prose and code, and a median paired cost increase of at most 10% in each domain. Keep persistent predictor data below 4 MiB. This timing allowance is a design choice, not a statistical threshold. Compare against the cheaper count alternatives even if the primary check succeeds. Do not tune after seeing the scores.

Use the same CPU runner with one thread, full output distributions, six balanced orders per file and seed. Time whole streams including online updates, excluding setup, fitting and evaluation logging. Check an additional untimed reset of both memory and network every 64 inputs. Separately test a repeated random key after a 256-byte gap. This tests literal retrieval only.
