# Phase 35 — Can a plaintext pair predict a repeated rune?

**No new plaintext was verified.** On LP2-15 through LP2-22 the ten repeats fit a particular relation between adjacent plaintext symbols. Searching the same 812 relations in ten sections produced an equally strong or stronger fit in 922 of 4,999 randomizations. Even when forced to use the selected relation, a reversible feedback cipher failed to predict the other positions.

The [previous phase](attack_phase34_report.md) listed the ten pairs and the dependence of a proposed EA reading on LP2-19. This phase keeps LP2-19 on the training side. All pages have prior research exposure. There is no claim of historical novelty.

## Direct tests on the other positions

For each page, retain the first processed rune as the initial plaintext and ciphertext state. Traverse forward or backward. Let x be the previous plaintext, D the current ciphertext minus the previous ciphertext modulo 29, and y = ax + b modulo 29. The 28 nonzero choices for a and 29 choices for b give 812 relations. A zero step always yields plaintext y. The reverse traversal tests the inverse relation when viewed in ordinary reading order.

* [E105](../experiments/pair_feedback_plan.json) assigns nonzero D the rank (m(D−1) + K[j]) modulo 28. Here m is a unit modulo 28. Either remove y from the ordered GP alphabet or exchange y with the last symbol and remove that last position. Invert by finding the plaintext rank, subtracting K, multiplying by the inverse of m and adding one. This [implementation](../src/liberprimus/pair_feedback.py) fits a key by approximate rank frequencies before scoring all 812 relations in each of eight modes.
* [E108](../experiments/multiplicative_pair_plan.json) uses P = y + K[j]D modulo 29 for every D, with K[j] nonzero. Its [inverse](../src/liberprimus/multiplicative_pair.py) computes D = (P−y)/K[j] modulo 29. Both ciphers reconstruct ciphertext by cumulative addition starting from the saved boundary. Periods 1 through 8 restart on each page. The cursor either advances every step or skips zeros.

Even pages and LP2-19 supply training. LP2-15, LP2-17 and LP2-21 supply the local test. Scoring uses adjacent GP pairs from Emerson I and III–IX with 0.5 smoothing and omits zero steps. Every comparison keeps the exact repeat positions, both boundary runes and the multiset of nonzero steps per page. Only the nonzero steps are permuted. Each frozen test uses 1,999 draws with plus-one correction. The family adjustment covers the global scope and ten possible sections and their complements. It does not cover the entire project.

| Attack | LP2-15 through LP2-22, 701 test steps | All 55 rune pages, 6,129 test steps | Other 47 pages, 5,428 test steps |
| --- | ---: | ---: | ---: |
| [E105 keyed ranks](../results/E105-pair-feedback-a329e78f9f48.json) | 0.9155 | 0.2190 | 0.3730 |
| [E109 multiplicative key list](../results/E109-pair-refine-1bc0156d0c88.json) | 0.4775 | 0.6960 | 0.7455 |
| [E110 fixed relation](../results/E110-pair-fixed-f27e3ead4ba6.json) | 0.3530 | — | — |

The table shows raw upper-tail probabilities. All seven adjusted values equal 1. None of the proposed keys warrants a plaintext reading.

## A test independent of the key

[E106](../experiments/pair_word_plan.json) uses the entire pattern of repeats and nonrepeats within each complete interior E026 segment of length 2–14. The other edges remain in the sources. The resulting 2,737 segments contain 9,721 eligible pairs, of which 60 repeat. The 86 in E001 included additional edges.

For each relation, count the corresponding binary patterns among training word tokens of the same GP length. Smooth with 20 pseudo-tokens of uniform independent runes per length. A particular mask with h hits on n edges then has background mass (1/29)^h (28/29)^(n−h). The fitted model P samples words independently conditional on length. Reference U integrates one shared hit rate over a Beta(½,½) prior. Under any specified P in the family, the probability of observing a maximum log(P/U) at most t is bounded by exp(t) for negative t. On that event each model assigns at most exp(t) times the reference mass.

