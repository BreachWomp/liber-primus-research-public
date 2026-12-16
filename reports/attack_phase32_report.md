# Phase 32 — Can one rule predict unseen parts of LP2?

**No new plaintext was verified.** Two leads failed prediction tests. Six scattered dictionary hits on LP2-25 did not predict the short words on that page. A stream fitted to eleven longer pages in LP2-40 through LP2-55 scored worse than about 95% of the possible alignments on four shorter pages in the same section.

The [previous experiment](attack_phase31_report.md) fixed the initial value for a substitution on first differences. With a fixed substitution, changing that value affects only the first rune. Refitting the substitution could still matter. We deferred that experiment (H053) to try two rules that make predictions throughout the text.

## H054 — Eliminate a different shift in every word

The [E087–E088 plan](../experiments/word_orbit_plan.json) uses the E026 lexical boundaries. For position j within segment w, starting at zero, test

    P[j] = (a X[j] + b j + k[w]) mod 29
    X[j] = inverse(a) (P[j] - b j - k[w]) mod 29

X is either the ciphertext or its first difference across the page, with initial value zero. Cumulative addition reverses the second mode. The same a and b apply to every segment on a page. Each segment has a free shift k. Within a word, adjacent differences satisfy ΔP = a ΔX + b. This removes every k before the search. A dictionary index groups compatible difference patterns. The [implementation](../src/liberprimus/word_orbits.py) evaluates both modes and all 28 × 29 parameter pairs per mode. It counts a segment's length once when at least one full word matches, even if several shifts work.

The dictionary contains 7,225 distinct GP forms of length 4–14 from Emerson I and III–IX. The first segment stays in the source but contributes no score in either mode, so the first difference can use any initial value without affecting the score. The source checks cover ten pinned files and 56 page layouts, including numeric LP2-50. No inferred word is inserted into the transcription.

* [E087 controls](../results/E087-word-orbits-8d0413676e99.json) recovered the unique injected mode and both parameters in 12 of 12 cases, using six texts in both modes. The true alignment always outranked every nonzero rotation. All 324 eligible in-vocabulary word instances were among 328 matches. This measures rule recovery with fresh keys on previously inspected material.
* [E088 unknown pages](../results/E088-word-orbits-1cb82c45f4b0.json) covered all 55 unknown rune pages. Every rotation of each ciphertext was scored against the original boundaries with a full parameter search. This preserves counts and circular order. The pooled score was **727 of 9,633 eligible runes**, against a rotation mean of 733.19. In 6,768 of 9,999 independent page-rotation draws the score was at least as high (plus-one p = 0.6769). Bonferroni correction covers 55 page tests and the pooled test.

### What appeared on LP2-25

The raw mode with a = 11 and b = 27 matched 24 of 226 eligible runes. Only the original alignment attained this score in 273 rotations. Its exact upper-tail p = 1/273 became 0.2051 after correction. The table gives zero-based rune offsets and literal GP transliterations. Each row has its own fitted shift. The gaps are unresolved.

| Start | Rune indices after transformation | GP reading | k |
| ---: | --- | --- | ---: |
| 97 | 13 22 19 15 | POEMS | 25 |
| 129 | 19 24 23 18 | MADE | 24 |
| 141 | 15 18 18 21 | SEENG | 3 |
| 161 | 11 18 7 15 | JEWS | 3 |
| 185 | 15 16 18 19 | STEM | 26 |
| 240 | 4 1 9 15 | RUNS | 20 |

The [E089 follow-up](../experiments/word_orbit_transfer_plan.json) froze the raw rule and scored the predicted difference patterns in 17 two- or three-rune segments unused by the long-word score. It excluded both endpoint segments. Training frequencies with 0.5 smoothing give the log likelihood relative to uniform differences. Only eligible short-word positions were shuffled, holding all other positions and the total adjacent-repeat count fixed. Each of 18 synthetic cases beat all 199 of its shuffles. Some windows overlap. On [LP2-25](../results/E089-short-transfer-856de0cbf9f2.json) the score was −30.641 and 1,242 of 9,999 shuffles equalled or exceeded it (p = 0.1243, adjusted across 55 pages to 1). This adaptive check gives no reason to join the six hits into a sentence.

