# Phase 33 — What can the missing double runes tell us?

**No new plaintext was verified.** A repeat shortage already known from [E001](research_report.md) constrains a broad class of additive models under explicit language assumptions. A search for an additional affine relation between *different* adjacent runes failed to transfer. A reversible cipher designed to explain the repeat shortage also failed its prediction test.

All runs use the 55 rune pages in LP2-00 through LP2-55. LP2-50 is preserved as numeric material. The [source checks](../results/phase33_validation.json) tie all 56 page layouts to ten pinned files. The even/odd split is new to this test. Earlier studies used both halves. Each plan fixes its own parameters, gates and seeds. Later experiments are exploratory responses to earlier outcomes.

## Does a directed transition predict other pages?

[E092 plan](../experiments/transition_plan.json) and [results](../results/E092-affine-transitions-8f08613e3679.json). Within each page, consider consecutive unequal runes x,y without wrapping. Among 811 nonidentity permutations y = ax + b modulo 29, select the largest absolute departure from the expected count on even pages. Under random, independent pagewise alphabet relabelings, each unequal edge is uniform over 812 ordered pairs. Translations cover 29 pairs. All other maps have a fixed point and cover 28 unequal pairs. Relabeling preserves every repetition, word boundary and the full adjacency graph up to labels.

| Split | Unequal edges | Observed +13 | Expected | Upper-tail p |
| --- | ---: | ---: | ---: | ---: |
| Even, search over all rules and signs | 6,421 | 273 | 229.32 | 0.8944 |
| Odd, fixed +13 enrichment | 6,394 | 226 | 228.36 | 0.5722 |

The four simulated suppressions or enrichments all yielded the exact injected rule and direction. Their effects were large. Each manuscript test used 9,999 relabelings. The fixed transfer is diagnostic because discovery already failed.

[E093 plan](../experiments/transition_profile_plan.json) and [results](../results/E093-transition-profile-830868df9785.json). A distributed signal might be too weak in any one rule. We compared the even and odd count vectors by dot product and relabeled both independently. The 42 even and 44 odd repeats showed no shared preference for specific letters (p = 0.5054). Ordered unequal pairs gave p = 0.4382 and nonzero modular steps gave p = 0.3422. Each adjusted value was 1 across these three tests. All three injected controls passed.

## How few repetitions could an independent additive key produce?

[E094 plan](../experiments/collision_bound_plan.json) and [results](../results/E094-collision-bound-84270eb96cc6.json). Partition every page from its first rune into disjoint complete four-rune blocks. Count a block once if any of its three internal edges repeats. This counts **54 of 3,219 blocks**. E001 counted all 86 repeating edges, including edges between blocks and in incomplete tails. The different denominators matter.

For C[i] = a P[i] + K[i] modulo 29, with nonzero a constant within a block, a repeat occurs exactly when

    P[i+1] - P[i] = (K[i] - K[i+1]) / a  (mod 29).

Each block therefore has three targets. Any target triple can be realized by a key. For each of the 29³ = 24,389 triples we count the empirical four-rune windows that match at least one target. The minimum fraction q gives a lower bound on the chance of a repeating block for any fixed key under that window model. An independent random key mixes such cases. The calculation permits a different triple in every block without fitting any key to LP2.

If plaintext blocks are independent draws, the number of repeating blocks stochastically dominates a binomial count with parameters 3,219 and q. This follows by generating each hit from its own independent uniform random variable with threshold at least q. Our observed lower-tail probability is therefore bounded above by the binomial CDF. E094 adjusts over two models and eleven overlapping scopes including the pool.

| Empirical window source | Minimum count / total | Minimizing triple | Minimum expected blocks | Pooled upper bound after ×22 |
| --- | ---: | --- | ---: | ---: |
| Emerson I, III–IX | 9,740 / 206,082 | 7, 7, 7 | 152.14 | 1.81 × 10⁻¹⁹ |
| Six eligible LP1 plaintext fixtures | 86 / 2,001 | 7, 7, 7 | 138.35 | 1.66 × 10⁻¹⁵ |

The 7s identify the least collision-prone difference targets in these two corpora. They provide no LP2 key. In both models, fixed minimizing and random independent keys passed the control check. Deliberately resampling plaintext to avoid hits violated the assumption and triggered the test. Contiguous Emerson X–XII with the minimizing rule produced 125 hits. Its unadjusted Emerson bound was 0.0117, a warning that actual prose can depart from the artificial independent-block model.

