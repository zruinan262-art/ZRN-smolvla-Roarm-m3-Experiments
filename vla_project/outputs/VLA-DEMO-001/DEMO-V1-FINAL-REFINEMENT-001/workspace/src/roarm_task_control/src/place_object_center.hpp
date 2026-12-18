#pragma once

#include <algorithm>
#include <cmath>
#include <deque>
#include <utility>
#include <vector>
#include <rclcpp/logging.hpp>
#include <moveit/planning_scene/planning_scene.h>
#include <moveit/task_constructor/storage.h>
#include <moveit/task_constructor/stage.h>
#include <moveit/robot_state/attached_body.h>

namespace roarm_moveit_mtc_demo {

// TranslationDirection5D gives a TCP position and axis, leaving the axial
// rotation free. Recompute the TCP translation from the realized rotation
// so the attached object's center converges to the requested world position.
class PlaceObjectCenter : public moveit::task_constructor::MonitoringGenerator {
  using Solution = moveit::task_constructor::SolutionBase;
  using InterfaceState = moveit::task_constructor::InterfaceState;

public:
  PlaceObjectCenter(Stage* pick, std::string object, std::string tcp, std::string group,
                    std::string reference, Eigen::Isometry3d target)
    : MonitoringGenerator("place pose IK", pick), object_(std::move(object)),
      tcp_(std::move(tcp)), group_(std::move(group)), reference_(std::move(reference)),
      target_(std::move(target)) {}

  bool canCompute() const override { return !picks_.empty(); }

  void reset() override {
    picks_.clear();
    MonitoringGenerator::reset();
  }

  void compute() override {
    const auto* pick = picks_.front();
    picks_.pop_front();
    auto scene = pick->end()->scene()->diff();
    auto& robot = scene->getCurrentStateNonConst();
    const auto* body = robot.getAttachedBody(object_);
    const auto* group = robot.getJointModelGroup(group_);
    const auto logger = rclcpp::get_logger("place_object_center");
    if (!body || body->getAttachedLinkName() != tcp_ || !group ||
        !scene->knowsFrameTransform(reference_)) {
      RCLCPP_WARN(logger, "invalid monitored scene object=%s attached=%d group=%d frame=%d",
                  object_.c_str(), bool(body), bool(group), scene->knowsFrameTransform(reference_));
      return;
    }

    const Eigen::Isometry3d target = scene->getFrameTransform(reference_) * target_;
    const Eigen::Isometry3d tcp_object = body->getPose();
    Eigen::Isometry3d request = target * tcp_object.inverse();
    // The tabletop prior supplies the vertical tool axis. The measured
    // attachment may retain small FK tilt errors from the grasp.
    request.linear() = target.linear();
    const Eigen::Vector3d original_axis = request.linear().col(2);
    for (int iteration = 0; iteration < 12; ++iteration) {
      if (!robot.setFromIK(group, request, tcp_, .03)) {
        RCLCPP_WARN(logger, "IK unavailable iteration=%d TCP request=[%.6f,%.6f,%.6f]",
                    iteration + 1, request.translation().x(), request.translation().y(),
                    request.translation().z());
        return;
      }
      if (!robot.satisfiesBounds(group)) {
        // IKFast can return a joint a few microradians outside a bound.
        // Reject larger excursions and verify FK again after clamping.
        std::vector<double> before, bounded;
        robot.copyJointGroupPositions(group, before);
        robot.enforceBounds(group);
        robot.copyJointGroupPositions(group, bounded);
        double correction = 0.;
        for (std::size_t i = 0; i < before.size(); ++i)
          correction = std::max(correction, std::abs(before[i] - bounded[i]));
        if (correction > .00001) {
          RCLCPP_WARN(logger, "IK exceeded a joint bound by %.8f rad", correction);
          return;
        }
        RCLCPP_DEBUG(logger, "IK joint-bound roundoff %.8f rad", correction);
      }
      robot.update();
      const auto& tcp = robot.getGlobalLinkTransform(tcp_);
      const Eigen::Isometry3d object = tcp * tcp_object;
      const Eigen::Vector3d error = target.translation() - object.translation();
      if (!error.allFinite()) return;
      RCLCPP_INFO(logger, "IK trial %d object=%s residual_mm=[%.4f,%.4f,%.4f]",
                  iteration + 1, object_.c_str(), 1000.*error.x(), 1000.*error.y(), 1000.*error.z());
      if (error.head<2>().norm() <= .00025 && std::abs(error.z()) <= .00005) {
        const double object_up = object.linear().col(2).dot(target.linear().col(2));
        const double tcp_up = tcp.linear().col(2).dot(original_axis);
        const bool bounds = robot.satisfiesBounds(group);
        const bool colliding = scene->isStateColliding(robot, group_);
        if (object_up < std::cos(.0035) || tcp_up < std::cos(.0035) || !bounds || colliding) {
          RCLCPP_WARN(logger, "IK endpoint rejection object_up=%.8f tcp_up=%.8f bounds=%d colliding=%d",
                      object_up, tcp_up, bounds, colliding);
          return;
        }

        RCLCPP_INFO(rclcpp::get_logger("place_object_center"),
                    "object=%s iterations=%d xyz_error_mm=[%.4f,%.4f,%.4f]",
                    object_.c_str(), iteration + 1, -1000.*error.x(), -1000.*error.y(), -1000.*error.z());
        InterfaceState output(scene);
        forwardProperties(*pick->end(), output);
        spawn(std::move(output), 0.);
        return;
      }
      // Retain the commanded IK axis. Update only the translation using
      // the actual axial rotation of this IKFast solution.
      request.translation() = target.translation() - tcp.linear() * tcp_object.translation();
    }
  }

protected:
  void onNewSolution(const Solution& solution) override { picks_.push_back(&solution); }

private:
  std::string object_, tcp_, group_, reference_;
  Eigen::Isometry3d target_;
  std::deque<const Solution*> picks_;
};

}  // namespace roarm_moveit_mtc_demo
