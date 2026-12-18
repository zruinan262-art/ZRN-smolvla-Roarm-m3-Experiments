#include <roarm_moveit_mtc_demo/pick_place_task.h>
#include "validate.hpp"

#include <action_msgs/msg/goal_status_array.hpp>
#include <controller_manager_msgs/srv/list_controllers.hpp>
#include <control_msgs/action/follow_joint_trajectory.hpp>
#include <control_msgs/action/gripper_command.hpp>
#include <moveit/robot_state/conversions.h>
#include <moveit_msgs/srv/get_planning_scene.hpp>
#include <rclcpp/serialization.hpp>
#include <rclcpp_action/rclcpp_action.hpp>
#include <std_msgs/msg/string.hpp>
#include <std_srvs/srv/trigger.hpp>

#include <algorithm>
#include <atomic>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <mutex>
#include <set>
#include <sstream>
#include <thread>
#include <spawn.h>
#include <fcntl.h>
#include <signal.h>
#include <sys/wait.h>
#include <unistd.h>

extern char** environ;
using namespace std::chrono_literals;
using namespace moveit::task_constructor;
namespace fs = std::filesystem;
using Trigger = std_srvs::srv::Trigger;
using Scene = moveit_msgs::msg::PlanningScene;
using Execute = moveit_task_constructor_msgs::action::ExecuteTaskSolution;
using Solution = moveit_task_constructor_msgs::msg::Solution;
using Status = action_msgs::msg::GoalStatus;
constexpr char action_name[] = "/_roarm_control/execute_task_solution";
constexpr char hand_name[] = "/_roarm_control/hand";
constexpr char gripper_name[] = "/_roarm_control/gripper";

namespace {
void require(bool ok, const std::string& error) {
  if (!ok) throw std::runtime_error(error);
}

template<class Future>
auto result(Future future, std::chrono::milliseconds timeout = 5000ms) {
  require(future.wait_for(timeout) == std::future_status::ready, "ROS request timed out");
  return future.get();
}

pid_t python(const fs::path& script, const std::vector<std::string>& arguments,
             const fs::path& output) {
  std::vector<std::string> args{"python3", script};
  args.insert(args.end(), arguments.begin(), arguments.end());
  std::vector<char*> argv;
  for (auto& arg : args) argv.push_back(arg.data());
  argv.push_back(nullptr);
  posix_spawn_file_actions_t actions;
  require(posix_spawn_file_actions_init(&actions) == 0, "spawn file actions");
  const int opened = posix_spawn_file_actions_addopen(&actions, STDOUT_FILENO,
      output.c_str(), O_CREAT | O_WRONLY | O_EXCL, 0644);
  const int duplicated = posix_spawn_file_actions_adddup2(&actions, STDOUT_FILENO, STDERR_FILENO);
  pid_t child{};
  const int error = (opened || duplicated) ? EINVAL
      : posix_spawnp(&child, "python3", &actions, nullptr, argv.data(), environ);
  posix_spawn_file_actions_destroy(&actions);
  require(error == 0, "could not start evidence process: " + std::to_string(error));
  return child;
}

struct Recorder {
  pid_t pid;
  ~Recorder() {
    if (pid > 0) { kill(pid, SIGTERM); waitpid(pid, nullptr, 0); }
  }
};

template<class Message>
void archive(const fs::path& path, const Message& message) {
  rclcpp::SerializedMessage bytes;
  rclcpp::Serialization<Message>().serialize_message(&message, &bytes);
  const auto& data = bytes.get_rcl_serialized_message();
  std::ofstream out(path, std::ios::binary);
  out.write(reinterpret_cast<const char*>(data.buffer), data.buffer_length);
  require(bool(out), "cannot store " + path.string());
}

bool sameScene(Scene left, Scene right) {
  for (auto* scene : {&left, &right}) {
    for (auto& object : scene->world.collision_objects) object.header.stamp = builtin_interfaces::msg::Time();
    for (auto& object : scene->robot_state.attached_collision_objects) object.object.header.stamp = builtin_interfaces::msg::Time();
    for (auto& transform : scene->fixed_frame_transforms) transform.header.stamp = builtin_interfaces::msg::Time();
  }
  if (left.world != right.world || left.allowed_collision_matrix != right.allowed_collision_matrix ||
      left.fixed_frame_transforms != right.fixed_frame_transforms ||
      left.robot_state.attached_collision_objects != right.robot_state.attached_collision_objects ||
      left.link_padding != right.link_padding || left.link_scale != right.link_scale)
    return false;
  const auto& q = left.robot_state.joint_state;
  const auto& p = right.robot_state.joint_state;
  if (q.name.size() != p.name.size() || q.name.empty() ||
      q.name.size() != q.position.size() || p.name.size() != p.position.size()) return false;
  for (std::size_t i = 0; i < q.name.size(); ++i) {
    const auto it = std::find(p.name.begin(), p.name.end(), q.name[i]);
    if (it == p.name.end() || !std::isfinite(q.position[i]) ||
        !std::isfinite(p.position[it-p.name.begin()]) ||
        std::abs(q.position[i]-p.position[it-p.name.begin()]) > 1e-4) return false;
  }
  return true;
}
}

