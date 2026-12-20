import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import maximum_bipartite_matching

METRICS = ['dice', 'iou', 'f1', 'count_error', 'relative_error']


def evaluate(ref, pred):
    a = np.bincount(ref.ravel())
    b = np.bincount(pred.ravel())
    n, m = len(a)-1, len(b)-1
    overlap = (ref > 0) & (pred > 0)
    inter = overlap.sum()
    total = a[1:].sum()+b[1:].sum()
    pairs, size = np.unique(ref[overlap].astype('int64')*(m+1)+pred[overlap], return_counts=True)
    i, j = np.divmod(pairs, m+1)
    keep = 3*size >= a[i]+b[j]  # IoU >= 0.5
    graph = csr_matrix((np.ones(keep.sum()), (i[keep]-1, j[keep]-1)), shape=(n, m))
    tp = (maximum_bipartite_matching(graph) >= 0).sum() if n*m else 0
    return dict(reference=n, predicted=m, dice=2*inter/total if total else 1.,
                iou=inter/(total-inter) if total else 1., f1=2*tp/(n+m) if n+m else 1.,
                count_error=abs(n-m), relative_error=abs(n-m)/n if n else np.nan)
