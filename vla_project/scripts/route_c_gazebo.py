"""路线 C 本地 Gazebo 专用验收。只加载 MOCK 策略。"""
import argparse
from dataclasses import replace
from pathlib import Path
import sys
from threading import Event
import time

import cv2
import rclpy
from action_msgs.msg import GoalStatus
from control_msgs.action import FollowJointTrajectory
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from trajectory_msgs.msg import JointTrajectoryPoint

from app.control import ActionAdapter, Calibration, Controller, SafetyController, SafetyError
from app.hardware import DeviceError
from app.observation import Frame, capture
from app.policy import MockPolicy
from app.route_c import ObservationContext, absolute_joint_target, joint_names
from app.transport import PolicyClient, PolicyServer, TransportError

NAMES = joint_names(6)
CAMERA = "observation.images.overview"
NS = 10**9


class Camera:
    def __init__(self, node, decode, stamp_ns):
        self.decode, self.stamp_ns, self.message = decode, stamp_ns, None
        self.sub = node.create_subscription(Image, "/sim_world/overview/image_raw", self.update, qos_profile_sensor_data)

    def update(self, message):
        self.message = message

    def read(self):
        image = cv2.cvtColor(self.decode(self.message), cv2.COLOR_BGR2RGB)
        return Frame(image.shape[0], image.shape[1], image.tobytes())

    @property
    def stamp(self):
        return self.stamp_ns(self.message.header.stamp)


class GazeboRobot:
    arms, width = ("left",), 6

    def __init__(self, node, sim, plan):
        self.node, self.sim, self.plan = node, sim, plan
        self.stop_request = Event()
        self.heartbeat = None
        self.after_motion = None
        self.submitted = 0
        self.last_result = None
        self.stop_record = None
        self.latched = False

    def read(self):
        return tuple(self.sim.current()[1])

    def wait(self, predicate, timeout, watchdog=None):
        deadline = time.monotonic() + timeout
        while not predicate():
            if watchdog:
                watchdog()
            if time.monotonic() >= deadline:
                raise TimeoutError("等待 Gazebo 控制器超时")
            rclpy.spin_once(self.node, timeout_sec=.015)

    def cancel(self, handles, results):
        cancel = [handle.cancel_goal_async() for handle in handles]
        self.wait(lambda: all(future.done() for future in cancel), 2.)
        self.wait(lambda: all(future.done() for future in results), 3.)
        return [{"ack": future.result().return_code == 0 and any(
                     bytes(item.goal_id.uuid) == bytes(handle.goal_id.uuid) for item in future.result().goals_canceling),
                 "status": result.result().status}
                for handle, future, result in zip(handles, cancel, results)]

    def send_guarded(self, targets, expires_at):
        if self.latched:
            raise DeviceError("仿真执行器已锁存")
        stamp, current = self.sim.current()
        target = absolute_joint_target(targets["left"], current, NAMES, "radian", "absolute_joint", backend_unit="radian")
        goal, duration = self.plan(current, NAMES, target, "rad", "absolute")
        duration = max(duration, 2.2 if self.after_motion else .5)
        start = stamp + 120_000_000
        pending, handles, results = [], [], []
        next_probe = 0.
        triggered = False

        def watchdog():
            nonlocal next_probe, triggered
            _, measured = self.sim.current()
            if self.after_motion and results and not triggered and abs(measured[0]-current[0]) > .002:
                triggered = True
                self.after_motion()
            if self.stop_request.is_set():
                raise DeviceError("用户停止请求")
            if time.time() >= expires_at:
                raise DeviceError("动作执行期间过期")
            now = time.monotonic()
            if self.heartbeat and now >= next_probe:
                self.heartbeat()
                next_probe = now + .12

        try:
            watchdog()
            for client, segment in zip(self.sim.clients, (slice(0, 5), slice(5, 6))):
                action = FollowJointTrajectory.Goal()
                action.trajectory.header.stamp.sec, action.trajectory.header.stamp.nanosec = divmod(start, NS)
                action.trajectory.joint_names = list(NAMES[segment])
                a, b = list(current[segment]), list(goal[segment])
                finish = JointTrajectoryPoint(positions=b, velocities=[0.] * len(b))
                finish.time_from_start.sec, finish.time_from_start.nanosec = divmod(round(duration*NS), NS)
                action.trajectory.points = [JointTrajectoryPoint(positions=a, velocities=[0.] * len(a)), finish]
                pending.append(client.send_goal_async(action))
            self.submitted += 1
            self.wait(lambda: all(future.done() for future in pending), 2., watchdog)
            handles = [f.result() for f in pending if f.result().accepted]
            results = [handle.get_result_async() for handle in handles]
            if len(handles) != len(pending):
                raise DeviceError("轨迹目标被拒绝")
            self.wait(lambda: all(future.done() for future in results), max(6., duration*5), watchdog)
            watchdog()
            if any(f.result().status != GoalStatus.STATUS_SUCCEEDED or f.result().result.error_code != 0 for f in results):
                raise DeviceError("轨迹执行失败")
            actual = self.read()
            error = max(abs(a-b) for a,b in zip(actual, goal))
            if error > .02:
                raise DeviceError(f"目标反馈误差 {error}")
            self.last_result = {"command_rad": goal, "actual_rad": actual, "max_error_rad": error}
        except (RuntimeError, OSError, ValueError) as error:
            self.latched = True
            # 接收尚未返回的目标句柄再取消。无法确认时保留锁存，并报告取消未验证。
            try:
                self.wait(lambda: all(future.done() for future in pending), 2.)
                handles = [f.result() for f in pending if f.result().accepted]
                results = [handle.get_result_async() for handle in handles]
                confirmations = self.cancel(handles, results)
            except (RuntimeError, OSError, ValueError) as cancel_error:
                self.stop_record = {"reason": str(error), "cancel_error": str(cancel_error), "triggered": triggered}
            else:
                self.stop_record = {"reason": str(error), "controllers": confirmations, "triggered": triggered,
                                    "position_at_stop": self.read()}
            raise DeviceError(f"仿真停止：{error}") from error


