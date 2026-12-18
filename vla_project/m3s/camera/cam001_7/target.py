"""Shared calibration-target geometry and quality metrics."""
import cv2
import numpy as np

PATTERN = (9, 6)
SIZE = (1280, 720)
SQUARE_M = 0.019
MIN_SHARPNESS = 65
MIN_TRAIN = 20
MIN_VALIDATION = 5
MAX_TOTAL = 40
OBJECT = np.zeros((PATTERN[0]*PATTERN[1], 3), np.float64)
OBJECT[:, :2] = np.mgrid[:PATTERN[0], :PATTERN[1]].T.reshape(-1, 2) * SQUARE_M


def corners(gray, live=False):
    if live:
        # 在缩小的画面找角点，回到原分辨率做亚像素精修。
        preview = cv2.resize(gray, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
        ok, pts = cv2.findChessboardCorners(
            preview, PATTERN, cv2.CALIB_CB_ADAPTIVE_THRESH | cv2.CALIB_CB_NORMALIZE_IMAGE |
            cv2.CALIB_CB_FAST_CHECK)
        if ok:
            pts = cv2.cornerSubPix(gray, pts*2 + .5, (5, 5), (-1, -1),
                                   (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, .01))
    else:
        ok, pts = cv2.findChessboardCornersSB(gray, PATTERN, cv2.CALIB_CB_NORMALIZE_IMAGE)
    return pts.reshape(-1, 2) if ok else None


def quality(gray, points):
    height, width = gray.shape
    hull = cv2.convexHull(points)
    x, y, w, h = cv2.boundingRect(hull)
    mask = np.zeros((h, w), np.uint8)
    cv2.fillConvexPoly(mask, np.rint(hull - [x, y]).astype(np.int32), 255)
    lap = cv2.Laplacian(gray[y:y+h, x:x+w], cv2.CV_64F)
    sharpness = float(lap[mask != 0].var())
    bins = {min(2, int(cy*3/height))*3+min(2, int(cx*3/width)) for cx, cy in points}
    center = points.mean(axis=0) / [width, height]
    margin = min(x, y, width-x-w, height-y-h)
    return dict(sharpness=sharpness, area=cv2.contourArea(hull)/(width*height),
                margin=int(margin), bins=sorted(bins), center=center.tolist())


def repeated_pose(points, previous):
    # 比较全分辨率角点位移，同时允许棋盘格检测返回相反的排序。
    for saved in previous:
        for ordered in (saved, saved[::-1]):
            displacement = points - ordered
            if np.sqrt(np.mean(np.sum(displacement**2, axis=1))) < 15:
                return True
    return False
