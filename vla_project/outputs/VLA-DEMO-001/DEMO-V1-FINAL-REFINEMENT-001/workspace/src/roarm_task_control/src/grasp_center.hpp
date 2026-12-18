#pragma once

#include <deque>
#include <moveit/planning_scene/planning_scene.h>
#include <moveit/task_constructor/stage.h>

namespace roarm_moveit_mtc_demo {

// 使用闭合到圆柱预设开度时测得的夹爪中线。5D IK 的轴向角由求解器决定，
// 每次用其真实 FK 更新 TCP 平移，在原碰撞场景中检查收敛端点。
inline constexpr double cylinder_lateral_m = -.0028;
inline constexpr double cylinder_gripper_rad = .60;
// 20 mm 球面与实际 STL 指面的标定。固定指预留安全审计所需的净空。
inline constexpr double sphere_lateral_m = -.00265;
inline constexpr double sphere_vertical_m = -.015;
inline constexpr double sphere_gripper_rad = .584;

class GraspCenter : public moveit::task_constructor::MonitoringGenerator {
public:
  GraspCenter(Stage* opened, std::string object, std::string tcp, std::string group,
              Eigen::Vector3d center)
      : MonitoringGenerator("grasp pose IK", opened), object_(std::move(object)),
        tcp_(std::move(tcp)), group_(std::move(group)), center_(std::move(center)) {}

  bool canCompute() const override { return !opened_.empty(); }

  void reset() override {
    opened_.clear();
    MonitoringGenerator::reset();
  }

  void compute() override {
    const auto* opened = opened_.front();
    opened_.pop_front();
    const auto logger = rclcpp::get_logger("grasp_center");
    auto scene = opened->end()->scene()->diff();
    const auto object = scene->getWorld()->getObject(object_);
    auto& state = scene->getCurrentStateNonConst();
    const auto* group = state.getJointModelGroup(group_);
    if (!object || object->global_shape_poses_.size() != 1 || !group) return;
    const auto target = object->global_shape_poses_.front().translation().eval();
    const double yaw = std::atan2(target.y(), target.x());
    // 各初值使用同一视觉中心和工具 Z 轴，收敛后按关节解去重。
    std::vector<moveit::core::RobotState> accepted;
    for (const double angle : {0., -.26, .26, -.52, .52}) {
      state = opened->end()->scene()->getCurrentState();
      Eigen::Isometry3d request = Eigen::Isometry3d::Identity();
      request.linear() = Eigen::AngleAxisd(yaw+angle, Eigen::Vector3d::UnitZ()).toRotationMatrix();
      request.translation() = target-request.linear()*center_;
      for (unsigned iteration=1; iteration<=8; ++iteration) {
        if (!state.setFromIK(group, request, tcp_, .03)) break;
        if (!state.satisfiesBounds(group)) {
          const auto original = state;
          state.enforceBounds(group);
          if (state.distance(original, group) > .00001) break;
        }
        state.update();
        const auto actual_tcp = state.getGlobalLinkTransform(tcp_);
        const Eigen::Vector3d error = target-actual_tcp*center_;
        RCLCPP_INFO(logger, "IK trial %u object=%s residual_mm=[%.4f,%.4f,%.4f]",
                    iteration, object_.c_str(), 1000*error.x(), 1000*error.y(), 1000*error.z());
        if (error.norm() <= .00025) {
          if (actual_tcp.linear().col(2).z() < std::cos(.0035) ||
              scene->isStateColliding(state) ||
              std::any_of(accepted.begin(), accepted.end(), [&](const auto& q) {
                return state.distance(q, group) < .02;
              })) break;
          accepted.push_back(state);
          moveit::task_constructor::InterfaceState output(scene->diff());
          forwardProperties(*opened->end(), output);
          spawn(std::move(output), 0.);
          break;
        }
        request.translation() = target-actual_tcp.linear()*center_;
      }
    }
  }

protected:
  void onNewSolution(const moveit::task_constructor::SolutionBase& s) override { opened_.push_back(&s); }

private:
  std::string object_, tcp_, group_;
  Eigen::Vector3d center_;
  std::deque<const moveit::task_constructor::SolutionBase*> opened_;
};

}  // namespace roarm_moveit_mtc_demo
