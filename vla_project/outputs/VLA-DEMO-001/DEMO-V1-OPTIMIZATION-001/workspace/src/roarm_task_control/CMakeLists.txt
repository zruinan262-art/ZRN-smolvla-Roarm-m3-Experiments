cmake_minimum_required(VERSION 3.16)
project(roarm_task_control)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

find_package(ament_cmake REQUIRED)

find_package(generate_parameter_library REQUIRED)
find_package(moveit_common REQUIRED)
moveit_package()
find_package(moveit_core REQUIRED)
find_package(moveit_ros_planning REQUIRED)
find_package(moveit_ros_planning_interface REQUIRED)
find_package(moveit_task_constructor_core REQUIRED)
find_package(moveit_task_constructor_msgs REQUIRED)
find_package(rclcpp REQUIRED)
find_package(joint_trajectory_controller REQUIRED)
find_package(tf2_eigen REQUIRED)

set(THIS_PACKAGE_INCLUDE_DEPENDS
	moveit_core
	moveit_ros_planning
	moveit_ros_planning_interface
	moveit_task_constructor_core
	moveit_task_constructor_msgs
	rclcpp
	joint_trajectory_controller
	tf2_eigen
)

add_library(${PROJECT_NAME}_pick_place_task SHARED src/pick_place_task.cpp src/validate.cpp)
ament_target_dependencies(${PROJECT_NAME}_pick_place_task ${THIS_PACKAGE_INCLUDE_DEPENDS})
install(TARGETS ${PROJECT_NAME}_pick_place_task
	ARCHIVE DESTINATION lib
	LIBRARY DESTINATION lib
	RUNTIME DESTINATION lib/${PROJECT_NAME})

include_directories(include)

generate_parameter_library(pick_place_parameters src/pick_place_parameters.yaml)
target_link_libraries(${PROJECT_NAME}_pick_place_task pick_place_parameters)

find_package(rclcpp_action REQUIRED)
find_package(std_msgs REQUIRED)
find_package(std_srvs REQUIRED)
find_package(controller_manager_msgs REQUIRED)
find_package(control_msgs REQUIRED)
find_package(rviz_common REQUIRED)
find_package(pluginlib REQUIRED)
find_package(Qt5 REQUIRED COMPONENTS Widgets)
find_package(roarm_vision_interfaces REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(sensor_msgs REQUIRED)
find_package(visualization_msgs REQUIRED)
find_package(rosidl_default_generators REQUIRED)
rosidl_generate_interfaces(${PROJECT_NAME} "srv/TaskCommand.srv" "srv/TruthAudit.srv" DEPENDENCIES moveit_task_constructor_msgs)
rosidl_get_typesupport_target(command_support ${PROJECT_NAME} rosidl_typesupport_cpp)

add_executable(task_manager src/manager.cpp)
target_link_libraries(task_manager ${PROJECT_NAME}_pick_place_task Qt5::Core "${command_support}")
ament_target_dependencies(task_manager ${THIS_PACKAGE_INCLUDE_DEPENDS}
  rclcpp_action std_msgs std_srvs controller_manager_msgs control_msgs roarm_vision_interfaces visualization_msgs)
add_executable(truth_auditor src/truth_auditor.cpp)
target_link_libraries(truth_auditor ${PROJECT_NAME}_pick_place_task "${command_support}")
ament_target_dependencies(truth_auditor ${THIS_PACKAGE_INCLUDE_DEPENDS} geometry_msgs)
add_library(task_panel SHARED src/panel.cpp)
target_link_libraries(task_panel Qt5::Widgets "${command_support}")
ament_target_dependencies(task_panel rviz_common pluginlib rclcpp std_msgs std_srvs sensor_msgs)
pluginlib_export_plugin_description_file(rviz_common panel.xml)
install(TARGETS task_manager task_panel truth_auditor
  LIBRARY DESTINATION lib
  RUNTIME DESTINATION lib/${PROJECT_NAME})
ament_package()
