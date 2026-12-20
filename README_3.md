# MicroVision | Counting nuclei in fluorescence images

**Watershed reduced mean absolute count error by 55.5%** across 20 held-out [BBBC039](https://bbbc.broadinstitute.org/BBBC039) fields. It counted more accurately than Otsu on 19 of 20 fields, even though both identified the same foreground pixels.

[View the report](report/MicroVision_Report.pdf) · [Open the notebook](notebooks/MicroVision.ipynb) · [Browse 780 evaluations](results/metrics/test.csv) · [Reproduce on CPU](#reproduce-on-cpu)

## One image, three different counts

![Field K03, site 5 with original image, smoothed image, reference and three segmentation outputs](results/figures/01_pipeline.png)

| Field K03, site 5 | Reference | Watershed | Adaptive | Otsu |
|---|---:|---:|---:|---:|
| Nuclei | 139 | 127 | 114 | 106 |
| Count shortfall | — | 12 | 25 | 33 |

Colors distinguish objects within each panel and may repeat. Adaptive thresholding had the highest foreground Dice on this image (0.957), yet watershed came closest to the reference count.

![In the top row watershed separates a pair merged by Otsu. In the bottom row it splits a single nucleus.](results/figures/06_failures.png)

In the upper row, Otsu treats two touching nuclei as one connected object. Watershed places a boundary between them. In the lower row, the same procedure divides a single annotated nucleus into two. A pixel-overlap score cannot detect either change when all foreground pixels remain in place.

## Results on held-out images

### Clean images · 2,219 annotated nuclei

Higher overlap and F1 scores are better. Count error measures the average number of nuclei by which each estimate differs from the reference.

| Method | Dice ↑ | IoU ↑ | Instance F1 ↑ | Mean absolute count error ↓ |
|---|---:|---:|---:|---:|
| Watershed | 0.949 | 0.903 | **0.894** | **10.40** |
| Otsu | 0.949 | 0.903 | 0.827 | 23.35 |
| Adaptive | 0.807 | 0.727 | 0.701 | 38.65 |

Watershed had lower absolute count error than Otsu on **19 of 20** clean fields. The two methods used identical foreground masks throughout the experiment, which explains why their Dice and IoU values coincide. The [field-level results](results/metrics/per_image.csv) show how the differences vary across images.

### Response to noise and uneven illumination

![Mean instance F1 and absolute count error under Gaussian noise and increasing left-edge attenuation, with 95% bootstrap intervals](results/figures/05_instances.png)

| Method | Clean F1 | F1 at noise SD 0.10 | F1 at 60% attenuation |
|---|---:|---:|---:|
| Watershed | 0.894 | **0.879** | **0.847** |
| Otsu | 0.827 | 0.818 | 0.788 |
| Adaptive | 0.701 | 0.583 | 0.702 |

**Noise.** Adaptive thresholding showed the largest decline. At noise SD 0.10, its mean instance F1 fell by 0.118 and its mean absolute count error rose from 38.65 to 81.50 nuclei per field. Watershed retained the highest F1, although Otsu showed a slightly smaller drop from its own baseline.

**Uneven illumination.** Adaptive F1 remained nearly unchanged at 60% attenuation. The paired change was +0.001, with a 95% interval from −0.002 to +0.003. Watershed F1 declined by 0.047, with a 95% interval for the change from −0.063 to −0.031. Its final score still exceeded the other two methods.

**Uncertainty.** Shaded bands show pointwise 95% percentile bootstrap intervals. The analysis resampled 20 fields with replacement 2,000 times using seed 42. Each paired comparison uses the same fields for the perturbed and clean measurements. The [summary table](results/metrics/summary.csv) includes means, standard deviations and intervals for both means and paired changes.

| Gaussian noise | Uneven illumination |
|---|---|
| ![Dice under noise](results/figures/03_noise.png) | ![Dice under uneven illumination](results/figures/04_gradient.png) |

### Individual nuclei

The first three reference nuclei in field K03, site 5 illustrate how size and shape vary within a single image.

| Label | Area (px²) | Perimeter (px) | Eccentricity | Circularity |
|---:|---:|---:|---:|---:|
| 1 | 598.0 | 93.60 | 0.780 | 0.858 |
| 2 | 33.0 | 21.66 | 0.914 | 0.884 |
| 3 | 57.0 | 29.31 | 0.870 | 0.834 |

[Preview 10 rows](results/metrics/nuclei_sample.csv) · [Download all 89,702 measurements (CSV.gz)](https://raw.githubusercontent.com/AIMRAN-ai/MicroVision-Automated-Cell-Nuclei-Segmentation-and-Quantitative-Analysis/main/results/metrics/nuclei.csv.gz)

## Conclusions and limitations

For counting nuclei in these fields, watershed was the strongest of the three tested configurations. Adaptive thresholding was the most stable under the simulated gradient, but its lower baseline accuracy limited its usefulness here. The choice of metric matters whenever individual objects touch.

The experiment covers a small subset of one cell line. Gaussian noise and a single horizontal gradient capture only part of the variation seen in microscope acquisitions. The intervals reflect field sampling with the chosen settings held fixed. They do not capture uncertainty from parameter selection or changes in microscope, stain or cell type.

A follow-up experiment could compare the same frozen methods with and without flat-field correction on new fields acquired under measured illumination profiles.

## Study design

The experiment tested two predictions. A local threshold should adapt to gradual changes in illumination. Watershed should separate touching nuclei more reliably than connected-component labeling alone. The benchmark measures both **absolute accuracy** and **change from each method’s baseline**.

### 1. Select images and decode annotations

The Broad Bioimage Benchmark Collection provides 200 DNA-channel fields of U2OS cells exposed to different chemical treatments, with approximately 23,000 manually annotated nuclei. A field is one microscope image. The study uses a reproducible subset of Broad’s official partitions.

| Partition | Fields | Purpose |
|---|---:|---|
| Validation | 10 | Compare settings and choose one configuration per method |
| Test | 20 | Evaluate the frozen configurations against 2,219 annotated nuclei |

The [data loader](src/dataset.py) samples sorted filenames without replacement using seed 42, validation first. It pairs each TIFF with its PNG annotation by filename stem. The masks reuse colors, so each connected region of a single nonblack RGB color receives a separate integer label. This preserves boundaries between touching nuclei of different colors. The [split manifest](results/metrics/splits.json) lists every selected field.

### 2. Simulate changes in image quality

The pipeline maps the 1st and 99.8th intensity percentiles of each original field to 0 and 1, then clips values to that range. **Clean** refers to this normalized baseline. It can still contain noise from acquisition.

| Input | Transformation | Inputs per field |
|---|---|---:|
| Clean | No additional distortion | 1 |
| Gaussian noise | Add zero-mean noise with standard deviation 0.02, 0.05 or 0.10, with three draws per level | 9 |
| Uneven illumination | Dim the left edge by 20%, 40% or 60%, fading linearly to zero attenuation on the right | 3 |

![Three noise levels on the same crop and three illumination gradients on the full field](results/figures/02_perturbations.png)

The [perturbation code](src/preprocessing.py) applies noise and illumination changes separately, clips to the original range and skips further normalization. All methods receive identical inputs. Noise draws use seed 42 and a unique field index. The reference labels stay fixed because the transformations leave the spatial positions of the nuclei unchanged.

**20 test fields × 13 inputs × 3 methods = 780 evaluations.** The independent sampling unit for uncertainty estimates is the field. Repeated noise draws do not increase the number of sampled fields.

### 3. Segment individual nuclei

Each [segmentation method](src/segmentation.py) starts with Gaussian smoothing. The pipeline fills enclosed holes in the foreground and removes small connected components before assigning final object labels.

| Method | How it works | Settings selected on validation |
|---|---|---|
| Global Otsu | Choose one threshold from the 8-bit intensity histogram and label connected foreground regions. | Minimum area 30 px² |
| Adaptive thresholding | Compare each pixel with a Gaussian-weighted local mean and label connected foreground regions. | 101 × 101 px window, zero offset, minimum area 60 px² |
| Marker-controlled watershed | Compute distance to the background inside the Otsu mask. Use local distance peaks as markers and partition the mask along boundaries between them. | Minimum peak spacing 10 px, minimum area 30 px² |

The [validation grid](results/metrics/validation.csv) covered 20 configurations. It varied Gaussian smoothing standard deviation (1 or 2 px), minimum component area (30 or 60 px²), adaptive window width (51 or 101 px) and watershed peak spacing (5 or 10 px). All three methods selected 1 px smoothing.

The [experiment runner](src/run.py) averages noise draws within each field and level, then gives each field and each of seven conditions equal weight. It selects the highest mean validation instance F1 for each method, using Dice to break ties. It saves the [selected settings](results/metrics/selected.csv) before evaluating the test fields.

### 4. Measure segmentation quality

The [evaluation code](src/evaluation.py) answers three questions. How much nuclear area was recovered? Which individual nuclei were correctly identified? How close was the total count?

| Metric | Calculation | Interpretation |
|---|---|---|
| Dice | Twice the shared foreground area divided by the sum of predicted and reference areas | Higher means better foreground overlap |
| Intersection over union (IoU) | Shared area divided by the area covered by either mask | 1 means identical masks |
| Instance F1 | Twice the number of matched pairs divided by the sum of predicted and reference object counts | Higher means more individual nuclei were recovered with fewer false detections |
| Absolute count error | Absolute difference between predicted and reference counts | Zero means the predicted and reference counts agree |
| Relative count error | Absolute count error divided by reference count | Expresses the discrepancy relative to field density |

For instance F1, each predicted nucleus can match at most one reference nucleus and vice versa. The algorithm finds the largest possible set of pairs with object IoU ≥ 0.5. This penalizes merges and splits even when their effects on the total count cancel out.

The pipeline also records area, perimeter, eccentricity and circularity for each labeled object. These measurements support follow-up morphology analysis. The benchmark evaluates segmentation and counting accuracy only.

## Reproduce on CPU

**Google Colab** — [Open the notebook in Colab](https://colab.research.google.com/github/AIMRAN-ai/MicroVision-Automated-Cell-Nuclei-Segmentation-and-Quantitative-Analysis/blob/main/notebooks/MicroVision.ipynb) and choose a CPU runtime. Run all cells and upload the [project ZIP](https://github.com/AIMRAN-ai/MicroVision-Automated-Cell-Nuclei-Segmentation-and-Quantitative-Analysis/archive/refs/heads/main.zip) when prompted. The notebook installs the requirements and runs the benchmark in subprocesses. Download the results folder before ending the session if you want to keep new outputs.

**Local** — Use Python 3.12 in the project root. The commands below use a POSIX shell.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m src.run
python -m src.visualization
```

For interactive use, install JupyterLab in the same environment with `python -m pip install jupyterlab` and launch `jupyter lab notebooks/MicroVision.ipynb`. The CPU workflow was verified locally with Python 3.12 and a fresh Jupyter kernel. Google-hosted Colab was not tested.

The first run retrieves [images](https://data.broadinstitute.org/bbbc/BBBC039/images.zip), [masks](https://data.broadinstitute.org/bbbc/BBBC039/masks.zip) and [metadata](https://data.broadinstitute.org/bbbc/BBBC039/metadata.zip) from Broad. For offline analysis place the original archives in `data/` under those filenames. Checksums guard against corrupt files or changed releases. The workflow overwrites generated metrics and figures. The PDF describes the original run.

## Repository guide

| Resource | Contents |
|---|---|
| [Notebook](notebooks/MicroVision.ipynb) | Guided execution, validation settings, plots and paired comparisons |
| [Python modules](src) | Data loading, perturbations, segmentation, evaluation, experiment orchestration and figure generation |
| [Tests](tests/test_pipeline.py) | Mask decoding, one-to-one matching, empty predictions, touching nuclei and repeatable perturbations |
| [Raw evaluation table](results/metrics/test.csv) | One row per field, input variant and method |
| [Per-object preview](results/metrics/nuclei_sample.csv) | First 10 rows of the [full compressed CSV](https://raw.githubusercontent.com/AIMRAN-ai/MicroVision-Automated-Cell-Nuclei-Segmentation-and-Quantitative-Analysis/main/results/metrics/nuclei.csv.gz) |
| [Figures](results/figures) | Six PNG figures at 300 dpi |
| [Research report](report/MicroVision_Report.pdf) | Three-page summary of the design, results and limitations |

All tables are in [results/metrics](results/metrics). The split manifest records filenames. Validation scores and selected settings are separate from test rows. In the parameter column, 0 means unused, adaptive values are window widths and watershed values are peak spacings. The per-image table averages repetitions. Summary changes equal perturbed minus clean. Relative errors are fractions and can exceed 1.

The compressed nuclei table contains one row per predicted object plus reference objects once per field. Area uses square pixels, perimeter uses pixels and circularity is 4π × area / perimeter². Discrete perimeter estimates can give values above one. Undefined circularities are blank. Object labels are local to each segmentation.

## Sources and attribution

- [Broad Bioimage Benchmark Collection, BBBC039](https://bbbc.broadinstitute.org/BBBC039). U2OS DNA-channel fields, annotations and official partitions. The illustrated crops and derived masks use these data. See Broad for usage terms.
- Caicedo et al. (2019). [Evaluation of Deep Learning Strategies for Nucleus Segmentation in Fluorescence Images](https://pmc.ncbi.nlm.nih.gov/articles/PMC6771982/). Cytometry Part A, 95, 952–965.

Independent educational research project. No laboratory affiliation or endorsement is implied. Codex assisted with implementation, analysis and writing.
