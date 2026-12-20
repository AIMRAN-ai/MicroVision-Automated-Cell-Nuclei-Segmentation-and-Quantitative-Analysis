import numpy as np
import cv2


def conditions(x, index):
    yield 'clean', 0., 0, x
    rng = np.random.default_rng([42, index])
    for level in [.02, .05, .10]:
        for rep in range(1, 4):
            y = x + level*rng.standard_normal(x.shape, dtype=np.float32)
            yield 'noise', level, rep, np.clip(y, 0, 1)
    for level in [.2, .4, .6]:
        yield 'gradient', level, 0, x*np.linspace(1-level, 1, x.shape[1], dtype=np.float32)


def smooth(x, sigma):
    return cv2.GaussianBlur(x, (0, 0), sigma)
