"""独立透视渲染。场景配置只供生成端和离线评分使用。"""
import cv2
import numpy as np

WIDTH, HEIGHT, FOCAL = 512, 352, 470.
CX, CY = 255.5, 175.5
EYE = np.array([.68, .28, .46])
LOOK = np.array([.30, 0., .16])
FRAME = "roarm_vision/camera/optical_frame"
PALETTE = {"red": (235, 29, 27), "blue": (29, 65, 239),
           "green": (40, 215, 65), "table": (137, 129, 110),
           "screen": (171, 166, 154)}


def unit(vector):
    return vector / np.linalg.norm(vector)


forward = unit(LOOK - EYE)
right = unit(np.cross(forward, [0, 0, 1]))
down = np.cross(forward, right)
ROTATION = np.column_stack((right, down, forward))


def scene(case):
    """物体落在与 OFFICIAL-011 相同高度的台面，位置扰动限于视觉试验。"""
    def obj(color, shape, y, x=.30, z=None):
        return dict(color=color, shape=shape, center=[x, y, z if z is not None else
                    (.175 if shape == "cylinder" else .160)])

    red = obj("red", "cylinder", .05)
    blue = obj("blue", "sphere", -.05)
    cases = {
        "V01": [red, blue],
        "V02": [obj("red", "cylinder", -.05), obj("blue", "sphere", .05)],
        "V03": [obj("red", "sphere", .05), obj("blue", "cylinder", -.05)],
        "V04": [red, obj("red", "sphere", -.05)],
        "V05": [obj("red", "sphere", .05), blue],
        "V06": [red],
        "V07": [blue],
        "V08": [],
        "V09": [red, blue],
        "V10": [red, blue, {**obj("screen", "box", .080, .338, .174),
                           "half": [.009, .006, .023]}],
        "V11": [obj("green", "sphere", -.05), obj("red", "box", .05)],
    }
    return cases[case]


def project(center):
    x, y, z = ROTATION.T @ (np.asarray(center) - EYE)
    return [float(CX + FOCAL*x/z), float(CY + FOCAL*y/z)]


def box(ray, offset, half):
    """用三个坐标轴的 slab 交集计算可见盒面。"""
    inv = np.divide(1, ray, out=np.full_like(ray, 1e20), where=ray != 0)
    a, b = (-half-offset)*inv, (half-offset)*inv
    near = np.minimum(a, b)
    start = near.max(axis=-1)
    end = np.maximum(a, b).min(axis=-1)
    axis = near.argmax(axis=-1)
    normals = np.eye(3)[axis] * np.where(ray < 0, 1, -1)
    normal = np.take_along_axis(normals, axis[..., None], axis=-1)
    return np.where((end >= start) & (start > 0), start, np.inf), normal[..., 0]


def sphere(ray, offset):
    a = np.sum(ray*ray, axis=-1)
    b = ray @ offset
    discr = b*b-a*(offset@offset-.01**2)
    t = (-b-np.sqrt(np.maximum(discr, 0)))/a
    normal_z = (offset[2]+t*ray[..., 2])/.01
    return np.where((discr >= 0) & (t > 0), t, np.inf), normal_z


def cylinder(ray, offset):
    """分别求柱侧和两盖的交点，再选择最近可见表面。"""
    a = np.sum(ray[..., :2]**2, axis=-1)
    b = ray[..., :2] @ offset[:2]
    d = b*b-a*(offset[:2]@offset[:2]-.01**2)
    root = np.sqrt(np.maximum(d, 0))
    hits = []
    with np.errstate(divide="ignore", invalid="ignore"):
        for t in ((-b-root)/a, (-b+root)/a):
            z = offset[2]+t*ray[..., 2]
            hits.append(np.where((d >= 0) & (t > 0) & (abs(z) <= .025), t, np.inf))
        for z in (.025, -.025):
            t = (z-offset[2])/ray[..., 2]
            radial = offset[:2]+t[..., None]*ray[..., :2]
            hits.append(np.where((t > 0) & ((radial**2).sum(axis=-1) <= .01**2), t, np.inf))
    kind = np.argmin(hits, axis=0)
    return np.min(hits, axis=0), np.where(kind == 2, 1., np.where(kind == 3, -1., 0.))


def render(case, objects=None, eye=EYE, rotation=ROTATION, intrinsics=(FOCAL, FOCAL, CX, CY)):
    fx, fy, cx, cy = intrinsics
    scale = 2
    u, v = np.meshgrid((np.arange(WIDTH*scale)+.5)/scale-.5,
                       (np.arange(HEIGHT*scale)+.5)/scale-.5)
    ray = np.stack(((u-cx)/fx, (v-cy)/fy, np.ones_like(u)), axis=-1) @ rotation.T
    rgb = np.full(ray.shape, (70, 74, 79) if case != "V09" else (106, 90, 78), dtype=np.uint8)
    depth = np.full(u.shape, np.inf)
    table = dict(color="table", shape="box", center=[.30, 0., .10], half=[.20, .25, .05])
    for obj in [table, *(scene(case) if objects is None else objects)]:
        offset = eye - obj["center"]
        shape = obj["shape"]
        if shape == "box":
            dist, _ = box(ray, offset, np.array(obj.get("half", [.01]*3)))
            shade = np.where(np.isfinite(dist), .91, 0.)
        else:
            if shape == "cylinder" and "rotation" in obj:
                orientation = np.asarray(obj["rotation"])
                dist, normal_z = cylinder(ray @ orientation, offset @ orientation)
            else:
                dist, normal_z = (sphere if shape == "sphere" else cylinder)(ray, offset)
            shade = .73+.25*np.clip(normal_z, 0., 1.)
        visible = dist < depth
        shade *= .80 if case == "V09" else 1.
        rgb[visible] = (shade[visible, None]*PALETTE[obj["color"]]).astype(np.uint8)
        depth[visible] = dist[visible]
    return cv2.resize(rgb, (WIDTH, HEIGHT), interpolation=cv2.INTER_AREA)
