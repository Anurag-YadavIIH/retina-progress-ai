# Results: cup-to-disc change did not help

Run on 26 December 2026, following [STUDY_DESIGN.md](STUDY_DESIGN.md) with no changes.
Reproduce with `python -m scripts.run_grape_study`.

## Main result

Adding the change in vertical cup-to-disc ratio (vCDR) between two visits did not
improve the prediction of later vision. It made it very slightly worse.

| Eyes | Patients | Error without change (A) | Error with change (B) | Gain (95% interval) |
|---|---|---|---|---|
| 127 | 70 | 1.680 dB | 1.705 dB | -0.026 dB (-0.044 to -0.012) |
| 81, same camera both times | 45 | 1.855 dB | 1.901 dB | -0.045 dB (-0.102 to 0.017) |

- 136 of the 263 eyes had no usable second photo with a later field test.
- Association of vCDR change with the published PLR2 label: AUC 0.55 (0.37 to 0.72),
  with only 15 progressing eyes. That cannot be told apart from chance.
- The interval resamples patients with the fitted predictions held fixed, so it
  leaves out the extra uncertainty of refitting the models.

## Likely reason: the outlines vary more than the eyes do

This part was looked at after the design was fixed, so treat it as exploratory.

- Between consecutive photos of the same eye (368 pairs, median 0.87 years apart),
  vCDR changed by -0.002 on average with a standard deviation of 0.094.
- It fell in 50.5% of pairs. Real glaucoma damage should mostly push it up.
- In some eyes (for example 6 OD, 30 OD and 38 OS) the cup was drawn much smaller at
  the second visit, although the photos look much the same.

So this does not show that cup-to-disc change is useless. It shows that change
measured from these single-reader outlines is too noisy to help here.

**Update, 27 December 2026:** noise is not the whole reason. Software measured the same
eyes more steadily, and the change still did not help. See
[STEADINESS_RESULTS.md](STEADINESS_RESULTS.md).

## Checks on the measurements

- All 631 outline files were read, and every photo matches its spreadsheet row.
- The authors' drawn lines sit on the measured outline for 630 of 631 discs and 628
  of 631 cups. File `66_OD_1` lists the cup first, so the authors' `draw.py` swaps
  its colours. This project reads the labels, so it is not affected.