The [best pooled model](../results/E106-pair-words-119b185fafdf.json) was y = 15x + 27. It predicts 104.85 repeating pairs on average. Its log ratio was −11.425, giving a conservative upper bound of 0.0001311 after adjustment across 12 scopes. A different relation per section gave an adjusted bound of 0.4181. This is inconclusive. The bounds depend on the empirical word model and independence. They cannot exclude other forms of feedback or other plaintext distributions. All four injected relations were recovered on synthetic controls and on a reused held-out Emerson passage.

### LP2-15 through LP2-22

Here the best rule was **y = 8x + 19 modulo 29**. For example, E has index 18, and 8 × 18 + 19 is congruent to 18. C followed by U and G followed by N also satisfy this rule. These are allowed pairs. No particular pair has been decoded. The winning rule fits 10 observed repeats among 1,409 interior edges across 407 segments, against a modeled expectation of 13.59.

[E107](../experiments/pair_local_plan.json) held the number of eligible repeats fixed on every page, selected their locations uniformly without replacement, and recomputed the entire word pattern including unmarked segments. Both synthetic controls identified their injected relation in the specified region.

| Choices included in the random search | [Upper-tail probability](../results/E107-pair-local-e734b31643a3.json) |
| --- | ---: |
| Pretend the winning relation and section were fixed | 0.0054 |
| Select among 812 relations in that section | 0.0198 |
| Select among 812 relations and ten overlapping sections | **0.1846** |

Only the last comparison includes the full local selection. Each draw uses the same randomized page wherever groups overlap. The earlier conditional EA test in phase 34 used a different family and sample space.

## What improved in the solver

The first [E108 controls](../results/E108-multiplicative-pair-58d27abe49cd.json) recovered only three of eight entire texts. The manuscript gate stayed closed. Each injected relation and mode led the preliminary score based on the distribution of P−ax−b. Five keys still had one or two errors. Feedback propagates such errors to later positions.

[E109](../experiments/pair_refine_plan.json) retained up to 4,096 [ranked combinations](../src/liberprimus/key_lists.py) of the leading fit's multipliers and rescored complete training pages. It solved all eight shifted controls. The seed sequence overlapped E108 by seven keys paired with different rules. [E110](../experiments/pair_fixed_plan.json) therefore repeated the new estimator on the old eight inputs and tested eight additional distinct keys on disjoint positions of the same held-out corpus. The latter windows concatenate unused pieces and contain artificial joins. Both sets yielded eight exact recoveries. Four further fixed-relation controls also passed. These checks cover eight-entry keys in the tested models.

Finally E110 fixed the local rule (8,19) or its inverse (11,23) for reverse traversal. Searching both directions, both cursor policies and all eight periods scored 101,552 candidate entries. The best training key had period seven. Its conditional test failed as shown above. The search caps and empirical scoring prevent a general exclusion.

## Verification and next direction

The [independent verifier](../scripts/verify_phase35.py) checked all source anchors, recalculated 8,932 word scores using a separate counting method and replayed all 4,999 local maxima and 13,993 manuscript transfer draws. It checked the inverses and scores of 580 page records including controls. It shares GP tokenization and random number generation with the runners and does not repeat the full fitting search. See the [verification record](../results/phase35_validation.json), [162 passing tests](../results/validation_phase35.txt) and [process log](../results/phase35_processes.json). The six supervised jobs used 39.09 seconds in total, one worker and under 201 MiB sampled peak. The batch limit was 900 seconds, with 180 seconds per experiment and a 768 MiB ceiling.

Next, test whether the same pair relation should be required across lexical boundaries. A state reset could make word-internal and cross-word predictions differ. Use the cross-word edges excluded from E106 as a separate model check before expanding the key search. All such tests remain exploratory because the project has already inspected the pages. Numeric LP2-50 is preserved without a rune score.