class Manager {
 public:
  Manager(rclcpp::Node::SharedPtr node, fs::path session, fs::path source, fs::path baseline)
      : node_(std::move(node)), session_(std::move(session)), source_(std::move(source)),
        baseline_(std::move(baseline)), listener_(node_) {
    pub_ = node_->create_publisher<std_msgs::msg::String>("/roarm_task/state", rclcpp::QoS(1).transient_local());
    scenes_ = node_->create_client<moveit_msgs::srv::GetPlanningScene>("/get_planning_scene");
    controllers_ = node_->create_client<controller_manager_msgs::srv::ListControllers>(
        "/controller_manager/list_controllers");
    executor_ = rclcpp_action::create_client<Execute>(node_, action_name);
    hand_ = rclcpp_action::create_client<control_msgs::action::FollowJointTrajectory>(node_, hand_name);
    gripper_ = rclcpp_action::create_client<control_msgs::action::GripperCommand>(node_, gripper_name);
    for (const auto& channel : {std::string(hand_name), std::string(gripper_name), std::string(action_name)}) {
      subscriptions_.push_back(node_->create_subscription<action_msgs::msg::GoalStatusArray>(
          channel + "/_action/status", rclcpp::QoS(10).transient_local(),
          [this, channel](const action_msgs::msg::GoalStatusArray& msg) {
            std::lock_guard<std::mutex> lock(goals_mutex_);
            unsigned count = 0;
            for (const auto& goal : msg.status_list) {
              if (goal.status == Status::STATUS_ACCEPTED || goal.status == Status::STATUS_EXECUTING ||
                  goal.status == Status::STATUS_CANCELING) ++count;
              if (goal.status == Status::STATUS_EXECUTING && seen_goals_.insert(goal.goal_info.goal_id.uuid).second) {
                if (channel != action_name) {
                  std::size_t& i = channel == hand_name ? hand_index_ : gripper_index_;
                  const auto& stages = channel == hand_name ? hand_stages_ : gripper_stages_;
                  current_ = i < stages.size() ? stages[i++] : "控制器执行";
                }
              }
            }
            active_[channel] = count;
          }));
    }
    for (const std::string command : {"plan", "check", "start", "stop", "reset", "select_cylinder", "select_sphere"}) {
      services_.push_back(node_->create_service<Trigger>("/roarm_task/" + command,
          [this, command](std::shared_ptr<Trigger::Request>, std::shared_ptr<Trigger::Response> response) {
            request(command, *response);
          }));
    }
    timer_ = node_->create_wall_timer(150ms, [this] { publish(); });
  }

  ~Manager() {
    cancel_ = true;
    if (worker_.joinable()) worker_.join();
  }

  void initialize() {
    std::lock_guard<std::mutex> lock(mutex_);
    worker_ = std::thread([this] {
      try {
        for (int attempt = 0; ; ++attempt) {
          try { requireControllers(); break; }
          catch (const std::exception&) {
            if (attempt >= 20 || !rclcpp::ok()) throw;
            std::this_thread::sleep_for(250ms);
          }
        }
        roarm_moveit_mtc_demo::setupDemoScene(parameters(false));
        const auto initial = snapshot();
        baseline_acm_ = initial.allowed_collision_matrix;
        verifyWorld(initial, false);
        commitTarget(false);
        setState("READY", "选择 Plan Task");
      } catch (const std::exception& error) { setState("ERROR", error.what()); }
    });
  }

 private:
  void log(const std::string& text) {
    std::lock_guard<std::mutex> lock(log_mutex_);
    std::ofstream out(session_ / "events.log", std::ios::app);
    out << node_->now().nanoseconds() << ' ' << text << '\n';
    if (!out) RCLCPP_ERROR(node_->get_logger(), "Failed to write evidence event");
  }

  void setState(std::string state, std::string text) {
    log(state + " " + text);
    std::lock_guard<std::mutex> lock(mutex_);
    state_ = std::move(state);
    message_ = std::move(text);
  }

  void show(const std::string& line) {
    std::lock_guard<std::mutex> lock(mutex_);
    metrics_ = line;
  }

