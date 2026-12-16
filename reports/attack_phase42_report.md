# Phase 42 — Running shifts and second modular differences

**No new plaintext verified.** A running shift applied to ciphertext steps makes a strong prediction. On a given page, identical plaintext pairs must produce identical second differences. Even with unknown initial states and free tables per page, the transcription allows only **four** repeated five-rune sequences and **zero** repeated six-rune sequences within pages under this rule. The four possible matches have ordinary frequencies in matched randomizations.

This report belongs to the branch descending from phase 41 on plaintext feedback. Experiment numbers and phase numbers are local to this research line. Use full filenames and output hashes for identification.

## Derivation

All arithmetic is modulo 29. Let D_i = C_i − C_{i−1} and Q_i = D_i − D_{i−1}. Suppose D_i = s P_i + S_i, with s equal to +1 or −1, and S_i − S_{i−1} = f(P_{i−1}). Then

    Q_i = C_i − 2 C_{i−1} + C_{i−2}
        = s(P_i − P_{i−1}) + f(P_{i−1})
    P_i = s Q_i + K[P_{i−1}], where K[x] = x − s f(x).

The [inverse](../src/liberprimus/curvature.py) adds s(P_i − K[P_{i−1}]) to the preceding step, then adds that step to the last ciphertext rune. This includes any of 29 choices for each table entry. A running shift applied to raw ciphertext was already covered in [phase 41](attack_phase41_report.md).

## Direct attempts

[E149](../results/E149-curve-fit-04098d041f28.json) adapted the E142 beam of width 64 to both signs on the step stream. Previous plaintext, ciphertext and step start at zero per page. Four E123 Emerson X–XII windows were encrypted via the running shift. Three were recovered exactly. Control 1 had 4 training and 12 reserved errors. The search recovered 114 of 115 visited shifts. All four reserved scores beat 199 shuffles each, meeting the predefined gate. A high score alone can coexist with errors.

On LP2-00 through LP2-55, each fold withheld pages by numeric ID modulo four. We preserved all 12,956 runes on 55 pages and kept numeric LP2-50 separately. E026 cuts affect scoring only. Each test shuffles nonzero first steps within reserved pages, keeps the first rune and exact zero positions, then recomputes Q. The score combines E125 transitions and E141 position probabilities trained on Emerson I and III–IX.

| Fold | Sign | Inclusive upper tail against 4,999 shuffles |
| --- | ---: | ---: |
| 0 | − | 0.3252 |
| 1 | − | 0.2572 |
| 2 | − | 0.8276 |
| 3 | + | 0.4520 |

After four comparisons all adjusted values are one. Same-sign tables agree at 0, 1 and 1 of 29 entries. The folds share training data.

[E154](../results/E154-curve-visible-25942b90e8d1.json) also allowed P_i = M[h] Q_i + K[h], with 812 invertible affine choices per row. The visible selector h is a preceding step or ciphertext rune. For each row we exactly maximized the E141 positional score on one parity of pages and predicted the opposite parity. The initial two positions were reconstructed with zero padding and excluded from scoring. All six pooled synthetic trials recovered every row (174/174). The same matched shuffle scheme gave the following results.

| Selector | Even to odd p | Odd to even p | Smallest p across scopes |
| --- | ---: | ---: | ---: |
| Previous step | 0.8734 | 0.4910 | 0.0336 |
| Previous ciphertext | 0.8890 | 0.6882 | 0.0646 |
| Penultimate ciphertext | 0.1762 | 0.1294 | 0.0458 |

None passed the correction across 66 comparisons. These tests use four earlier calibration texts and manuscript pages already explored in previous phases.

## A necessary condition independent of solver quality

A repeated plaintext sequence of length L forces its last L−1 outputs Q to repeat. Count every occurrence beyond the first on the same page, including overlaps. The number of repeated output suffixes is an upper bound because each distinct suffix requires a distinct plaintext sequence. The rule can even be an arbitrary deterministic function of the previous and current plaintext rune.

[E150](../results/E150-curve-bound-2504756250d7.json) first excluded starts at rune offset zero because Q at offset one needs an initial value. [E155](../results/E155-curve-profile-54be62654c4d.json) then checked all possible first missing outputs, maximizing separately per page and length. The limits for five and six hold for the entire pages, including offset zero.

