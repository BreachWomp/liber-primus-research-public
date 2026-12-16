# Phase 40 — Can switching shifts hide the repeat deficit?

**No new plaintext was verified.** The apparent lead on LP2-29 failed to predict the five other pages of its section. A second attack allowed a different shift for every preceding ciphertext rune. It recovered all 29 shifts in each of four pooled controls and failed to transfer on LP2.

There is also a conditional constraint on much broader families of keys. If words are sampled independently at their observed lengths from any one of three specified token banks, the first two differences within a word strain even arbitrary mixtures of additive schedules chosen before reading that word. This result is sensitive to the plaintext model. A test allowing the bank itself to change per word had no useful power.

## Direct attacks

### Switch after reading a plaintext rune

[E139](../results/E139-mix-feedback-3247f35d48dc.json) tested 11,774 parameter combinations per page. For GP indices modulo 29 let D be the current ciphertext rune minus the preceding one. Both previous values start at zero on each page. The [rule](../src/liberprimus/switch.py) is

    Pᵢ = sign × Dᵢ + K[class(Pᵢ₋₁)]
    Cᵢ = Cᵢ₋₁ + sign × (Pᵢ − K[class(Pᵢ₋₁)])

Seven binary partitions include parity, GP index primality, the upper half, prime value modulo four, vowel groups, F alone and frequent symbols. We tested two signs and all 841 shift pairs. The prefix ends at the first lexical segment end reaching 60% of the page. Emerson initial and within-word transition probabilities select one rule on this prefix. The prediction test freezes that rule and state and shuffles nonzero differences only in the suffix, including the join. All zero locations remain fixed.

Thirteen of 14 injected plaintexts were recovered exactly. One F-only case selected shift 20 instead of 28. All 14 suffix scores beat 199 shuffles each. On the manuscript the pooled raw upper-tail p was 0.1464. LP2-29 had the lowest individual p at 0.0026 (0.1456 after 56 comparisons). Its rule subtracts the difference from 27 after an even plaintext index and from 3 after an odd one. Its 109 reserved positions yielded no verified reading.

[E140](../results/E140-mix-transfer-160e71949457.json) applied each frozen page rule to the other pages of its E012 group, without fitting any new parameters. The first nine groups form a disjoint partition. The anchor page is excluded. We retained each recipient's first ciphertext rune and all zero differences. Two injected five-page groups passed at p = 0.002 each. These controls reuse the selected rule and earlier Emerson material.

| Anchor | Recipients | Raw upper-tail p | Adjusted over 55 anchors |
| --- | --- | ---: | ---: |
| LP2-29 | LP2-27, 28, 30, 31, 32 | 0.4778 | 1 |
| LP2-22, lowest p | LP2-15 through LP2-21 | 0.0090 | 0.495 |

### Switch after reading a ciphertext rune

[E141](../results/E141-mix-lookup-1749337b36b9.json) substituted K[previous ciphertext] for the binary switch. For each of the two signs, the previous ciphertext is known, so every table entry can be optimized separately under a positional score. This is an exact search over 29 independent choices for each of 29 rows. The model uses Emerson frequencies by word length and offset, with smoothing and a marginal distribution at the two page fragments.

We fitted on even pages and predicted the odd pages, then reversed the roles. The key stays fixed within each scope. The 4,999 shuffles per test page preserve the first rune and all repeats. The first position is omitted from the test score. The four pooled controls recovered every shift with p = 0.005 each. LP2 pooled p values were 0.1454 and 0.4664. The smallest section value was 0.021 for training on LP2-54 and testing LP2-55. It becomes 0.462 over 22 comparisons. Small groups have fewer samples per key entry.

## A constraint on mixtures chosen before the current word