  void publish() {
    std_msgs::msg::String msg;
    {
      std::lock_guard<std::mutex> lock(mutex_);
      const std::string target = target_valid_ ? targetName(sphere_) : "Unverified";
      const std::string geometry = sphere_ ? "diameter 20 mm; center Z 160 mm" :
                                           "diameter 20 mm; height 50 mm; center Z 175 mm";
      const std::string grasp = sphere_ ? "[-0.030, 0, -0.015, 0, 0, 0]" :
                                        "[-0.030, 0, 0, 0, 0, 0]";
      msg.data = state_ + "\n" + message_ + "\nTarget Object: " + target +
          (target_valid_ ? "\nGeometry: " + geometry + "\nGrasp Frame: " + grasp : "") +
          "\nScene Version: " + std::to_string(scene_version_) +
          "\nSafety: " + (state_ == "SAFE" ? std::string("authorized") :
              state_ == "CHECKING" ? std::string("checking") : std::string("no execution authorization")) +
          "\n" + metrics_ + "\nController Status: " +
          (controller_ok_ ? "active (last preflight)" : "unverified") +
          "\nEvidence Directory:\n" + display_dir_.string();
    }
    {
      std::lock_guard<std::mutex> lock(goals_mutex_);
      msg.data += "\nCurrent Stage: " + current_;
    }
    pub_->publish(msg);
  }

  void request(const std::string& command, Trigger::Response& response) {
    std::unique_lock<std::mutex> lock(mutex_);
    log("BUTTON " + command + " state=" + state_);
    auto reject = [&] {
      response.success = false;
      response.message = "Rejected in state " + state_;
      log(response.message);
    };
    if (command == "stop") {
      if (state_ != "EXECUTING") return reject();
      state_ = "STOPPING";
      log("STOPPING software cancellation");
      message_ = "软件取消中";
      cancel_ = true;
      response.success = true;
      response.message = "Cancellation requested";
      return;
    }
    std::string busy;
    if (command == "plan" && (state_ == "READY" || state_ == "PLANNED" || state_ == "SAFE"))
      busy = "PLANNING";
    if (command == "check" && state_ == "PLANNED") busy = "CHECKING";
    if (command == "start" && state_ == "SAFE") busy = "EXECUTING";
    if (command == "reset" && (state_ == "COMPLETED" || state_ == "STOPPED" || state_ == "ERROR" ||
                              state_ == "READY" || state_ == "PLANNED" || state_ == "SAFE"))
      busy = "RESETTING";
    const bool switching = command == "select_cylinder" || command == "select_sphere";
    if (switching && state_ == "READY" && target_valid_ && idle()) busy = "SWITCHING";
    if (busy.empty() || (!target_valid_ && command != "reset")) return reject();
    state_ = busy;
    message_ = command;
    cancel_ = false;
    response.success = true;
    response.message = busy;
    log(busy);
    lock.unlock();
    if (worker_.joinable()) worker_.join();
    worker_ = std::thread([this, command] {
      try {
        if (command == "plan") plan();
        else if (command == "check") check();
        else if (command == "start") start();
        else if (command == "reset") reset();
        else switchTarget(command == "select_sphere");
      } catch (const std::exception& error) {
        selected_ = Solution();
        setState("ERROR", error.what());
      }
    });
  }

  Scene snapshot() {
    require(scenes_->wait_for_service(3s), "Planning Scene unavailable");
    auto request = std::make_shared<moveit_msgs::srv::GetPlanningScene::Request>();
    request->components.components = 0x3ff;
    return result(scenes_->async_send_request(request))->scene;
  }

  void requireControllers() {
    controller_ok_ = false;
    require(controllers_->wait_for_service(3s), "Controller manager unavailable");
    auto list = result(controllers_->async_send_request(
        std::make_shared<controller_manager_msgs::srv::ListControllers::Request>()));
    for (const std::string name : {"hand_controller", "gripper_controller", "joint_state_broadcaster"}) {
      require(std::any_of(list->controller.begin(), list->controller.end(), [&](const auto& c) {
        return c.name == name && c.state == "active";
      }), "Controller not active: " + name);
    }
    require(hand_->action_server_is_ready() && gripper_->action_server_is_ready(), "Protected controller actions unavailable");
    controller_ok_ = true;
  }

  bool idle() {
    std::lock_guard<std::mutex> lock(goals_mutex_);
    return std::none_of(active_.begin(), active_.end(), [](const auto& item) { return item.second != 0; });
  }

  static std::string targetName(bool sphere) { return sphere ? "Sphere" : "Cylinder"; }

  pick_place_task_demo::Params parameters(bool sphere) {
    auto params = listener_.get_params();
    params.object_dimensions = {sphere ? 0.0 : 0.050, 0.010};
    params.grasp_frame_transform = {-0.030, 0.0, sphere ? -0.015 : 0.0, 0.0, 0.0, 0.0};
    return params;
  }

