"""Controller-blind scoring of one M2-030-format physics trace.

World Z points up from the table. SI units in Bullet, mm in derived geometry.
A half-open interval [i,j) contains j-i solver samples. No controller stages,
commands from future steps or policy identity enter the physical predicates.
"""
import numpy as np

LOW = np.array([-3.1416, -1.5708, -1., -1.5708, -3.1416, 0.])
HIGH = np.array([3.1416, 1.5708, 2.95, 1.5708, 3.1416, 1.7073206169167185])
OPEN_CHANGE = np.radians(3)
BOX = np.array([450.76054486, 147.6137098])
FINGERS = 32 | 64
BASKET = 512


def spans(mask):
    """Return all uninterrupted true intervals, including boundary runs."""
    edges = np.diff(np.r_[False, mask, False].astype(int))
    return list(zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)))


def longest(mask):
    return max(spans(mask), key=lambda pair: pair[1] - pair[0], default=(0, 0))


def outside(q):
    return np.any((q < LOW - 1e-6) | (q > HIGH + 1e-6))


def geometry(a):
    """Return ball, TCP and ball relative to fixed finger link, all in mm."""
    ball = a[:, 6:9] * 1000
    rotation = a[:, 67:76].reshape(-1, 3, 3)
    origin = a[:, 64:67]
    tcp = origin + rotation[:, :, 2] * 115.428
    return ball, tcp, np.einsum('ij,ijk->ik', ball - origin, rotation)


