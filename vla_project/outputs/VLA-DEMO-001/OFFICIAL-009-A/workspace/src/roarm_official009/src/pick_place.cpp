/*********************************************************************
 * BSD 3-Clause License
 *
 * Copyright (c) 2019 PickNik LLC.
 * All rights reserved.
 *
 * Redistribution and use in source and binary forms, with or without
 * modification, are permitted provided that the following conditions are met:
 *
 *  * Redistributions of source code must retain the above copyright notice, this
 *    list of conditions and the following disclaimer.
 *
 *  * Redistributions in binary form must reproduce the above copyright notice,
 *    this list of conditions and the following disclaimer in the documentation
 *    and/or other materials provided with the distribution.
 *
 *  * Neither the name of the copyright holder nor the names of its
 *    contributors may be used to endorse or promote products derived from
 *    this software without specific prior written permission.
 *
 * THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
 * AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
 * IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
 * DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
 * FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
 * DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
 * SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
 * CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
 * OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
 * OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
 *********************************************************************/

/* Author: Henning Kayser, Simon Goldstein
  Desc:   A demo to show MoveIt Task Constructor in action
*/

// ROS
#include <rclcpp/rclcpp.hpp>

// MTC pick/place demo implementation
#include <roarm_moveit_mtc_demo/pick_place_task.h>

#include "pick_place_parameters.hpp"

static const rclcpp::Logger LOGGER = rclcpp::get_logger("roarm_moveit_mtc_demo");

int main(int argc, char** argv) {
	rclcpp::init(argc, argv);
	rclcpp::NodeOptions node_options;
	node_options.automatically_declare_parameters_from_overrides(true);
	auto node = rclcpp::Node::make_shared("roarm_moveit_mtc_demo", node_options);
	std::thread spinning_thread([node] { rclcpp::spin(node); });

  int result = 1;
  try {
    const auto listener = std::make_shared<pick_place_task_demo::ParamListener>(node);
    const auto params = listener->get_params();
    roarm_moveit_mtc_demo::setupDemoScene(params);
    roarm_moveit_mtc_demo::PickPlaceTask task("official009_cylinder");
    if (task.init(node, params) && task.plan(params.max_solutions))
      result = task.execute() ? 0 : 3;
    else
      RCLCPP_ERROR(LOGGER, "OFFICIAL009 planning failed");
  } catch (const std::exception& error) {
    RCLCPP_ERROR(LOGGER, "%s", error.what());
  }
  rclcpp::shutdown();
  spinning_thread.join();
  return result;
}
