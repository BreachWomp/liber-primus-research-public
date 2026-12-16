# Phase 39 — Is the cipher avoiding repeated runes?

**LP2 strongly suppresses adjacent matches. The evidence cannot establish intent.** Simple local swaps and fixed displacements predict side effects missing from the manuscript. A reversible marker cipher recovered all planted examples but failed to predict the ends of LP2 pages. No new plaintext was verified.

[Earlier E001](research_report.md) found 86 equal neighbors where page-wise count-preserving shuffles averaged 439.17. This known deficit motivated the tests. The 12,901 within-page edges give a repeat rate of 0.667%. The 55 rune pages are LP2-00 through LP2-55 excluding numeric LP2-50, which remains in all source records. Offsets are zero-based. Each experiment has its own correction family and uses previously inspected data.

## Which interventions leave detectable traces?

[E133](../results/E133-avoid-repair-c250dba801fa.json) started with independent uniform proposals on each page. On a proposed repeat, intervene with probability 0.81. This rate was calibrated to the known shortage. Move left to right. We compared three proposed interventions against 1,999 simulations per model. The step statistic sums the largest frequency of any nonzero modular difference on each page. It allows a different favored difference on each page.

| Mechanism | Repeated neighbors | Equal runes two places apart | Sum of page peak step counts |
| --- | ---: | ---: | ---: |
| LP2 | 86 | 435 | 801 |
| Exchange second copy with following rune if available | 98.9 | 788.3 | 799.9 |
| Shift second copy by a fixed nonzero amount | 84.2 | 452.8 | 886.1 |
| Replace second copy uniformly among 28 alternatives | 84.3 | 453.6 | 801.2 |
| Uniform nonzero steps, observed repeat locations fixed | 86 | 453.3 | 801.4 |

Exchanging AAB yields ABA. This predicts too many distance-two matches. A fixed displacement concentrates too many steps at one value. Each mismatch has adjusted p = 0.011 with two-sided plus-one tails and Bonferroni across 11 comparisons. The other checks did not reject. These are exploratory generative models. The swaps and overwrites alone do not define a decoder. The tests assume independent uniform proposals and do not rule out more complex repairs.

[E132](../results/E132-avoid-spacing-a29efc82fbf0.json) found no regular clock for the exceptions. We scanned periods 2–64 and all residues, counting from page starts, from nine E012 section starts or continuously over rune pages. In 9,999 placements preserving each page's count the scan p values were 0.228, 0.723 and 0.861. All three clocks use every residue modulo 5, 8 and 13. The closest two repeat starts are six positions apart. LP2-27 has second-rune indices 84 and 90. Therefore a strict rule requiring more than six positions between starts within a page fails. A scan over seven proximity thresholds gave p = 0.280. Page-to-page count dispersion gave p = 0.578. All five adjusted values are 1. The periodic and clustered controls passed.

## Can we reverse a deliberate avoidance rule?

[E129](../results/E129-avoid-swap-7d5444be6f95.json) first forms A = P + K modulo 29. At every position after the first, exchange the two output labels equal to the previous ciphertext and M + K, where M is a designated plaintext marker. The operation is its own inverse. A match with the preceding ciphertext occurs exactly when P = M, including when both labels coincide. The cursor always advances. This [rule](../src/liberprimus/avoid.py) can explain a low rate if M is rare.

On 12 matched synthetic pairs the ordinary additive version produced 129 repeats and the modified version produced 10. All 12 modified texts and markers and all 12 ordinary texts were recovered exactly. The examples reuse previously inspected Emerson X–XII material.

On each page we tried all 29 markers and an ordinary baseline on the 5,830 E125 keys, rotations, stream offsets and signs. The first segment end at or after 60% separates fitting from prediction. We froze both prefix winners and compared suffix bigram scores to 4,999 shuffles preserving the prefix, every repeat location and nonzero suffix differences as a multiset. The pooled raw upper-tail p values were 0.750 for the new rule, 0.579 for improvement over the best ordinary prefix fit, and 0.620 for improvement over the identical key without the exchange. The smallest page p was 0.004 on LP2-25 (0.672 across 168 tests). No reading passed. This limits the specified catalog search.

