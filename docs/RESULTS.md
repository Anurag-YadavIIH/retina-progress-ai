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

## How this fits with earlier work

Added on 27 December 2026, after both studies were finished. The papers were found
through PubMed and arXiv, and this was not a systematic review.

**Closest earlier study.** Kamdar, Medeiros and Swaminathan (2025,
[DOI](https://doi.org/10.1016/j.ajo.2025.07.005)) followed 2,174 eyes with glaucoma or
suspected glaucoma for 5.6 years on average. Change in cup-to-disc ratio did not
clearly pick out the 221 eyes with worsening fields: AUC 0.53 (0.49 to 0.57). This study
points the same way. It differs in three respects:

| | Kamdar 2025 | This study |
|---|---|---|
| Ratio | Estimates from eye examinations, in health records | Measured on photos, by hand and by AutoMorph |
| Timing | Change in the ratio and in the field over the same period | Change first, then a later field test |
| Comparison | The change alone | The change added to the latest field test, age and first ratio |

**What is new.** We found no earlier study that tested automatically measured
cup-to-disc change against subsequent field loss beyond baseline. This is not the first
study of cup-to-disc change and worsening, the first to predict worsening on GRAPE, or
the first to measure AutoMorph's repeatability.

**Other related work:**

- Macri et al. (1998, [DOI](https://doi.org/10.1038/eye.1998.238)) compared computerised
  disc measurements with field change over the same two years in 30 patients. The two
  agreed in 80% of patients for the cup-to-disc area ratio. (Abstract read only.)
- Medeiros et al. (2009, [DOI](https://doi.org/10.1001/archophthalmol.2009.276)) found
  that worsening of the disc, judged by experts comparing photos, strongly predicted
  later field loss in people with suspected glaucoma. So photos can carry a signal that
  the ratio may miss.
- Mohammadzadeh et al. (2024, [DOI](https://doi.org/10.1136/bjo-2023-324277)) predicted
  field worsening from pairs of disc photos with a neural network in 3,919 eyes: AUC
  0.86 (0.81 to 0.91). (Abstract read only.)
- Several models have been tested on GRAPE's own labels, including the dataset authors'
  ([DOI](https://doi.org/10.1038/s41597-023-02424-4)), Hemelings et al. (2026,
  [DOI](https://doi.org/10.1016/j.landig.2026.101032), abstract read only) and one that
  uses differences in the disc and cup region between two photos
  ([arXiv 2606.09140](https://arxiv.org/abs/2606.09140)).

## Limits

Added on 27 December 2026. Reproduce the figures with `python -m scripts.check_limits`,
after both studies have been run.

**Short follow-up.** The two photos were typically 0.8 years apart, and the later field
test 1.1 years after the second. In a cohort of 508 eyes tested about 13 times each, the
average field score typically took 7.3 years to show a significant fall (Gardiner and
Demirel 2017, [DOI](https://doi.org/10.1016/j.ajo.2017.01.013)).

**Few worsening eyes.** The label check compares 15 worsening eyes with 112 stable ones.
By the Hanley and McNeil formula, an AUC from those numbers has a margin of about 0.16
either way, and only a true AUC of about 0.72 or more would be detected with 80% power.
The formula treats eyes as independent, though many patients gave both. The interval
measured by resampling patients is a little wider: 0.37 to 0.72.

**Labels that may be chance.** The dataset paper calls an eye worse on the PLR2 rule when
two or more of 59 points fall with P < 0.01. It describes no confirming visit and does
not say whether the test is one-sided. Applied to the published field values, a one-sided
test brings back all 40 of the published PLR2 eyes and 5 others. A two-sided test finds
only 14. The table shows what the one-sided rules give after shuffling the order of each
eye's visits 1,000 times, which removes any real trend.

| Rule | Published, 263 eyes | After shuffling, 263 eyes (95% range) | Published, 127 study eyes | After shuffling, 127 study eyes (95% range) |
|---|---|---|---|---|
| PLR2 | 40 | 26 (16 to 34) | 15 | 11 (5 to 17) |
| PLR3 | 14 | 9 (4 to 15) | 5 | 4 (1 to 8) |
| MD | 27 | 13 (7 to 19) | 12 | 7 (2 to 12) |

So the labels may be mostly chance for the two point rules, and up to about half for the
MD rule. The rules are rebuilt from the raw sensitivities, without the authors' age
correction, so the match is close but not exact (45, 21 and 34 eyes rebuilt). Labels this
uncertain would hide a real link. The main result does not use them.

**Measurement noise.** Between consecutive photos the ratio varied with a standard
deviation of 0.094 by hand and 0.036 with AutoMorph. Measured on OCT scans, it grew by
0.006 a year in worsening eyes and 0.004 in stable ones (Na et al. 2013,
[DOI](https://doi.org/10.1016/j.ophtha.2012.12.014), abstract read only). Over 0.8 years
that is about 0.005 against 0.003, far smaller than the noise of either method.

## Checks on the measurements

- All 631 outline files were read, and every photo matches its spreadsheet row.
- The authors' drawn lines sit on the measured outline for 630 of 631 discs and 628
  of 631 cups. File `66_OD_1` lists the cup first, so the authors' `draw.py` swaps
  its colours. This project reads the labels, so it is not affected.
