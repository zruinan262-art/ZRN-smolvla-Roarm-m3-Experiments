"""Merge matched five-hertz results with physically unchanged prefixes."""
import json
import sys
from pathlib import Path
from stats import read, write


def main(directory):
    results = []
    for row in read('paired.csv'):
        i, group = int(row['scene']), row['group']
        if i == 0 or group == 'G':
            continue
        changed = group == 'A' or bool(row['switch_mm'])
        if changed:
            scores = json.loads((directory/f'{i}-{group}.json').read_text())
        else:
            scores = row
        results.append(dict(scene=i, group=group, geometry_reintegrated=changed,
                            original=row['placed'], placed=scores['placed'],
                            pick=scores['pick'], veto=scores['veto'], outcome=scores['outcome']))
    write('rate_sensitivity.csv',results)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
