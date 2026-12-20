from pathlib import Path
from zipfile import ZipFile
from urllib.request import urlretrieve
import hashlib
import numpy as np
import cv2
from skimage.measure import label

DATA = Path('data')
URL = 'https://data.broadinstitute.org/bbbc/BBBC039/'


def prepare():
    DATA.mkdir(exist_ok=True)
    for line in Path('checksums.txt').read_text().splitlines():
        digest, filename = line.split()
        path = Path(filename)
        if not path.exists():
            urlretrieve(URL + path.name, path)
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f'Invalid archive. Delete {path} and retry.')
    rng = np.random.default_rng(42)
    splits = {}
    with ZipFile(DATA/'metadata.zip') as meta:
        for split, n in [('validation', 10), ('test', 20)]:
            files = meta.read('metadata/' + split + '.txt').decode().splitlines()
            splits[split] = rng.choice(sorted(files), n, replace=False).tolist()
    assert len(set(sum(splits.values(), []))) == 30
    for folder, ext in [('images', '.tif'), ('masks', '.png')]:
        with ZipFile(DATA/(folder+'.zip')) as archive:
            for name in sum(splits.values(), []):
                archive.extract(folder+'/'+Path(name).stem+ext, DATA)
    return splits


def decode(bgra):
    b, g, r = bgra[:, :, :3].astype(np.int32).transpose(2, 0, 1)
    return label(r + 256*g + 65536*b, connectivity=2, background=0).astype('int32')


def load(name):
    raw = cv2.imread(str(DATA/'images'/Path(name).with_suffix('.tif')), -1)
    truth = decode(cv2.imread(str(DATA/'masks'/name), -1))
    assert raw.shape == truth.shape and truth.max() > 0
    lo, hi = np.percentile(raw, [1, 99.8])
    if hi <= lo:
        raise ValueError(name)
    return np.clip((raw-lo)/(hi-lo), 0, 1).astype('float32'), truth
