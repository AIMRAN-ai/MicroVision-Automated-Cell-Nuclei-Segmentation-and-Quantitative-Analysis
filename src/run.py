from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import os
import cv2
import numpy as np
import pandas as pd
from skimage.measure import regionprops_table
from .dataset import prepare, load
from .preprocessing import conditions
from .segmentation import predict, GRID
from .evaluation import evaluate, METRICS

OUT = Path('results/metrics')
PARAMS = ['method', 'sigma', 'area_min', 'parameter']
KEY = ['image', 'condition', 'level', 'rep']


def morphology(labels, keys):
    table = pd.DataFrame(regionprops_table(labels, properties=[
        'label', 'area', 'eccentricity', 'perimeter']))
    table['circularity'] = 4*np.pi*table.area/table.perimeter.replace(0, np.nan)**2
    return table.assign(**keys)


def process(item, configs, test):
    cv2.setNumThreads(1)
    index, name = item
    x, ref = load(name)
    rows, objects = [], []
    if test:
        objects.append(morphology(ref, dict(image=name, method='Reference',
                                            condition='clean', level=0., rep=0)))
    for kind, level, rep, y in conditions(x, index):
        keys = dict(zip(KEY, [name, kind, level, rep]))
        for config, pred in zip(configs, predict(y, configs)):
            rows.append({**keys, **dict(zip(PARAMS, config)), **evaluate(ref, pred)})
            if test:
                objects.append(morphology(pred, dict(keys, method=config[0])))
    return rows, pd.concat(objects) if test else None


def summarize(df):
    means = df.groupby(['method', 'condition', 'level', 'image'])[METRICS].mean()
    means.to_csv(OUT/'per_image.csv')
    samples = np.random.default_rng(42).integers(20, size=(2000, 20))
    results = []
    for (method, kind, level), group in means.groupby(level=[0, 1, 2]):
        values = group.droplevel([0, 1, 2])
        assert len(values) == 20
        delta = values - means.loc[(method, 'clean', 0.)]
        for metric in METRICS:
            row = dict(method=method, condition=kind, level=level, metric=metric,
                       sd=values[metric].std())
            for key, series in [('mean', values[metric]), ('change', delta[metric])]:
                row[key] = series.mean()
                lo, hi = np.quantile(series.to_numpy()[samples].mean(axis=1), [.025, .975])
                row[key+'_low'], row[key+'_high'] = lo, hi
            results.append(row)
    pd.DataFrame(results).to_csv(OUT/'summary.csv', index=False)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    splits = prepare()
    (OUT/'splits.json').write_text(json.dumps(splits, indent=2))
    with ProcessPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
        val = list(pool.map(partial(process, configs=GRID, test=False),
                            enumerate(splits['validation'], 20)))
        df = pd.DataFrame([r for rows, _ in val for r in rows])
        scores = df.groupby(PARAMS+['image','condition','level'])[['f1','dice']].mean()
        scores = scores.groupby(PARAMS).mean().reset_index().sort_values(
            ['f1','dice'], ascending=False, kind='stable')
        scores.to_csv(OUT/'validation.csv', index=False)
        best = scores.drop_duplicates('method')[PARAMS]
        best.to_csv(OUT/'selected.csv', index=False)
        print(best, flush=True)
        configs = list(best.itertuples(index=False, name=None))
        test = pool.map(partial(process, configs=configs, test=True), enumerate(splits['test']))
        rows = []
        for i, (records, nuclei) in enumerate(test):
            rows.extend(records)
            nuclei.to_csv(OUT/'nuclei.csv.gz', mode='a' if i else 'w', header=i==0,
                          index=False, compression={'method':'gzip', 'mtime':0})
            print(f'Tested {i+1}/20', flush=True)
    df = pd.DataFrame(rows)
    assert len(df.drop_duplicates(KEY+['method'])) == len(df) == 780
    df.to_csv(OUT/'test.csv', index=False)
    summarize(df)


if __name__ == '__main__':
    main()
