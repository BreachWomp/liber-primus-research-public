# Phase 34 — Do double runes mark a plaintext symbol?

**No new plaintext was verified.** In LP2-15 through LP2-22, all ten pairs of neighboring identical runes start strictly inside a lexical segment. A language model favored EA at those first positions, but that interpretation depended on LP2-19 and the training text. A reversible attack using EA failed on three reserved pages.

## The ten pairs

Offsets below count runes from zero on each page. The offset identifies the **first** rune of the pair. Segment positions count from one for readability. Each segment uses the canonical [E026 boundaries](attack_phase8_report.md). The first rune of each pair has at least one rune on either side within the segment. LP2-15 and LP2-17 had no pairs. All ten survive exclusion of page-edge fragments.

| Page | Offset | Ciphertext segment | Pair | Position |
| --- | ---: | --- | --- | ---: |
| LP2-16 | 89 | ᛈᚹᚷᚷ | ᚷᚷ | 3/4 |
| LP2-18 | 86 | ᛉᛇᚷᚠᛡᛡᛟᚢ | ᛡᛡ | 5/8 |
| LP2-19 | 17 | ᚱᚩᚩᛄ | ᚩᚩ | 2/4 |
| LP2-19 | 44 | ᛞᛁᚾᛗᛗᚳ | ᛗᛗ | 4/6 |
| LP2-19 | 109 | ᚪᛠᚻᚻᛋᚫ | ᚻᚻ | 3/6 |
| LP2-19 | 150 | ᛄᚷᚹᚹ | ᚹᚹ | 3/4 |
| LP2-19 | 211 | ᚦᛞᛞᛈᛝ | ᛞᛞ | 2/5 |
| LP2-20 | 241 | ᚩᛉᛉ | ᛉᛉ | 2/3 |
| LP2-21 | 158 | ᛖᛝᚦᛄᛄᚠᛚᚾᚩᛒ | ᛄᛄ | 4/10 |
| LP2-22 | 100 | ᛟᛠᛠᚪ | ᛠᛠ | 2/4 |

## From a global test to a local observation

[E097 plan](../experiments/marker_plan.json) and [results](../results/E097-marker-9fe4c7211e17.json). Use every pair on the 55 unknown rune pages, omit the page-initial rune as a possible second endpoint, and preserve numeric LP2-50. Fit GP symbol probabilities by segment length and position on Emerson I, III–IX. Each cell has 20 prior observations distributed by the global frequencies with 0.5 pseudocounts. For k hits on n eligible edges, the probability of a particular k-subset is proportional to the product of its marker odds. The normalization is the elementary symmetric polynomial of degree k. Compare with uniform k-subsets by log likelihood ratio.

The 86 second endpoints comprised 23 starts of multi-rune words, 44 interiors, 19 ends and zero singletons. All twelve positive controls found the correct NG, IA or EA marker and passed transfer. None of the 29 marker scores was positive on either manuscript split. M ranked first on the 42 even-page hits (maximum over markers p = 0.2692), then failed on the 44 odd-page hits (frozen p = 0.4122). Each used 9,999 pagewise placements.

[E098](../results/E098-marker-envelope-88c0c9454bec.json) and [E100](../results/E100-section-marker-b9a5515790bf.json) removed edges touching the first or last segment, leaving 83 hits. The [12 options](../experiments/marker_envelope_plan.json) combine NG, IA, EA, either endpoint, and exact or coarse position classes. The best common log ratio was −43.56. Allowing one option per section across [two E012 partitions](../experiments/section_marker_plan.json) gave −11.24. Allowing each page to choose freely gave +41.65, which supplies no rejection. Four synthetic checks passed in each experiment.

For any specified law P in the section family and uniform placement law U, the event that the maximum log ratio is at most −11.24 implies P/U ≤ exp(−11.24) pointwise. Its probability under P is at most 0.00001313. This conditional bound depends on the fitted position distributions and independent pages. It measures the fit of those models only. Section boundaries come from source groupings with uncertain cryptographic meaning.

## How strong is the local EA reading?