## Why the positions alone cannot identify the mechanism

[E134](../results/E134-avoid-identity-ce50d0c84542.json) gives an exact counterexample to identifying deliberate replacement from ciphertext alone. With uniform proposals and intervention rate r, the previous rune recurs with probability q = (1−r)/29. Each different rune has probability (1−q)/28. The observed rate corresponds to r = 10407/12901, about 80.67%, **only within this model**.

Consider independent plaintext symbols with a marker of probability q. Start each page with a uniform independent additive shift. At later positions encode the marker as the preceding ciphertext. Map the other 28 symbols bijectively to the other 28 outputs by independently rotating their sorted ranks. A known rotation gives a unique inverse. With independent uniform rotations each different output again has probability (1−q)/28, regardless of the relative frequencies of nonmarkers. The E129 exchange also has this distribution when the nonmarker plaintext is uniform and shifts are independent uniform. We checked 1,390,173 transitions at each of two rates by integer arithmetic. A skewed nonmarker example breaks the E129 equivalence.

The same initial and conditional probabilities give the same distribution for entire pages under these examples. An ordinary cumulative sum of independent plaintext steps with probability q at zero and the remaining mass spread uniformly has the same law too, without testing for collisions. Real prose, reused keys and external constraints could distinguish mechanisms. These examples establish ambiguity under specified assumptions.

## How much does word structure change the previous bound?

[E130](../results/E130-avoid-words-cf730caf9cb9.json) follows E128 by sampling entire Emerson words independently at the observed lengths. A local key can depend on length and prior data, with no access to the sampled word. Consider only internal edges of 2,737 complete interior E026 segments of length 2–14. **59 words** contain a repeat, with 60 repeated edges. This statistic differs from the 54 four-rune blocks in E128.

For each active key difference, index the words in which it forces a repeat. Minimize the size of the union, with empirical token multiplicities. An encrypted F followed by F forces a hit. Other F holds consume no edge target. [Branch and bound](../src/liberprimus/avoid_words.py) was exact for lengths 2–10. Longer words contribute only unavoidable hits to the lower bound. The minimum expected counts are bounded below by 31.51 for ordinary shifts and 48.06 for encrypted F holds. Neither lower bound creates a contradiction with 59. All 22 pooled and section lower-tail tests gave adjusted p = 1. The alternate LP2-35 cut changes each bound by less than 0.01. Minimizing simulations yielded 29 and 49 hits, while deliberate avoidance yielded zero. Empirical support is sparse and all word joins are omitted. The stronger E128 finding depends on the block model and sample space.

[E131](../results/E131-avoid-profile-d2e0235bd53c.json) tested the actual minimizing schedules from E130. They predict distinctive nonzero modular differences at fixed word positions. Their observed scores were −3,273 and −3,316 against model means +2,607 and +2,528. None of 4,999 matched model simulations scored as low (adjusted lower tail 0.0008 each). Within-page shuffles by word length retaining all repeat sites gave raw upper tails 0.457 and 0.912. Both specific schedules fail, even though their counts alone appeared plausible. Other mixtures of schedules remain possible.

## Reproduction and next step

The [verifier](../scripts/verify_phase39.py) checked hashes and source layouts, 110 selected page inverses, prefix and suffix scores, 18 minima using sets, the two nonzero-step scores, repeat sites and saved simulation tails. It shares tokenization and used stored draws. See [verification](../results/phase39_validation.json), [183 passing tests](../results/validation_phase39.txt) and [process measurements](../results/phase39_processes.json). Six runs used 38.84 supervised seconds and less than 258 MiB sampled peak. One worker, 180 seconds per job, 900 seconds total, 768 MiB. Plans and seeds are in experiments/avoid_*_plan.json.

The next discriminating test is whether a *mixture* of shift schedules can simultaneously suppress repeats and preserve the observed distribution of nonzero differences under a whole-word prior. Use held-out scores or a conservative simultaneous inequality. Avoid optimizing a new marker on the same few exceptions.
