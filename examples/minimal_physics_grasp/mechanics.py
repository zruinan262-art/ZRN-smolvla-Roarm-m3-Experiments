"""M2-030 skin1 finite servo with a controller-independent free-flight trigger."""
import ctypes as ct
import hashlib
from math import acos, atan2, cos, hypot, pi, sin
import numpy as np
from evaluate import LOW as lo, HIGH as hi


def transform(pose):
    """URDF xyz in metres and fixed-axis roll, pitch and yaw in radians."""
    xyz, (roll, pitch, yaw) = pose
    ca, cb, cc = cos(roll), cos(pitch), cos(yaw)
    sa, sb, sc = sin(roll), sin(pitch), sin(yaw)
    result = np.eye(4)
    result[:3, 3] = xyz
    result[:3, :3] = [[cc*cb, cc*sb*sa-sc*ca, cc*sb*ca+sc*sa],
                       [sc*cb, sc*sb*sa+cc*ca, sc*sb*ca-cc*sa],
                       [-sb, cb*sa, cb*ca]]
    return result


def configure(config, mesh_dir, solver):
    """Load the seven pinned binary STL meshes. One simulation per process."""
    global settings, rawh, joints, box, library
    settings, library = config, solver
    box = np.array(config['box_mm'])
    rawh, joints = [], []
    for index, name in enumerate(['base_link', 'link1', 'link2', 'link3',
                                  'link4', 'link5', 'gripper_link']):
        spec = config['links'][name]
        joints.append(transform(spec['joint']))
        path = mesh_dir / (name + '.stl')
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != spec['sha256']:
            raise ValueError(f'Unexpected STL revision: {name}')
        dtype = [('normal', '<f4', 3), ('vertices', '<f4', (3, 3)), ('attribute', '<u2')]
        vertices = np.frombuffer(data, dtype=dtype, offset=84)['vertices']
        pose = transform(spec['visual'])
        vertices = (vertices * np.array([.001]*3)) @ pose[:3,:3].T + pose[:3,3]
        points = np.unique(vertices.reshape(-1, 3), axis=0)
        groups = [points[points[:,2] < .072], points[points[:,2] >= .072]] if index == 5 else [points]
        rawh.extend((index, group) for group in groups)
    joints[0][2,3] = config['base_mm'] / 1000
    joints[2][2,3] = config['shoulder_mm'] / 1000 - joints[0][2,3]


def matrices(q):
    """World transforms for the serial chain with six local Z rotations."""
    frames = [joints[0]]
    for fixed, angle in zip(joints[1:], q):
        c, s = cos(angle), sin(angle)
        rotation = np.eye(4)
        rotation[:2, :2] = [[c, -s], [s, c]]
        frames.append(frames[-1] @ fixed @ rotation)
    return np.ascontiguousarray(frames)


def ik(pt, angle, tilt=0.22, x=13.1, z=104.0, roll=pi / 2):
    """Analytic planar inverse kinematics. Position in mm and angles in radians."""
    # URDF dimensions in mm, using the shoulder axis as the vertical reference.
    a = pi - tilt
    r = hypot(*pt[:2]) - (53.653 + z) * sin(a) - (15.147 + x) * cos(a)
    h = pt[2] - settings['shoulder_mm'] - (53.653 + z) * cos(a) + (15.147 + x) * sin(a)
    upper_arm = hypot(30, 236.815)
    forearm = 144.586
    beta = acos(np.clip((r * r + h * h - upper_arm * upper_arm - forearm * forearm) / (2 * upper_arm * forearm), -1, 1))
    s = atan2(r, h) - atan2(forearm * sin(beta), upper_arm + forearm * cos(beta))
    return np.array([atan2(pt[1], pt[0]), s - atan2(30, 236.815), beta + atan2(30, 236.815), a - s - beta, roll, angle])

def hulls():
    """Split the distal hull into overlapping parts without filling the finger gap."""
    for link, points in rawh:
        if link == 6:
            yield link, points[points[:, 0] <= .027]
            yield link, points[points[:, 0] >= .023]
        else:
            yield link, points


