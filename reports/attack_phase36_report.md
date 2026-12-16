# Phase 36 — Does the cipher restart at word boundaries?

**No new plaintext was verified.** Across 55 unknown LP2 rune pages, only two pairs of complete 2–8 rune segments repeat on the same page. This puts a hard constraint on any deterministic cipher that restarts with the same effective state for each word of a given length on a page. A separate reversible attack that resets only plaintext feedback failed on reserved pages.

## What a full restart would require

[E114](../experiments/word_equality_plan.json) used E026 lexical cuts. Physical line breaks alone do not split words. We omitted the first and last segment of each page from the equality tests to avoid fragment ambiguity. Numeric LP2-50 remains in the source record. We call these interior segments words for brevity. A one-to-one correspondence with plaintext words is an assumption.

Among **2,562** eligible words the only exact within-page matches were these [two pairs](../results/E114-word-equality-1f32f3d8bd75.json). Positions are zero-based rune offsets.

| Page | Rune offsets | Ciphertext |
| --- | --- | --- |
| LP2-07 | 134, 136 | ᛞᛝ |
| LP2-19 | 20, 219 | ᚪᛟ |

Equal plaintext words must produce equal ciphertext words under a deterministic full restart. Even an arbitrary additive offset applied after each word transformation preserves its sequence of differences. An arbitrary nonzero multiplier and offset preserve its shape after subtracting the first rune and normalizing the first nonzero contrast to one.

| Required invariant | Lengths | Observed pairs | Mean plaintext duplicates, Emerson | Mean plaintext duplicates, LP1 |
| --- | ---: | ---: | ---: | ---: |
| Exact word | 2–8 | 2 | 525.6 | 719.5 |
| Same differences | 3–8 | 8 | 302.0 | 490.7 |
| Same affine shape | 4–8 | 2 | 35.6 | 218.4 |

The means use independent draws conditional on exact segment lengths from Emerson I and III–IX or six eligible LP1 plaintext fixtures. None of the 9,999 draws per model had as few plaintext duplicates as the observed number of matching ciphertext pairs in any pooled test. The plus-one lower tail adjusted over 66 tests is 0.0066 for each. The two broader invariants give conservative tests because unrelated words can also match. Neither comparison is an identification of the plaintext language.

### An upper bound without a language model

[E117](../experiments/phase_capacity_plan.json) groups words by page, length and starting key phase. A single plaintext word can occupy at most one ciphertext category in each group. Its total frequency therefore cannot exceed the sum of the largest category sizes. For r plaintext words, sum the r largest sizes instead. This argument needs determinism in each group and the stated segmentation. It requires neither independence nor a dictionary.

For a full restart there is just one phase. Any one two-rune word, for instance THE under the GP encoding TH + E, can occupy **at most 56 of 443 positions (12.6%)**. Any one three-rune word can occupy at most 55 of 705 (7.8%). In the small LP1 comparison, THE occupies 28 of 116 two-rune positions (24.1%). The LP2 cap remains 56 if the alternate LP2-35 cut at offset 80 is used. LP1 frequency is a comparison, not a required property of LP2.

### What changes with a periodic key?

[E116](../experiments/phase_equality_plan.json) allows a different mapping at each phase of a period from 1 to 64. The phase advances by rune or by lexical segment, including singletons. A page may start at any phase. Within a group of n positions with fixed length, let pᵢ be an empirical token probability. The first three exact probabilities for the number of duplicate pairs are the coefficients of u⁰, u¹ and u² in

    n! [z^n] ∏ᵢ (1 + pᵢ z + pᵢ² z² u / 2).

A triple already contributes three pairs. Terms above degree two in u can therefore be dropped when comparing to the two observed matches. Multiply these truncated polynomials across groups. The lower tail is an upper bound on the chance of such a low ciphertext match count under a fixed deterministic mapping and the stated independent token model.

[Results](../results/E116-phase-equality-54be996496e4.json) after Bonferroni correction across two clocks, 64 periods and two empirical banks are below 0.05 for the following periods.

| Clock | Emerson | LP1 |
| --- | --- | --- |
| Rune index | 1–51 and 53 | 1–64 |
| Word index | 1–31 and 33 | 1–37 |

This does **not** give a minimum key length. The results are model-dependent and nonmonotone. A cursor that skips content, depends on earlier ciphertext, or changes the mapping within a phase breaks the premise. Sparse LP1 vocabulary can overstate rejection. The [contiguous-text checks](../results/E117-phase-capacity-48bb2b736336.json) preserve actual prose order. At period 32 on the rune clock, three held-out Emerson windows give 42, 33 and 40 equal pairs at equal phase, compared with zero in LP2. Those windows have different length profiles and are descriptive only.

