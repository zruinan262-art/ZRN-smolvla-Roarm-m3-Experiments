#pragma once

#include <moveit/task_constructor/task.h>
#include <moveit_task_constructor_msgs/msg/solution.hpp>
#include <moveit_task_constructor_msgs/msg/task_description.hpp>
#include <ostream>
#include <atomic>

namespace official009 {
struct Review {
  bool passed = false;
  double clearance = 0;
  double length = 0;
  double variation = 0;
};
Review validate(const moveit::core::RobotModelConstPtr& model,
                const moveit_task_constructor_msgs::msg::Solution& solution,
                const moveit_task_constructor_msgs::msg::TaskDescription& description,
                std::ostream& log, const std::string& target, const std::string& other, bool reset = false,
                const std::atomic<bool>* cancel = nullptr, double obstacle_padding = 0.,
                bool mock_obstacle_course = false);
}