  void verifyWorld(const Scene& scene, bool sphere) {
    require(scene.robot_state.attached_collision_objects.empty() && idle(), "Scene not idle");
    require(scene.allowed_collision_matrix == baseline_acm_, "Target ACM mismatch");
    for (const std::string name : {"table", "object"}) {
      const bool target = name == "object";
      require(std::count_if(scene.world.collision_objects.begin(), scene.world.collision_objects.end(),
                  [&](const auto& item) { return item.id == name; }) == 1, "Missing or duplicate " + name);
      const auto object = std::find_if(scene.world.collision_objects.begin(), scene.world.collision_objects.end(),
          [&](const auto& item) { return item.id == name; });
      require(object->primitives.size() == 1 && object->primitive_poses.size() == 1, "Target geometry missing");
      using Primitive = shape_msgs::msg::SolidPrimitive;
      const auto kind = !target ? Primitive::BOX : sphere ? Primitive::SPHERE : Primitive::CYLINDER;
      const auto dims = !target ? std::vector<double>{.4,.5,.1} :
                        sphere ? std::vector<double>{.01} : std::vector<double>{.05,.01};
      require(object->primitives.front().type == kind &&
              std::vector<double>(object->primitives.front().dimensions.begin(),
                                  object->primitives.front().dimensions.end()) == dims, "Target geometry mismatch");
      const auto& p = object->pose.position;
      require(std::abs(p.x-.3) < 1e-6 && std::abs(p.y) < 1e-6 &&
              std::abs(p.z-(!target ? .100 : sphere ? .160 : .175)) < 1e-6, "Target initial pose mismatch");
      const auto& offset = object->primitive_poses.front();
      const auto& rotation = object->pose.orientation;
      require(std::abs(offset.position.x)+std::abs(offset.position.y)+std::abs(offset.position.z) < 1e-6 &&
              std::abs(rotation.x)+std::abs(rotation.y)+std::abs(rotation.z) < 1e-6 &&
              std::abs(std::abs(rotation.w)-1.0) < 1e-6 &&
              std::abs(offset.orientation.x)+std::abs(offset.orientation.y)+std::abs(offset.orientation.z) < 1e-6 &&
              std::abs(std::abs(offset.orientation.w)-1.0) < 1e-6, "Target transform mismatch");
    }
  }

  void invalidate() {
    selected_ = Solution();
    task_.reset();
    description_ = moveit_task_constructor_msgs::msg::TaskDescription();
    std::lock_guard<std::mutex> lock(mutex_);
    target_valid_ = false;
    metrics_.clear();
  }

  void commitTarget(bool sphere) {
    {
      std::lock_guard<std::mutex> lock(goals_mutex_);
      current_ = "idle";
    }
    std::lock_guard<std::mutex> lock(mutex_);
    sphere_ = sphere;
    target_valid_ = true;
    ++scene_version_;
    log("TARGET " + targetName(sphere_) + " version=" + std::to_string(scene_version_));
  }

  bool atHome(const Scene& scene) {
    const auto& joints = scene.robot_state.joint_state;
    const std::map<std::string, double> home{{"base_link_to_link1",0}, {"link1_to_link2",0},
        {"link2_to_link3",1.5708}, {"link3_to_link4",0}, {"link4_to_link5",0}, {"link5_to_gripper_link",0}};
    for (const auto& [name, value] : home) {
      auto joint = std::find(joints.name.begin(), joints.name.end(), name);
      if (joint == joints.name.end() || std::abs(joints.position.at(joint-joints.name.begin())-value) > .001)
        return false;
    }
    return true;
  }

  void switchTarget(bool sphere) {
    requireControllers();
    auto dir = newDirectory("switch");
    const auto first = snapshot();
    archive(dir/"before.cdr", first);
    verifyWorld(first, sphere_);
    std::this_thread::sleep_for(250ms);
    auto second = snapshot();
    archive(dir/"stationary.cdr", second);
    require(sameScene(first, second) && idle(), "Switch requires stationary scene");
    if (!atHome(second)) {
      log("SWITCH requires screened home reset");
      reset(false);
      second = snapshot();
      require(atHome(second), "Switch did not reach home/close");
      archive(dir/"after-home.cdr", second);
    }
    invalidate();
    requireControllers();
    require(idle() && sameScene(second, snapshot()), "Switch reference changed");
    moveit::planning_interface::PlanningSceneInterface interface;
    Scene diff;
    diff.is_diff = true;
    diff.robot_state.is_diff = true;
    diff.allowed_collision_matrix = baseline_acm_;
    auto new_target = roarm_moveit_mtc_demo::createObject(parameters(sphere));
    auto remove = new_target;
    remove.operation = moveit_msgs::msg::CollisionObject::REMOVE;
    diff.world.collision_objects = {remove, new_target};
    require(interface.applyPlanningScene(diff), "Cannot apply target scene");
    const auto after = snapshot();
    archive(dir/"after.cdr", after);
    verifyWorld(after, sphere);
    requireControllers();
    commitTarget(sphere);
    setState("READY", "目标已加载，可重新规划");
  }

