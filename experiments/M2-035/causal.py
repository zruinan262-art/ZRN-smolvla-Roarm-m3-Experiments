"""Reference for the R2 retrospective cutoff (nanoseconds on one host clock).

All events must be preassigned to nonoverlapping 200 ms slots. Call choose()
once per feedback slot, including gaps. Verify per-stream sequence, timestamps
and content digests before use. The caller supplies the previously finalized
pair only when it came from the immediately preceding slot. No device access.
"""
from dataclasses import dataclass
from itertools import product
from math import isfinite, pi
from typing import Iterable, Optional, Sequence, Tuple

MS = 1_000_000


@dataclass(frozen=True)
class Frame:
    slot: int
    stamp: int
    digest: str
    repeat: bool = False
    available: Optional[int] = None  # Application receipt time, if instrumented.


@dataclass(frozen=True)
class Feedback:
    episode: str
    slot: int
    sent: int
    received: int
    q: Tuple[float, ...]  # J1 through J6 in radians, increasing J6 opens the gripper.


@dataclass(frozen=True)
class Pair:
    state: Feedback
    front: Frame
    wrist: Frame

    def clocks(self) -> Tuple[int, int, int, int]:
        return self.state.sent, self.state.received, self.front.stamp, self.wrist.stamp


def regular(left: Pair, right: Pair) -> bool:
    """Check timing only. Joint validity belongs to the later label check."""
    return (left.state.episode == right.state.episode
            and left.state.slot + 1 == right.state.slot
            and all(150 * MS <= b - a <= 250 * MS
                    for a, b in zip(left.clocks(), right.clocks())))


def choose(state: Optional[Feedback], front: Iterable[Frame], wrist: Iterable[Frame],
           previous: Optional[Pair], *, reserve_ms: int = 0,
           require_receipt: bool = False) -> Optional[Pair]:
    """Freeze the best available pair. Return None on a gap, never backfill.

    A missing receipt timestamp is allowed for retrospective replay only.
    For live use, set require_receipt=True and log the image buffer entry time.
    """
    if not 0 <= reserve_ms <= 50:
        raise ValueError("reserve_ms must lie in [0, 50]")
    if state is None:
        return None
    deadline = state.received - reserve_ms * MS

    def allowed(frame: Frame) -> bool:
        if frame.slot != state.slot or frame.repeat or not frame.digest:
            return False
        if not state.received - 50 * MS <= frame.stamp <= deadline:
            return False
        if frame.available is None:
            return not require_receipt
        return frame.stamp <= frame.available <= deadline

    def rank(pair: Pair):
        t1, t2 = pair.front.stamp, pair.wrist.stamp
        follows = previous is not None and regular(previous, pair)
        return follows, min(t1, t2), -abs(t1 - t2), t1, t2

    candidates = (Pair(state, a, b) for a, b in
                  product(filter(allowed, front), filter(allowed, wrist))
                  if a.digest != b.digest)
    return max(candidates, key=rank, default=None)


def edge(left: Optional[Pair], right: Optional[Pair],
         bounds: Sequence[Tuple[float, float]]) -> bool:
    """Validate a derived-action transition. Bounds are an offline profile."""
    if left is None or right is None or not regular(left, right):
        return False
    if len(bounds) != 6:
        raise ValueError("six joint ranges are required")
    return feedback_edge(left.state, right.state, bounds)


def feedback_edge(left: Feedback, right: Feedback, bounds: Sequence[Tuple[float, float]]) -> bool:
    """Check measured targets with no assumption about later image availability."""
    if left.episode != right.episode or left.slot + 1 != right.slot:
        return False
    if len(bounds) != 6:
        raise ValueError("six joint ranges are required")
    for a, b in [(left.sent, right.sent), (left.received, right.received)]:
        if not 150 * MS <= b - a <= 250 * MS:
            return False
    for item in (left, right):
        q = item.q
        if len(q) != 6 or not all(isfinite(x) and lo - 1e-8 <= x <= hi + 1e-8
                                  for x, (lo, hi) in zip(q, bounds)):
            return False
        if round(q[2] * 4096 / (2 * pi)) < 0:
            return False
    return max(abs(x - y) for x, y in zip(left.q, right.q)) <= 0.20


def target_window(current: Optional[Pair], later: Sequence[Optional[Feedback]],
                  bounds: Sequence[Tuple[float, float]]) -> Optional[Tuple[Tuple[float, ...], ...]]:
    """M2-038 R2Q diagnostic. Only current enters the observation.

    The caller uses an already finalized R2 pair and applies the same retry and
    episode masks as in the baseline. Later feedback is for supervision only.
    A target with no valid image cannot become the next policy input.
    """
    if current is None or len(later) != 5:
        return None
    before = current.state
    result = []
    for after in later:
        if after is None or not feedback_edge(before, after, bounds):
            return None
        result.append(after.q)
        before = after
    return tuple(result)


def starts(valid_edges: Iterable[bool], length: int):
    """Yield starts of overlapping length-k edge windows within one episode."""
    if length < 1:
        raise ValueError("length must be positive")
    run = 0
    for i, valid in enumerate(valid_edges):
        run = run + 1 if valid else 0
        if run >= length:
            yield i - length + 1
