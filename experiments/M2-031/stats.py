"""Recompute descriptive and paired results from the public M2-031 tables."""
from collections import Counter
import csv
from math import comb, sqrt
from pathlib import Path
from statistics import mean, median
import random

ROOT = Path(__file__).resolve().parent
FLAGS = ['near', 'touched', 'both', 'stable', 'lift', 'pick', 'physical_place',
         'placed', 'table', 'joint_limit', 'at_cap']
MEANS = ['min_mm', 'switch_mm', 'gain_mm', 'model_s', 'model_fraction', 'gain_2s_mm',
         'min_prefix_mm', 'completion_s', 'end_s']


def read(name):
    with (ROOT/name).open() as f:
        return list(csv.DictReader(f))


def write(name, rows):
    with (ROOT/name).open('w') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def interval(k, n):
    """Wilson score interval, two-sided 95 percent."""
    z = 1.95996398454
    p = k/n
    center = (p+z*z/(2*n))/(1+z*z/n)
    radius = z*sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return max(0., center-radius), min(1., center+radius)


def summary(group, rows):
    data = dict(group=group, n=len(rows), switches=sum(bool(r['switch_mm']) for r in rows))
    for field in FLAGS:
        count = sum(r[field] == 'True' for r in rows)
        data[field] = count
        low, high = interval(count, len(rows))
        data[field+'_lo'], data[field+'_hi'] = round(low, 5), round(high, 5)
    for field in MEANS:
        values = [float(r[field]) for r in rows if r[field]]
        data[field] = round(mean(values), 5) if values else None
    return data


def paired(left, right, field, arms):
    """Estimate left minus right, pairing by scene. Exact McNemar for binary outcomes."""
    a, b = arms[left], arms[right]
    keys = [k for k in sorted(a) if a[k][field] and b[k][field]]
    binary = field in FLAGS
    value = (lambda x: int(x == 'True')) if binary else float
    diff = [value(a[k][field])-value(b[k][field]) for k in keys]
    wins, losses = sum(d > 0 for d in diff), sum(d < 0 for d in diff)
    n = wins+losses
    p = min(1., 2*sum(comb(n, k) for k in range(min(wins, losses)+1))/2**n)
    rng = random.Random(31031)
    samples = sorted(mean(rng.choices(diff, k=len(diff))) for _ in range(10000))
    return dict(left=left, right=right, metric=field, n=len(keys), higher=wins, lower=losses,
                mean_delta=round(mean(diff), 6), low=round(samples[249], 6),
                high=round(samples[9749], 6), exact_p=round(p, 10) if binary else None)


def main():
    attempts = read('paired.csv')
    held = [r for r in attempts if int(r['scene']) > 0]
    arms = {g: {int(r['scene']): r for r in held if r['group'] == g} for g in 'ABCDEFGH'}
    assert len(held) == 240 and all(set(d) == set(range(1,31)) for d in arms.values())
    assert all(arms['G'][k]['digest'] == arms['C'][k]['digest'] for k in arms['C'])
    assert len(set(r['digest'] for r in arms['B'].values())) == 30
    independent = 'ABCDEFH'
    write('summary.csv', [summary(g, list(arms[g].values())) for g in independent])
    write('paired_differences.csv', [paired(l,r,m,arms) for l,r,m in [
        ('C','H','placed'), ('C','A','placed'), ('C','B','placed'),
        ('B','H','gain_2s_mm'), ('C','H','min_prefix_mm'),
        ('D','C','placed'), ('E','C','placed'), ('F','C','placed')]])
    reasons = Counter((r['group'], r['outcome']) for r in held if r['group'] != 'G')
    write('outcomes.csv', [dict(group=g, outcome=o, count=n) for (g,o),n in sorted(reasons.items())])
    for r in read('summary.csv'):
        print(*(r[k] for k in ['group','n','switches','near','both','pick','placed','table','joint_limit','gain_2s_mm']))


if __name__ == '__main__':
    main()
