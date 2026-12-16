# Phase 38 — What if F is encrypted while the key pauses?

**No new plaintext was verified.** The proposed rule is reversible. It forces a specific difference after any plaintext F. Four LP2 word pairs could represent OF THE under this constraint. The surrounding text did not support any of them. A separate count of adjacent repetitions strongly strains this rule under three explicit plaintext models.

## Rule and controls

Use GP indices with F = 0 and cursor j. Encrypt as Cᵢ = Pᵢ + Kⱼ modulo 29. Advance j only when Pᵢ is nonzero. To decrypt, subtract the current shift and advance on a nonzero result. Every step has exactly one inverse given the key and cursor. A terminal F still reads the current key value. Whenever Pᵢ = F and the stream continues,

    (Cᵢ₊₁ − Cᵢ) mod 29 = Pᵢ₊₁.

This holds for FF too. The implication goes one way. Observing a difference of 2 does not identify F followed by TH. Non-F plaintext can also give this difference.

[E123](../results/E123-hold-gate-6d8cc977047c.json) checked 34,226 toy cases, including all GP pairs with 29 initial shifts, and four new encryptions of previously used Emerson X–XII material. The [implementation](../src/liberprimus/hold.py) also reconstructs the shortest required key prefix from an alignment. Each historical interrupted fixture (LP1-03/04, LP1-14/15, LP2-56) violates the new identity even with arbitrary shifts. All three are reproduced by the earlier literal rule. This is a separate hypothesis for the unsolved pages.

The analysis retains LP2-00 through LP2-55 including numeric LP2-50, with 12,956 runes on 55 pages. Offsets count runes from zero. E026 lexical cuts define words for these tests. First and last segments are excluded from placement counts. Corpus training used Emerson I and III–IX.

## Direct tests of the key and the words

[E125](../results/E125-hold-keys-20fe8fcba6d9.json) tried 5,830 recipes per page. These included all rotations of 381 catalog cycles and three streams at offsets 0–255 (prime minus one, prime and integer totient), with either shift sign. The highest within-word bigram score through the first segment end at or beyond 60% selected a key. The frozen key and cursor predicted the suffix. All six planted plaintexts were recovered exactly. Each suffix beat all 399 matched shuffles.

On LP2, permuting nonzero suffix differences 4,999 times while retaining the prefix and all zero sites gave pooled p = 0.3484 (adjusted 0.6968). LP2-53 had the smallest page p at 0.0494, adjusted to 1 over the two endpoints and 55 pages. The saved winning strings are outputs of a search with no validated reading.

[E126](../results/E126-hold-cribs-ba80a717cf46.json) enumerated all placements of three common phrases. Under this rule the compatible counts are exact upper bounds given the cuts, regardless of key length. The null shuffles nonzero differences within each page and holds the zero locations fixed.

| Assumed reading | Length matches | Compatible | Null mean | Raw enrichment p |
| --- | ---: | ---: | ---: | ---: |
| OF THE | 61 | 4 | 2.06 | 0.150 |
| OF A | 18 | 1 | 0.73 | 0.526 |
| FOR | 705 | 23 | 24.46 | 0.652 |

The alternate LP2-35 cut changes the last two denominators to 17 and 706. No enrichment or illustrative binomial deficit passed correction over nine comparisons. OF THE counts in the empirical banks were 481/2,651 for Emerson and 1/19 for LP1, with very limited LP1 support. Adjacent pairs can overlap.

### Four local tests of OF THE

OF THE is [3,0,2,18]. Each surviving placement determines three successive shifts. [E127](../results/E127-hold-predict-e42e4d1c1fff.json) used them to predict all positions outside the four-rune phrase on each page. The last column includes the period scan and four placements.

| Page | Start | Ciphertext | Required shifts | Best period | Adjusted p |
| --- | ---: | --- | --- | ---: | ---: |
| LP2-07 | 134 | ᛞᛝ ᛞᛝ | 20, 21, 3 | 27 | 1 |
| LP2-11 | 47 | ᛚᚾ ᛄᛉ | 17, 9, 25 | 22 | 0.990 |
| LP2-20 | 28 | ᚪᛇ ᛉᚳ | 21, 12, 16 | 31 | 0.376 |
| LP2-33 | 123 | ᚾᚹ ᚾᛗ | 6, 7, 1 | 27 | 0.402 |