  void requireCurrent() {
    require(target_valid_ && planned_version_ == scene_version_ && planned_sphere_ == sphere_,
            "Target version changed; replan required");
    requireControllers();
    require(idle(), "Unexpected active Action; plan invalidated");
    require(sameScene(reference_, snapshot()), "Scene or joints changed; replan required");
  }

  fs::path newDirectory(const std::string& label) {
    auto dir = session_ / (label + "-" + std::to_string(++counter_));
    require(fs::create_directory(dir), "Evidence directory already exists");
    std::lock_guard<std::mutex> lock(mutex_);
    display_dir_ = dir;
    return dir;
  }

  void plan() {
    requireControllers();
    require(idle(), "Active controller target");
    dir_ = newDirectory("task");
    selected_ = Solution();
    reference_ = snapshot();
    archive(dir_/"plan-start.cdr", reference_);
    require(reference_.robot_state.attached_collision_objects.empty(), "Reset required: object attached");
    verifyWorld(reference_, sphere_);
    planned_version_ = scene_version_;
    planned_sphere_ = sphere_;
    std::ofstream context(dir_/"target.txt");
    context << targetName(sphere_) << " scene_version=" << planned_version_ << '\n';
    require(bool(context), "Cannot record target context");
    auto params = parameters(sphere_);
    task_ = std::make_unique<roarm_moveit_mtc_demo::PickPlaceTask>("roarm_ui_" + targetName(sphere_));
    const auto begin = std::chrono::steady_clock::now();
    require(task_->init(node_, params), "MTC initialization failed");
    task_->task().setTimeout(20.0);
    require(task_->plan(params.max_solutions), "No complete MTC solution");
    requireCurrent();
    auto& task = task_->task();
    task.introspection().fillTaskDescription(description_);
    archive(dir_/"stages.cdr", description_);
    const auto elapsed = std::chrono::duration<double>(std::chrono::steady_clock::now()-begin).count();
    show("Planning Solutions: " + std::to_string(task.solutions().size()) + " in " +
         std::to_string(elapsed) + " s\nSafety Result: pending");
    setState("PLANNED", "选择 Check Safety");
  }

  void check() {
    requireCurrent();
    auto& task = task_->task();
    unsigned total = 0, passed = 0, rejected = 0, skipped = 0, chosen = 0;
    std::tuple<double, double, double> best;
    double min = 0;
    std::string failures;
    selected_ = Solution();
    for (const auto& candidate : task.solutions()) {
      Solution message;
      candidate->toMsg(message, &task.introspection());
      auto path = dir_ / ("candidate_" + std::to_string(++total));
      archive(path.string()+".cdr", message);
      if (chosen && candidate->cost() > std::get<0>(best)) {
        ++skipped;
        std::ofstream skipped_log(path.string()+".txt");
        skipped_log << "SKIP higher cost, safety not established\n";
        require(bool(skipped_log), "Candidate trace write failed");
        continue;
      }
      std::ostringstream evidence;
      auto checked = official009::validate(task.getRobotModel(), message, description_, evidence);
      std::ofstream out(path.string()+".txt");
      out << "COST " << candidate->cost() << '\n' << evidence.str();
      require(bool(out), "Candidate trace write failed");
      if (!checked.passed) {
        ++rejected;
        auto text = evidence.str();
        auto at = text.find("REJECT ");
        if (at != std::string::npos)
          failures += "\n#" + std::to_string(total) + " " + text.substr(at, text.find('\n',at)-at);
        continue;
      }
      ++passed;
      const auto rank = std::make_tuple(candidate->cost(), checked.length, checked.variation);
      if (chosen == 0 || rank < best) {
        selected_ = std::move(message);
        min = checked.clearance;
        best = rank;
        chosen = total;
      }
    }
    show("Planning Solutions: " + std::to_string(total) + "\nSafety Result: " + std::to_string(passed) +
         " passed / " + std::to_string(rejected) + " rejected / " + std::to_string(skipped) + " untested\nSelected Solution: " + std::to_string(chosen) +
         "\nMinimum Clearance: " + std::to_string(min*1000) + " mm" + failures);
    require(chosen != 0, "No candidate passed safety");
    requireCurrent();
    archive(dir_/"selected.cdr", selected_);
    setState("SAFE", "选择 Start Task");
  }