[E101 plan](../experiments/local_marker_plan.json) and [results](../results/E101-local-marker-5d8b4cf70b74.json). E100 prompted a local check. The largest of 120 scores was +7.9724 on LP2-15 through LP2-22 for the earlier endpoint, EA, and exact positions. Both injected controls recovered the selected region, direction and marker. Under uniform placement with per-page counts fixed, 37 of 19,999 draws attained at least this score after repeating the entire search (plus-one p = 0.0019). This controls the 120 choices within that search. The analysis was adaptive and does not correct for the research history.

[E102 stress tests](../experiments/marker_stress_plan.json) held that candidate fixed and compared it with each draw's maximum over the same family. These [results](../results/E102-marker-stress-c778eb86724b.json) reuse the manuscript.

| Change | p against 120-option maximum | Sensitivity ×5 |
| --- | ---: | ---: |
| Drop the page with most hits per group, LP2-19 here | 0.2861 | 1 |
| Move the hit pattern together within each page | 0.0025 | 0.0125 |
| Refit on Emerson X–XII | 0.4359 | 1 |
| Refit on six eligible LP1 plaintext fixtures | 0.9432 | 1 |
| Preserve the word-length distribution of earlier endpoints | 0.0011 | 0.0055 |

The LP1 fit contains only 18 EA observations. Both alternative fits weaken the case for this particular letter. The simpler [E104 count](../results/E104-interior-b82d08207faa.json) uses no training text. Uniform pagewise placement predicts 5.48 interior first endpoints. The exact chance of ten out of ten is 0.002323, or 0.04646 after Bonferroni correction across ten sections and both endpoints. [This feature was chosen after inspection](../experiments/interior_plan.json), so this is a descriptive diagnostic. It shares the same pairs with E101.

## Direct attacks

[E099 plan](../experiments/word_position_plan.json) and [results](../results/E099-word-position-4568fc87ea0e.json). For raw ciphertext or first differences with initial value zero, solve P = aX + K[slot] modulo 29 with a shared nonzero a. Slots count from the start, from the end or by length and index. Invert by subtracting K, dividing by a and integrating differences when needed. Optimize every slot on even pages, then freeze for odd pages. Unseen slots default to zero and are flagged. Six synthetic transfers achieved 99.86–100% rune accuracy. None of the six manuscript fits passed even the unadjusted discovery test (minimum p = 0.239 against 999 rotations).

[E103 plan](../experiments/reverse_marker_plan.json) and [results](../results/E103-reverse-marker-79786211f0b8.json). On LP2-15 through LP2-22, preserve each final rune as unresolved state. Let D[i] = C[i] − C[i+1] modulo 29. Zero yields EA. Otherwise P[i] = (a(D[i]−1) + K[j]) modulo 28. For encryption, EA emits zero and all others emit 1 + ((P[i]−K[j])/a mod 28). Add the steps backwards from the saved final rune. Try both cursor directions, counting or skipping zeros, periods 1–16 and all 12 units modulo 28. Maximize the 28 shifts per residue exactly under the smoothed external unigram score. EA sites contribute no score. Permuting only nonzero steps within each page preserves every marker location.

All four period-16 controls recovered the key and plaintext exactly apart from the declared anchors. Training on LP2-16, 18, 19, 20 and 22 gave p = 0.072 over 1,184 nonzero steps. The frozen key scored p = 0.521 on the 701 remaining nonzero steps of LP2-15, 17 and 21. These pages were reserved for this key fit but previously used in choosing the section. **No letter assignment is validated.**

## Reproduction and next decision

The [verifier](../scripts/verify_phase34.py) checked ten pinned files, 56 layouts, all 86 sites and the ten segments above, then used Newton identities to recompute the likelihood normalizers. It replayed all 19,999 E101 maxima, recomputed the E104 local probability by direct products and checked the E099 and E103 transformations. It shares the GP tokenizer and source data. Other null tails were recounted from saved draws. See the [validation record](../results/phase34_final_validation.json), [158 passing tests](../results/validation_phase34.txt) and [process measurements](../results/phase34_processes.json). Eight experiments took 26.10 supervised seconds, below 225 MiB sampled peak. One worker, 180 seconds per experiment, 900 seconds for the batch, 768 MiB ceiling.

Next, test whether repeated steps encode a property of *adjacent plaintext pairs* instead of one fixed letter. Freeze a reversible plaintext-feedback family and withhold nonzero-step scores from marker selection. Treat any further use of LP2-15 through LP2-22 as exploratory. No public novelty claim.
