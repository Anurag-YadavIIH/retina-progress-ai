# Results: the two methods cannot be swapped, and the cup is why

Run on 27 December 2026, following [AGREEMENT_DESIGN.md](AGREEMENT_DESIGN.md) with no
changes. Reproduce with `python -m scripts.measure_crops --automorph <folder>` in
AutoMorph's environment, then `python -m scripts.run_agreement_check`.

Differences are AutoMorph minus hand. Intervals are 95%, from resampling patients.

## Overall agreement

| | All photos | First photo of each eye |
|---|---|---|
| Photos (patients) | 627 (143) | 260 (143) |
| Average difference | 0.041 (0.029 to 0.054) | 0.036 (0.021 to 0.051) |
| Lower limit of agreement | -0.150 (-0.173 to -0.127) | -0.172 (-0.200 to -0.143) |
| Upper limit of agreement | 0.232 (0.213 to 0.253) | 0.243 (0.218 to 0.268) |
| ICC for absolute agreement | 0.66 (0.58 to 0.71) | 0.64 (0.57 to 0.70) |

The upper limit is beyond 0.2, so by the rule set beforehand the methods are not close
enough to swap. As the design says, this verdict was already known when the rule was
written. The two differed by 0.2 or more in 44 photos (7%).

For scale, three clinicians outlining the same 16 photos reached an ICC of 0.79 (Hatch
et al. 1999, PubMed 10209725, abstract read only). That was a different set of eyes, so
it is only a rough guide.

## The cup, not the disc

| | Cup height | Disc height |
|---|---|---|
| AutoMorph's height divided by the hand-drawn height | 1.17 (1.14 to 1.21) | 1.06 (1.05 to 1.07) |
| Share of the spread in disagreement | 1.00 (0.97 to 1.02) | 0.00 (-0.02 to 0.03) |

AutoMorph draws both a little taller, but the cup by more. Nearly all of the
photo-to-photo disagreement comes from where the cup edge is placed. The two methods
largely agree on the disc.

## Where is it worse?

| Group | Photos | Average difference | Limits of agreement |
|---|---|---|---|
| Canon CR-2 AF | 112 | 0.045 (0.024 to 0.067) | -0.13 to 0.22 |
| Canon CR-2 PLUS AF | 324 | 0.049 (0.035 to 0.063) | -0.13 to 0.23 |
| Topcon TRC-NW8 | 191 | 0.026 (0.005 to 0.047) | -0.19 to 0.24 |
| Small ratios | 209 | 0.097 (0.085 to 0.111) | -0.04 to 0.24 |
| Medium ratios | 209 | 0.051 (0.037 to 0.066) | -0.11 to 0.21 |
| Large ratios | 209 | -0.025 (-0.043 to -0.007) | -0.22 to 0.17 |

- **Camera:** much the same for all three.
- **Size:** AutoMorph reads higher than the hand outline when the ratio is small and
  slightly lower when it is large. The difference falls by 0.51 (0.45 to 0.59) for each
  1.0 of ratio. So AutoMorph covers a narrower range than the hand outlines. This cannot
  show whether AutoMorph squeezes the true range or the hand outlines stretch it.

## The 20 largest disagreements

These differ by 0.24 to 0.41 and come from 17 eyes of 16 patients. AutoMorph gave the
larger ratio in 15. The judge was the AI coding assistant, not an eye specialist.

| Which outline looked closer? | Photos |
|---|---|
| Cannot tell | 14 |
| Hand | 5 |
| AutoMorph | 1 |

- In most of them the edge of the cup is hard to see on a flat photo.
- Pale tissue around the disc was noted in 14, an unusually pale disc in 5, and blur in
  3. Photos with good agreement were not checked for the same things, so
  these are not shown to be the cause.
- One AutoMorph disc outline had a notch in it (`113_OD_1`). One hand-drawn disc outline
  left out part of the disc (`85_OS_1`).
- The judging was only partly blind. The sides were random and unnamed, but it was
  already known that AutoMorph usually draws the larger cup.

<details>
<summary>Photo by photo</summary>

| Photo | Hand | AutoMorph | Looked closer | Noted |
|---|---|---|---|---|
| `89_OD_3` | 0.29 | 0.70 | Cannot tell | Pale tissue around disc |
| `89_OD_1` | 0.34 | 0.71 | Cannot tell | Pale tissue around disc |
| `110_OD_3` | 0.43 | 0.77 | Cannot tell | Pale tissue around disc, very pale disc |
| `15_OS_1` | 0.81 | 0.48 | Hand | Pale tissue around disc |
| `98_OD_2` | 0.38 | 0.68 | Cannot tell | Very pale disc |
| `7_OS_1` | 0.29 | 0.58 | Cannot tell | Pale tissue around disc |
| `7_OD_1` | 0.21 | 0.49 | Cannot tell | Pale tissue around disc |
| `100_OS_1` | 0.19 | 0.46 | Cannot tell | Pale tissue around disc, blur |
| `40_OS_2` | 0.24 | 0.51 | Cannot tell | Pale tissue around disc |
| `133_OS_5` | 0.50 | 0.77 | Cannot tell | Very pale disc |
| `8_OD_1` | 0.42 | 0.68 | Cannot tell | Nothing noted |
| `140_OS_2` | 0.89 | 0.63 | Hand | Very pale disc |
| `56_OS_3` | 0.21 | 0.47 | Cannot tell | Blur |
| `34_OS_1` | 0.24 | 0.49 | Cannot tell | Pale tissue around disc |
| `113_OD_1` | 0.96 | 0.71 | Hand | One disc outline has a notch |
| `85_OS_1` | 0.37 | 0.62 | AutoMorph | Pale tissue around disc, one disc outline cuts off part of the disc |
| `53_OD_3` | 0.35 | 0.60 | Hand | Pale tissue around disc |
| `15_OS_4` | 0.72 | 0.47 | Hand | Pale tissue around disc |
| `110_OD_4` | 0.48 | 0.72 | Cannot tell | Pale tissue around disc, very pale disc |
| `137_OS_1` | 0.75 | 0.52 | Cannot tell | Pale tissue around disc, blur |

</details>

The drawings were made with a one-off script that is not in this repository.

## What this means for the two studies

- Neither main result changes. Both studies measured change within one method and never
  mixed the two.
- An eye should be followed with one method throughout. Switching between them could look
  like a change of 0.2 when nothing happened.
- AutoMorph being steadier does not make it more correct. With one ophthalmologist and
  no second reader, this check cannot say which method is right.
