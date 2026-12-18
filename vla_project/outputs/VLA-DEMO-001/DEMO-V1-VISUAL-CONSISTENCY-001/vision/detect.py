"""纯像素 OpenCV 算法。颜色掩膜和轮廓形状特征彼此独立。"""
import math
import cv2
import numpy as np
from catalog import IDENTITIES, OBJECTS

RED = (((0, 105, 55), (10, 255, 255)), ((170, 105, 55), (179, 255, 255)))
BLUE = (((100, 105, 55), (132, 255, 255)),)
MIN_AREA = 38
KERNEL = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))


def segment(hsv, intervals):
    mask = np.zeros(hsv.shape[:2], dtype=np.uint8)
    for low, high in intervals:
        mask |= cv2.inRange(hsv, low, high)
    # 开运算去除离散噪点，保留物体轮廓边缘的空缺。
    return cv2.morphologyEx(mask, cv2.MORPH_OPEN, KERNEL)


def round_silhouette(contour):
    """沿轮廓链逐像素评价拟合椭圆，减小多边形顶点随亚像素平移变化的影响。"""
    if len(contour) < 5:
        return False
    (x,y), (w,h), degrees = cv2.fitEllipse(contour)
    if min(w,h) < 2.:
        return False
    radians = math.radians(degrees)
    c,s = math.cos(radians), math.sin(radians)
    rotation = np.array([[c,-s],[s,c]])
    radial_error = np.linalg.norm((contour[:,0,:]-[x,y]) @ rotation / [w/2,h/2], axis=1)-1.
    return np.sqrt(np.mean(radial_error**2)) <= .042 and np.max(np.abs(radial_error)) <= .10


def features(contour, width, height):
    area = cv2.contourArea(contour)
    if area < MIN_AREA:
        return None
    perimeter = cv2.arcLength(contour, True)
    x, y, w, h = cv2.boundingRect(contour)
    (_, _), (a, b), _ = cv2.minAreaRect(contour)
    aspect = max(a, b)/max(min(a, b), 1.)
    circularity = 4*math.pi*area/perimeter**2
    fill = area/max(a*b, 1.)
    solidity = area/cv2.contourArea(cv2.convexHull(contour))
    corners = len(cv2.approxPolyDP(contour, .027*perimeter, True))
    moments = cv2.moments(contour)
    center = moments["m10"]/area, moments["m01"]/area
    shape = "UNKNOWN"
    if x > 0 and y > 0 and x+w < width and y+h < height and solidity >= .92:
        if (1.00 <= aspect <= 1.16 and circularity >= .82 and .68 <= fill <= .89 and
                (corners >= 7 or (corners == 6 and circularity >= .86 and round_silhouette(contour)))):
            shape = "sphere"
        elif 1.65 <= aspect <= 2.95 and .48 <= circularity <= .81 and .71 <= fill <= .96:
            shape = "cylinder"
    return dict(shape=shape, bounding_box=[x, y, w, h], center_u=center[0], center_v=center[1],
                contour_area=area, perimeter=perimeter, aspect_ratio=aspect,
                circularity=circularity, detection_status="UNKNOWN" if shape == "UNKNOWN" else "VALID")


def detect(bgr):
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    red, blue = segment(hsv, RED), segment(hsv, BLUE)
    annotated = bgr.copy()
    results = []
    for color, mask in (("red", red), ("blue", blue)):
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        for contour in sorted(contours, key=lambda item: cv2.boundingRect(item)[:2]):
            row = features(contour, bgr.shape[1], bgr.shape[0])
            if row is None:
                continue
            index = IDENTITIES.get((color, row["shape"]))
            key = OBJECTS[index][0] if index is not None else None
            row.update(color=color, detection_id=int(key[-3:]) if key else 0)
            results.append(row)
    occupied = []
    for row in results:
        x, y, w, h = row["bounding_box"]
        cv2.rectangle(annotated, (x, y), (x+w-1, y+h-1), (0, 255, 255), 1)
        cv2.drawMarker(annotated, (round(row["center_u"]), round(row["center_v"])),
                       (255, 255, 255), cv2.MARKER_CROSS, 5)
        occupied.append((x, y, x+w, y+h))

    for row in results:
        x, y, w, h = row["bounding_box"]
        color, shape = row["color"], row["shape"]
        number = row["detection_id"]
        label = f"{color.title()} {shape.title()}"
        if number:
            label += f" OBJ-{number:03}"
        font = cv2.FONT_HERSHEY_SIMPLEX
        (width, height), baseline = cv2.getTextSize(label, font, .35, 1)
        left = max(2, min(x, bgr.shape[1]-width-3))
        # 标签互相避让，同时保留每个实测轮廓的边界框。
        for dy in (0,-13,13,-26,26,-39,39,-52,52):
            bottom = max(height+3, min(y-4+dy, bgr.shape[0]-baseline-3))
            candidate = (left-1,bottom-height-1,left+width+1,bottom+baseline+1)
            if not any(candidate[0]<r and candidate[2]>l and candidate[1]<b and candidate[3]>t
                       for l,t,r,b in occupied):
                break
        occupied.append(candidate)
        cv2.rectangle(annotated, candidate[:2], candidate[2:], (35,35,35), cv2.FILLED)
        cv2.putText(annotated,label,(left,bottom),font,.35,(255,255,255),1,cv2.LINE_AA)
    return results, (red, blue, red | blue, annotated)