### Stress test with lexical boundaries

[E095 plan](../experiments/layout_collision_plan.json) and [results](../results/E095-layout-collisions-7da2d7109560.json). Split the Emerson training windows by the three internal word cuts using E026 endpoints for LP2. The key can exploit this layout. There are seven populated strata. The all-cuts pattern has zero windows and zero LP2 blocks. An initial run stopped on this empty stratum. The retry explicitly records it as null, checks support before scoring, and uses the full LP2 IDs to look up E026 endpoints. Seeds and scoring remained fixed.

The sum of minimum probabilities falls to **96.27**. Under independent blocks the Poisson-binomial lower-tail bound is 0.00000139. Held-out contiguous Emerson with its own cuts gives 94 hits against 93.42 expected at the minimum. The matched synthetic control gave 99 hits and forced avoidance gave zero.

The next table relaxes independence within groups. For a group of m blocks with expected hits at least u, convexity bounds E[exp(−tX)] by 1 − (u/m)(1 − exp(−tm)). Multiply over independent groups and multiply by exp(54t) to bound the lower tail. The minimum over the fixed grid gives the values below. Groups restart on each page except in the final row.

| Allowed dependence | Upper bound |
| --- | ---: |
| Within groups of 2 blocks | 0.00570 |
| Within groups of 4 blocks | 0.05689 |
| Within groups of 8 blocks | 0.23239 |
| Within groups of 16 blocks | 0.47532 |
| Within each page | 0.83116 |
| Unrestricted | 1 |

A loose upper bound cannot establish compatibility. These calculations depend on empirical plaintext distributions and omit uncertainty in those estimates. They do not exclude additive encryption of arbitrary prose, a different transcription convention, plaintext-dependent skips or feedback. H058 is a model diagnostic motivated by the previously known deficit. No historical novelty or project-wide significance is claimed.

## Direct decryption attempt

[E096 plan](../experiments/step_cipher_plan.json) and [results](../results/E096-step-cipher-cc03f3a800f8.json). A reversible alternative maps a zero step to one fixed plaintext rune. NG, IA and EA were chosen after inspecting approximate training frequencies. Number the remaining 28 runes in GP order from zero. Starting each page with previous ciphertext zero, compute D = current − previous modulo 29. For D > 0 decode the reduced-alphabet rank

    rank = (D − 1 + sign × schedule[j] + offset) mod 28.

For encryption the marker emits D = 0. Other runes emit D = 1 + ((rank − sign × schedule[j] − offset) mod 28). Cumulative addition recovers ciphertext. The two schedules are j and the j-th prime minus one, starting with 2. The cursor either advances on every position or skips zeros. Three markers, two signs, two schedules, two cursor rules and 28 offsets give 672 rules.

All three synthetic trials recovered the exact rule and every rune. The best even-page bigram score used IA, negative prime-minus-one, skipped zero steps and offset 2. Randomizing nonzero step phases independently per page and refitting gave p = 0.1906. On odd pages, keeping zero positions fixed and permuting nonzero steps gave p = 0.8437 with the frozen rule. The experiment supplies no credible reading. The next test will check the premise that zero steps predict a fixed symbol using its position in a word, independently of any schedule.

## Reproduction and limits

The [verifier](../scripts/verify_phase33.py) checks raw anchors, input and output hashes, all observed E092 discovery counts, both E093 matrices and three sampled graph relabelings per partition and experiment. It recomputes all saved randomization tails. A complementary tensor calculation checks nine minima, polynomial multiplication checks the 22 E094 group bounds and the E095 pooled bound, and a scalar decoder replays all 672 E096 scores and 220 page round trips including controls. This uses the shared corpus tokenizer. The complete null draws were not independently regenerated.

The [process log](../results/phase33_processes.json) records six launches including the failed E095 attempt, 19.82 supervised seconds and less than 204 MiB sampled peak. One worker, 180 seconds per experiment, 900 seconds for the batch, 768 MiB ceiling. [153 tests passed](../results/validation_phase33.txt). The [checkpoint](../checkpoints/phase33_complete.json) preserves the fingerprints and the next research priorities.