def legacy_gate(a, hz, ball, tcp, fingers, box):
    """Preserve the older 120 Hz contact and 5 Hz placement gates as a veto."""
    stride = hz // 5
    n = len(a) // stride
    if n < 7:
        return False
    end = n * stride
    sample = slice(stride - 1, end, stride)
    points = ball[sample]
    height = points[:, 2]
    opening = a[sample, 5]
    over = (np.abs(points[:, :2] - box) < [32, 41]).all(1) & (height > 72)
    marks = np.bitwise_and.reduce(fingers[:end].reshape(-1, hz // 120), axis=1)
    for left, right in spans(marks == FINGERS):
        first, last = left // 24, right // 24
        if right-left < 48 or last+5 >= n:
            continue
        if opening[max(0, first-5):first+1].max()-opening[first:last+1].min() < OPEN_CHANGE:
            continue
        for j in range((left+47)//24, last):
            if height[j] < 42 or tcp[sample][j, 2]-tcp[sample][first, 2] < 15:
                continue
            k = next((u for u in range(j, last) if over[u]), None)
            if (k is not None and min(height[j:k+1]) >= 40 and over[last-1]
                    and opening[last+3]-opening[k] >= OPEN_CHANGE
                    and not marks[(last+2)*24:].any()):
                return True
            break
    return False


def evaluate(trace, hz=240, box=BOX, torque=.22, terminated=False):
    """Score complete observations. Separate physical events and safety vetoes."""
    a = trace['a']
    if hz % 120 or len(a) == 0 or a.shape[1] != 76 or not np.isfinite(a).all():
        raise ValueError('Expected finite 76-column observations at a multiple of 120 Hz')
    ball, tcp, local = geometry(a)
    q = a[:, :6]
    bits = a[:, 12].astype(int)
    fingers = bits & FINGERS
    support = a[:, 51].astype(int)
    both = (fingers == FINGERS) & (a[:, 36] > .001) & (a[:, 38] > .001)
    rise = ball[:, 2] - 22.5
    free = both & (rise >= 20) & (support == 0)
    start, stop = longest(free)
    two_start, two_end = longest(both)
    speed = np.linalg.norm(a[:, 9:12], axis=1)
    distance = np.linalg.norm(ball-tcp, axis=1)
    flags = a[:, 63].astype(int)
    depth = max(a[:, 13].max(), a[:, 32].max()) * 1000
    errors = []
    if terminated:
        errors.append('safety_stop')
    if abs(rise[0]) > .02 or bits[0] or speed[0] > .01 or a[0, 36:40].any():
        errors.append('initial')
    if np.any(flags & 1):
        errors.append('table')
    if np.any(flags & 6):
        errors.append('rim_or_self')
    if (bits & 31).any() or a[:, 59].any():
        errors.append('nonfinger')
    if abs(a[:, 58]).max() > torque + .0001:
        errors.append('torque')
    sub = trace.get('sub', np.empty(0))
    if len(sub):
        if not np.isfinite(sub).all():
            errors.append('substep_invalid')
        depth = max(depth, sub[:, [9, 28]].max()*1000)
        if (sub[:, 8].astype(int) & 31).any() or sub[:, 55].any():
            errors.append('substep_body')
        if abs(sub[:, 54]).max() > torque+.0001:
            errors.append('substep_load')
    if depth > .5:
        errors.append('penetration')
    drive = trace.get('drive', np.empty(0))
    if len(drive) and (not np.isfinite(drive).all() or
                       (abs(drive[:, :6]) > np.array([1.4, 2.8, 1.4, .8, .45, torque])+1e-6).any()):
        errors.append('motor')
    if outside(q) or outside(trace['init']):
        errors.append('executed_limit')
    for key in ('raw', 'y'):
        values = trace.get(key, np.empty(0))
        if len(values) and (not np.isfinite(values).all() or outside(values)):
            errors.append(key+'_limit')

    inside_xy = (abs(ball[:, :2]-box) < [32, 41]).all(1)
    above = inside_xy & (ball[:, 2] > 72)
    settled = inside_xy & (abs(ball[:, 2]-26) < 1) & (speed < .01) & (support == BASKET)
    at_rest = len(a) >= hz and settled[-hz:].all() and not fingers[-hz:].any()
    slip = None
    grasp = released = carried = False
    release_time = None
    if stop > start and start > 0:
        slip = np.linalg.norm(local[start:stop]-local[start], axis=1).max()
        closing = np.maximum.accumulate(q[:start+1, 5])-q[:start+1, 5]
        active = closing.max() >= OPEN_CHANGE and tcp[start:stop, 2].max()-tcp[:start, 2].min() >= 15
        grasp = active and stop-start >= 2*hz
        # Opening must coincide with separation. Reject late reopening after a drop.
        left = max(start, stop-hz//10)
        right = min(len(a), stop+hz)
        released = (stop+hz <= len(a) and not fingers[stop+hz//3:].any()
                    and not fingers[-hz:].any()
                    and q[stop:right, 5].max()-q[left:stop, 5].min() > OPEN_CHANGE
                    and q[stop, 5] > q[left:stop, 5].min())
        carried = above[stop-1] and above[start:stop].any()
        if released:
            release_time = stop/hz
    placement = bool(grasp and carried and released and at_rest
                     and legacy_gate(a, hz, ball, tcp, fingers, box))
    fail = ('safety' if errors else 'placed' if placement else 'transfer/release' if grasp
            else 'hold' if free.any() else 'lift' if both.any() else 'bilateral' if fingers.any()
            else 'contact' if distance.min() <= 50 else 'approach')
    return dict(min_mm=float(distance.min()), near=bool(distance.min() <= 50),
                touched=bool(fingers.any()), both=bool(both.any()), bilateral_s=(two_end-two_start)/hz,
                stable=bool(two_end-two_start >= .4*hz), lift=bool(free.any()), peak_mm=float(rise.max()),
                hold_s=(stop-start)/hz, slip_mm=slip, hold_start=start/hz if stop else None,
                release_s=release_time, released=bool(released), settled=bool(at_rest),
                physical_grasp=bool(grasp), physical_place=placement, depth_mm=float(depth),
                table=bool((flags & 1).any()), joint_limit=any('limit' in x for x in errors),
                veto='|'.join(errors), pick=bool(grasp and not errors),
                placed=bool(placement and not errors), outcome=fail)
