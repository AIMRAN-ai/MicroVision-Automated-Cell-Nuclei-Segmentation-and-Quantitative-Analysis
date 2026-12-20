import numpy as np
import cv2
from src.dataset import decode
from src.segmentation import separate, components
from src.evaluation import evaluate
from src.preprocessing import conditions


def test_colors():
    a = np.zeros((1, 4, 4), dtype='uint8')
    a[0, :, 2] = [1, 2, 0, 1]
    assert decode(a).tolist() == [[1, 2, 0, 3]]


def test_matching():
    a = np.array([[1, 1, 2, 2, 0]])
    assert evaluate(a, a)['f1'] == 1
    assert evaluate(a, a*0)['relative_error'] == 1
    assert evaluate(a*0, a*0)['dice'] == 1
    scores = evaluate(a, (a > 0).astype(int))
    assert scores['dice'] == 1 and scores['f1'] == 2/3
    assert scores['count_error'] == 1


def test_watershed():
    x = np.zeros((60, 90), dtype='uint8')
    for center in [(32, 30), (56, 30)]:
        cv2.circle(x, center, 15, 1, -1)
    labels = components(x, 30)
    out = separate(labels, 10)
    assert labels.max() == 1 and out.max() == 2
    assert np.array_equal(out > 0, x > 0)


def test_perturbations():
    x = np.ones((10, 10), dtype='float32')
    a, b = [list(conditions(x, 0)) for _ in range(2)]
    assert len(a) == 13 and np.array_equal(a[1][-1], b[1][-1])
    assert np.allclose(a[-1][-1][:, [0,-1]], [.4, 1])
    assert all(0 <= y.min() <= y.max() <= 1 for *_, y in a)