class InvalidPolicy(MockPolicy):
    def predict_chunk(self, obs):
        chunk = super().predict_chunk(obs)
        return replace(chunk, actions=(replace(chunk.actions[0], values=(0.,) * 12),))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sim_root", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.sim_root / "scripts"))
    from capture_sim import decode_image, stamp_ns
    from sim_action import LIMITS, SimAction, plan
    from verify_sim import log
    rclpy.init()
    node = rclpy.create_node("vla_route_c_gazebo")
    try:
        sim = SimAction(node)
        sim.check_simulation()
        camera = Camera(node, decode_image, stamp_ns)
        # SIMULATION_ONLY: MOCK 值表示围绕起始仿真位姿的小幅偏移。
        def make_robot():
            robot = GazeboRobot(node, sim, plan)
            low, high = zip(*LIMITS)
            calibration = Calibration(low, high, (.085,) * 6, (1.,) * 6, robot.read(), True)
            return robot, SafetyController(ActionAdapter(robot.arms, calibration), False, 9.)

        def obs(robot, task, session, seq):
            robot.wait(lambda: camera.message is not None and abs(camera.stamp-sim.current()[0]) < 110_000_000, 4.)
            context = ObservationContext("SIMULATION_DATA", NAMES, "radian",
                                         {CAMERA: "gazebo-overview"}, camera.stamp, "simulation")
            result = capture(robot, {"gazebo-overview": camera}, {CAMERA: "gazebo-overview"},
                             task, time.time(), session, seq, context=context)
            return result

        def rejected(controller, observation, robot):
            before = robot.submitted
            try:
                controller.step(observation, continuous=True)
            except (SafetyError, DeviceError):
                assert robot.submitted == before and len(controller.queue) == 0 and controller.safety.stopped
            else:
                raise AssertionError("拒绝用例提交了动作")

        with PolicyServer(lambda: MockPolicy(6, ttl=8.), 6).start() as server:
            robot, safety = make_robot()
            client = PolicyClient(server.server_address[1], 6, timeout=.6)
            robot.heartbeat = client.check_connection
            controller = Controller(robot, client, safety, period=.02)
            controller.reset("normal")
            for seq, task in enumerate(("hold pose A", "hold pose A", "switch to pose B")):
                controller.step(obs(robot, task, "normal", seq), continuous=True)
                log(stage="MOCK_POLICY_SIMULATION", seq=seq, chunk=controller.last_chunk,
                    queue=len(controller.queue), **robot.last_result)
                assert controller.last_chunk["action_index"] == (1 if seq == 1 else 0)
                time.sleep(.03)
            controller.stop()
            rejected(controller, obs(robot, "switch to pose B", "normal", 3), robot)
            log(stage="stopped_reject", old_queue=len(controller.queue))
            client.close()

        with PolicyServer(lambda: InvalidPolicy(6, ttl=8.), 6).start() as server:
            robot, safety = make_robot()
            client = PolicyClient(server.server_address[1], 6, timeout=.6)
            controller = Controller(robot, client, safety)
            controller.reset("malformed")
            rejected(controller, obs(robot, "malformed", "malformed", 0), robot)
            log(stage="wrong_width_rejected", submitted=robot.submitted)
            client.close()

        for mode in ("tcp_disconnect", "explicit_stop"):
            with PolicyServer(lambda: MockPolicy(6, ttl=8.), 6).start() as server:
                robot, safety = make_robot()
                client = PolicyClient(server.server_address[1], 6, timeout=.45)
                robot.heartbeat = client.check_connection
                def trigger():
                    if mode == "tcp_disconnect":
                        server.shutdown()
                        server.server_close()
                    else:
                        robot.stop_request.set()
                robot.after_motion = trigger
                controller = Controller(robot, client, safety)
                controller.reset(mode)
                current = obs(robot, "cancel while moving", mode, 0)
                try:
                    controller.step(current, continuous=True)
                except (DeviceError, SafetyError):
                    record = robot.stop_record
                    log(stage=mode, record=record, stopped=safety.stopped, queue=len(controller.queue))
                    assert record["triggered"] and len(record["controllers"]) == 2
                    assert all(row["ack"] and row["status"] == GoalStatus.STATUS_CANCELED for row in record["controllers"])
                    initial = robot.read()
                    stamp = sim.current()[0]
                    robot.wait(lambda: sim.current()[0] - stamp >= 500_000_000, 4.)
                    drift = max(abs(a-b) for a,b in zip(initial, robot.read()))
                    assert drift < .012
                    rejected(controller, obs(robot, "cancel while moving", mode, 1), robot)
                    log(stage="cancel_hold", case=mode, drift_rad=drift, submitted=robot.submitted)
                else:
                    raise AssertionError("断链或停止没有中断轨迹")
                try:
                    client.close()
                except TransportError:
                    if mode != "tcp_disconnect":
                        raise
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
