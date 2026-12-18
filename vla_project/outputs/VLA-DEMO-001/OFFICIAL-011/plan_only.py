"""Expose RViz MoveGroup planning while refusing combined planning/execution."""
import rclpy
from rclpy.action import ActionServer, GoalResponse, CancelResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from moveit_msgs.action import MoveGroup
from moveit_msgs.srv import GetMotionPlan


class PlanningProxy:
    def __init__(self, node):
        self.node = node
        self.group = ReentrantCallbackGroup()
        self.planner = node.create_client(GetMotionPlan, "/plan_kinematic_path", callback_group=self.group)
        self.server = ActionServer(
            node, MoveGroup, "/move_action", self.plan,
            goal_callback=self.accept, cancel_callback=lambda _: CancelResponse.ACCEPT,
            callback_group=self.group)

    def accept(self, goal):
        if goal.planning_options.plan_only:
            return GoalResponse.ACCEPT
        self.node.get_logger().warn("Refused ordinary MoveGroup execution; use RoArm Task Control")
        return GoalResponse.REJECT

    async def plan(self, goal):
        result = MoveGroup.Result()
        if not self.planner.service_is_ready():
            result.error_code.val = -1
            goal.abort()
            return result
        request = GetMotionPlan.Request(motion_plan_request=goal.request.request)
        response = await self.planner.call_async(request)
        planned = response.motion_plan_response
        result.trajectory_start = planned.trajectory_start
        result.planned_trajectory = planned.trajectory
        result.planning_time = planned.planning_time
        result.error_code = planned.error_code
        if goal.is_cancel_requested:
            goal.canceled()
        elif planned.error_code.val == 1:
            goal.succeed()
        else:
            goal.abort()
        return result


rclpy.init()
node = rclpy.create_node("roarm_plan_only")
proxy = PlanningProxy(node)
executor = MultiThreadedExecutor(num_threads=2)
executor.add_node(node)
try:
    executor.spin()
except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
    pass
finally:
    executor.shutdown()
    proxy.server.destroy()
    node.destroy_node()
    if rclpy.ok():
        rclpy.shutdown()
