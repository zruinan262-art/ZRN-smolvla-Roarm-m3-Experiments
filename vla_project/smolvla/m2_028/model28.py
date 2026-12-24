"""M2-028 offline entry point. Import this module first inside the dedicated simulation process."""
from source28 import *
import hashlib
from pathlib import Path
import scene
urdf=out/'model/roarm_m3.urdf'
assert Path.cwd()==out and hashlib.sha256(urdf.read_bytes()).hexdigest()==profile['model_sha256']
scene.URDF=urdf
assert [list(x) for x in scene.limits()]==bounds
import sim16, audit, numpy as np
assert sim16.c.URDF==urdf and np.array_equal(sim16.lim,profile['baseline'])
sim16.lim[:]=bounds
assert np.array_equal(audit.lim,bounds)
from sim16 import Trial,Bullet,matrices,view
from score28 import judge
