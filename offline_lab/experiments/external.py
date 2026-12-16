"""Score the frozen detector on external TACO photos. Run with PYTHONPATH=."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess

import cv2
import torch

from ground_station.vision.litter import LitterDetector
from score import iou
from offline_lab.candidates import bottle_hints

LABELS = {4: 'bottle', 5: 'bottle', 6: 'bottle', 10: 'can', 12: 'can'}
URL = 'https://raw.githubusercontent.com/pedropro/TACO/master/data/annotations.json'


def evaluate(predictions, truth, counts):
    remaining = list(truth)
    for box in sorted(predictions, key=lambda p: -p['conf']):
        label = box['class']
        if label not in LABELS.values():
            continue
        candidates = [v for v in remaining if v['label'] == label]
        match = max(candidates, key=lambda v: iou(v, box), default=None)
        if match and iou(match, box) >= .5:
            remaining.remove(match)
            counts[label]['tp'] += 1
        else:
            counts[label]['fp'] += 1
    for obj in remaining:
        counts[obj['label']]['fn'] += 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('cache', type=Path)
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)

    def cached(url, name):
        path = args.cache / name
        if not path.exists():
            response = subprocess.check_output(["curl", "-fsSL", "--max-time", "30", "--retry", "2", url])
            path.write_bytes(response)
        return path

    annotations = cached(URL, 'taco.json').read_bytes()
    dataset = json.loads(annotations)
    images = sorted([x for x in dataset['images'] if x.get('flickr_640_url')], key=lambda x: hashlib.sha256(
        ('EcoDroneMap-v1-' + str(x['id'])).encode()).digest())[:100]

    def download(row):
        filename = row['flickr_640_url'].split('/')[-1]
        return cached('https://img.tacodataset.org/thumb/' + filename, str(row['id'])+'.jpg')

    with ThreadPoolExecutor(4) as pool:
        files = list(pool.map(download, images))
    torch.set_num_threads(2)
    model = LitterDetector(device='cpu')
    results = {key: {c: Counter(tp=0, fp=0, fn=0) for c in ('can','bottle')}
               for key in ('opt','main','opt_with_hints','main_with_hints')}
    digest = hashlib.sha256()
    for row, path in zip(images, files):
        digest.update(path.read_bytes())
        frame = cv2.imread(str(path))
        h, w = frame.shape[:2]
        sx, sy = w / row['width'], h / row['height']
        truth = []
        for ann in dataset['annotations']:
            if ann['image_id'] == row['id'] and ann['category_id'] in LABELS:
                x, y, dx, dy = ann['bbox']
                truth.append(dict(label=LABELS[ann['category_id']],
                                  bbox=[x*sx, y*sy, (x+dx)*sx, (y+dy)*sy]))
        for key in ("opt","main"):
            accepted, _, scene = model.inspect(frame, forward=key=='main')
            evaluate(accepted, truth, results[key])
            evaluate(accepted + bottle_hints(scene), truth, results[key+'_with_hints'])
    print(json.dumps(dict(images=len(images), annotations=hashlib.sha256(annotations).hexdigest(),
                          photos=digest.hexdigest(), results=results), indent=2))


if __name__ == '__main__':
    main()
