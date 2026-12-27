# RetinaProgress AI

[![CI](https://github.com/Anurag-YadavIIH/retina-progress-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/Anurag-YadavIIH/retina-progress-ai/actions/workflows/ci.yml)

A research study asking whether changes in the optic nerve, measured on eye photos, help predict later vision in glaucoma.

- **Question:** does the change in cup-to-disc ratio between two visits tell you anything the latest vision test does not?
- **Result 1:** software measured the same eye more consistently than hand-drawn outlines did (repeatability 0.92 against 0.79, where 1 is perfect).
- **Result 2:** the change still did not improve predictions of later vision, by hand or by software.
- **How:** 631 photos from 144 patients in a public dataset, with the rules for judging each result written down before it was run.
- **Built with:** Python, PyTorch, pandas, scikit-learn, pytest, GitHub Actions.

> Research and education only. This is not a medical device and must not be used for clinical decisions.

![Two scatter plots of the cup-to-disc ratio on one photo against the next photo of the same eye. Hand-drawn values are widely scattered around the no-change line. AutoMorph values sit close to it.](docs/images/steadiness.png)

*Each dot is one eye photographed at two visits in a row (367 pairs, so an eye can appear more than once). The closer a dot is to the line, the less the measurement changed. The two panels show the same pairs.*

## In plain words

Glaucoma slowly damages the nerve at the back of the eye. In a photo, that nerve is a pale disc with a paler cup in the middle. The cup tends to grow as the disease advances, so doctors compare its height with the height of the disc. This is the cup-to-disc ratio.

It seems natural that a growing cup should warn of worse vision to come. I tested that on real patient records. Over the short follow-up available here, it did not add anything to simply knowing the patient's latest vision test.

## What I found

### 1. The change does not improve the prediction

I compared two simple models that predict an eye's later vision score, its average light sensitivity in decibels (dB). Both know the latest vision test, the patient's age, the first cup-to-disc ratio and the time to the later test. Only one also knows how the ratio changed.

| Ratio measured | Average error without the change | Average error with the change | Improvement (95% interval) |
|---|---|---|---|
| By hand | 1.680 dB | 1.705 dB | -0.026 dB (-0.044 to -0.012) |
| By AutoMorph (exploratory) | 1.673 dB | 1.685 dB | -0.012 dB (-0.024 to -0.002) |

Both rows use 127 eyes of 70 patients. Negative means slightly worse, though the differences are tiny next to an error of about 1.7 dB. The second row is exploratory because the same vision data had already been used for the first.

Details: [design](docs/STUDY_DESIGN.md) and [results](docs/RESULTS.md).

### 2. Software is steadier than hand outlines

After the first result, noisy hand outlines looked like the likely reason. So I measured every photo again with [AutoMorph](https://github.com/rmaphoh/AutoMorph), a published tool, without retraining it.

- Repeatability between visits (intraclass correlation) rose from 0.79 to 0.92. The gain is 0.13, with a 95% interval of 0.07 to 0.20.
- AutoMorph also agreed better with a separate scan of nerve thickness that neither method had seen: rank correlation -0.54 against -0.41, where more negative is better.

So steadier measurement is possible, but noise was not the only reason the change failed to help.

Details: [design](docs/STEADINESS_DESIGN.md) and [results](docs/STEADINESS_RESULTS.md).

### 3. The two methods cannot be swapped

I also compared the two methods on the same 627 photos. AutoMorph read 0.04 higher on average, but for a single photo the gap was usually anywhere from 0.15 lower to 0.23 higher. A difference of 0.2 is large enough to matter to a doctor, so an eye should be followed with one method throughout.

They mostly agree on the disc. Nearly all of the disagreement is about where the cup ends. Being steadier does not make AutoMorph more correct: only one ophthalmologist outlined the photos, so this cannot show which method is right.

Details: [design](docs/AGREEMENT_DESIGN.md) and [results](docs/AGREEMENT_RESULTS.md).

### How this fits with earlier work

The closest earlier study is [Kamdar et al., 2025](https://doi.org/10.1016/j.ajo.2025.07.005). In 2,174 eyes followed for 5.6 years on average, change in cup-to-disc ratio was close to chance at picking out the eyes losing vision (AUC 0.53, where 0.5 is chance and 1 is perfect). They used doctors' estimates from health records and looked at change in the ratio and in vision over the same period. I used ratios measured on photos, and asked whether the change adds to the latest vision test when predicting a later one.

We found no earlier study that tested automatically measured cup-to-disc change against subsequent field loss beyond baseline. Mine is a small test of that question, not a final answer. Other groups have already predicted worsening on this dataset, and measured how repeatable AutoMorph is. [More on earlier work](docs/RESULTS.md#how-this-fits-with-earlier-work).

## Why you can trust it

- **Rules first.** Each main analysis and its pass mark were written before the result was seen, and neither was changed afterwards. Later checks are labelled as exploratory or unplanned.
- **No patient on both sides.** Both eyes of a patient always stay in the same fold, and the intervals come from resampling patients, not eyes.
- **Tested code.** The tests use made-up data where the right answer is known. They check that a real effect is found and that pure noise is rarely mistaken for one.
- **Checked measurements.** All 631 hand outlines were read, and AutoMorph gave a value for 627 of the 631 photos. The four failures are listed in the results.

## Worth a closer look

- **Not using the dataset's own progression labels as the target.** They are worked out from every visit, including the ones used to measure change, so predicting them would be circular. [Reasoning](docs/STUDY_DESIGN.md#why-the-published-progression-labels-are-not-the-main-outcome).
- **Why a small spread is not enough.** Software that gives every eye the same value looks perfectly steady and measures nothing. [The design](docs/STEADINESS_DESIGN.md#comparison) uses a score that accounts for this, and [a test](tests/test_steadiness.py) checks it.
- **A swapped label in the dataset.** One outline file lists the cup before the disc. The code reads the labels instead of trusting the order. [Details](docs/RESULTS.md#checks-on-the-measurements).

## Quick start

You need Git and Python (I ran this on 3.12 and 3.13). These commands are for Windows PowerShell and do not need a GPU.

```powershell
git clone https://github.com/Anurag-YadavIIH/retina-progress-ai.git
cd retina-progress-ai
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-study.txt
.\.venv\Scripts\python.exe -m pytest
```

The tests need no data. To repeat the first study, download two files from figshare into `data/raw/GRAPE/`: [VF and clinical information.xlsx](https://springernature.figshare.com/articles/dataset/GRAPE_dataset_VF_and_clinical_information_xlsx/23674350) and [json.rar](https://springernature.figshare.com/articles/dataset/GRAPE_dataset_json_files/23575932). Then:

```powershell
C:\Windows\System32\tar.exe -xf data\raw\GRAPE\json.rar -C data\raw\GRAPE
.\.venv\Scripts\python.exe -m scripts.run_grape_study
```

<details>
<summary>Repeat the AutoMorph study</summary>

Also download [CFPs.rar](https://springernature.figshare.com/articles/dataset/GRAPE_dataset_CFPs/23575926) (116 MB) into `data/raw/GRAPE/`. Clone AutoMorph next to this folder and set up its own environment with its [local guide](https://github.com/rmaphoh/AutoMorph/blob/main/LOCAL.md). I used Python 3.11 and PyTorch 2.3.1.

Unpack the photos, then measure them from this folder with AutoMorph's Python active. Use `--device cpu` if you have no NVIDIA GPU. A 4 GB GTX 1050 measured about two photos a second.

```powershell
C:\Windows\System32\tar.exe -xf data\raw\GRAPE\CFPs.rar -C data\raw\GRAPE
python -m scripts.measure_automorph --automorph ..\AutoMorph --device cuda
python -m scripts.measure_crops --automorph ..\AutoMorph
```

Compare the two methods, work out the figures in the limitations section and redraw the figure with this project's Python. The second command also needs the output of the first study.

```powershell
.\.venv\Scripts\python.exe -m scripts.run_steadiness_study
.\.venv\Scripts\python.exe -m scripts.check_limits
.\.venv\Scripts\python.exe -m scripts.run_agreement_check
.\.venv\Scripts\python.exe -m scripts.plot_steadiness
```

</details>

## Repository map

| Path | What it holds |
|---|---|
| `docs/` | The design and results of both studies and the agreement check |
| `src/grape/` | Reading the data, measuring the ratio, and the statistics |
| `scripts/` | One script per step of the studies |
| `tests/` | Tests, run by GitHub Actions on every push to `main` and every pull request |
| `configs/`, `requirements.txt`, `scripts/verify_setup.py`, other folders in `src/` | Left over from the original plan, not used by the studies |

## Status and limitations

Both studies are finished. This project began as a plan for a full diabetic retinopathy and glaucoma reporting system. I narrowed it to this one question, and the original system was not built.

**The main limit is what this dataset can show.** The later vision test was typically only 1.1 years after the second photo, and glaucoma usually moves slowly. Only 15 of the 127 eyes were labelled as getting worse, so the check against those labels could reliably detect only a strong signal (a true AUC of about 0.72 or more). Many of the labels may be chance: when I shuffled the order of each eye's visits, which removes any real trend, the same rule still flagged about 11 of the 127 eyes. The ratio is also noisy next to the change it should show. Between photos it varied by 0.036 with AutoMorph and 0.094 by hand (standard deviations), while [one study using eye scans](https://doi.org/10.1016/j.ophtha.2012.12.014) found it grew by only 0.006 a year in worsening eyes. So I found no benefit here, but a small one could have been missed. The main result does not use the labels. [How these figures were worked out](docs/RESULTS.md#limits).

Other limits:

- **Many eyes left out.** 136 of the 263 eyes had no usable second photo with a later vision test.
- **One hospital, one person outlining.** The results may not carry over to other clinics or cameras.
- **AutoMorph makes mistakes too.** Some of its largest changes came with a change in lighting, and at least one broken outline passed the automatic checks.

## How this was built

I set the direction and chose which questions to pursue. The code, analysis and documents were written with an AI coding assistant.

## Data, credits and licence

- **GRAPE dataset:** Huang et al., *Scientific Data*, 2023, [doi.org/10.1038/s41597-023-02424-4](https://doi.org/10.1038/s41597-023-02424-4), released under CC0. It is not included in this repository.
- **Closest earlier study:** Kamdar, Medeiros and Swaminathan, *American Journal of Ophthalmology*, 2025, [doi.org/10.1016/j.ajo.2025.07.005](https://doi.org/10.1016/j.ajo.2025.07.005).
- **AutoMorph:** Zhou et al., *Translational Vision Science & Technology*, 2022, [paper](https://tvst.arvojournals.org/article.aspx?articleid=2783477), Apache 2.0. It is not included either.
- **This repository** has no licence yet, so please ask before reusing the code.

## Contact

Anurag Yadav, [github.com/Anurag-YadavIIH](https://github.com/Anurag-YadavIIH)