Periods 1 and 2 contradict the three distinct shifts in each row. At period 3 there are no missing key entries. On LP2-07 start the cycle [20,21,3] at phase 0, 1 or 2 at offset 124. After the ten runes ᚩᚷᚢᚾᚫᛖᚾᚣᛁᛖ those starts reach phases 1, 2 and 2 respectively at offset 134. OF THE requires phase 0. This rules out the reading for that cycle with no intervening reset. Period 3 likewise fails on LP2-11 and LP2-33. LP2-20 is compatible but has no verified reading.

For periods 3–32 the [scorer](../src/liberprimus/hold_score.py) sums over phase paths on both sides. A known shift implies an exact plaintext symbol and advance. Unspecified shifts are integrated as fresh uniform values on each visit, relaxing key consistency. The positional prior uses word length and offset. For each of 1,999 shuffles per page all adjacent two-rune word pairs stay pinned. The maximum over periods is recalculated. All four injected periods (5, 8, 13, 19) led their controls and beat all 199 corresponding shuffles. These are exploratory tests on reused pages. The null does not preserve adjacency outside the pinned positions.

## Evidence independent of a particular key

[E124](../results/E124-hold-delta-acec81675510.json) scored the difference after each possible F using training pair frequencies conditional on word lengths and positions. The score assumes fresh uniform shifts outside holds. All four synthetic texts beat their 399 pooled shuffles. Across 12,405 nonzero eligible differences in LP2 the pooled raw p was 0.0217, adjusted to **0.0651** over pooled, within-word and cross-boundary scores. The last two raw values were 0.1637 and 0.0268. This weak lead motivated the placement tests.

[E128](../results/E128-hold-bound-ddd0efc1f4ea.json) extends the earlier E094/E095 repeat calculation to the plaintext-dependent cursor. Divide each page into disjoint four-rune blocks, omitting trailing fragments and between-block edges only from this count. An FF pair always repeats. For any other edge starting with F there is no repeat. On each edge starting with a non-F rune a repeat occurs exactly when the plaintext difference equals the current shift minus the next shift. Only those edges advance the cursor.

Before each block allow any triple of shift differences, even one chosen from prior blocks and current layout. Minimize the probability of at least one repeat over all 24,389 triples. Under independent draws of plaintext blocks from the respective empirical bank, the conditional hit probability is always at least this minimum. Coupling each hit to a uniform draw gives a lower bound on the count by independent Bernoulli variables at these minima. The resulting lower-tail probabilities are conservative within each model.

| Empirical block bank | Minimum expected count | Observed out of 3,219 | Adjusted upper bound on lower tail |
| --- | ---: | ---: | ---: |
| Emerson | 149.23 | 54 | 1.76 × 10⁻¹⁹ |
| LP1 | 148.00 | 54 | 4.03 × 10⁻¹⁹ |
| Emerson by three internal word cuts | 100.48 | 54 | 5.67 × 10⁻⁷ |

The adjustment covers three tests. Four contiguous Emerson controls under layout-specific minimizing schedules yielded 85, 93, 92 and 84 hits. The bound assumes independent empirical blocks and no key adaptation to the current block. It cannot exclude different plaintext statistics, changed segmentation, feedback within a block, or a mechanism confined to a few pages. The pooled deficit was already known. Corrections throughout this report are within experiment families.

## Verification and next decision

The [verifier](../scripts/verify_phase38.py) checked source anchors and hashes, recalculated the observed difference scores, re-encrypted all 55 selected outputs, enumerated eligible sites, checked 120 phase scores by forward propagation, and recomputed nine minima by tensor contraction and the three tails by polynomial multiplication. It shares corpus tokenization and used stored null scores. See [verification](../results/phase38_validation.json), [177 passing tests](../results/validation_phase38.txt) and [process measurements](../results/phase38_processes.json). Six supervised jobs took 35.34 seconds with sampled peak below 187 MiB. One worker, 180 seconds per job, 900 seconds total, 768 MiB. Plans and seeds are in experiments/hold_*_plan.json.

Deprioritize a single encrypted-F additive clock for all LP2 pages. Next test how far the repeat bound survives when entire words are sampled at the observed lengths. This preserves within-word dependence and allows different prior key states at each word. Use matched controls before deciding whether any section merits additional key recovery.
