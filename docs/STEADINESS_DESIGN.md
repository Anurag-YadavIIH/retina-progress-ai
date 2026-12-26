# Second study: is automatic measurement steadier?

Written on 27 December 2026, before AutoMorph was run on any GRAPE photo.

## Why

In the first study ([RESULTS.md](RESULTS.md)) the hand-drawn outlines seemed to vary
more between visits than the eyes themselves did. If software measures the same eye
more consistently, cup-to-disc change may still be worth tracking.

## Question

Is the vertical cup-to-disc ratio (vCDR) of an eye more repeatable between
consecutive photos when AutoMorph measures it than when it is outlined by hand?

## Measuring

- AutoMorph (Zhou et al., 2022) with its eight released disc and cup models, averaged.
  They were trained on other datasets, not on GRAPE. Nothing is retrained.
- Its own cropping is used, then the photo is resized to 512 x 512, as in its code.
- Disc = rim plus cup. Only the largest region of each is kept. This is stricter than
  AutoMorph, which keeps the two largest.
- A photo counts as failed if the disc or cup is missing, the disc is taller or wider
  than a third of the photo, the cup centre is outside the disc, or the cup is not
  smaller than the disc. These are AutoMorph's own checks. Failures are reported.

## Comparison

Pairs of consecutive photos of the same eye, where both methods have a value for both
photos, so both are judged on the same pairs.

**Main number:** the intraclass correlation (ICC), which is near 1 when an eye keeps
its value between photos compared with how much eyes differ from each other. The
spread of the change alone is not enough: software that gave every eye nearly the
same value would look steady while measuring nothing.

**Rule:** AutoMorph is steadier if the 95% interval of (its ICC minus the hand-drawn
ICC) is entirely above zero. The interval comes from resampling patients.

Real change between visits affects both methods equally, so it does not favour either.

## Is it also measuring the right thing?

Steady but wrong is no use. Two checks, reported whatever they show:

- Correlation with the hand-drawn vCDR.
- Correlation of each method's first-visit vCDR with nerve fibre layer thickness from
  the OCT scan, which neither method has seen. A larger cup should go with a thinner
  layer, so a more negative value is better.

## What happens next

If AutoMorph is steadier, the first study is repeated with its measurements. The
outcome data has already been used once, so that repeat is exploratory.

## Change log

None.
