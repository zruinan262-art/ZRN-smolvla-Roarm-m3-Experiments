"""Fixture-only, fail-closed bridge from the admission gate to MoveIt/FCL."""
import json
from pathlib import Path
import subprocess
import sys
import time

import numpy as np

from recovery_safety import RecoverySafety


class RuntimeAudit(RecoverySafety):
    def __init__(self, binary, urdf, srdf):
        super().__init__()
        self.command = [str(binary), str(urdf), str(srdf)]

    def review_fixture(self, path, durations, observation, started, epoch, scene,
                       freshness=.9, deadline=1., clock=time.monotonic):
        def preflight(now):
            return self.preflight(path,durations,epoch,observation,started,now,
                                  freshness,deadline,[.1]*6,.05)
        now = clock()
        rejected = preflight(now)
        if rejected:
            return {"decision":rejected, "commands":0}
        try:
            request = "\n".join([str(len(path)), *(" ".join(map(str,p)) for p in path),
                                  " ".join(map(str,durations))])
            budget = min(observation+freshness, started+deadline)-now
            result = subprocess.run([*self.command,scene], input=request, text=True,
                                    capture_output=True, timeout=budget, check=True)
            status, samples, segments = result.stdout.strip().split()
            if status not in ("WORLD_COLLISION","SELF_COLLISION","SAMPLED_CLEAR_DIAGNOSTIC",
                              "JOINT_LIMIT","VELOCITY_LIMIT","INVALID_DURATION"):
                raise ValueError("Unknown collider reply")
            decision = preflight(clock())
            if decision is None:
                # Discrete clearance alone never authorizes a command.
                decision = "MAPPING_NOT_VERIFIED" if status == "SAMPLED_CLEAR_DIAGNOSTIC" else status
            return {"decision":decision,"mesh_result":status,"samples":int(samples),
                    "segment_or_count":int(segments),"continuous_clearance_verified":False,"commands":0}
        except subprocess.TimeoutExpired:
            return {"decision":preflight(clock()) or "AUDIT_TIMEOUT","commands":0}
        except (OSError, subprocess.CalledProcessError, ValueError):
            return {"decision":"COLLISION_CHECK_UNAVAILABLE","commands":0}


def test(out, binary, urdf, srdf):
    gate = RuntimeAudit(binary,urdf,srdf)
    home = np.array([0,0,1.5708,0,0,.2])
    near = home + [.04,0,0,0,0,0]
    crossing = np.tile(home,(26,1))
    crossing[:,0] = np.linspace(-.5,.5,len(crossing))
    cases = {}
    def check(name, expected, path=None, durations=None, scene="table", **kwargs):
        now = time.monotonic()
        params = {"observation":now,"started":now,"epoch":gate.epoch,"scene":scene}
        params.update(kwargs)
        result = gate.review_fixture([home,near] if path is None else path,
                                     [1] if durations is None else durations, **params)
        cases[name] = result
        if result["decision"] != expected or result["commands"] != 0:
            raise RuntimeError(f"{name}: {result}")

    check("sampled_clear_but_mapping_locked","MAPPING_NOT_VERIFIED")
    check("collision_inside_submitted_path","WORLD_COLLISION",crossing,[.5]*25,"center-obstacle")
    folded = np.array([2.64934,1.0682,2.49371,.944334,.0125457,.738298])
    check("self_collision","SELF_COLLISION",[folded,folded])
    check("over_step","STEP_LIMIT",[home,home+[.06,0,0,0,0,0]])
    check("outside_joint_range","JOINT_LIMIT",[home,home+[0,0,2,0,0,0]])
    check("over_speed","VELOCITY_LIMIT",durations=[.1])
    now = time.monotonic()
    check("stale_observation","STALE_OBSERVATION",observation=now-2,started=now)
    check("inference_timeout","DEADLINE_EXCEEDED",observation=now-2,started=now-2)
    check("invalid_scene","COLLISION_CHECK_UNAVAILABLE",scene="unknown")
    # Successful collision sampling must not rescue an expired observation.
    # Inject monotonic readings while leaving the real collider call intact.
    base = time.monotonic()
    readings = iter([base, base+1.])
    check("expires_during_audit","STALE_OBSERVATION",observation=base,started=base,
          deadline=2.,clock=lambda:next(readings))
    old = gate.epoch
    gate.stop()
    check("stopped","STOPPED")
    gate.reset()
    check("old_epoch","STALE_EPOCH",epoch=old)
    (out/"runtime-safety.json").write_text(json.dumps(
        {"cases":cases,"controller_commands":0,"authorization":"LOCKED",
         "coverage":"generic M3 fixed-scene fixtures, discrete path sampling"},indent=2)+"\n")
    print(f"{len(cases)} runtime diagnostic cases passed; controller_commands=0")


if __name__ == "__main__":
    test(*(Path(arg) for arg in sys.argv[1:]))
