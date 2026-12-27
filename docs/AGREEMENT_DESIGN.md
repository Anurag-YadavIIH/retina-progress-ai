# Third check: how well does AutoMorph agree with the ophthalmologist?

Written on 27 December 2026, before the analysis below was run.

This compares two ways of measuring the same photos. It uses no vision outcomes, so it
is not a third study of worsening glaucoma.

## What was already known

Two results had been seen before this was written:

- Rank correlation between the two methods: 0.76 on 627 photos.
- A side check: AutoMorph reads 0.041 higher on average, with a standard deviation of
  0.097. That puts most differences between -0.15 and +0.23.

So the overall verdict under the rule below was already known: the upper limit is past
0.2. The rule comes from published work and was not adjusted to change that. What is new
here is where the disagreement comes from.

## Question

How far apart are the two methods on the same photo, and is it the cup or the disc that
they see differently?

## Data

- Every GRAPE photo where both methods gave a value (627 of 631).
- The hand outlines are in original photo pixels. AutoMorph crops and shrinks each photo
  first, so its heights are scaled back using the crop its own code makes.
- Differences are always AutoMorph minus hand. Intervals come from resampling patients.

## 1. Overall agreement

- Average difference, and the 95% limits of agreement (average plus and minus 1.96
  standard deviations).
- Intraclass correlation for absolute agreement, which also counts a constant gap
  against the methods. For scale, three clinicians outlining the same 16 photos reached
  0.79 (Hatch et al. 1999, PubMed 10209725, abstract read only).
- The same again with only the first photo of each eye, because eyes with several photos
  count more than once.

**Rule:** agreement is good enough to swap one method for the other if both limits of
agreement, with their 95% intervals, lie within 0.2 either way. A difference of 0.2 is
the cutoff for a clinically meaningful difference used by Mwanza et al. (2017,
[DOI](https://doi.org/10.1038/eye.2017.50), abstract read only).

## 2. Cup or disc?

- Average ratio of AutoMorph's height to the hand-drawn height, for the cup and for the
  disc. This shows which one explains the average gap.
- The share of the spread in the ratio's disagreement that comes from the cup and from
  the disc. On a log scale the two shares add up to 1.

**Rule:** the cup (or the disc) is called the main source of the spread if the 95%
interval for its share is entirely above one half.

## 3. Where is it worse?

Reported without a verdict, because these groups were not chosen to be comparable:

- The three cameras. Camera goes with visit date and patient, so a difference between
  cameras is not proof that the camera causes it.
- Small, medium and large ratios, in equal thirds of the average of the two methods.
  Using the average avoids favouring either one. The slope of the difference against
  that average is reported too.

## 4. The 20 largest disagreements

The 20 photos with the largest absolute difference are looked at. Both outlines are
drawn in the same style on the same crop, side by side in random order and without
names. For each photo one of these is written down before the names are revealed:

- A looks closer, B looks closer, cannot tell, or neither looks right.
- Anything visible that could explain it, such as blur, poor light or pale tissue around
  the disc.

The judge is the AI coding assistant used in this project, not an eye specialist. This
part describes what the disagreements look like. It does not show which method is right.
No photo is removed because of it.

## What this cannot show

Only one ophthalmologist outlined the photos, so there is no measure of how far two
ophthalmologists would differ here. Disagreement does not say who is wrong.

## Change log

None.
