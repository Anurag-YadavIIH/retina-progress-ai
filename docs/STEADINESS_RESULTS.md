# Results: software is steadier, but the change still does not help

Run on 27 December 2026, following [STEADINESS_DESIGN.md](STEADINESS_DESIGN.md) with
no changes. Reproduce with `python -m scripts.measure_automorph --automorph <folder>`
and then `python -m scripts.run_steadiness_study`.

## Main result

AutoMorph measures the same eye more consistently than the hand-drawn outlines do.
The interval for the gain is entirely above zero, so it meets the rule set beforehand.

| 367 pairs of consecutive photos, 105 patients | By hand | AutoMorph |
|---|---|---|
| Repeatability, ICC (95% interval) | 0.79 (0.71 to 0.85) | 0.92 (0.88 to 0.94) |
| Spread of the change between photos (SD) | 0.094 | 0.036 |

ICC gain: 0.13 (0.07 to 0.20). With the same camera both times (193 pairs, 71
patients) it is 0.15 (0.07 to 0.26).

## Is it measuring the right thing?

- Rank correlation with the hand-drawn ratio, 627 photos: 0.76 (0.68 to 0.82). A closer
  comparison is in [AGREEMENT_RESULTS.md](AGREEMENT_RESULTS.md).
- Rank correlation with nerve fibre layer thickness, 241 eyes at the first visit
  (more negative is better): AutoMorph -0.54 (-0.64 to -0.42), by hand -0.41
  (-0.53 to -0.28). The difference is -0.13 (-0.22 to -0.05). Testing that difference
  was not planned beforehand.

## Does steadier change predict later vision?

No. This repeats the first study with AutoMorph's values. It is exploratory, because
the outcome data had already been used once.

| Eyes | Patients | Error without change (A) | Error with change (B) | Gain (95% interval) |
|---|---|---|---|---|
| 127 | 70 | 1.673 dB | 1.685 dB | -0.012 dB (-0.024 to -0.002) |
| 81, same camera both times | 45 | 1.840 dB | 1.879 dB | -0.039 dB (-0.074 to -0.012) |

Association of the change with the PLR2 label: AUC 0.53 (0.36 to 0.70), with 15
progressing eyes. That cannot be told apart from chance.

So noisy outlines were not the only problem. In this dataset, change in cup-to-disc
ratio adds nothing useful to the latest field test, even when measured more steadily.
The later field test was typically only 1.1 years on and few eyes got worse, so this
does not rule out a benefit in a larger or longer study.

## Checks

- Four of 631 photos failed: `125_OS_1` and `125_OS_3` (no cup found), `13_OS_1` and
  `29_OS_1` (no disc found). `13_OS_1` is almost black.
- No two photos are the same file, so repeats are not inflated by copies.
- AutoMorph's values span a narrower range than the hand-drawn ones (SD 0.093 against
  0.148). The ICC allows for this; the spread of the change alone does not.
- One pixel in the 512 x 512 photo is roughly 0.013 of the ratio for a typical disc,
  but only 4% of AutoMorph's changes were exactly zero.

## Limits

- Steadiness is judged between visits, not between two photos taken the same day. Giesser
  et al. (2024, [DOI](https://doi.org/10.1167/iovs.65.13.24)) did repeat photos within one
  session and within two weeks, with AutoMorph's cup-to-disc ratio among 76 measures, in
  people without progressive optic nerve disease.
- AutoMorph's repeatability on GRAPE had been studied before, for blood vessels: Engelmann
  et al. (2024, [DOI](https://doi.org/10.1167/iovs.65.6.10)).
- The later-vision check shares the limits of the first study: short follow-up, 15
  worsening eyes, labels that may be chance, and noise larger than the expected change.
  See [Limits](RESULTS.md#limits).
- The largest AutoMorph changes looked at (110 OD and 133 OD) came with a clear change
  in lighting or colour between the photos, so they may not be real.
- The failure checks miss some bad outlines. In `52_OD_1` the disc outline is broken
  into pieces, yet the photo passed.
