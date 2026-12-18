"""Non-actuating path admission diagnostics, using explicit robot-unit fixtures."""
import numpy as np

from sim_adapter import ActionAdapter


def swept_sphere_collision(a_start, a_end, b_start, b_end, sum_radii):
    """Exact minimum distance of two linearly moving spheres over one common segment."""
    relative_start = np.asarray(a_start) - b_start
    relative_end = np.asarray(a_end) - b_end
    delta = relative_end - relative_start
    square = float(delta @ delta)
    t = np.clip(-float(relative_start @ delta) / square, 0, 1) if square else 0
    gap = relative_start + t * delta
    return bool(gap @ gap <= sum_radii**2)


class RecoverySafety(ActionAdapter):
    """Production output stays locked. Only test fixtures exercise path checks."""

    def preflight(self, path, segment_seconds, epoch, observation_time, inference_start, now,
                  freshness_limit, timeout, velocity_limits, max_step):
        # Seconds use a single injected monotonic clock. Freshness is checked again at admission.
        if self.stopped:
            return "STOPPED"
        if epoch != self.epoch:
            return "STALE_EPOCH"
        clock = [observation_time, inference_start, now, freshness_limit, timeout]
        if not np.isfinite(clock).all() or not 0 <= observation_time <= inference_start <= now:
            return "INVALID_TIMESTAMP"
        if timeout <= 0 or now - inference_start >= timeout:
            return "DEADLINE_EXCEEDED"
        if freshness_limit <= 0 or now - observation_time >= freshness_limit:
            return "STALE_OBSERVATION"
        path = np.asarray(path, dtype=float)
        segment_seconds = np.asarray(segment_seconds, dtype=float)
        velocity_limits = np.asarray(velocity_limits, dtype=float)
        if (path.ndim != 2 or path.shape[1] != 6 or len(path) < 2 or
                segment_seconds.shape != (len(path) - 1,) or velocity_limits.shape != (6,) or
                not np.isfinite(path).all() or not np.isfinite(segment_seconds).all() or
                not np.isfinite(velocity_limits).all() or not np.isfinite(max_step) or
                np.any(segment_seconds <= 0) or np.any(velocity_limits <= 0) or max_step <= 0):
            return "INVALID_PATH"
        if np.any((path < self.limits[:, 0]) | (path > self.limits[:, 1])):
            return "JOINT_LIMIT"
        delta = np.abs(np.diff(path, axis=0))
        if np.any(delta > max_step):
            return "STEP_LIMIT"
        if np.any(delta / segment_seconds[:, None] > velocity_limits):
            return "VELOCITY_LIMIT"
        return None

    def review(self, path, segment_seconds, epoch, observation_time, inference_start, now,
               freshness_limit, timeout, velocity_limits, max_step, collision_checks=None):
        failure = self.preflight(path, segment_seconds, epoch, observation_time, inference_start,
                                 now, freshness_limit, timeout, velocity_limits, max_step)
        if failure is not None:
            return failure
        if (collision_checks is None or len(collision_checks) != 2 or
                not all(callable(check) for check in collision_checks)):
            return "COLLISION_CHECK_UNAVAILABLE"
        for left, right in zip(path[:-1], path[1:], strict=True):
            for verdict, check in zip(("SELF_COLLISION", "ENVIRONMENT_COLLISION"), collision_checks, strict=True):
                try:
                    collision = check(left, right)
                except (RuntimeError, ValueError):
                    return "COLLISION_CHECK_UNAVAILABLE"
                if collision is True:
                    return verdict
                if collision is not False:
                    return "COLLISION_CHECK_UNAVAILABLE"
        return "MAPPING_NOT_VERIFIED"
