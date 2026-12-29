# The tracker: is a change bigger than noise?

The tracker compares photos of one eye from different visits. It measures the cup-to-disc
ratio on each photo with AutoMorph and says whether the latest ratio differs from the
first by more than photos of the same eye normally do. It does not predict anything,
because [the study](RESULTS.md) found no benefit from using this change to predict vision.

## The rule

1. Each ratio is rounded to 0.01.
2. The latest usable visit is compared with the first.
3. The change counts as larger than noise when it is above the limit:

| Cameras | Limit | GRAPE pairs (patients) | Changes above the limit in patients not used to set it |
|---|---|---|---|
| Same camera, both named | 0.06 | 193 (71) | 4.4% |
| Different cameras, or not named | 0.08 | 174 (82) | 4.9% |

4. If the visit before the latest is also above its limit in the same direction, the
   tracker says "at two visits in a row". Otherwise it says "only at the latest visit".

Each limit is the size that 95% of changes between two photos in a row stayed within,
rounded up to 0.01. The aim was therefore 5% in the last column. Reproduce the table with
`python -m scripts.make_noise_limits`.

## What the answers mean

- **Within noise does not mean healthy or stable.** A real change smaller than the limit is
  missed.
- **Beyond noise does not mean disease.** About 1 comparison in 20 goes over the limit by
  noise alone. Among the 195 GRAPE eyes with two or more measured photos the rule flags 15,
  and noise alone would be expected to flag about 10. Three of the 15 were at two visits in
  a row.
- **The outlines are smoothed for display only.** The ratio, and the two bars beside the
  outlines, come from the outlines before smoothing.
- **The outlines need a look.** Lighting can move the cup outline. A visit with a wrong
  outline can be left out, and the report says so.

## Limits

- **The noise limits include some real change.** The photos were taken at different visits,
  often a year or more apart, so the limits may be a little too wide.
- **One hospital and three cameras.** Photos from other cameras may be noisier.
- **Large ratios are noisier than small ones**, but both use the same limit. The tracker
  warns when a ratio is outside 0.33 to 0.88, the range seen in GRAPE.
- **An odd first photo affects every comparison**, since all visits are compared with it.
- **The vision test is only drawn, not judged.** No rule for it was built or tested here.
- **The rule was chosen after looking at this dataset's noise.** It has not been tested on
  photos from anywhere else.

## Where the photos go

Everything stays in `outputs/tracker/` on this computer, which Git ignores. The pages are
served only to this computer, and requests coming from other websites are refused. The
files are not encrypted and there is no password, so do not use names that identify a
patient.
