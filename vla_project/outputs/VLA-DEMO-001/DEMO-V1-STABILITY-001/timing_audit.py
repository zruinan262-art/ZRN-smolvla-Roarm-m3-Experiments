"""Join recorded controller feedback and terminal Action results to selected MTC segments."""
from pathlib import Path
import json
import sys
from moveit_task_constructor_msgs.msg import Solution, TaskDescription
from rclpy.serialization import deserialize_message

def measure(task):
    solution = deserialize_message((task/"selected.cdr").read_bytes(), Solution)
    stages = {s.id:s.name for s in deserialize_message((task/"stages.cdr").read_bytes(), TaskDescription).stages}
    plan = {"hand": [], "gripper": []}
    for part in solution.sub_trajectory:
        trajectory = part.trajectory.joint_trajectory
        if trajectory.points:
            end = trajectory.points[-1].time_from_start
            key = "gripper" if len(trajectory.joint_names) == 1 else "hand"
            plan[key].append((stages[part.info.stage_id], end.sec+end.nanosec*1e-9))
    goals = {}
    results = []
    known = {"/hand_controller/follow_joint_trajectory":"hand",
             "/gripper_controller/gripper_cmd":"gripper", "/execute_task_solution":"mtc"}
    for line in (task/"observe.jsonl").read_text().splitlines():
        if not line.startswith("["):
            continue
        stamp, event, data = json.loads(line)
        if event in known:
            for uid, status in data:
                record = goals.setdefault(uid, {})
                if status == 1:
                    record.setdefault("accepted_ros_s", stamp)
                if status == 2:
                    record.setdefault("executing_ros_s", stamp)
        elif event == "action_feedback" and data[0] in known:
            record = goals.setdefault(data[1], {})
            record.setdefault("first_feedback_ros_s", stamp)
            record["last_feedback_ros_s"] = stamp
            record["feedback_count"] = record.get("feedback_count", 0)+1
        elif event == "action_result" and data[0] in known:
            channel = known[data[0]]
            item = dict(goals.get(data[1], {}))
            item.update(channel=channel, uuid=data[1], status=data[2], result=data[3], terminal_ros_s=stamp)
            if channel in plan:
                indices = [x for x in results if x["channel"] == channel]
                item["stage"], item["trajectory_s"] = plan[channel][len(indices)]
            results.append(item)
    return {"task":str(task), "results":results}

if __name__ == "__main__":
    print(json.dumps([measure(Path(task)) for task in sys.argv[1:]], indent=2))