## H055 — Test a common stream without assuming a period

[E090](../experiments/page_stream_plan.json) tested C[p,i] = P[p,i] + K[i] modulo 29. Subtract the same stream starting at the first rune of each page, with no skips. For each of 200 columns, choose the shift maximizing summed log probability under the same training corpus with 0.5-smoothed rune frequencies. Trying all 29 shifts per column gives the exact optimum for this objective. The four global controls each recovered 200 of 200 shifts and beat all 199 optimized rotation draws. Small groups had less information per column.

The [unknown search](../results/E090-page-stream-2b2de76c86e2.json) included 46 pages with at least 200 runes. It used the full set and nine E012 groups with at least three eligible pages. Each of 9,999 draws rotated the prefixes independently, then refitted all shifts. The same draws served overlapping groups. Group ranges include only eligible pages.

| LP2 range | Pages | Upper-tail p | Adjusted ×10 |
| --- | ---: | ---: | ---: |
| All eligible | 46 | 0.2631 | 1 |
| 00–02 | 3 | 0.9750 | 1 |
| 03–07 | 4 | 0.6709 | 1 |
| 08–14 | 6 | 0.7559 | 1 |
| 15–22 | 6 | 0.0233 | 0.233 |
| 23–26 | 4 | 0.4992 | 1 |
| 27–32 | 5 | 0.4503 | 1 |
| 33–39 | 7 | 0.3051 | 1 |
| 40–53 | 10 | 0.0187 | 0.187 |
| 40–55 | 11 | 0.0070 | 0.070 |

### A prediction on four shorter pages

The most unusual group used LP2-40 through LP2-48, LP2-52 and LP2-54. After seeing this result, we [fixed the stream and phase](../experiments/page_stream_transfer_plan.json) and predicted every rune of LP2-49, LP2-51, LP2-53 and LP2-55. These pages were too short for E090 but had appeared elsewhere in the project. LP2-50 contains no rune stream.

[E091](../results/E091-stream-transfer-d567e0f7f8b4.json) compared the pooled score against all 66 × 92 × 179 × 76 = **82,603,488** independent circular alignments by combining pair sums. On four synthetic trials the estimated keys recovered 343, 335, 354 and 359 of 413 positions. In each trial the true alignment ranked first without ties. On the manuscript **78,431,714 alignments scored at least as well as the original** (exact p = 0.949496, sensitivity adjustment ×10 capped at 1). The fitted stream failed this prediction. Reuse confined to longer pages, different starting phases and other language models remain open.

## Verification and next decision

The [word verifier](../scripts/verify_word_orbit.py) used second differences and explicit slope checks, then inverted matches at their source positions. It checked [3,128 control](../results/phase32_controls_validation.json) and [12,956 manuscript](../results/phase32_unknown_validation.json) rotation scores. A [second implementation](../scripts/verify_phase32_followups.py) replayed 13,581 short-word null scores, 23 observed stream fits and 69 sampled null fits. It rechecked every saved tail count and all five exact alignment distributions using different pair groupings. See the [verification record](../results/phase32_followups_validation.json). The implementations share GP conventions and source data. The selection adjustments are local to the specified families. Neither follow-up supplies independent historical validation.

The [process log](../results/phase32_processes.json) records six launches including a failed E090 serialization attempt. Converting a NumPy integer to a native integer allowed the retry with the same seeds and search. Total supervised time was 40.1 seconds with a sampled peak below 186 MiB, one worker, a 900-second batch limit and 180 seconds per experiment. The [test suite](../results/validation_phase32.txt) passed 148 tests. The [summary](../results/phase32_summary.json) records input-linked fingerprints. Completed runs remain registered for resume.

Next, test whether the scarcity of adjacent identical runes extends to a predictable relation between *different* runes. Select a relation on one page set and test it unchanged on another. Randomly relabel each page's alphabet to preserve every equality and word boundary. Require synthetic recovery and correction for relation selection before considering any inverse cipher.
