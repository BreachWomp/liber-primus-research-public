# Phase 41 — Can the preceding plaintext rune choose the next shift?

**No new plaintext verified.** Under the fixed one-rune rule, a six-rune plaintext sequence cannot occur twice on any one of the 55 LP2 rune pages tested. Only two pairs could accommodate a five-rune repeat. This conclusion about possible repeats is exact for the transcription and the specified cipher. The inference about the language depends on the comparison texts.

## Rule and a check by hand

Use the 29 Gematria Primus indices. With sign s in {+1, −1}, take X_i equal to C_i or (C_i − C_{i−1}) mod 29. Decryption gives

    P_i = s X_i + K[P_{i−1}] mod 29

Encryption recovers X_i = s (P_i − K[P_{i−1}]) mod 29. In difference mode it adds the previous ciphertext rune to recover C_i. K can have any 29 entries including repeated shifts. A previous plaintext rune may be F.

If ABCDE appears twice on one page, its four transitions AB, BC, CD, DE force the same four outputs X on both occasions. The very first output can differ. This necessary condition works with any initial state, table and sign per page. It even works for arbitrary deterministic output functions of a pair of plaintext runes. It requires a fixed mode on each page and uninterrupted processing of its rune stream.

[The complete scan](../results/E147-plain-stream-45ae449da0f7.json) finds just these possible pairs among 12,736 overlapping starts. Offsets count rune slots from zero on each page. The strings are **ciphertext**.

| Page | Starts | First | Second | Common output after the first rune |
| --- | --- | --- | --- | --- |
| LP2-07 | 90, 169 | ᛗᛝᚳᚻᛟ | ᛖᛝᚳᚻᛟ | raw ᛝᚳᚻᛟ |
| LP2-34 | 110, 147 | ᛏᛒᚷᛁᚢ | ᚪᚫᛉᛖᚾ | steps 1, 18, 4, 20 |

A repeated six-rune string would require matches at two consecutive pairs of starts on the same page. Neither pair has a successor. Matching four outputs does not guarantee a repeat. These are upper bounds. If the entire book uses one mode, only one of the two pairs remains. Word divisions play no role.

## Direct recovery and prediction

[E142](../results/E142-plain-front-398d3d44967f.json) starts each page with both previous values set to zero. A beam of 64 partial tables per sign and mode advances simultaneous page prefixes. The most frequently blocking missing entry branches into all 29 values. Ranking averages log probabilities from the E125 within-word bigram model and E141 position model, relative to uniform. The models use Emerson I and III–IX.

All four synthetic injections into E123 contiguous Emerson X–XII windows yielded exact training and reserved text. The search recovered 115 of 115 visited shifts. One unvisited slot (index 25 in control 1, zero-based) defaulted to zero. Each reserved test gave p = 0.005 with 199 shuffles. These are reused calibration texts.

[E143](../results/E143-plain-transfer-7261a66096b2.json) applied this search to 12,956 runes in LP2-00 through LP2-55. LP2-50 is numeric and retained separately in all results. Each fold reserved pages whose numeric ID modulo four equaled the fold. A fixed trained rule faced 4,999 permutations per fold of nonzero within-page steps, preserving the initial rune and every zero step. The inclusive upper tail includes the observation.

| Fold | Winner | p | Bonferroni ×4 |
| --- | --- | ---: | ---: |
| 0 | +step | 0.5052 | 1 |
| 1 | +step | 0.1900 | 0.7600 |
| 2 | −raw | 0.0666 | 0.2664 |
| 3 | +raw | 0.7532 | 1 |

The first two tables agree at 0 of 29 entries. The folds share training data. [E144](../results/E144-plain-sections-8ed63a60a984.json) tried two injections per E012 section with its last rune page reserved. Only 2 of 20 training texts and 3 of 20 reserved texts were exact. No section passed both gates, so this smaller training regime stopped before scoring unknowns. The beam can miss correct keys.

## Repeat bounds independent of the solver

