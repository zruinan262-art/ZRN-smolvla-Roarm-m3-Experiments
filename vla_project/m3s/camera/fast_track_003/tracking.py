"""Same-color assignment with bounded prediction and short occlusion recovery."""
from dataclasses import dataclass

import numpy as np
from scipy.optimize import linear_sum_assignment


@dataclass
class Track:
    color: str
    center: np.ndarray
    velocity: np.ndarray
    area: float
    bbox: tuple
    seen: float


def iou(left, right):
    lx, ly, lw, lh = left
    rx, ry, rw, rh = right
    intersection = max(0, min(lx+lw, rx+rw)-max(lx, rx))*max(0, min(ly+lh, ry+rh)-max(ly, ry))
    return intersection/(lw*lh+rw*rh-intersection)


class Tracker:
    def __init__(self, wait_seconds=1.15, reappear_seconds=4.0):
        self.tracks = {}
        self.next_id = 1
        self.wait_seconds = wait_seconds
        self.reappear_seconds = reappear_seconds

    def update(self, rows, now, image_shape):
        self.tracks = {k: t for k,t in self.tracks.items() if now-t.seen <= self.reappear_seconds}
        ids = list(self.tracks)
        gates = .085*np.hypot(*image_shape[:2])
        predicted = {}
        for identity, t in self.tracks.items():
            # Keep the last position useful when predictions age during occlusion.
            projected = t.center + t.velocity*min(.22, max(0., now-t.seen))
            predicted[identity] = projected
        blocked = set()
        costs = np.full((len(ids), len(rows)), 1e8)
        for j, row in enumerate(rows):
            x,y,w,h = row['bbox']
            covered = [i for i in ids if self.tracks[i].color == row['color']
                       and now-self.tracks[i].seen <= self.wait_seconds
                       and x <= predicted[i][0] <= x+w and y <= predicted[i][1] <= y+h]
            if len(covered) >= 2 and row['area'] >= 1.40*max(self.tracks[i].area for i in covered):
                # One merged detection should not pull either trajectory to its center.
                blocked.add(j)
                row['id'] = None
                continue
            for i, identity in enumerate(ids):
                track = self.tracks[identity]
                if row['color'] != track.color:
                    continue
                delta = row['center']-predicted[identity]
                distance = np.linalg.norm(delta)
                age = now-track.seen
                if age > .30:
                    distance = min(distance, 1.08*np.linalg.norm(row['center']-track.center))
                box = np.array(track.bbox, dtype=float)
                box[:2] += predicted[identity]-track.center
                gate = gates*(1+min(.46, max(0., now-track.seen)))
                ratio = row['area']/track.area
                if age > self.wait_seconds:
                    # Long reappearance requires a similar-sized contour near the last observed position.
                    gate = .90*gates
                    if not .60 <= ratio <= 1.70:
                        continue
                if distance <= gate and .24 <= ratio <= 4.2:
                    costs[i,j] = (distance/gate + .22*abs(np.log(ratio))
                                  + .25*(1-iou(box,row['bbox'])) + (.45 if age > self.wait_seconds else 0.))
        for i,j in zip(*linear_sum_assignment(costs)):
            if costs[i,j] < 1e8:
                rows[j]['id'] = ids[i]
        for j, row in enumerate(rows):
            if j in blocked:
                continue
            identity = row.get('id')
            velocity = np.zeros(2)
            area = row['area']
            if identity is None:
                identity = self.next_id
                self.next_id += 1
            else:
                old = self.tracks[identity]
                elapsed = now-old.seen
                if .001 < elapsed <= .30:
                    motion = (row['center']-old.center)/elapsed
                    speed = np.linalg.norm(motion)
                    velocity = .45*old.velocity + .55*motion*min(1., 850/max(speed, 1.))
                area = .75*old.area + .25*area
            row['id'] = identity
            self.tracks[identity] = Track(row['color'], row['center'], velocity, area, row['bbox'], now)
        return rows
