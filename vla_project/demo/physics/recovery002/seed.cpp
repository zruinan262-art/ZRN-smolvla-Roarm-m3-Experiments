#include <cmath>
#include <vector>

#include <joint_trajectory_controller/joint_trajectory_controller.hpp>
#include <pluginlib/class_list_macros.hpp>

namespace vla_demo
{
class SeededJTC : public joint_trajectory_controller::JointTrajectoryController
{
public:
  controller_interface::CallbackReturn on_activate(
    const rclcpp_lifecycle::State & previous) override
  {
    // 接管在 read 后、同周期 write 前。先核对所有已借用接口，再更新位置命令缓存。
    std::vector<double> measured;
    measured.reserve(command_interfaces_.size());
    for (const auto & command : command_interfaces_) {
      if (command.get_interface_name() != "position") {
        return controller_interface::CallbackReturn::ERROR;
      }
      bool found = false;
      for (const auto & state : state_interfaces_) {
        if (state.get_name() == command.get_name() && std::isfinite(state.get_value())) {
          measured.push_back(state.get_value());
          found = true;
          break;
        }
      }
      if (!found) {
        return controller_interface::CallbackReturn::ERROR;
      }
    }
    if (measured.empty()) {
      return controller_interface::CallbackReturn::ERROR;
    }
    for (size_t i = 0; i < measured.size(); ++i) {
      auto & command = command_interfaces_[i];
      RCLCPP_INFO(get_node()->get_logger(), "SEED %s old=%.12f read=%.12f",
        command.get_name().c_str(), command.get_value(), measured[i]);
      command.set_value(measured[i]);
    }
    return JointTrajectoryController::on_activate(previous);
  }
};
}
PLUGINLIB_EXPORT_CLASS(vla_demo::SeededJTC, controller_interface::ControllerInterface)