## Do double runes stop at a word cut?

[E111](../experiments/boundary_transfer_plan.json) stopped at its [control gate](../results/E111-boundary-transfer-03deb354fb24.json). We had required the frozen E106 pooled rule to produce a repeat deficit. Its prediction at cuts actually averages 130.73 hits, above the uniform benchmark of 99.21. The relation score detected all four injections. The original gate was retained in the log. [E112](../experiments/boundary_split_plan.json) separated the two control mechanisms before any manuscript scoring. Three of four new relation controls and four of four deficit controls passed their respective corrected thresholds.

* [E112 results](../results/E112-boundary-split-b13937c2e8ba.json) show 23 repeats at 2,877 lexical cuts. The mean is 99.20 over 4,999 independent within-page shuffles of equal-length words with both page fragments pinned. No shuffle gave as few (adjusted p = 0.0044 across 22 tests). The best pooled E106 relation scored p = 0.5368 against the same shuffles. None of the frozen relation scores survived correction. On LP2-15 through LP2-22 there were zero repeats at 434 cuts.
* [E113](../experiments/cut_specificity_plan.json) asks whether word cuts carry a **separate** effect after conditioning on the existing repeat deficit. Its [exact calculation](../results/E113-cut-specificity-361ebb849b7e.json) places each page's repeat count uniformly over all adjacent pairs, then convolves the hypergeometric laws. The expected count at cuts is 19.00, two-sided p = 0.359. The alternate LP2-35 cut gives p = 0.357. LP2-15 through LP2-22 has 2.31 expected and p = 0.143. None survives correction over eleven scopes.

The two comparisons answer different questions. Shuffling full words changes the total number of repeats. Conditioning on the total isolates where they occur. The data support a general repeat shortage that extends across word boundaries. They provide no clear evidence of an additional boundary effect.

## Direct attack with continuing state

[E115](../experiments/state_reset_plan.json) tested a distinct partial restart. In either direction use Dᵢ = Cᵢ − Cᵢ₋₁ modulo 29, starting from ciphertext zero. Let the base be h at a word start and aPᵢ₋₁ + b elsewhere. Then Pᵢ = base + Kᵢ Dᵢ modulo 29. To invert, subtract the base, divide by the nonzero multiplier Kᵢ, and accumulate the differences. Both ciphertext and key phase continue across cuts. This family escapes the full-reset equality argument.

Fit word starts for periods 1–8 on even pages plus LP2-19. Retain four start fits per direction and test all 812 affine relations for each, using Emerson within-word bigrams. Freeze one fit per scope. The test score uses only nonzero differences inside words. Permute nonzero differences separately at starts and interiors, pinning the first difference and every zero. All eight synthetic texts and keys were recovered exactly. The [manuscript results](../results/E115-state-reset-2a3cd7b1ab23.json) use 1,999 permutations each.

| Training and test scope | Reserved nonzero interior positions | Raw upper-tail p |
| --- | ---: | ---: |
| All 55 rune pages | 4,759 | 0.4125 |
| LP2-15 through LP2-22 | 542 | 0.1390 |
| Other 47 pages | 4,217 | 0.6065 |

All three adjusted values are 1 across 21 possible group and complement choices. The training shortlist is heuristic. The material and target section have been examined in earlier work.

## Reproduction and next decision

The [verifier](../scripts/verify_phase36.py) checked ten pinned files and 56 LP2 layouts, replayed the 4,999 pooled cut counts and all 5,997 manuscript transfer draws, and verified 174 page inverses and scores. It recomputed all 256 phase bounds using weighted integer counts of ordered strings and checked the capacity sums and literal ciphertext matches. E114 simulation tails were recounted from saved histograms. Corpus tokenization is shared. See the [verification record](../results/phase36_validation.json), [167 passing tests](../results/validation_phase36.txt) and [process measurements](../results/phase36_processes.json). The seven supervised launches used 24.83 seconds and less than 188 MiB sampled peak. One worker, 180 seconds per job, 900 seconds for the batch, 768 MiB ceiling.

Next, test whether individual common plaintext tokens can recur at the same key phase after selective F interruptions. Use exact possible cursor advances and validate on the known interrupted examples before applying constraints to LP2. Do not equate lack of exact ciphertext matches with proof of a particular key or cipher.
