"""CAM-DATA-002 timestamp matching. This module does not write training data."""
from bisect import bisect_left
from dataclasses import dataclass
import math

PROVENANCE = {
    ('SYNTHETIC_IMAGE_EVENT', 'SYNTHETIC_STATE'),
    ('REAL_CAMERA', 'REAL_ROBOT_STATE'),
}


@dataclass(frozen=True)
class ImageEvent:
    sequence: int
    timestamp_ns: int
    clock_domain: str
    provenance: str


@dataclass(frozen=True)
class RobotState:
    timestamp_ns: int
    clock_domain: str
    provenance: str
    positions_rad: tuple[float, ...]


@dataclass(frozen=True)
class Pair:
    image: ImageEvent
    state: RobotState | None
    delta_ns: int | None
    reason: str


def synchronize(images, states, joint_names, tolerance_ns):
    """Nearest timestamp, tie goes to earlier state; an out-of-window image stays unmatched."""
    images, states, names = tuple(images), tuple(states), tuple(joint_names)
    if type(tolerance_ns) is not int or tolerance_ns < 0:
        raise ValueError('invalid tolerance')
    if not names or len(set(names)) != len(names) or not all(isinstance(n, str) and n for n in names):
        raise ValueError('invalid joint names')
    events = (*images, *states)
    if any(not isinstance(event.clock_domain, str) or not event.clock_domain.strip() for event in events):
        raise ValueError('events must use one explicit common clock domain')
    domains = {event.clock_domain for event in events}
    if len(domains) > 1:
        raise ValueError('events must use one explicit common clock domain')
    if any(type(event.timestamp_ns) is not int or event.timestamp_ns < 0 for event in events):
        raise ValueError('invalid event timestamp')
    if len({i.provenance for i in images}) > 1 or len({s.provenance for s in states}) > 1:
        raise ValueError('mixed source provenance')
    if any(i.provenance not in {p[0] for p in PROVENANCE} for i in images):
        raise ValueError('invalid image provenance')
    if any(s.provenance not in {p[1] for p in PROVENANCE} for s in states):
        raise ValueError('invalid state provenance')
    if images and states and (images[0].provenance, states[0].provenance) not in PROVENANCE:
        raise ValueError('synthetic and real data cannot be paired')
    if any(type(i.sequence) is not int or i.sequence < 0 for i in images):
        raise ValueError('invalid image sequence')
    for series in (images, states):
        if any(a.timestamp_ns >= b.timestamp_ns for a, b in zip(series, series[1:])):
            raise ValueError('timestamps must be strictly increasing')
    if any(a.sequence >= b.sequence for a, b in zip(images, images[1:])):
        raise ValueError('image sequences must be strictly increasing')
    if any(len(s.positions_rad) != len(names) or not all(math.isfinite(x) for x in s.positions_rad)
           for s in states):
        raise ValueError('invalid joint state values')
    timestamps = [s.timestamp_ns for s in states]
    pairs = []
    for image in images:
        i = bisect_left(timestamps, image.timestamp_ns)
        candidates = states[max(0, i-1):i+1]
        if not candidates:
            pairs.append(Pair(image, None, None, 'NO_STATE'))
            continue
        best = min(candidates, key=lambda s: abs(image.timestamp_ns-s.timestamp_ns))
        delta = best.timestamp_ns-image.timestamp_ns
        if abs(delta) > tolerance_ns:
            pairs.append(Pair(image, None, delta, 'OUTSIDE_TOLERANCE'))
        else:
            pairs.append(Pair(image, best, delta, 'MATCHED'))
    return pairs
