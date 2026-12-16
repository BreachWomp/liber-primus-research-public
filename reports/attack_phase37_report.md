# Phase 37 — When can F interrupt a periodic key?

**No new plaintext was verified.** On LP2-27 two possible OF placements give a direct, testable constraint. The intervening pause rules out a seven-rune cycle for this reading. Other periods gave no convincing predictions elsewhere on the page. Across the manuscript, selective pauses weaken the previous word recurrence test substantially.

## Reproducing the interruption rule

[E118](../results/E118-f-cursor-0c45dc7a1ea3.json) counted every cursor path given the established plaintext, ciphertext and key. At a paired F the cursor may pause. Each ordinary step must satisfy C = P + K modulo 29. Each fixture has exactly one compatible schedule. Every plaintext F in these fixtures pauses, while **21 of 35 ciphertext Fs consume a key value**.

| Known control | Ciphertext Fs | Pauses | Consumed steps |
| --- | ---: | ---: | ---: |
| LP1-03/04 DIVINITY | 25 | 11 | 504 |
| LP1-14/15 CIRCUMFERENCE | 5 | 2 | 317 |
| LP2-56 prime minus one | 5 | 1 | 84 |

Copying all ciphertext Fs fails all three controls. For an interval of d runes with f ciphertext Fs the cursor can advance by d−f through d steps before imposing key or plaintext constraints. The gate checked 7,373 toy outcomes, 5,630 intervals and four synthetic texts. This replicates established solutions.

## Testing the literal channel

[E120](../results/E120-f-carrier-ce342a8f534a.json) assumed every plaintext F survives. Then OF (ᚩᚠ) must end in F regardless of the key. Only **10 of 443** two-rune interior words qualify on LP2-00 through LP2-55. The alternate cut on LP2-35 changes the denominator to 442 and leaves all ten sites intact. Numeric LP2-50 is retained. Offsets below are zero-based word starts in the rune sequence.

| LP2 page | Offsets |
| --- | --- |
| 17, 22, 24 | 50, 12, 222 respectively |
| 27 | 26 and 34 |
| 31, 34, 36 | 10, 211, 189 respectively |
| 43, 52 | 248, 164 respectively |

This is an upper bound. Even IF or an accidental encrypted F could occupy these slots. The expected OF counts from independent draws conditional on length differ greatly. Emerson gives 71.4 and LP1 gives 19.1. The inclusive binomial lower tails adjusted for two banks and 29 possible carriers are 5.14 × 10⁻²⁰ and 0.911 respectively. LP1 supplies just five OF examples in 116 slots. The Emerson comparison is sensitive to style. No fixed carrier passed the separate enrichment test using 9,999 within-page shuffles and 58 comparisons. F ranked first in four synthetic controls with literal copying.

## Direct attack on LP2-27

The only page with two such endings contains this sequence beginning at offset 26.

    ᛒᚠ ᛞᛄᚢ ᛒᛖᛁ ᚫᚠ

Assume the first and fourth words both mean OF and both Fs pause. The first O requires a shift of 17−3 = 14. The second requires 25−3 = 22. Just seven active positions separate the starts. A period dividing seven would require the same shift twice. This excludes periods 1 and 7 **under those assumptions**.

[E121](../results/E121-f-double-e3cc665faeeb.json) tried all 512 schedules for the remaining nine Fs at each period 1–32. For each of the 30 feasible periods the two shifts predict other positions. Score only non-F interior positions outside the cribs using Emerson length and position probabilities. Compare the best total log odds over schedules with the same search on 1,999 shuffles preserving both cribs and all F positions. Two injected controls passed at p = 0.005 each. The smallest manuscript p was 0.133 at period 21 before correction and 1 after correction across 32 periods. Periods 8 and 13 gave 0.8615 and 0.2485.

If every plaintext F must pause, each active key slot must avoid all ciphertext values observed in that slot. This also excludes period 2 and leaves 120 schedules at period 8 and 458 at period 13. The predictive test used the broader set of schedules. The page was selected using the F endings, which the null preserves. The crib itself remains speculative.

## Two checks across all 55 unknown rune pages

[E119](../results/E119-f-intervals-a180ee081bb7.json) compares equal plaintext words of lengths 2–8 entirely inside the same F-free **plaintext** stretch. If their start distance is divisible by the period, a deterministic phase mapping forces equal ciphertext words under every skip choice. The mapping and starting phase may differ by page. There are 10,981 within-page comparisons. Only gaps 2 and 199 exhibit actual ciphertext word equality. E026 lexical cuts are assumed and edge fragments are omitted.

We sampled 19,999 texts per bank independently by interior word length, including singletons. The three length-14 slots missing from the LP1 bank always break the stretch. The table gives guaranteed-pair means and inclusive plus-one lower tails adjusted over 128 tests.

| Period | Observed | Emerson mean | Adjusted p | LP1 mean | Adjusted p |
| --- | ---: | ---: | ---: | ---: | ---: |
| 8 | 0 | 14.74 | 0.0064 | 36.92 | 0.0064 |
| 13 | 0 | 9.37 | 0.0128 | 22.51 | 0.0064 |
| 14 | 0 | 7.83 | 0.0832 | 19.40 | 0.0064 |
| 32 | 0 | 3.22 | 1 | 7.80 | 0.0384 |

Emerson flags periods 1–13. LP1 flags 1–27, 29 and 32. Four contiguous Emerson windows produced 10–30 guaranteed pairs at period 13. The no-pause Emerson test in E116 flagged 1–51 and 53. Retaining only guaranteed pairs sacrifices power. These are conditional tests of a common period and empirical text model. They give no unconditional minimum key length.

[E122](../results/E122-f-runs-b49f08a1d913.json) uses F-free **ciphertext** stretches without word boundaries. Inside each stretch every position advances. We counted equal rune pairs at positive multiples of each period 2–64. Within-page shuffles preserve all F sites and rune totals. A maximum over 11 scopes and 63 periods on 4,999 permutations accounts for selection. The joint null ignores adjacent-repeat suppression. Each synthetic period led its pooled scan, with adjusted p = 0.005 for 8, 13 and 31 and 0.415 for 53. Each has only one injected example.

The pooled leader was period 13 with 649 matches against a shuffle mean of 599.8, adjusted p = 1. The largest standardized peak was period 51 in LP2-40 through LP2-53, 19 matches among 244 opportunities, adjusted p = 0.3506. Neither supports a periodic key. All corrections here apply within the specified experiment families. Previous searches used the same material.

## Reproduction and next step

The [verifier](../scripts/verify_phase37.py) checked hashes, source layouts, known cursor paths, histogram tails, binomial probabilities, 15,360 feasible schedule fits and the pooled coincidence curve. It recounted stored null maxima and scores. It shares corpus tokenization and did not regenerate random draws. See the [verification record](../results/phase37_validation.json), [172 passing tests](../results/validation_phase37.txt) and [process measurements](../results/phase37_processes.json). Five supervised jobs took 27.32 seconds, each below 193 MiB sampled memory. Limits were one worker, 180 seconds per job, 900 seconds total and 768 MiB. Plans and seeds are in experiments/f_*_plan.json.

The next test should allow the copied symbol to vary with key phase. A skipped plaintext F could emit the current key value while leaving the cursor unchanged. That mechanism predicts a relation to the next active ciphertext rune independent of the key. Check invertibility and ambiguity before attempting any plaintext inference.
