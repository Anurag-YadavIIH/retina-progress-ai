# RetinaProgress AI

**A local app that compares photos of the same eye over time and says whether the optic nerve has changed by more than normal measurement noise.**

[![CI](https://github.com/Anurag-YadavIIH/retina-progress-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/Anurag-YadavIIH/retina-progress-ai/actions/workflows/ci.yml)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE)

| At a glance | |
|---|---|
| **What it does** | Measures each photo, shows the outlines side by side, and makes a one-page report. |
| **Problem** | Two photos of an unchanged eye rarely measure exactly the same, so small changes can look like disease. |
| **How it decides** | Noise limits from 367 pairs of photos in a public dataset. In patients not used to set them, about 5% of changes went beyond the limits. |
| **What it will not do** | Predict vision loss. I tested that on 127 eyes, and the change did not improve the prediction. |
| **Built with** | Python, PyTorch, Flask, pandas, scikit-learn, pytest, GitHub Actions |

> Research and education only. This is not a medical device and must not be used for clinical decisions.

<img src="docs/images/tracker.png" width="720" alt="The tracker showing one eye. A message says the ratio changed by more than normal noise, but only at the latest visit, from 0.48 to 0.68. Below, a chart shows the first two visits inside the grey noise band and the third above it.">

*The tracker on a real eye from the public GRAPE dataset. The grey band is normal noise around the first visit.*

**Contents:** [In plain words](#in-plain-words) | [How the tracker works](#how-the-tracker-works) | [What the study found](#what-the-study-found) | [Why you can trust it](#why-you-can-trust-it) | [Quick start](#quick-start) | [Limitations](#status-and-limitations)

## In plain words

Glaucoma slowly damages the nerve at the back of the eye. In a photo, that nerve is a pale disc with a paler cup in the middle. The cup tends to grow as the disease advances, so doctors compare its height with the height of the disc. This is the cup-to-disc ratio.

![Three close-up photos of the same optic disc, at the first visit, 1.4 years later and 2.0 years later. A thin white line marks the disc and a dotted blue line marks the cup. Two bars beside them show their heights. The ratio reads 0.48, 0.52 and 0.68.](docs/images/outlines.png)

*The same eye at three visits, with the disc (thin line) and cup (dotted) as measured by the software. The ratio is the short bar divided by the long one. I chose this eye because the ophthalmologist's outlines also show the ratio rising. The last photo has different lighting and came from a different camera than the first, so part of the change may not be real.*

The measurement is never exact. The tracker shows whether a change is larger than two photos of the same eye normally differ by.

It also seems natural that a growing cup should warn of worse vision to come. I tested that on real patient records. Over the short follow-up available here, it did not add anything to simply knowing the patient's latest vision test. So the tracker describes change and makes no forecast.

## How the tracker works

```mermaid
flowchart TB
    A[Photos of one eye from each visit] --> B[AutoMorph outlines the disc and cup]
    B --> C[Cup-to-disc ratio for each visit]
    C --> D[Is the change from first to latest above the noise limit?]
    D -->|No| E[Within normal noise]
    D -->|Yes| F[Larger than noise]
```

- **Measures each photo** with [AutoMorph](https://github.com/rmaphoh/AutoMorph), a published tool, and draws the outlines so you can check them.
- **Compares the latest visit with the first.** A change counts as larger than noise above 0.06 on the same camera, or 0.08 on different ones.
- **Says whether the change was seen once or at two visits in a row.** One odd photo should not count as much as two that agree.
- **Lets you leave out a visit** when its outline is wrong, and says so in the report.
- **Keeps photos on your computer.** Nothing is uploaded.

![Two bar charts of how much the ratio changes from one photo to the next. With the same camera, 96% of 193 changes are within 0.06. With different cameras, 95% of 174 changes are within 0.08. Most changes are close to zero.](docs/images/noise.png)

*Where the limits come from: the change between photos taken at two visits in a row, for all 367 pairs. The shaded area is within the limit, and orange bars are beyond it.*

A change within noise does not mean the eye is healthy, and one beyond it does not mean disease. [How the rule works, and its limits](docs/TRACKER.md).

## What the study found

### 1. The change does not improve the prediction

I compared two simple models that predict an eye's later vision score, its average light sensitivity in decibels (dB). Both know the latest vision test, the patient's age, the first cup-to-disc ratio and the time to the later test. Only one also knows how the ratio changed.

![Bar chart of the average prediction error. By hand: 1.680 dB without the change and 1.705 dB with it. By AutoMorph: 1.673 dB without and 1.685 dB with it. The bars are almost the same length.](docs/images/prediction.png)

| Ratio measured | Improvement from adding the change (95% interval) |
|---|---|
| By hand | -0.026 dB (-0.044 to -0.012) |
| By AutoMorph (exploratory) | -0.012 dB (-0.024 to -0.002) |

Both comparisons use 127 eyes of 70 patients. Negative means slightly worse, though the differences are tiny next to an error of about 1.7 dB. They were worked out before rounding. The second row is exploratory because the same vision data had already been used for the first.

Details: [design](docs/STUDY_DESIGN.md) and [results](docs/RESULTS.md).

### 2. Software is steadier than hand outlines

After the first result, noisy hand outlines looked like the likely reason. So I measured every photo again with AutoMorph, without retraining it.

![Two scatter plots of the cup-to-disc ratio on one photo against the next photo of the same eye. Hand-drawn values are widely scattered around the no-change line. AutoMorph values sit close to it.](docs/images/steadiness.png)

*Each dot is one eye photographed at two visits in a row (367 pairs, so an eye can appear more than once). The closer a dot is to the line, the less the measurement changed. The two panels show the same pairs.*

- Repeatability between visits (intraclass correlation) rose from 0.79 to 0.92. The gain is 0.13, with a 95% interval of 0.07 to 0.20.
- AutoMorph also agreed better with a separate scan of nerve thickness that neither method had seen: rank correlation -0.54 against -0.41, where more negative is better.

So steadier measurement is possible, but noise was not the only reason the change failed to help.

Details: [design](docs/STEADINESS_DESIGN.md) and [results](docs/STEADINESS_RESULTS.md).

### 3. The two methods cannot be swapped

I also compared the two methods on the same 627 photos. AutoMorph read 0.04 higher on average, but for a single photo the gap was usually anywhere from 0.15 lower to 0.23 higher. A difference of 0.2 is large enough to matter to a doctor, so an eye should be followed with one method throughout.

![Scatter plot of AutoMorph minus hand against the average of the two, for 627 photos. The average difference is +0.04, and the 95% limits are -0.15 and +0.23. AutoMorph reads higher for small ratios and lower for large ones.](docs/images/agreement.png)

*Each dot is one photo. The dashed lines are the average difference and the range expected to hold about 95% of photos. AutoMorph tends to read higher when the ratio is small and lower when it is large.*

They mostly agree on the disc. Nearly all of the disagreement is about where the cup ends. Being steadier does not make AutoMorph more correct: only one ophthalmologist outlined the photos, so this cannot show which method is right.

Details: [design](docs/AGREEMENT_DESIGN.md) and [results](docs/AGREEMENT_RESULTS.md).

### How this fits with earlier work

The closest earlier study is [Kamdar et al., 2025](https://doi.org/10.1016/j.ajo.2025.07.005). In 2,174 eyes followed for 5.6 years on average, change in cup-to-disc ratio was close to chance at picking out the eyes losing vision (AUC 0.53, where 0.5 is chance and 1 is perfect). They used doctors' estimates from health records and looked at change in the ratio and in vision over the same period. I used ratios measured on photos, and asked whether the change adds to the latest vision test when predicting a later one.

We found no earlier study that tested automatically measured cup-to-disc change against subsequent field loss beyond baseline. Mine is a small test of that question, not a final answer. Other groups have already predicted worsening on this dataset, and measured how repeatable AutoMorph is. [More on earlier work](docs/RESULTS.md#how-this-fits-with-earlier-work).

## Why you can trust it

- **Rules first.** Each main analysis and its pass mark were written before the result was seen, and neither was changed afterwards. Later checks are labelled as exploratory or unplanned.
- **No patient on both sides.** Both eyes of a patient always stay in the same fold, and the intervals come from resampling patients, not eyes.
- **Tested code.** The tests use made-up data where the right answer is known. They check that a real effect is found and that pure noise is rarely mistaken for one.
- **The app gives the study's numbers.** I uploaded six of the study's photos through the tracker, and every ratio matched exactly.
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

The tests need no data.

To measure your own photos, clone AutoMorph next to this folder and set up its own environment with its [local guide](https://github.com/rmaphoh/AutoMorph/blob/main/LOCAL.md). I used Python 3.11 and PyTorch 2.3.1. Then start the tracker with the path to that environment's Python. It remembers the path afterwards.

```powershell
.\.venv\Scripts\python.exe -m src.tracker --automorph-python C:\path\to\automorph\python.exe
```

It opens at `http://127.0.0.1:8321`. AutoMorph loads in the background, which took up to four minutes on my PC (8 GB of memory, AutoMorph on a hard disk). After that each photo took about two seconds on a GTX 1050. The example eyes appear once you have downloaded GRAPE and run the AutoMorph steps below.

### Repeat the studies

To repeat the first study, download two files from figshare into `data/raw/GRAPE/`: [VF and clinical information.xlsx](https://springernature.figshare.com/articles/dataset/GRAPE_dataset_VF_and_clinical_information_xlsx/23674350) and [json.rar](https://springernature.figshare.com/articles/dataset/GRAPE_dataset_json_files/23575932). Then:

```powershell
C:\Windows\System32\tar.exe -xf data\raw\GRAPE\json.rar -C data\raw\GRAPE
.\.venv\Scripts\python.exe -m scripts.run_grape_study
```

<details>
<summary>Repeat the AutoMorph study</summary>

Also download [CFPs.rar](https://springernature.figshare.com/articles/dataset/GRAPE_dataset_CFPs/23575926) (116 MB) into `data/raw/GRAPE/`, and set up AutoMorph as above.

Unpack the photos, then measure them from this folder with AutoMorph's Python active. Use `--device cpu` if you have no NVIDIA GPU. A 4 GB GTX 1050 measured about two photos a second.

```powershell
C:\Windows\System32\tar.exe -xf data\raw\GRAPE\CFPs.rar -C data\raw\GRAPE
python -m scripts.measure_automorph --automorph ..\AutoMorph --device cuda
python -m scripts.measure_crops --automorph ..\AutoMorph
```

Compare the two methods, work out the figures in the limitations section and the tracker's noise limits, and redraw the charts with this project's Python. The second command also needs the output of the first study.

```powershell
.\.venv\Scripts\python.exe -m scripts.run_steadiness_study
.\.venv\Scripts\python.exe -m scripts.check_limits
.\.venv\Scripts\python.exe -m scripts.run_agreement_check
.\.venv\Scripts\python.exe -m scripts.make_noise_limits
.\.venv\Scripts\python.exe -m scripts.plot_steadiness
.\.venv\Scripts\python.exe -m scripts.plot_readme
```

</details>

## Repository map

| Path | What it holds |
|---|---|
| `docs/` | How the tracker decides, and the design and results of each study |
| `src/tracker/` | The app: noise rule, measuring, storage, charts and pages |
| `src/grape/` | Reading the data, measuring the ratio, and the statistics |
| `scripts/` | One script per step of the studies, and the measuring step the app calls |
| `tests/` | Tests, run by GitHub Actions on every push to `main` and every pull request |

## Status and limitations

The tracker works and the studies are finished. This project began as a plan for a full diabetic retinopathy and glaucoma reporting system with its own trained models. That system was not built.

**The tracker's noise limits come from one hospital and three cameras.** They have not been tested on photos from anywhere else. About 1 comparison in 20 will go over the limit by noise alone.

**The study's main limit is what this dataset can show.** The later vision test was typically only 1.1 years after the second photo, and glaucoma usually moves slowly. Only 15 of the 127 eyes were labelled as getting worse, so the check against those labels could reliably detect only a strong signal (a true AUC of about 0.72 or more). Many of the labels may be chance: when I shuffled the order of each eye's visits, which removes any real trend, the same rule still flagged about 11 of the 127 eyes. The ratio is also noisy next to the change it should show. Between photos it varied by 0.036 with AutoMorph and 0.094 by hand (standard deviations), while [one study using eye scans](https://doi.org/10.1016/j.ophtha.2012.12.014) found it grew by only 0.006 a year in worsening eyes. So I found no benefit here, but a small one could have been missed. The main result does not use the labels. [How these figures were worked out](docs/RESULTS.md#limits).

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
- **This repository:** the code and documents are under the [MIT licence](LICENSE). It does not cover the dataset or AutoMorph, which keep their own terms.

## Contact

Anurag Yadav, [github.com/Anurag-YadavIIH](https://github.com/Anurag-YadavIIH)
