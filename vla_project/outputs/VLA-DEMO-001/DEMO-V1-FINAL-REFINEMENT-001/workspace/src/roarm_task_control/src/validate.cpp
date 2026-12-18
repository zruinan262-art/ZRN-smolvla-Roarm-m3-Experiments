#include "validate.hpp"
#include <geometric_shapes/shapes.h>

#include <joint_trajectory_controller/trajectory.hpp>
#include <moveit/planning_scene/planning_scene.h>
#include <algorithm>
#include <cmath>
#include <iomanip>
#include <limits>
#include <stdexcept>

namespace official009 {
namespace {
// 碰撞最多 2 ms，距离最多 10 ms，均为离散采样。净空由演示场景决定。
constexpr double height_tolerance = 0.001;
constexpr double speed_limit = 1.0;
constexpr int64_t step_ns = 2000000;
using Point = trajectory_msgs::msg::JointTrajectoryPoint;

Eigen::Isometry3d attachedPose(const moveit::core::RobotState& state, const std::string& target) {
  const auto* object = state.getAttachedBody(target);
  if (!object || object->getGlobalCollisionBodyTransforms().size() != 1)
    throw std::runtime_error("missing attached object");
  return object->getGlobalCollisionBodyTransforms().front();
}

void require(bool condition, const std::string& message) {
  if (!condition) throw std::runtime_error(message);
}
}

Review validate(const moveit::core::RobotModelConstPtr& model,
                const moveit_task_constructor_msgs::msg::Solution& solution,
                const moveit_task_constructor_msgs::msg::TaskDescription& description,
                std::ostream& log, const std::string& target, const std::string& other, bool reset,
                const std::atomic<bool>* cancel, double obstacle_padding, bool mock_obstacle_course) {
  const double clearance_limit = mock_obstacle_course && !reset ? .001 : .002;
  const std::string clearance_error = mock_obstacle_course && !reset ?
      "clearance below 1 mm" : "clearance below 2 mm";
  log << "MINIMUM_CLEARANCE_M " << clearance_limit << '\n';
  Review review;
  review.clearance = std::numeric_limits<double>::infinity();
  std::string stage, minimum_stage, pair;
  std::vector<double> at_minimum;
  std::size_t checked = 0, distances = 0;
  bool measured_lift = false, measured_retreat = false, attached = false, detached = false;
  try {
    planning_scene::PlanningScene scene(model);
    auto padded = solution.start_scene;
    for (auto& object : padded.world.collision_objects) {
      if (object.id.rfind("OBJ-", 0) != 0 || object.id == target || obstacle_padding == 0.) continue;
      require(object.primitives.size() == 1, "Unexpected obstacle geometry");
      auto& shape = object.primitives.front();
      require(shape.type == shape_msgs::msg::SolidPrimitive::SPHERE ||
              shape.type == shape_msgs::msg::SolidPrimitive::CYLINDER, "Unsupported obstacle envelope");
      shape.dimensions.at(shape.type == shape_msgs::msg::SolidPrimitive::SPHERE ? 0 : 1) += obstacle_padding;
    }
    log << "NON_TARGET_ENVELOPE_M " << obstacle_padding << '\n';
    require(scene.setPlanningSceneMsg(padded), "invalid start scene");
    auto state = scene.getCurrentState();
    if (reset) attached = state.hasAttachedBody(target);
    require(scene.getPlanningFrame() == "world" && scene.getWorld()->hasObject("table"),
            "missing table or unexpected planning frame");
    const auto obstacle_start = scene.getWorld()->getObject(other);
    require(bool(obstacle_start) && obstacle_start->global_shape_poses_.size() == 1, "Missing non-target obstacle");
    // 保存所有非目标物体及静态障碍，逐阶段检查几何、位姿和权限。
    std::vector<collision_detection::World::ObjectConstPtr> protected_objects;
    for (const auto& entry : padded.world.collision_objects) {
      if (entry.id != target && (entry.id.rfind("OBJ-", 0) == 0 || entry.id == "static_obstacle"))
        protected_objects.push_back(scene.getWorld()->getObject(entry.id));
    }
    joint_trajectory_controller::Trajectory interpolator;
    auto check = [&](bool transition = false, bool sample_distance = true) {
      require(!cancel || !*cancel, "Safety screening canceled");
      state.update();
      require(state.satisfiesBounds(1e-5), "joint position limits");
      collision_detection::CollisionRequest req;
      // 有效样本只查询是否碰撞，命中后重新查询接触对以保留原审计和台面相切判据。
      collision_detection::CollisionResult collisions;
      const auto& acm = scene.getAllowedCollisionMatrix();
      for (const auto& initial : protected_objects) {
      const auto& other = initial->id_;
      const auto& obstacle_pose = initial->global_shape_poses_.front();
      const auto obstacle_object = scene.getWorld()->getObject(other);
      require(bool(obstacle_object) && !state.hasAttachedBody(other) && obstacle_object->shapes_ == initial->shapes_ &&
              obstacle_object->global_shape_poses_.size() == 1 &&
              obstacle_object->global_shape_poses_.front().isApprox(obstacle_pose, 1e-9), "Non-target obstacle changed");
      if (transition) {
        std::vector<std::string> names;
        acm.getAllEntryNames(names);
        collision_detection::AllowedCollision::Type allowance;
        require(!acm.getDefaultEntry(other, allowance) || allowance == collision_detection::AllowedCollision::NEVER,
                "Non-target default ACM permission");
        for (const auto& name : names)
          require(!acm.getEntry(other, name, allowance) || allowance == collision_detection::AllowedCollision::NEVER,
                  "Non-target ACM permission");
        log << "NON_TARGET " << stage << ' ' << other << ' ' << obstacle_pose.translation().transpose() << '\n';
      }
      }
      scene.checkCollision(req, collisions, state, acm);
      if (collisions.collision) {
        req.contacts = true;
        req.max_contacts = 1000;
        req.max_contacts_per_pair = 8;
        collisions.clear();
        scene.checkCollision(req, collisions, state, acm);
        require(collisions.collision, "Collision query disagreement");
      }
      for (const auto& contact : collisions.contacts) {
        log << "CONTACT " << stage << ' ' << contact.first.first << ' ' << contact.first.second
            << " depth=" << contact.second.front().depth << '\n';
      }
      const bool support_boundary = transition && state.hasAttachedBody(target) &&
          (stage == "attach object" || stage == "allow collision (object,support)" ||
           (reset && stage == "current state"));
      const bool tangency_only = support_boundary && collisions.contacts.size() == 1 &&
          std::all_of(collisions.contacts.begin(), collisions.contacts.end(), [&target](const auto& item) {
            return ((item.first.first == target && item.first.second == "table") ||
                    (item.first.first == "table" && item.first.second == target)) &&
                std::all_of(item.second.begin(), item.second.end(),
                            [](const auto& contact) { return std::abs(contact.depth) <= 1e-8; });
          });
      require(!collisions.collision || tangency_only, "unallowed collision");
      if (collisions.collision && tangency_only)
        log << "SUPPORT_TANGENCY " << stage << '\n';
      if (state.hasAttachedBody(target)) {
        const auto pose = attachedPose(state, target);
        const auto& shape = *state.getAttachedBody(target)->getShapes().at(0);
        double half_extent;
        if (shape.type == shapes::SPHERE) {
          half_extent = static_cast<const shapes::Sphere&>(shape).radius;
        } else if (shape.type == shapes::CYLINDER) {
          const auto& cylinder = static_cast<const shapes::Cylinder&>(shape);
          half_extent = cylinder.length / 2 * std::abs(pose.linear()(2,2)) +
                        cylinder.radius * std::hypot(pose.linear()(2,0), pose.linear()(2,1));
        } else {
          throw std::runtime_error("Unsupported attached geometry");
        }
        const double gap = pose.translation().z() - half_extent - 0.150;
        require(gap >= -1e-5, "attached object penetrates table");
        if (transition) log << "SUPPORT_GAP " << stage << ' ' << gap << '\n';
      }
      ++checked;
      if (!sample_distance) return;
      // 距离排除预期的夹持与台面接触。上方碰撞检查仍使用原阶段 ACM。
      auto distance_acm = acm;
      distance_acm.setEntry(target, "table", true);
      distance_acm.setEntry(target, "gripper_link", true);
      collision_detection::DistanceRequest distance_request;
      distance_request.acm = &distance_acm;
      distance_request.distance_threshold = 0.012;
      collision_detection::DistanceResult obstacle, self;
      scene.getCollisionEnv()->distanceRobot(distance_request, obstacle, state);
      scene.getCollisionEnvUnpadded()->distanceSelf(distance_request, self, state);
      const auto& closest = obstacle.minimum_distance.distance < self.minimum_distance.distance
          ? obstacle.minimum_distance : self.minimum_distance;
      const double clearance = closest.link_names[0].empty() ? distance_request.distance_threshold : closest.distance;
      require(std::isfinite(clearance) && clearance >= 0.0, "clearance unavailable");
      ++distances;
      if (clearance < review.clearance) {
        review.clearance = clearance;
        minimum_stage = stage;
        pair = closest.link_names[0].empty() ? "none_within_query_radius" : closest.link_names[0] + "/" + closest.link_names[1];
        at_minimum.assign(state.getVariablePositions(), state.getVariablePositions() + model->getVariableCount());
      }
      require(clearance >= clearance_limit, clearance_error);
    };
    for (const auto& part : solution.sub_trajectory) {
      auto definition = std::find_if(description.stages.begin(), description.stages.end(),
          [&](const auto& item) { return item.id == part.info.stage_id; });
      stage = definition == description.stages.end() ? "unknown" : definition->name;
      require(stage != "unknown", "stage identity missing");
      const auto& trajectory = part.trajectory.joint_trajectory;
      require(part.trajectory.multi_dof_joint_trajectory.points.empty(), "unsupported multi-DOF trajectory");
      check(true);
      Eigen::Isometry3d before = Eigen::Isometry3d::Identity();
      if (stage == "lift object") before = attachedPose(state, target);
      if (stage == "retreat after place") before = state.getGlobalLinkTransform("hand_tcp");
      double previous_height = before.translation().z();
      // 直接参考路径为同一搬运起终点的关节直线。仅统计与注册障碍的接触。
      if (stage == "move to place" && scene.getWorld()->hasObject("static_obstacle") &&
          !trajectory.points.empty()) {
        auto goal = state;
        for (std::size_t j=0; j<trajectory.joint_names.size(); ++j)
          goal.setVariablePosition(trajectory.joint_names[j], trajectory.points.back().positions.at(j));
        bool blocked = false;
        for (int i=0; i<=200 && !blocked; ++i) {
          auto probe = state;
          state.interpolate(goal, i/200.0, probe);
          probe.update();
          collision_detection::CollisionRequest request;
          request.contacts = true;
          request.max_contacts = 1000;
          collision_detection::CollisionResult contacts;
          scene.checkCollision(request, contacts, probe, scene.getAllowedCollisionMatrix());
          for (const auto& item : contacts.contacts)
            blocked |= item.first.first == "static_obstacle" || item.first.second == "static_obstacle";
        }
        log << "DIRECT_REFERENCE_OBSTACLE " << (blocked ? "BLOCKED" : "CLEAR") << '\n';
        require(blocked, "Direct reference must intersect the static obstacle");
      }
      Point last;
      for (const auto& name : trajectory.joint_names) last.positions.push_back(state.getVariablePosition(name));
      std::vector<double> prior_velocity;
      int64_t last_ns = 0;
      for (const auto& point : trajectory.points) {
        const int64_t end_ns = rclcpp::Duration(point.time_from_start).nanoseconds();
        require(end_ns >= last_ns && point.positions.size() == last.positions.size(), "invalid timing or joint count");
        for (const auto* values : {&point.positions, &point.velocities, &point.accelerations, &point.effort})
          require((values->empty() || values->size() == point.positions.size()) &&
                  std::all_of(values->begin(), values->end(), [](double v) { return std::isfinite(v); }),
                  "non-finite or malformed joint data");
        if (end_ns == last_ns) {
          for (std::size_t j = 0; j < last.positions.size(); ++j)
            require(std::abs(last.positions[j]-point.positions[j]) < 1e-4, "joint discontinuity");
        }
        const auto samples = std::max<int64_t>(1, (end_ns-last_ns+step_ns-1)/step_ns);
        for (int64_t i = 1; i <= samples; ++i) {
          Point sample = point;
          if (end_ns > last_ns) {
            const auto stamp = last_ns + (end_ns-last_ns)*i/samples;
            interpolator.interpolate_between_points(rclcpp::Time(last_ns), last, rclcpp::Time(end_ns),
                                                    point, rclcpp::Time(stamp), sample);
          }
          for (std::size_t j = 0; j < sample.positions.size(); ++j) {
            const auto& name = trajectory.joint_names[j];
            const double value = sample.positions[j];
            require(std::isfinite(value), "non-finite interpolated position");
            review.length += std::abs(value-state.getVariablePosition(name));
            state.setVariablePosition(name, value);
            if (!sample.velocities.empty()) {
              const auto& bounds = model->getVariableBounds(name);
              const double limit = bounds.velocity_bounded_ ? bounds.max_velocity_ : speed_limit;
              require(std::isfinite(sample.velocities[j]) && std::abs(sample.velocities[j]) <= limit+0.01,
                      "joint velocity limit " + name + " " + std::to_string(sample.velocities[j]));
              if (prior_velocity.size() == sample.velocities.size())
                review.variation += std::abs(sample.velocities[j]-prior_velocity[j]);
            }
          }
          prior_velocity = sample.velocities;
          check(false, i % 5 == 0 || i == samples);
          if (stage == "lift object" || stage == "retreat after place") {
            const auto pose = stage == "lift object" ? attachedPose(state, target) : state.getGlobalLinkTransform("hand_tcp");
            const auto delta = pose.translation()-before.translation();
            require(pose.translation().z() >= previous_height-0.00005 &&
                    delta.z() >= -0.0001 && delta.head<2>().norm() <= height_tolerance,
                    "nonvertical or downward sample");
            previous_height = pose.translation().z();
          }
        }
        last = point;
        last_ns = end_ns;
      }
      if (stage == "lift object" || stage == "retreat after place") {
        require(!trajectory.points.empty(), "empty lift or retreat");
        const bool lift = stage == "lift object";
        require(lift || (detached && !state.hasAttachedBody(target)), "retreat before release");
        const auto after = lift ? attachedPose(state, target) : state.getGlobalLinkTransform("hand_tcp");
        const auto delta = after.translation()-before.translation();
        const double rotation = Eigen::AngleAxisd(before.linear().transpose()*after.linear()).angle();
        log << "FK " << stage << " from=" << before.translation().transpose()
            << " to=" << after.translation().transpose() << " delta=" << delta.transpose()
            << " rotation_rad=" << rotation << '\n';
        require(std::abs(delta.z()-0.030) <= height_tolerance &&
                delta.head<2>().norm() <= height_tolerance && rotation <= 0.01,
                "vertical movement outside tolerance");
        if (lift) measured_lift = true;
        else measured_retreat = true;
      }
      if (!reset && stage == "move home") require(measured_retreat, "home before retreat");
      auto diff = part.scene_diff;
      diff.robot_state.joint_state = sensor_msgs::msg::JointState();
      diff.robot_state.multi_dof_joint_state = sensor_msgs::msg::MultiDOFJointState();
      diff.robot_state.is_diff = true;
      scene.setCurrentState(state);
      require(scene.setPlanningSceneDiffMsg(diff), "invalid scene diff");
      state = scene.getCurrentState();
      if (stage == "attach object") {
        require(state.hasAttachedBody(target), "attach failed");
        attached = true;
      }
      if (stage == "detach object") {
        require(attached && !state.hasAttachedBody(target) && scene.getWorld()->hasObject(target),
                "detach failed");
        detached = true;
        const auto object = scene.getWorld()->getObject(target);
        for (const auto& body : protected_objects) {
          if (body->id_.rfind("OBJ-", 0) != 0) continue;
          require((object->global_shape_poses_.front().translation() -
                   body->global_shape_poses_.front().translation()).head<2>().norm() >= .022,
                  "Target drop overlaps non-target footprint");
        }
        log << "PLACED " << object->global_shape_poses_.front().translation().transpose() << '\n';
      }
      check(true);
    }
    require(reset || (attached && detached && measured_lift && measured_retreat), "required stages missing");
    require(review.clearance >= clearance_limit, clearance_error);
    review.passed = true;
  } catch (const std::exception& e) {
    log << "REJECT " << stage << ' ' << e.what() << '\n';
  }
  log << "REVIEW " << (review.passed ? "PASS" : "REJECT") << " samples=" << checked
      << " distance_samples=" << distances << " min_m=" << review.clearance << " pair=" << pair << " stage=" << minimum_stage
      << " length_rad=" << review.length << " variation=" << review.variation << " q=";
  for (auto value : at_minimum) log << value << ' ';
  log << std::endl;
  return review;
}
}