| L | Second difference ceiling, starts ≥ 1 | Four matched natural samples | Eligible LP1, 11 pages | Adjusted lower tail |
| ---: | ---: | --- | ---: | ---: |
| 4 | 59 | 575, 678, 586, 590 | 212 | 4.03e−71 |
| 5 | 4 | 302, 382, 305, 315 | 151 | 4.55e−47 |
| 6 | 0 | 172, 257, 190, 187 | 108 | 1.18e−25 |

All possible matches for five plaintext runes are shown below. Starts count rune slots from zero on each page. The two strings are **ciphertext**. A common output is necessary but insufficient for common plaintext.

| Page | Starts | First | Second | Four common Q values |
| --- | --- | --- | --- | --- |
| LP2-11 | 193, 263 | ᚦᚩᚾᛟᛁ | ᚹᚳᚻᛖᚩ | 21, 5, 7, 4 |
| LP2-25 | 183, 224 | ᚹᛇᛠᛞᚣ | ᚦᚣᚩᛒᛁ | 27, 11, 8, 8 |
| LP2-42 | 34, 262 | ᛚᚾᛏᛚᚢ | ᚹᛞᛠᚢᚾ | 5, 18, 26, 6 |
| LP2-48 | 254, 264 | ᛇᚩᛋᚻᚫ | ᚠᚢᛞᚣᚪ | 13, 21, 10, 24 |

The E150 comparison enumerates uniform contiguous passages of length page size minus one in the 58,099-rune Emerson X–XII stream, independently per page. Exact histograms are convolved with integer weights. We correct for three lengths and eleven scopes. The size of the lower tail is specific to this reference corpus. Nine of ten sections show a shortfall at length five. LP2-54_55 remains inconclusive. The LP1 counts are descriptive.

## How much can the rule change?

* [E151](../results/E151-curve-filters-195bef0e6a02.json) maximized the cap over all 841 outputs C_i − a C_{i−1} − b C_{i−2} independently per page and length. This permits any plaintext pair table after filtering. At lengths 4, 5 and 6 the pooled caps are 325, 102 and 38. A common filter would allow only 93, 8 and 3. Each pooled page-specific cap has adjusted lower tail below 6e−9 under E150. Earlier E033 scored a finite linear family directly. This extension constrains arbitrary pair functions.
* [E152](../results/E152-curve-guard-05a4b1a88b4b.json) allows arbitrary output at a plaintext marker and the next two positions. A clean window includes its left guard rune. With marker F the four control samples still contain 255, 339, 263 and 270 clean five-rune repeats. Even choosing a marker separately per plaintext page to minimize repeats yields 30, 40, 38 and 41. The second-difference cap of four has adjusted lower tail 6.09e−5 in that permissive model. Combining free marker and free filter loses discrimination. The correction covers 12 comparisons. A lasting key change after a marker lies outside the local exception model.
* [E153](../results/E153-curve-ratio-d6abdf276d44.json) uses D_i = S_i(P_i − r) with nonzero scale updated by multiplying by a function of the previous plaintext. Zero steps identify r. Where the previous step is nonzero, D_i / D_{i−1} depends only on the plaintext pair. Otherwise use a separate sentinel even if the scale resets. The respective caps are 78, 3 and 0. E155 confirmed 3 and 0 with the missing boundary output allowed.
* E155 compares coincidences of symbols, pairs, triples and within-page four-gram excess with 4,999 matched first-step permutations. Four repeated Q blocks had a raw upper tail of 0.1806 against a mean of 2.16. Three ratio matches gave 0.4910. Nothing passed the two-sided correction over 88 comparisons. These randomizations assess accidental matches. The natural passage comparisons ask how many repeats a proposed plaintext would require.

## Limits and record

The claims assume the existing GP transcription, sequential reading and fixed rules in the stated scopes. They do not constrain every possible language or cipher. Evidence favors moving away from a fixed pair rule. A next test could let an interruption change the state permanently, using a count of preceding plaintext markers as the phase. Such a counter can make equal clean windows encode differently.

Seven [frozen plans](../experiments/) named curve_*_plan.json specify parameters and seeds. Each run used one worker with a 185-second watchdog and a 768 MiB sampled memory limit. Total supervised time was 101.69 seconds, peak sampled usage 261.73 MiB. The [separate verifier](../scripts/verify_phase42.py) checked hashes and source anchors, 970 page inversions and prediction scores, 138,765 filter counts, the boundary maxima and 21 pooled tails from stored laws. It does not re-run the search or generate fresh permutations. [All 198 tests passed](../results/validation_phase42.txt). No new source bytes were retrieved.
