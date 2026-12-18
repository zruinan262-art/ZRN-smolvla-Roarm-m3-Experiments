"""场景配置只供 Mock 成像。识别端只用颜色和轮廓确定类别编号。"""

OBJECTS = (
    ("OBJ-003", "red", "cylinder"),
    ("OBJ-002", "blue", "sphere"),
    ("OBJ-004", "blue", "cylinder"),
    ("OBJ-001", "red", "sphere"),
)
IDENTITIES = {(color, shape): i for i, (_, color, shape) in enumerate(OBJECTS)}

SORT_LAYOUTS = (
    ((.265,.075),(.265,-.070),(.334,-.045),(.331,.015)),
    ((.265,.075),(.265,-.070),(.334,-.045),(.331,.007)),
)
PICK_LAYOUTS = (
    ((.300,.050),(.300,-.050),(.338,-.102),(.252,.095)),
    ((.300,-.050),(.300,.050),(.334,-.115),(.258,.104)),
)
OBSTACLE_B_LAYOUT = ((.300,.050),(.300,-.035),(.338,-.102),(.265,-.143))
OBSTACLES = {
    "obstacle_b": ((.268,.138,.207),(.018,.024,.114)),
    "obstacle_c": ((.200,.200,.235),(.075,.080,.170)),
}


def layout(mode, second):
    positions = (SORT_LAYOUTS if mode == "sort" else PICK_LAYOUTS)[int(second)]
    if mode == "obstacle_b":
        positions = OBSTACLE_B_LAYOUT
    return [
        {"id": key, "color": color, "shape": shape, "center": [x,y,.160 if shape == "sphere" else .175]}
        for (key, color, shape), (x,y) in zip(OBJECTS, positions)
    ]