class Sim:

    """Single-arm, single-ball simulator using the pinned finite motor profile."""

    def __init__(self, name, *, pt, hz, mu, K, D, t, split, mass, it, basket,
                 tilt, x, z, force, speed, seed, torque, sheet, gain, motor,
                 skin, q=None):
        if not all((split, sheet, motor, skin, basket)) or t <= 0:
            raise ValueError("The minimal example requires the skin1 geometry and servo.")
        self.cfg = {k: v for (k, v) in locals().items() if k not in ('self', '__class__')}
        self.hz = hz
        self.name = name
        self.force = force
        self.speed = speed
        self.torque = torque
        self.target = np.array(pt, float)
        self.goal = lambda v, a: ik(v, a, tilt, x, z)
        self.q = self.goal(self.target + [0, 0, 60], 1.24) if q is None else q.copy()
        self.drive = []
        self.vel = np.zeros(6)
        self.load = np.zeros(6)
        # Per-axis equivalent inertia, viscous damping and torque caps in SI.
        self.inertia = np.array([0.026, 0.037, 0.009, 0.002, 0.00065, 0.00045])
        self.visc = np.array([0.11, 0.15, 0.08, 0.05, 0.025, 0.02])
        self.limit = np.array([1.4, 2.8, 1.4, 0.8, 0.45, torque])
        self.initial = self.q.copy()
        self.o = np.zeros(57)
        self.o[:3] = self.target / 1000
        self.log = []
        self.sub = []
        self.stage = []
        self.bad = False
        self.control = []
        solver = self.lib = ct.CDLL(str(library.resolve()))
        ptr = ct.c_void_p
        db = ct.c_double
        solver.config22.argtypes = [db] * 4
        solver.config22(mass, 0.6, hz, it)
        solver.extra.argtypes = [db] * 3 + [ct.c_int]
        solver.extra(K, D, mu, basket)
        solver.plane(1)
        solver.create.argtypes = [ptr, ptr]
        solver.create.restype = ptr
        solver.hull.argtypes = [ptr, ct.c_int, ptr, ct.c_int, ptr]
        solver.tick.argtypes = [ptr] * 4
        solver.destroy.argtypes = [ptr]
        pts = self.target * 0.001
        b = box * 0.001
        self.obj = solver.create(pts.ctypes.data, b.ctypes.data)
        m = self.matrix(self.q)
        for (k, p) in hulls():
            p = np.ascontiguousarray(p, dtype=float)
            solver.hull(self.obj, k, p.ctypes.data, len(p), m.ctypes.data)
        # Inner pads in each finger frame, bounds in millimetres.
        if sheet:
            from itertools import product
            assert split and t > 0
            for (k, dims) in [(5, [[-10.1, -10.1 + t], [-13, 13], [82, 109]]), (6, [[28, 57], [-6 - t, -6], [-32, -6]])]:
                p = np.array(list(product(*dims)), dtype=float) / 1000
                solver.hull(self.obj, k, p.ctypes.data, -8, m.ctypes.data)
        assert np.all(self.q >= lo) & np.all(self.q <= hi), self.q

    def matrix(self, q):
        return matrices(q)

    def __del__(self):
        if hasattr(self, 'obj'):
            self.lib.destroy(self.obj)

    def step(self, y, stage, grip=False, vmax=1.0):
        """Integrate one servo step with finite torque, contact feedback and the table guard."""
        o = self.o
        dt = 1 / self.hz
        if np.any(y < lo - 1e-06) or np.any(y > hi + 1e-06):
            self.bad = True
        dq = np.clip((np.clip(y, lo, hi) - self.q) / dt, -vmax, vmax)
        # Local J6 feedback uses load and a 60 mm effective lever arm.
        if grip:
            f = max(o[32], abs(o[52]) / 0.06)
            dq[5] = np.clip((f - self.force) * self.cfg['gain'], -self.speed, 0.5) if f > 0 or o[30] > 0 else -self.speed
            if self.q[5] < 0.56:
                dq[5] = max(0.0, dq[5])
        if abs(o[52]) > self.torque:
            dq[5] = max(0.3, dq[5])
        if self.cfg['motor']:
            tau = np.clip(self.inertia * (dq - self.vel) / dt + self.visc * self.vel - self.load, -self.limit, self.limit)
            dq = np.clip(self.vel + (tau + self.load - self.visc * self.vel) * dt / self.inertia, -vmax, vmax)
            self.drive.append(np.r_[tau, self.load, self.vel])
        q = np.clip(self.q + dq * dt, lo, hi)
        m = self.matrix(q)
        o = np.zeros(66)
        o[42] = 10
        # Use small steps in fast, unsupported flight regardless of stage name.
        if self.o[5] < -0.12 and (not int(self.o[6])) and (not self.o[45]):
            n = max(1, int(np.ceil(4200 / self.hz)))
            self.lib.config22(self.cfg['mass'], 0.6, n * self.hz, self.cfg['it'])
            peak = 0
            flag = 0
            for j in range(1, n + 1):
                u = self.matrix(self.q + (q - self.q) * (j / n))
                o = np.zeros(66)
                o[42] = 10
                flag |= self.lib.tick(self.obj, u.ctypes.data, o.ctypes.data, None)
                peak = max(peak, o[26])
                self.sub.append(np.r_[len(self.log), j / n, o[:57]])
            o[26] = peak
            self.lib.config22(self.cfg['mass'], 0.6, self.hz, self.cfg['it'])
        else:
            flag = self.lib.tick(self.obj, m.ctypes.data, o.ctypes.data, None)
        if self.cfg['motor']:
            self.vel = (q - self.q) / dt if not flag else np.zeros(6)
            self.load = o[57:63].copy()
            self.drive[-1] = np.r_[self.drive[-1], o[63:66]]
        o = o[:57]
        if not flag:
            self.q = q
        else:
            m = self.matrix(self.q)
        self.o = o
        # Stable record layout documented in README. The stage list is separate.
        self.log.append(np.r_[self.q, o, flag, m[5, :3, 3] * 1000, m[5, :3, :3].ravel()])
        self.control.append(y.copy())
        self.stage.append(stage)

    def line(self, stage, dur, pt, a, grip=False):
        """Interpolate joint targets with a cubic ramp over dur seconds."""
        end = self.goal(pt, a)
        start = self.q.copy()
        n = round(dur * self.hz)
        for i in range(1, n + 1):
            r = i / n
            self.step(start + (end - start) * (r * r * (3 - 2 * r)), stage, grip)

    def pick(self, carry=False):
        """Descend, close on a force target, lift, hold and conditionally carry."""
        pt = self.target.copy()
        a = 1.24
        for _ in range(round(0.24 * self.hz)):
            self.step(self.q, 'OPEN')
        pt[:2] = self.o[:2] * 1000
        self.line('ALIGN', 0.8, pt + [0, 0, 25], a)
        self.line('DESCEND', 0.85, pt, a)
        for i in range(round(5 * self.hz)):
            self.step(self.q, 'CLOSE', True)
            if self.o[30] > 0.4 and self.o[32] > 0.4:
                break
        for i in range(round(0.32 * self.hz)):
            self.step(self.q, 'CHECK', True)
        top = pt + [0, 0, 60]
        self.line('LIFT', 1.25, top, 0.8, True)
        self.line('HOLD', 2.4, top, 0.8, True)
        if carry == 'local':
            return
        if carry and self.o[2] > 0.045 and (int(self.o[6]) & 96 == 96):
            self.cfg['carry'] = True
            end = ik(box + [-16, -6, 98], 0.8, 0.83, self.cfg['x'], self.cfg['z'])
            start = self.q.copy()
            for i in range(3 * self.hz):
                r = (i + 1) / (3 * self.hz)
                self.step(start + (end - start) * r * r * (3 - 2 * r), 'CARRY', True)
            for i in range(round(0.65 * self.hz)):
                self.step(self.q, 'ABOVE', True)
            self.goal = lambda v, a: ik(v, a, 0.83, self.cfg['x'], self.cfg['z'])
            top = box + [-16, -6, 98]
        self.line('RELEASE', 0.85, top, 1.32)
        self.line('REST', 1.4, top, 1.32)
