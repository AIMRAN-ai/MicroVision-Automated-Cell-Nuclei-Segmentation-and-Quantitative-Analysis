**MicroVision — Robust Nucleus Segmentation in Fluorescence Microscopy**

Independent computational research project · Python, OpenCV, scikit-image, NumPy, SciPy, pandas, Matplotlib

- Benchmarked three segmentation methods across 780 evaluations on 20 held-out BBBC039 images containing 2,219 annotated nuclei under clean, noisy and unevenly illuminated conditions.
- Found that watershed reduced mean absolute count error from 23.35 to 10.40 nuclei per clean image compared with Otsu, while both achieved 0.949 foreground Dice.
