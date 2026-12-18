"""Perspective render of a static candy-and-box scene, without physics."""
import numpy as np
from PIL import Image, ImageDraw

SIZE = (640, 480)

CAMERAS = {
    "front": {"eye": [0, -0.48, 1.0], "target": [0, -0.04, 0.0], "focal_px": 555},
    "wrist": {"eye": [0, 0.10, 0.34], "target": [0, -0.13, 0.0], "focal_px": 370},
}


def box(center, size, color):
    x, y, z = np.asarray(size) / 2
    vertices = np.array([[-x, -y, -z], [x, -y, -z], [x, y, -z], [-x, y, -z],
                         [-x, -y, z], [x, -y, z], [x, y, z], [-x, y, z]]) + center
    return [(vertices[list(indices)], tuple(int(c * light) for c in color))
            for indices, light in [((0, 1, 5, 4), .76), ((1, 2, 6, 5), .88),
                                   ((2, 3, 7, 6), .69), ((3, 0, 4, 7), .84),
                                   ((4, 5, 6, 7), 1.0)]]


def render(camera, config=None):
    config = CAMERAS[camera] if config is None else config
    eye = np.array(config["eye"])
    forward = np.array(config["target"]) - eye
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, config.get("up", [0, 0, 1]))
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    focal = config["focal_px"]
    # Fixed tabletop, candy packet, open carton and a simplified static arm silhouette.
    faces = [([[x0, y0, .001], [x1, y0, .001], [x1, y1, .001], [x0, y1, .001]], (196, 188, 171))
             for x0, x1, y0, y1 in [(-.70, .70, -.70, .50)]]
    for center, size, color in [
        ((-.19, -.18, .015), (.091, .037, .026), (46, 39, 44)),
        ((-.19, -.18, .029), (.045, .036, .002), (173, 65, 66)),
        ((.10, -.21, .009), (.16, .12, .014), (230, 226, 215)),
        ((.10, -.268, .045), (.16, .006, .085), (233, 229, 217)),
        ((.10, -.152, .045), (.16, .006, .085), (230, 228, 220)),
        ((.022, -.21, .045), (.006, .12, .085), (236, 232, 220)),
        ((.178, -.21, .045), (.006, .12, .085), (222, 217, 206)),
        ((0, .20, .026), (.15, .13, .048), (53, 63, 68)),
        ((0, .20, .125), (.063, .063, .19), (50, 58, 63)),
        ((0, .151, .234), (.06, .145, .054), (70, 77, 80)),
        ((0, .10, .26), (.053, .079, .029), (44, 51, 53)),
        ((-.024, .06, .248), (.012, .072, .025), (49, 54, 55)),
        ((.024, .06, .248), (.012, .072, .025), (49, 54, 55)),
    ]:
        faces.extend(box(center, size, color))
    screen = Image.new("RGB", SIZE, (170, 169, 164))
    draw = ImageDraw.Draw(screen)
    projected = []
    for index, (vertices, color) in enumerate(faces):
        points = np.array(vertices) - eye
        depth = points @ forward
        if np.min(depth) <= .015:
            continue
        coordinates = np.column_stack([320 + focal * (points @ right) / depth,
                                        240 - focal * (points @ up) / depth])
        if index == 0:
            draw.polygon([tuple(p) for p in coordinates], fill=color)
        else:
            projected.append((depth.mean(), coordinates, color))
    for _, coordinates, color in sorted(projected, key=lambda item: -item[0]):
        draw.polygon([tuple(p) for p in coordinates], fill=color)
    return screen