  bool execute(const Solution& solution, const fs::path& dir) {
    require(executor_->wait_for_action_server(2s), "MTC execution server unavailable");
    {
      std::lock_guard<std::mutex> lock(goals_mutex_);
      hand_stages_.clear(); gripper_stages_.clear(); hand_index_ = 0; gripper_index_ = 0;
      for (const auto& part : solution.sub_trajectory) {
        const auto& trajectory = part.trajectory.joint_trajectory;
        if (trajectory.points.empty()) continue;
        const auto stage = std::find_if(description_.stages.begin(), description_.stages.end(),
            [&](const auto& info) { return info.id == part.info.stage_id; });
        auto& list = trajectory.joint_names.size() == 1 ? gripper_stages_ : hand_stages_;
        list.push_back(stage == description_.stages.end() ? "trajectory" : stage->name);
      }
      current_ = "提交 MTC Action";
    }
    Execute::Goal goal;
    goal.solution = solution;
    auto handle = result(executor_->async_send_goal(goal));
    require(bool(handle), "MTC Action rejected");
    std::ostringstream identifier;
    identifier << std::hex << std::setfill('0');
    for (auto byte : handle->get_goal_id()) identifier << std::setw(2) << unsigned(byte);
    log("MTC goal " + identifier.str());
    auto outcome = executor_->async_get_result(handle);
    bool sent = false, accepted = false;
    const auto deadline = std::chrono::steady_clock::now()+120s;
    while (outcome.wait_for(100ms) != std::future_status::ready) {
      if ((cancel_ || !rclcpp::ok() || std::chrono::steady_clock::now() >= deadline) && !sent) {
        sent = true;
        auto response = result(executor_->async_cancel_goal(handle), 3000ms);
        accepted = !response->goals_canceling.empty();
        log("MTC cancel accepted=" + std::to_string(accepted));
        auto h = result(hand_->async_cancel_all_goals(), 3000ms);
        auto g = result(gripper_->async_cancel_all_goals(), 3000ms);
        log("Controller cancel replies " + std::to_string(h->return_code) + "/" + std::to_string(g->return_code));
      }
      require(std::chrono::steady_clock::now() < deadline+5s, "MTC final Action state timeout");
    }
    auto response = outcome.get();
    const int code = response.result ? response.result->error_code.val : -999;
    std::ofstream status(dir/"action.log");
    status << "id=" << identifier.str() << " status=" << int(response.code) << " MoveIt=" << code
           << " cancel_sent=" << sent << " cancel_accepted=" << accepted << '\n';
    log("MTC result " + std::to_string(int(response.code)) + " MoveIt=" + std::to_string(code));
    require(bool(status), "Action evidence write failed");
    for (int i = 0; i < 30 && !idle(); ++i) std::this_thread::sleep_for(100ms);
    require(idle(), "Controller Action still active");
    if (sent || cancel_) {
      require(accepted && response.code == rclcpp_action::ResultCode::CANCELED, "Stop not confirmed by MTC");
      // A canceled controller can still settle before it reaches a steady hold.
      for (unsigned window = 1; window <= 8; ++window) {
        const auto first = snapshot();
        std::this_thread::sleep_for(250ms);
        const auto second = snapshot();
        if (sameScene(first, second) && idle()) {
          archive(dir/"stop-sample-a.cdr", first);
          archive(dir/"stop-sample-b.cdr", second);
          log("STOP VERIFIED stationary samples 250 ms, no active Action");
          return false;
        }
        const auto sample = "stop-settling-" + std::to_string(window);
        archive(dir/(sample + "-a.cdr"), first);
        archive(dir/(sample + "-b.cdr"), second);
        log("STOP SETTLING sample " + std::to_string(window));
      }
      throw std::runtime_error("Stop not stationary");
    }
    require(response.code == rclcpp_action::ResultCode::SUCCEEDED && code == 1, "MTC execution failed");
    return true;
  }