[E135](../results/E135-mix-envelope-b3c4eaadf161.json) and [E136](../results/E136-mix-robust-7ddd1e90d806.json) used 2,685 complete interior E026 segments of length 2–10. Let the plaintext token be a fresh empirical draw conditional on length. A schedule may change on every word and depend on past history, page and layout. The sign is fixed for a test. Within a word the key either advances at each rune or holds at plaintext F, which is encrypted. E136 allows that choice to change per word.

For each observed internal difference assign a nonnegative factor. Compute its expected value over possible tokens for each choice of key increment. With F holds, split observations by consumed slot and maximize each slot separately, retaining the fixed contribution of a hold. Divide by the largest expected value. This gives a conditional expectation at most one for every allowed schedule and any mixture of those schedules. Averaging the factors inside a word preserves the property. Multiplying over words yields a nonnegative statistic with expectation at most one. For a product of exp(L), Markov's inequality gives a conservative upper tail of min(1, exp(−L)). The [implementation](../src/liberprimus/mixture.py) uses a numerical search for informative factors. Validity depends on the checked expectation bound, even if the numerical search is suboptimal.

E135 used the Emerson training bank, two reference repeat probabilities and two ways of aggregating positions, with fixed clocks. All eight adjusted bounds were below 0.000022. E136 tested both signs, four bank choices and eleven scopes. The pooled ordinary-sign bounds were 0.00000162 for Emerson I and III–IX, 0.00000371 for Emerson X–XII, and 0.475 for LP1. No individual section passed the 88-test threshold. The alternative LP2-35 cut did not change the pooled interpretation.

### Two consecutive differences

[E137](../results/E137-mix-pairs-c204887754ae.json) tried to fit the 841 outcomes jointly. In the two training-bank control sets it detected zero of 100 simulated low-repeat examples per sign and stopped before manuscript scoring. [E138](../results/E138-mix-product-aa7496511f8f.json) used a smaller set of candidates derived from the first two marginal factors, including their product, and normalized each choice by its joint expectation over all 841 increment pairs, both clocks and every allowed bank. It scores 2,242 words of lengths 3–10. Consecutive differences need not be independent within a word. The reference distribution uses a repeat probability of 1/150, motivated by the previously known LP2 deficit, and uniform nonzero steps.

| Token source | Adjusted bound, positive sign | Adjusted bound, negative sign | Reference detections out of 100, by sign |
| --- | ---: | ---: | ---: |
| Emerson training | 0.00000428 | 0.000000361 | 100, 100 |
| LP1 eligible interiors | 0.00266 | 0.00433 | 36, 57 |
| Emerson X–XII | 0.0000120 | 0.0000103 | 97, 98 |
| Bank may change every word | 1 | 1 | 0, 0 |

No model-consistent control crossed the threshold in 100 draws per case. The power column concerns a specific synthetic alternative. The LP1 result uses a small empirical bank. The unrestricted bank mixture is inconclusive. These tests do not cover arbitrary prose dependence or shifts that react to the current word while it is being read. The E139 and E141 attacks deliberately address two examples of that latter case.

## Verification and next decision

The [verifier](../scripts/verify_phase40.py) rechecked source anchors and hashes, marginal bounds, 161,472 joint shift constraints, pooled log scores and 671 page inverses with scalar scoring. It shares corpus tokenization and used stored randomization draws. See [verification](../results/phase40_validation.json), [188 passing tests](../results/validation_phase40.txt) and [process measurements](../results/phase40_processes.json). Seven supervised jobs used 72.14 seconds and less than 212 MiB sampled peak. One worker, 180 seconds per job, 900 seconds for the batch, 768 MiB. All 56 LP2-00 through LP2-55 layouts remain represented, including numeric LP2-50. Plans and seeds are in experiments/mix_*_plan.json.

The data have been inspected in earlier searches. Corrections apply within the specified families. The next direct test should let the previous plaintext rune select a free shift table. Unlike E141 the state is then hidden during fitting. Benchmark key recovery and distinguish unvisited entries from wrong entries before scoring any LP2 candidate.