[E145](../results/E145-plain-capacity-43ed58e81744.json) uses complete interior words under E026, excluding the two edge segments of each page. One shared table allows any particular three-rune word at most 6 times in raw mode or 5 in step mode out of 705 slots. AND occupies 12 of 100 such slots in eligible LP1 and 2,161 of 10,987 in training Emerson. With page-specific keys and modes the upper bound rises to 66. The LP1 plug-in binomial comparison then loses discrimination.

[E146](../results/E146-plain-distinct-fbd8997bad91.json) counts each occurrence beyond the first of a word on a page. For memory m, delete the first m outputs of each word. Distinct suffixes require distinct plaintext words. We allow the more permissive mode separately for each page and length. For m = 1, lengths 3–8 allow at most 12 repeats among 2,119 words. The four contiguous controls have 261/1,961, 238/1,872, 234/1,890 and 263/1,923. Removing the disputed cut at LP2-35 offset 80 yields 12/2,120. Independent empirical draws by length give adjusted lower tails of 1.62e−76 (Emerson) and 1.21e−200 (LP1). The small LP1 vocabulary can exaggerate repetition. E145 and E146 each correct 66 comparisons.

E147 removes both the lexical divisions and the assumption of independent words. The table counts overlapping substrings of length L beyond the first occurrence within each page. The last column uses independent uniform contiguous passages of matching page lengths from the 58,099-rune Emerson X–XII stream. Every start is enumerated and the page histograms are convolved, correcting for 4 cases × 11 scopes. LP1 is descriptive across 11 pages with 2,019 runes.

| Memory m | L | LP2 ceiling | Four matched controls | LP1 actual | Adjusted pooled lower tail |
| ---: | ---: | ---: | --- | ---: | ---: |
| 1 | 4 | 83 | 580, 682, 594, 594 | 216 | 4.94e−60 |
| 1 | 5 | 2 | 302, 384, 309, 318 | 154 | 5.35e−50 |
| 2 | 6 | 2 | 172, 259, 191, 188 | 111 | 3.50e−23 |
| 3 | 7 | 2 | 110, 175, 127, 115 | 76 | 2.56e−13 |

For m = 1 the two tests each flag nine of ten sections. LP2-54_55 remains inconclusive. The controls include random table encryption, inversion and direct checks of the inequality. The tail probabilities are conditional on this reference corpus. They do not measure the probability that a cipher is true.

## Rotating tables

[E148](../results/E148-plain-period-aece7cc5e058.json) allows a different shift table for every position modulo a common period T from 2 through 64. Each page can choose its own tables, initial phase, mode and sign. Only repeats at separations divisible by T count. All 126 injected cases passed. Tests use lengths four and five and correct 126 comparisons within each of two alternative reference models. One samples independent contiguous pages as above. The other enumerates all 45,144 contiguous volume starts with no gaps, maintaining dependence across pages. A count of zero in this finite collection describes its support only.

At length four both comparisons fall below 0.05 after correction for T = 2–17, 19–21, 23, 26 and 30. At T = 17 the cap is six, the independent adjusted tail is 0.0262 and five volume starts fit the cap. The test loses sensitivity as T increases. A surviving period is not positive evidence of a key.

## Scope and reproducibility

These are exploratory tests on reused pages. The constraints assume unchanged rune order and no extra state within a page. Irregular pauses or shifts driven by an additional key stream can break the implication. A simple running shift C_i = P_i + S_i with S_i − S_{i−1} = f(P_{i−1}) already gives ΔC_i = P_i + f(P_{i−1}) − P_{i−1}, covered by the step case. A different possibility applies the running shift to ΔC instead, predicting a constraint on second differences.

Plans and seeds are in [experiments](../experiments/) under plain_*_plan.json. The append-only log pins code, data dependencies and outputs. No source was changed. Seven supervised runs took 96.68 seconds with one worker and 192 MiB peak sampled memory. [Independent validation](../scripts/verify_phase41.py) checked hashes, source anchors, 220 scalar inversions and scores, six pooled word laws by a separate generating function, E147 sliding distributions and all 130 pooled stream capacities and lower tails from saved distributions. The periodic volume histograms were checked for totals and tails. [All 193 tests passed](../results/validation_phase41.txt).
