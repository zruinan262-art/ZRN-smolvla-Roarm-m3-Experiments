"""Audit public summary arithmetic, pair matching and figure inputs offline."""
import hashlib
import math
import statistics
from collections import Counter
from stats import read, ROOT


def main():
    historical = read('rescore.csv')
    assert len(historical) == 305
    valid = [r for r in historical if r['eligible'] == 'True']
    assert len(valid) == 297
    for row in valid:
        assert row['pick'] == row['old_pick'] and row['placed'] == row['old_place']
    assert sum(r['placed'] == 'True' for r in valid) == 62
    assert sum(r['pick'] == 'True' for r in valid) == 116
    assert sum(r['old_original'] != r['old_after'] for r in read('counterfactual.csv')) == 9
    checks = read('geometry.csv')
    for name, reference in zip(['original','mount','candidate'], [15.67,12.67,2.73]):
        assert round(statistics.median(float(r[name]) for r in checks),2) == reference
    assert all(int(r['windows']) == 352 for r in read('offline.csv'))
    assert round(max(float(r['ball_height_mm']) for r in read('skin1.csv'))-22.5,2) == 74.51
    commands = read('simulated_actions.csv')
    assert len(commands) == 31*120
    assert all(int(row['scene'])*120+int(row['tick']) == k for k,row in enumerate(commands))
    assert all(math.isfinite(float(r['j'+str(j)])) for r in commands for j in range(1,7))
    records = read('paired.csv')
    assert len(records) == 31*8
    index = {(int(r['scene']), r['group']):r for r in records}
    for i in range(31):
        arms = {g:index[i,g] for g in 'ABCDEFGH'}
        assert len({round(float(r['start_mm']),5) for r in arms.values()}) == 1
        assert arms['C']['digest'] == arms['G']['digest']
        for g, threshold in zip('CDEFH',[165,100,50,25,165]):
            r = arms[g]
            if r['switch_mm']:
                assert float(r['switch_mm']) < threshold and float(r['gain_mm']) > 30
            elif g != 'H':
                assert r['digest'] == arms['B']['digest']
        for r in arms.values():
            assert float(r['end_s']) <= 24
            if r['placed'] == 'True':
                assert not r['veto'] and r['pick'] == 'True' and r['settled'] == 'True'
    rate = read('rate_sensitivity.csv')
    assert len(rate) == 210
    for row in rate:
        if row['geometry_reintegrated'] == 'False':
            assert row['placed'] == row['original']
    for r in read('summary.csv'):
        arm = [index[i,r['group']] for i in range(1,31)]
        assert int(r['placed']) == sum(t['placed']=='True' for t in arm)
        assert int(r['switches']) == sum(bool(t['switch_mm']) for t in arm)
        assert sum(int(t['count']) for t in read('outcomes.csv') if t['group']==r['group']) == 30
    assert len(read('conditional.csv')) == sum(bool(index[i,'C']['switch_mm']) for i in range(1,31))
    print('PASS: historical decisions, episode geometry, 30 paired scenes, gates and rate sensitivity')


if __name__ == '__main__':
    main()
