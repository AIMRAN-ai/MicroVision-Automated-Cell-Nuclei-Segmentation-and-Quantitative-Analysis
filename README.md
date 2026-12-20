# MicroVision
### How do noise and uneven lighting affect nucleus segmentation?

On 20 held-out U2OS fluorescence images, marker-controlled watershed reduced mean absolute count error by **55.5%** compared with global Otsu on clean images. Both methods produced exactly the same foreground. Dividing connected regions into individual nuclei made the difference.

[Research report](report/MicroVision_Report.pdf) · [Notebook](notebooks/MicroVision.ipynb) · [Full results](results/metrics/summary.csv) · [CV draft](CV.md)

![Two crops from the same field show how watershed can resolve a merge and introduce a split](results/figures/06_failures.png)

In the upper circle, watershed separates two touching nuclei. In the lower circle, it divides one nucleus into two. Colors identify objects within a panel and may repeat. Both crops are from K03, site 5.

## Held-out results

| Method | Clean Dice | Clean instance F1 | Clean count MAE | F1 at noise SD 0.10 | F1 at 60% attenuation |
|---|---:|---:|---:|---:|---:|
| Watershed | 0.949 | 0.894 | 10.40 | 0.879 | 0.847 |
| Otsu | 0.949 | 0.827 | 23.35 | 0.818 | 0.788 |
| Adaptive | 0.807 | 0.701 | 38.65 | 0.583 | 0.702 |

Adaptive thresholding was the most stable under the simulated illumination gradient. Its absolute accuracy remained lowest. Under strong noise, its mean count error more than doubled. Watershed had the highest mean instance F1 across all seven conditions. These findings apply to the sampled fields and parameter grid. A single ramp and Gaussian noise capture only some acquisition artifacts.

![Instance F1 and mean absolute count error with pointwise 95% field-bootstrap intervals](results/figures/05_instances.png)

## Reproduce on CPU

**Google Colab** — Open [Colab](https://colab.research.google.com/), upload the notebook from the extracted project and choose a CPU runtime. Run all cells and upload the project ZIP when prompted. The notebook installs the requirements and runs the benchmark in subprocesses. Download the results folder before ending the session if you want to keep new outputs.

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

## Protocol

1. Sample without replacement from sorted official lists using NumPy seed 42, validation first (10 fields), test second (20 fields, 2,219 nuclei). Match TIFF and PNG stems. Decode each connected region of equal nonblack RGB color with 8-connectivity. Ignore alpha.
2. Map the 1st and 99.8th image percentiles to 0 and 1 and clip. Independently apply additive Gaussian noise at SD 0.02, 0.05 and 0.10 with three draws per level, or a linear ramp from 0.8, 0.6 or 0.4 on the left to 1 on the right. Clip without rescaling. Noise seeds use 42 and the field index (test 0–19, validation 20–29).
3. Smooth with Gaussian SD 1 or 2 pixels. Compare global Otsu on 8-bit intensities, local Gaussian thresholding with a 51 or 101 pixel window and zero offset, and watershed on the negative distance transform of the Otsu mask. Fill holes and remove components below 30 or 60 pixels before instance labeling. Test peak spacings of 5 and 10 pixels with a fallback marker for an unseeded component.
4. Rank 20 configurations by mean validation instance F1 with Dice as tiebreaker. Average noise draws first and weight each field and each of seven conditions equally. Freeze the top configuration per method. All selected SDs were 1 pixel. Otsu and watershed used 30 pixels minimum area and watershed used 10 pixel spacing. Adaptive used 60 pixels minimum area and a 101 pixel window.
5. Evaluate 20 fields × 13 inputs × 3 methods. Compute binary Dice and IoU, absolute count error, error divided by reference count, and instance F1 using maximum-cardinality one-to-one matching at IoU ≥ 0.5. For each condition, bootstrap 20 fields with replacement 2,000 times (seed 42). Use percentile intervals for means and paired changes from clean. Replicate draws are never counted as independent fields.

## Output guide

All tables are in [results/metrics](results/metrics). The split manifest records filenames. Validation scores and selected settings are separate from test rows. In the parameter column, 0 means unused, adaptive values are window widths and watershed values are peak spacings. The per-image table averages repetitions. Summary changes equal perturbed minus clean. Relative errors are fractions and can exceed 1.

The compressed nuclei table contains one row per predicted object plus reference objects once per field. Area uses square pixels, perimeter uses pixels and circularity is 4π × area / perimeter². Discrete perimeter estimates can give values above one. Undefined circularities are blank. Object labels are local to each segmentation.

[Six figures](results/figures) cover the pipeline, input examples, Dice under noise and gradients, instance metrics and two failure examples. The two global Dice curves coincide because the selected foreground masks are identical.

## Sources and attribution

- [Broad Bioimage Benchmark Collection, BBBC039](https://bbbc.broadinstitute.org/BBBC039). U2OS DNA-channel fields, annotations and official partitions. The illustrated crops and derived masks use these data. See Broad for usage terms.
- Caicedo et al. (2019). [Evaluation of Deep Learning Strategies for Nucleus Segmentation in Fluorescence Images](https://pmc.ncbi.nlm.nih.gov/articles/PMC6771982/). Cytometry Part A, 95, 952–965.

Independent educational research project. No laboratory affiliation or endorsement is implied. Codex assisted with implementation, analysis and writing.
