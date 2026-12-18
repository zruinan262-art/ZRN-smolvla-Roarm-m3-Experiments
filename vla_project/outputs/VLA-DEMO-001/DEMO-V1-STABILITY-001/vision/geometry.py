"""由相机标定和物体尺寸先验求解世界坐标，完全独立于渲染场景。"""
import numpy as np

TABLE_CENTER = (.300, 0., .100)
TABLE_SIZE = (.400, .500, .100)
TOP = round(TABLE_CENTER[2]+TABLE_SIZE[2]/2, 12)
RADIUS = .010
PRIORS = {shape: (height, round(TOP+height/2, 12), orientation)
          for shape, height, orientation in (("cylinder", .050, "UPRIGHT_ASSUMED_YAW_UNOBSERVABLE"),
                                              ("sphere", 2*RADIUS, "ROTATION_UNOBSERVABLE"))}


class Invalid(ValueError):
    pass


def camera_matrix(info):
    k = np.asarray(info.k).reshape(3, 3)
    p = np.asarray(info.p).reshape(3, 4)
    if (not 1 <= info.width <= 4096 or not 1 <= info.height <= 4096 or
            info.distortion_model != "plumb_bob" or len(info.d) != 5 or
            not np.allclose(info.d, 0., atol=1e-12, rtol=0) or
            not np.allclose(np.asarray(info.r).reshape(3, 3), np.eye(3)) or
            not np.isfinite(k).all() or min(k[0, 0], k[1, 1]) <= 0 or
            not np.allclose(k[2], [0., 0., 1.]) or
            not np.allclose(p, np.column_stack((k, np.zeros(3)))) or
            not (0 <= k[0, 2] < info.width and 0 <= k[1, 2] < info.height) or
            info.binning_x not in (0, 1) or info.binning_y not in (0, 1) or
            any((info.roi.x_offset, info.roi.y_offset, info.roi.width, info.roi.height, info.roi.do_rectify)) or
            abs(np.linalg.det(k)) < 1e-9):
        raise Invalid("INVALID_CAMERA_INFO")
    return k


def transform_matrix(transform):
    t, q = transform.translation, transform.rotation
    x, y, z, w = q.x, q.y, q.z, q.w
    params = [t.x, t.y, t.z, x, y, z, w]
    if not np.isfinite(params).all() or abs(x*x+y*y+z*z+w*w-1.) > 1e-6:
        raise Invalid("INVALID_TF")
    result = np.eye(4)
    result[:3, :3] = [[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                     [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                     [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]]
    result[:3, 3] = params[:3]
    r = result[:3, :3]
    if not np.allclose(r.T @ r, np.eye(3), atol=1e-6) or not abs(np.linalg.det(r)-1.) < 1e-6:
        raise Invalid("INVALID_TF")
    return result


def ray(u, v, inv_k, t_world_camera, width, height):
    if not (np.isfinite([u, v]).all() and 0 <= u < width and 0 <= v < height):
        raise Invalid("INVALID_PIXEL")
    direction = t_world_camera[:3, :3] @ (inv_k @ [u, v, 1.])
    if not np.isfinite(direction).all() or np.linalg.norm(direction) < 1e-9:
        raise Invalid("INVALID_RAY")
    return direction


def intersection(origin, direction, z):
    if not np.isfinite([*origin, *direction, z]).all():
        raise Invalid("INVALID_RAY")
    if abs(direction[2]) < 1e-8:
        raise Invalid("PARALLEL_RAY")
    distance_parameter = (z-origin[2])/direction[2]
    if not np.isfinite(distance_parameter) or distance_parameter <= 0.:
        raise Invalid("NONPOSITIVE_LAMBDA")
    point = origin+distance_parameter*direction
    half_xy = np.asarray(TABLE_SIZE[:2])/2-RADIUS
    if not np.isfinite(point).all():
        raise Invalid("INVALID_INTERSECTION")
    if np.any(abs(point[:2] - TABLE_CENTER[:2]) > half_xy):
        raise Invalid("OUTSIDE_TABLE")
    return point, distance_parameter