  void start() {
    requireCurrent();
    Recorder recorder{python(source_/"observe.py", {dir_, std::to_string(getpid())}, dir_/"observe.jsonl")};
    bool ready = false;
    for (int i = 0; i < 100 && !ready; ++i) {
      std::this_thread::sleep_for(50ms);
      std::ifstream stream(dir_/"observe.jsonl");
      std::string line;
      while (std::getline(stream, line)) {
        if (line.find("\"joint_states\"") != std::string::npos) { ready = true; break; }
      }
    }
    require(ready, "Recorder has no joint states");
    requireCurrent();
    if (cancel_) { selected_ = Solution(); setState("STOPPED", "提交前已取消"); return; }
    const bool completed = execute(selected_, dir_);
    selected_ = Solution();
    const auto terminal = snapshot();
    archive(dir_/"execution-end.cdr", terminal);
    if (completed) {
      require(terminal.robot_state.attached_collision_objects.empty(), "Successful task still attached");
      const auto target = std::find_if(terminal.world.collision_objects.begin(), terminal.world.collision_objects.end(),
          [](const auto& object) { return object.id == "object"; });
      require(target != terminal.world.collision_objects.end() && target->primitives.size() == 1 &&
              target->primitives.front().type == (planned_sphere_ ? shape_msgs::msg::SolidPrimitive::SPHERE :
                                                                  shape_msgs::msg::SolidPrimitive::CYLINDER),
              "Wrong geometry at execution end");
    }
    if (!completed) { setState("STOPPED", "MTC 已取消，控制器无活动目标"); return; }
    std::this_thread::sleep_for(500ms);
    const auto child = python(baseline_/"runtime_measure.py",
        {baseline_/"fk-model.urdf", dir_/"observe.jsonl", targetName(planned_sphere_)}, dir_/"runtime-fk.json");
    int status{};
    require(waitpid(child, &status, 0) == child && WIFEXITED(status) && WEXITSTATUS(status) == 0,
            "Action succeeded but FK or evidence verification failed");
    std::ifstream fk(dir_/"runtime-fk.json");
    std::stringstream data;
    data << fk.rdbuf();
    show("Execution Result: SUCCEEDED / SUCCESS\nLift Distance / Retreat Distance / Home Status\n"+data.str());
    setState("COMPLETED", "可 Reset Scene");
  }

  void restoreWorld() {
    require(idle(), "Cannot restore world while a goal is active");
    moveit::planning_interface::PlanningSceneInterface interface;
    Scene collision_rules;
    collision_rules.is_diff = true;
    collision_rules.robot_state.is_diff = true;
    collision_rules.allowed_collision_matrix = baseline_acm_;
    require(interface.applyPlanningScene(collision_rules), "Cannot restore baseline ACM");
    roarm_moveit_mtc_demo::setupDemoScene(parameters(sphere_));
  }

  void reset(bool ready = true) {
    invalidate();
    requireControllers();
    require(idle(), "Controller Action active");
    auto dir = newDirectory("reset");
    auto original = snapshot();
    archive(dir/"before.cdr", original);
    const auto& attached = original.robot_state.attached_collision_objects;
    require(attached.empty() || (attached.size() == 1 && attached.front().object.id == "object" &&
                                 attached.front().link_name == "hand_tcp"),
            "Reset rejected: unknown attachment");
    if (!attached.empty()) {
      Task recover;
      recover.setTimeout(20.0);
      recover.stages()->setName("roarm_attachment_recovery");
      recover.loadRobotModel(node_);
      recover.add(std::make_unique<stages::CurrentState>("current state"));
      auto cartesian = std::make_shared<solvers::CartesianPath>();
      cartesian->setStepSize(.01);
      auto lift = std::make_unique<stages::MoveRelative>("lift object", cartesian);
      lift->setGroup("hand");
      lift->setIKFrame("hand_tcp");
      lift->setMinMaxDistance(.030, .030);
      geometry_msgs::msg::Vector3Stamped up;
      up.header.frame_id = "world";
      up.vector.z = 1;
      lift->setDirection(up);
      recover.add(std::move(lift));
      auto home = std::make_unique<stages::MoveTo>("move home", std::make_shared<solvers::PipelinePlanner>(node_));
      home->setGroup("hand");
      home->setGoal("home");
      recover.add(std::move(home));
      auto release = std::make_unique<stages::ModifyPlanningScene>("detach object");
      release->detachObject("object", "hand_tcp");
      recover.add(std::move(release));
      require(bool(recover.plan(1)), "No safe attached-object recovery path");
      Solution recovery;
      recover.introspection().fillTaskDescription(description_);
      recover.solutions().front()->toMsg(recovery, &recover.introspection());
      archive(dir/"attachment-recovery.cdr", recovery);
      std::ofstream evidence(dir/"attachment-recovery.txt");
      require(official009::validate(recover.getRobotModel(), recovery, description_, evidence, true).passed &&
              bool(evidence), "Attached-object recovery rejected by safety screen");
      require(sameScene(original, snapshot()) && idle(), "Attachment recovery start changed");
      require(fs::create_directory(dir/"attachment"), "Attachment evidence path unavailable");
      require(execute(recovery, dir/"attachment"), "Attachment recovery canceled");
      auto scene = snapshot();
      require(scene.robot_state.attached_collision_objects.empty() && idle(), "Recovery still attached or active");
      restoreWorld();
      original = snapshot();
      archive(dir/"after-attachment.cdr", original);
    }
    Task reset;
    reset.setTimeout(20.0);
    reset.stages()->setName("roarm_reset");
    reset.loadRobotModel(node_);
    reset.add(std::make_unique<stages::CurrentState>("current state"));
    auto planner = std::make_shared<solvers::PipelinePlanner>(node_);
    auto home = std::make_unique<stages::MoveTo>("move home", planner);
    home->setGroup("hand");
    home->setGoal("home");
    reset.add(std::move(home));
    auto close = std::make_unique<stages::MoveTo>("initialize gripper", planner);
    close->setGroup("gripper");
    close->setGoal("close");
    reset.add(std::move(close));
    require(bool(reset.plan(1)), "No collision-checked home path");
    Solution solution;
    reset.introspection().fillTaskDescription(description_);
    reset.solutions().front()->toMsg(solution, &reset.introspection());
    archive(dir/"reset-solution.cdr", solution);
    std::ofstream trace(dir/"reset-safety.txt");
    require(official009::validate(reset.getRobotModel(), solution, description_, trace, true).passed && bool(trace),
            "Home path rejected by safety screen");
    require(sameScene(original, snapshot()) && idle(), "Reset start state changed");
    require(execute(solution, dir), "Reset execution canceled");
    restoreWorld();
    const auto after = snapshot();
    archive(dir/"after.cdr", after);
    require(after.robot_state.attached_collision_objects.empty() && idle(), "Reset state not idle");
    require(after.allowed_collision_matrix == baseline_acm_, "Reset ACM mismatch");
    requireControllers();
    moveit::core::RobotState q(reset.getRobotModel());
    moveit::core::robotStateMsgToRobotState(after.robot_state, q);
    moveit::core::RobotState expected(q);
    expected.setToDefaultValues(expected.getJointModelGroup("hand"), "home");
    expected.setToDefaultValues(expected.getJointModelGroup("gripper"), "close");
    require(q.distance(expected) <= 0.001, "Reset did not reach home/close");
    verifyWorld(after, sphere_);
    commitTarget(sphere_);
    show("Home Status: home / gripper close\nScene Status: table and " + targetName(sphere_) + " restored");
    if (ready) setState("READY", "场景已重置，可重新规划");
  }

