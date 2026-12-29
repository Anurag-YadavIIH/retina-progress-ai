# Study design: does cup-to-disc change add anything?

Written on 26 December 2026, before any GRAPE data was opened. If the design has
to change after the data is seen, the change and its reason go in the log at the end.

## Question

In glaucoma patients, does the change in vertical cup-to-disc ratio (vCDR) between
two visits help predict later vision, beyond the vCDR at the first visit?

## Data

GRAPE (Huang et al., 2023, https://doi.org/10.1038/s41597-023-02424-4), CC0.
263 eyes of 144 patients, 1115 visits, 631 photos. One ophthalmologist outlined the
disc and cup on every photo. vCDR is measured from those outlines, so no
segmentation model is needed for this question.

## Why the published progression labels are not the main outcome

The labels use every visit of an eye. A change in vCDR measured during the same
visits is not a prediction of them, because the label already contains that period.
They are used only for a secondary result, described as an association.

## Main analysis

For each eye:

1. **First visit:** the earliest visit with a photo.
2. **Second visit:** the next photo visit at least 0.5 years later that still has a
   visual field test at least 0.5 years after it.
3. **Outcome:** mean light sensitivity at the last visual field test.

Everything used to predict is known by the second visit. The outcome comes after it.

- **Model A:** mean sensitivity at the second visit, years from second visit to
  outcome, age, vCDR at the first visit.
- **Model B:** model A plus vCDR change per year.

Both are ridge regressions with the same fixed penalty. Predicting the later value
while adjusting for the current one avoids building the current value's
measurement error into both sides, as a "change" outcome would.

**Main number:** the drop in mean absolute error (dB) from A to B in
cross-validation. Both eyes of a patient always stay in the same fold. The 95%
interval comes from resampling patients, not eyes.

**Reading it:** vCDR change helps only if the whole interval is above zero.
Otherwise the result is reported as "no evidence that it helps", which is not proof
that it does not.

## Other results

- **Same camera only:** the main analysis on eyes photographed twice with the same
  camera, since a change of camera could look like a change in the eye.
- **Association with the published PLR2 label:** AUC of vCDR change per year.
- **Measurement noise:** the share of eyes whose vCDR falls. The cup rarely shrinks
  in treated glaucoma, so falls mostly show outlining noise.

## Known limits

- One hospital, mostly open-angle glaucoma, about 2.5 years of follow-up.
- One person outlined the photos, so repeat error between graders is unknown.
- Eyes without a usable second photo and a later field test are left out. The number
  is reported.
- Research only. Not a medical device.

## Change log

None.
