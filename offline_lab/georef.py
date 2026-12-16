"""Local planar registration of confirmed Atlas points to measured WGS 84 control."""
import argparse
import csv
import json
import math
from pathlib import Path

import cv2
import numpy as np


def fit(controls, tolerance):
    if not math.isfinite(tolerance) or tolerance <= 0:
        raise ValueError('Specify a finite positive tolerance in metres')
    if any(r['role'] not in ('fit', 'check') for r in controls):
        raise ValueError('Unknown role')
    rows = sorted(controls, key=lambda r: r['role'] != 'fit')
    n = sum(r['role'] == 'fit' for r in rows)
    if n < 4 or len(rows) - n < 2:
        raise ValueError('Need four fit and two independent check points')
    xy = np.array([[float(r[k]) for k in ('x_px', 'y_px')] for r in rows])
    ll = np.array([[float(r[k]) for k in ('lon', 'lat')] for r in rows])
    if not np.isfinite(xy).all() or not np.isfinite(ll).all():
        raise ValueError('Nonfinite coordinate')
    if (xy < 0).any() or (np.abs(ll) > [180, 85]).any():
        raise ValueError('Invalid pixel or WGS 84 range')
    for arr in [xy, ll]:
        if len(np.unique(arr, axis=0)) != len(rows):
            raise ValueError('Repeated control point')
    origin = ll[:n].mean(axis=0)
    units = np.array([math.cos(math.radians(origin[1])), 1]) * 111195
    metres = (ll - origin) * units
    if np.linalg.norm(metres, axis=1).max() > 1000:
        raise ValueError('Only small local sites supported')
    design = np.column_stack([xy, np.ones(len(rows))])
    matrix, _, rank, _ = np.linalg.lstsq(design[:n], metres[:n], rcond=None)
    if rank < 3 or np.linalg.cond(matrix[:2]) > 100:
        raise ValueError('Degenerate control geometry')
    errors = np.linalg.norm(design @ matrix - metres, axis=1)
    metrics = dict(fit_max_m=float(max(errors[:n])), check_max_m=float(max(errors[n:])))
    if errors.max() > tolerance:
        raise ValueError(f'Control error exceeds tolerance: {metrics}')
    hull = cv2.convexHull(xy[:n].astype(np.float32))

    def project(x, y):
        if not math.isfinite(x+y) or cv2.pointPolygonTest(hull, (float(x), float(y)), False) < 0:
            raise ValueError('Point outside surveyed area')
        return (origin + (np.array([x, y, 1]) @ matrix) / units).tolist()

    return project, metrics


def convert(rows, controls, tolerance):
    project, metrics = fit(controls, tolerance)
    features = []
    for row in rows:
        coords = project(float(row['x_px']), float(row['y_px']))
        features.append(dict(type='Feature', properties=row,
                             geometry=dict(type='Point', coordinates=coords)))
    return dict(type='FeatureCollection', registration=metrics, features=features)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for field in ('confirmed', 'controls', 'output'):
        parser.add_argument(field, type=Path)
    parser.add_argument('--max-error-m', required=True, type=float)
    args = parser.parse_args()
    with args.confirmed.open(encoding='utf-8-sig') as data, args.controls.open(encoding='utf-8-sig') as points:
        result = convert(csv.DictReader(data), list(csv.DictReader(points)), args.max_error_m)
    with args.output.open('x', encoding='utf8') as out:
        json.dump(result, out, ensure_ascii=False, allow_nan=False, indent=2)
    print(result['registration'], len(result['features']), 'features')