  rclcpp::Node::SharedPtr node_;
  fs::path session_, source_, baseline_, dir_, display_dir_;
  pick_place_task_demo::ParamListener listener_;
  std::mutex mutex_, goals_mutex_, log_mutex_;
  std::thread worker_;
  std::string state_ = "RESETTING", message_ = "启动预检", metrics_, current_ = "idle";
  std::atomic<bool> cancel_{false}, controller_ok_{false};
  unsigned counter_ = 0;
  unsigned scene_version_ = 0, planned_version_ = 0;
  bool sphere_ = false, planned_sphere_ = false, target_valid_ = false;
  std::size_t hand_index_ = 0, gripper_index_ = 0;
  std::vector<std::string> hand_stages_, gripper_stages_;
  std::map<std::string,unsigned> active_;
  std::set<std::array<uint8_t,16>> seen_goals_;
  std::unique_ptr<roarm_moveit_mtc_demo::PickPlaceTask> task_;
  Scene reference_;
  moveit_msgs::msg::AllowedCollisionMatrix baseline_acm_;
  Solution selected_;
  moveit_task_constructor_msgs::msg::TaskDescription description_;
  rclcpp::TimerBase::SharedPtr timer_;
  rclcpp::Publisher<std_msgs::msg::String>::SharedPtr pub_;
  std::vector<rclcpp::Service<Trigger>::SharedPtr> services_;
  std::vector<rclcpp::Subscription<action_msgs::msg::GoalStatusArray>::SharedPtr> subscriptions_;
  rclcpp::Client<moveit_msgs::srv::GetPlanningScene>::SharedPtr scenes_;
  rclcpp::Client<controller_manager_msgs::srv::ListControllers>::SharedPtr controllers_;
  rclcpp_action::Client<Execute>::SharedPtr executor_;
  rclcpp_action::Client<control_msgs::action::FollowJointTrajectory>::SharedPtr hand_;
  rclcpp_action::Client<control_msgs::action::GripperCommand>::SharedPtr gripper_;
};

int main(int argc, char** argv) {
  rclcpp::init(argc, argv);
  auto node = rclcpp::Node::make_shared("roarm_task_manager",
      rclcpp::NodeOptions().automatically_declare_parameters_from_overrides(true));
  const auto path = [](const char* variable) {
    const char* value = std::getenv(variable);
    if (!value || !*value) throw std::runtime_error(std::string("Missing ") + variable);
    return fs::path(value);
  };
  Manager manager(node, path("ROARM_UI_EVIDENCE"), path("ROARM_UI_ROOT"), path("ROARM_UI_BASELINE"));
  manager.initialize();
  rclcpp::spin(node);
  return 0;
}
