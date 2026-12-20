"""Regenerate six figures from the frozen settings and test summaries."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from skimage.color import label2rgb
from .dataset import load
from .segmentation import predict
from .preprocessing import smooth, conditions

ROOT = Path('results/metrics')
DEST = Path('results/figures')
COLORS = {'Watershed':'#06796f', 'Otsu':'#364ea0', 'Adaptive':'#bf5116'}
PALETTE = ['#45c6bb','#f4ba60','#8c91ed','#eb7588','#a4d26e','#63a8ef']
plt.rcParams.update({'axes.spines.top':False, 'axes.spines.right':False,
                     'text.color':'#162f44', 'axes.labelcolor':'#162f44',
                     'font.size':10, 'axes.titleweight':'bold'})


def save(fig, name):
    fig.savefig(DEST/(name+'.png'), dpi=300, bbox_inches='tight', pad_inches=.18)
    plt.close(fig)


def panel(ax, img, title, labels=False):
    if labels:
        img = label2rgb(img, colors=list(map(plt.matplotlib.colors.to_rgb, PALETTE)), bg_label=0, bg_color=(.03,.09,.15))
    ax.imshow(img, cmap='gray', vmin=0, vmax=1, interpolation='nearest')
    ax.set_title(title, fontsize=10)
    ax.axis('off')


def examples(names, configs):
    x, ref = load(names[0])
    predictions = dict(zip([c[0] for c in configs], predict(x, configs)))
    fig, axes = plt.subplots(2, 3, figsize=(11, 6), layout='constrained')
    for i, (title, img) in enumerate([('Original', x), ('Gaussian smoothing', smooth(x, 1)),
                                      ('Reference', ref), *predictions.items()]):
        panel(axes.flat[i], img, title if i<2 else f'{title}  ·  {img.max()} nuclei', i>=2)
    save(fig, '01_pipeline')
    fig, axes = plt.subplots(2, 3, figsize=(10, 5.6), layout='constrained')
    for ax, (kind, level, _, img) in zip(axes.flat, [r for r in conditions(x, 0)
                                                       if r[0]!='clean' and r[2]<=1]):
        title = f'Noise   σ = {level:.2f}' if kind=='noise' else f'Gradient   {level:.0%}'
        panel(ax, img[120:360, 200:520] if kind=='noise' else img, title)
    save(fig, '02_perturbations')


def find_error(a, b):
    """Find a label with substantial overlap with two labels in the other mask."""
    pairs = np.bincount((a*(b.max()+1)+b).ravel(), minlength=(a.max()+1)*(b.max()+1)).reshape(-1, b.max()+1)
    for i, row in enumerate(pairs[1:], 1):
        if (row[1:] >= 80).sum() == 2 and row.sum() < 1800:
            y, x = np.where(a == i)
            return int(y.mean()), int(x.mean())


def failures(names, configs):
    fig, axes = plt.subplots(2, 4, figsize=(10, 5.4), layout='constrained')
    found = set()
    for name in names:
        x, ref = load(name)
        preds = dict(zip([c[0] for c in configs], predict(x, configs)))
        o, w = preds['Otsu'], preds['Watershed']
        for i, (a, b, title) in enumerate([(o, ref, 'Otsu merge'), (ref, w, 'Watershed split')]):
            if i in found or not (center := find_error(a, b)):
                continue
            y, col = center
            yy, xx = np.clip(center, 55, np.array(x.shape)-55)
            for j, (label, img) in enumerate([(title, x), ('Reference', ref), ('Otsu', o), ('Watershed', w)]):
                ax = axes[i, j]
                panel(ax, img[yy-55:yy+55, xx-55:xx+55], label, j>0)
                ax.add_patch(plt.Circle((col-xx+55, y-yy+55), 27, fill=False, color='white', lw=1.2))
            print(title, name, center)
            found.add(i)
        if len(found)==2:
            save(fig, '06_failures')
            return
    raise ValueError('No matching example found')


def chart(ax, data, kind, metric, title):
    for i, (method, color) in enumerate(COLORS.items()):
        group = data[(data.method==method) & data.condition.isin(['clean', kind]) &
                     (data.metric==metric)].sort_values('level')
        if method=='Otsu' and metric=='dice':
            continue
        label = 'Watershed and Otsu' if method=='Watershed' and metric=='dice' else method
        x = group.level*(100 if kind=='gradient' else 1)
        ax.plot(x, group['mean'], marker='os^'[i], color=color, lw=2, label=label)
        ax.fill_between(x, group.mean_low, group.mean_high, color=color, alpha=.12)
    ax.set_xticks(x)
    ax.set_xlabel('Noise standard deviation' if kind=='noise' else 'Left-edge attenuation (%)')
    ax.set_title(title, loc='left')
    ax.grid(axis='y', alpha=.2)
    ax.set_ylim({'dice':(.64, 1), 'f1':(.44, 1), 'count_error':(0, 120)}[metric])


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    names = json.loads((ROOT/'splits.json').read_text())['test']
    configs = list(pd.read_csv(ROOT/'selected.csv').itertuples(index=False, name=None))
    examples(names, configs)
    failures(names, configs)
    data = pd.read_csv(ROOT/'summary.csv')
    for kind, name in [('noise','03_noise'), ('gradient','04_gradient')]:
        fig, ax = plt.subplots(figsize=(6, 3.5))
        chart(ax, data, kind, 'dice', 'Mean foreground Dice')
        ax.legend(frameon=False, loc='lower left', ncol=2, fontsize=9)
        save(fig, name)
    fig, axes = plt.subplots(2, 2, figsize=(9, 5.8))
    for i, kind in enumerate(['noise', 'gradient']):
        chart(axes[0,i], data, kind, 'f1', 'Instance F1')
        chart(axes[1,i], data, kind, 'count_error', 'Mean absolute count error')
    fig.tight_layout(h_pad=1.6)
    fig.legend(*axes[0,0].get_legend_handles_labels(), ncol=3, loc='upper center',
               bbox_to_anchor=(.5, 1.08), frameon=False)
    save(fig, '05_instances')


if __name__ == '__main__':
    main()
