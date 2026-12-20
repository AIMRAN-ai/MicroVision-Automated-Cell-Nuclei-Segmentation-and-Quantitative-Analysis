from itertools import product
import cv2
import numpy as np
from skimage.segmentation import watershed
from skimage.feature import peak_local_max
from .preprocessing import smooth

GRID = list(product(['Otsu'], [1, 2], [30, 60], [0])) + list(
    product(['Adaptive'], [1, 2], [30, 60], [51, 101])) + list(
    product(['Watershed'], [1, 2], [30, 60], [5, 10]))


def components(mask, area):
    padded = np.pad(mask.astype('uint8'), 1)
    flood = padded.copy()
    cv2.floodFill(flood, None, (0, 0), 2)
    filled = (flood != 2)[1:-1, 1:-1].astype('uint8')
    n, labels, stats, _ = cv2.connectedComponentsWithStats(filled)
    valid = stats[:, -1] >= area
    valid[0] = False
    return (valid.cumsum(dtype=np.int32)*valid)[labels]


def separate(labels, spacing):
    dist = cv2.distanceTransform((labels > 0).astype('uint8'), cv2.DIST_L2, 5)
    peaks = peak_local_max(dist, min_distance=spacing, exclude_border=False)
    markers = np.zeros_like(labels)
    markers[tuple(peaks.T)] = np.arange(1, len(peaks)+1)
    # Retain small components even when a nearby peak suppresses their maximum.
    missing = np.setdiff1d(np.arange(1, labels.max()+1), labels[tuple(peaks.T)])
    if missing.size:
        from scipy.ndimage import maximum_position
        coords = maximum_position(dist, labels, missing)
        markers[tuple(np.array(coords).T)] = len(peaks)+1+np.arange(len(coords))
    return watershed(-dist, markers, mask=labels > 0, connectivity=2)


def predict(x, configs):
    from functools import lru_cache

    @lru_cache(None)
    def foreground(sigma, area, window):
        y = smooth(x, sigma)
        if window:
            mask = y > cv2.GaussianBlur(y, (window, window), 0)
        else:
            _, mask = cv2.threshold(np.rint(y*255).astype('uint8'), 0, 1, cv2.THRESH_OTSU)
        return components(mask, area)

    for method, sigma, area, param in configs:
        labels = foreground(sigma, area, param if method == 'Adaptive' else 0)
        yield separate(labels, param) if method == 'Watershed' else labels
