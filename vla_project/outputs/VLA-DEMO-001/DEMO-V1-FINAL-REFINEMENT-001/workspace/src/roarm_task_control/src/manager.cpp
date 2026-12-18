#include <roarm_moveit_mtc_demo/pick_place_task.h>
#include "validate.hpp"
#include "grasp_center.hpp"
#include "task_command.hpp"
#include <roarm_task_control/srv/task_command.hpp>
#include <roarm_task_control/srv/truth_audit.hpp>
#include <roarm_vision_interfaces/msg/localization_frame.hpp>
#include <visualization_msgs/msg/marker_array.hpp>

#include <action_msgs/msg/goal_status_array.hpp>
#include <controller_manager_msgs/srv/list_controllers.hpp>
#include <control_msgs/action/follow_joint_trajectory.hpp>
#include <control_msgs/action/gripper_command.hpp>
#include <moveit/robot_state/conversions.h>
#include <moveit_msgs/srv/get_planning_scene.hpp>
#include <moveit/planning_scene/planning_scene.h>
#include <rclcpp/serialization.hpp>
#include <rclcpp_action/rclcpp_action.hpp>
#include <std_msgs/msg/string.hpp>
#include <std_srvs/srv/trigger.hpp>

#include <algorithm>
#include <atomic>
#include <cerrno>
#include <filesystem>
#include <fstream>
#include <future>
#include <iomanip>
#include <mutex>
#include <optional>
#include <array>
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
using Command = roarm_task_control::srv::TaskCommand;
using Vision = roarm_vision_interfaces::msg::LocalizationFrame;
using Estimate = roarm_vision_interfaces::msg::Localization;
using Audit = roarm_task_control::srv::TruthAudit;
using Trigger = std_srvs::srv::Trigger;
using Scene = moveit_msgs::msg::PlanningScene;
using Execute = moveit_task_constructor_msgs::action::ExecuteTaskSolution;
using Solution = moveit_task_constructor_msgs::msg::Solution;
using Status = action_msgs::msg::GoalStatus;
constexpr char action_name[] = "/_roarm_control/execute_task_solution";
constexpr char hand_name[] = "/_roarm_control/hand";
constexpr char gripper_name[] = "/_roarm_control/gripper";

namespace {
struct IncompletePlan : std::runtime_error { using std::runtime_error::runtime_error; };
struct VisionFailure : std::runtime_error { using std::runtime_error::runtime_error; };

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
    if (pid <= 0) return;
    kill(pid, SIGTERM);
    const auto deadline = std::chrono::steady_clock::now()+2s;
    while (std::chrono::steady_clock::now() < deadline) {
      const auto result = waitpid(pid, nullptr, WNOHANG);
      if (result == pid || (result < 0 && errno != EINTR)) return;
      std::this_thread::sleep_for(10ms);
    }
    // 只回收本任务的只读采集子进程。运动和审计已经由父进程独立核查。
    RCLCPP_WARN(rclcpp::get_logger("task_recorder"), "Recorder %d did not exit; reaping it", int(pid));
    kill(pid, SIGKILL);
    while (waitpid(pid, nullptr, 0) < 0 && errno == EINTR) {}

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
                  current_ = i < stages.size() ? stages[i++] : "Controller execution";
                }
              }
            }
            active_[channel] = count;
          }));
    }
    for (const std::string command : {"plan", "check", "start", "stop", "reset", "select_0", "select_1", "select_2", "select_3", "scene_01", "scene_02", "scene_03", "exp_1", "exp_2", "exp_3", "collision_probe"}) {
      if (command == "collision_probe" && !std::getenv("ROARM_MULTI_TEST")) continue;
      services_.push_back(node_->create_service<Trigger>("/roarm_task/" + command,
          [this, command](std::shared_ptr<Trigger::Request>, std::shared_ptr<Trigger::Response> response) {
            request(command, *response);
          }));
    }
    command_service_ = node_->create_service<Command>("/roarm_task/task_command",
        [this](const std::shared_ptr<Command::Request> input, std::shared_ptr<Command::Response> output) {
          requestText(*input, *output);
        });
    vision_sub_ = node_->create_subscription<Vision>("/roarm_vision/localizations", 16,
        [this](const Vision& frame) {
          std::lock_guard<std::mutex> lock(vision_mutex_);
          vision_ = frame;
        });
    path_markers_ = node_->create_publisher<visualization_msgs::msg::MarkerArray>(
        "/roarm_task/approved_path", rclcpp::QoS(1).transient_local());
    slot_markers_ = node_->create_publisher<visualization_msgs::msg::MarkerArray>(
        "/roarm_task/sort_slots", rclcpp::QoS(1).transient_local());
    layout_reset_ = node_->create_client<Command>("/roarm_vision/mock/layout");
    lifecycle_ = node_->create_client<Trigger>("/roarm_vision/mock/lifecycle");
    truth_audit_ = node_->create_client<Audit>("/roarm_evaluation/audit");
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
        baseline_acm_ = snapshot().allowed_collision_matrix;
        restoreWorld(false);
        auto initial = snapshot();
        archive(session_/"initial.cdr", initial);
        verifyInitial(initial, false);
        expected_ = initial;
        commitTarget(false, false);
        setState("READY", "Select Plan Task");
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
    std::lock_guard<std::mutex> lock(mutex_);
    if (state_ == "STOPPING" && (state == "PLANNED" || state == "SAFE" || state == "READY")) {
      state = "STOPPED";
      text = "Preparation canceled; no motion authorized";
    }
    if (queue_running_) {
      if (state == "SAFE") text = "Next target screened";
      if (state == "COMPLETED") text = "Target released; checking queue";
      state = cancel_ ? "STOPPING" : "EXECUTING";
    }
    log(state + " " + text);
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
      const std::string target = target_valid_ ? targetName(targetIndex()) : "Unverified";
      const std::string geometry = isSphere(targetIndex()) ? "diameter 20 mm; center Z 160 mm" :
                                           "diameter 20 mm; height 50 mm; center Z 175 mm";
      std::ostringstream grasp;
      const auto frame = parameters(targetIndex()).grasp_frame_transform;
      grasp << '[' << frame[0] << ", " << frame[1] << ", " << frame[2] << ", 0, 0, 0]";
      const auto scene_label = experiment_ == 3
          ? std::string("Scene ") + char('A' + obstacle_scene_.load())
          : (second_scene_ ? "Scene 02" : "Scene 01");
      msg.data = state_ + "\n" + message_ + "\nScene: " + scene_label +
          "\nExperiment: " + std::to_string(experiment_.load()) +
          "\nSYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION\nSelected Target: " + target +
          "\nNon-target Object: " + (target_valid_ ? targetName((targetIndex()+1)%objectCount()) : "Unverified") +
          "\nTask Status: " + state_ +
          (target_valid_ ? "\nGeometry: " + geometry + "\nGrasp Frame: " + grasp.str() : "") +
          "\nScene Version: " + std::to_string(scene_version_) +
          "\nImage Epoch: " + std::to_string(image_epoch_) +
          "\nAuthorization: " + std::to_string(authorization_) +
          "\nCommand Data: " + QByteArray::fromStdString(instruction_.raw).toBase64().toStdString() +
          "\nParsed Action: " + field(instruction_.action) +
          "\nParsed Color: " + field(instruction_.color) +
          "\nParsed Shape: " + field(instruction_.shape) +
          "\nMatched Object: " + field(matched_) +
          "\nMatch Status: " + match_status_ +
          "\nSafety Status: " + (state_ == "SAFE" ? std::string("authorized") :
              state_ == "CHECKING" ? std::string("checking") : std::string("no execution authorization")) +
          (experiment_ == 3 ? "\nObstacle: " + std::string(obstacle_scene_ == 0 ? "none" :
               obstacle_scene_ == 1 ? "orange box (world configuration)" : "drop blocked (world configuration)") +
               "\nDrop: (0.200, 0.200) m" : "") +
          (experiment_ == 2 ? "\nRED ZONE +Y | BLUE ZONE -Y\n" + queue_metrics_ + indexed_tracks_ : "") +
          "\n" + metrics_ + "\nController Status: " +
          (controller_ok_ ? "active (last preflight)" : "unverified") +
          "\nEvidence Directory:\n" + display_dir_.string();
    }
    {
      const auto frame = visionFrame();
      const auto age = ageOf(frame);
      msg.data += "\nVision Status: " + visionStatus(frame) + "\nImage Age: " +
          std::to_string(age >= 0 ? age*1000 : -1.) + " ms";
      for (const auto& object : frame.estimates) {
        msg.data += "\n" + object.color + " " + object.shape + " pixel (" +
            std::to_string(object.center_u) + ", " + std::to_string(object.center_v) + ") " +
            object.localization_status + " XYZ (" + std::to_string(object.estimated_x) + ", " +
            std::to_string(object.estimated_y) + ", " + std::to_string(object.estimated_z) + ")";
      }
    }
    {
      std::lock_guard<std::mutex> lock(goals_mutex_);
      msg.data += "\nCurrent Stage: " + current_;
    }
    pub_->publish(msg);
  }

  static std::string field(const std::string& value) { return value.empty() ? "-" : value; }

  struct TargetDescription {
    std::string object_id, color, shape;
    std::vector<double> dimensions;
    geometry_msgs::msg::Pose pose;
    std::vector<double> grasp_frame_transform;
    bool placement_status;
    unsigned scene_version;
    unsigned index;
  };

  Vision visionFrame() {
    std::lock_guard<std::mutex> lock(vision_mutex_);
    return vision_;
  }

  double ageOf(const Vision& frame) const {
    if (frame.source_header.stamp.sec == 0) return -1.;
    return (node_->now()-rclcpp::Time(frame.source_header.stamp)).seconds();
  }

  std::string visionStatus(const Vision& frame) const {
    if (frame.frame_status == "NO_IMAGE" || frame.frame_status.empty() ||
        frame.frame_status.find("STALE") == 0 || ageOf(frame) < 0 || ageOf(frame) > .45)
      return "STALE_VISION";
    if (frame.frame_status != "LOCALIZED_FRAME" || frame.world_frame != "world" ||
        frame.source_header.frame_id != "roarm_vision/camera/optical_frame" ||
        frame.source_header.stamp != frame.tf_timestamp) return "INVALID_LOCALIZATION";
    for (const auto& item : frame.estimates) {
      if (item.shape == "UNKNOWN" || item.localization_status == "UNKNOWN_SHAPE") return "UNKNOWN_TARGET";
      if (item.localization_status != "VALID" ||
          (item.shape != "sphere" && item.shape != "cylinder") ||
          (item.color != "red" && item.color != "blue") ||
          !std::isfinite(item.estimated_x) || !std::isfinite(item.estimated_y) ||
          !std::isfinite(item.estimated_z) ||
          std::abs(item.estimated_z-(item.shape == "sphere" ? .160 : .175)) > .001 ||
          std::abs(item.estimated_x-.300) > .190 || std::abs(item.estimated_y) > .240)
        return "INVALID_LOCALIZATION";
    }
    return "VISION_VALID";
  }

  Vision freshObservation() {
    // 有效帧还必须晚于本次感知请求，避免接收前一世界的缓存帧。
    const auto request_time = node_->now();
    auto frame = visionFrame();
    for (int attempt=0; attempt<60 && !cancel_; ++attempt) {
      const auto status = visionStatus(frame);
      if (rclcpp::Time(frame.source_header.stamp) > request_time &&
          status != "STALE_VISION" && status != "INVALID_LOCALIZATION") return frame;
      std::this_thread::sleep_for(50ms);
      frame = visionFrame();
    }
    require(!cancel_, "Observation canceled");
    const auto status = visionStatus(frame);
    if (rclcpp::Time(frame.source_header.stamp) <= request_time && status == "VISION_VALID")
      frame.frame_status = "STALE_IMAGE";
    return frame;
  }

  std::vector<Estimate> tracked(const Vision& frame, bool initial = false) {
    const auto status = visionStatus(frame);
    if (status != "VISION_VALID") throw VisionFailure(status);
    if (frame.estimates.size() != objectCount()) throw VisionFailure("INCOMPLETE_VISION");
    std::vector<Estimate> tracks(objectCount());
    for (unsigned i=0; i<objectCount(); ++i) {
      const auto match = [&](const auto& item) {
        return item.shape == (isSphere(i) ? "sphere" : "cylinder") && item.color == color(i);
      };
      const auto it = std::find_if(frame.estimates.begin(), frame.estimates.end(), match);
      if (it == frame.estimates.end() || std::count_if(frame.estimates.begin(), frame.estimates.end(), match) != 1 ||
          it->detection_id != catalogNumber(i) ||
          (!initial && !matchesPose(*it, object(expected_, id(i)).pose, .005)))
        throw VisionFailure("MISSING_OR_AMBIGUOUS_TRACK " + id(i));
      tracks[i] = *it;
    }
    return tracks;
  }

  bool matchesPose(const Estimate& estimate, const geometry_msgs::msg::Pose& pose, double xy = .002) const {
    return std::hypot(estimate.estimated_x-pose.position.x, estimate.estimated_y-pose.position.y) <= xy &&
           std::abs(estimate.estimated_z-pose.position.z) <= .001;
  }

  void requireFresh(const fs::path& evidence) {
    const auto frame = freshObservation();
    const auto tracks = tracked(frame);
    for (unsigned i=0; i<objectCount(); ++i) {
      auto body = object(reference_, id(i));
      if (tracks[i].color != color(i) || !matchesPose(tracks[i], body.pose))
        throw VisionFailure(id(i) == id(targetIndex()) ? "TARGET_CHANGED" : "NON_TARGET_CHANGED");
    }
    archive(evidence, frame);
  }

  void applyPerceived(const Vision& frame, bool reset_world = false) {
    const auto tracks = tracked(frame, reset_world);
    require(idle(), "Visual world update while Action is active");
    const auto before = snapshot();
    if (!reset_world) verifyKnown(before);
    auto diff = sceneDiff();
    diff.world.collision_objects.push_back(roarm_moveit_mtc_demo::createTable(parameters(0)));
    for (unsigned i=0; i<objectCount(); ++i) {
      const auto& item = tracks[i];
      if (!reset_world && placed_[i]) {
        auto placed = object(before, id(i));
        if (item.color != color(i) ||
            std::hypot(item.estimated_x-placed.pose.position.x,item.estimated_y-placed.pose.position.y) > .005)
          throw VisionFailure("PLACED_OBJECT_CHANGED");
        placed.pose.position.x = item.estimated_x;
        placed.pose.position.y = item.estimated_y;
        diff.world.collision_objects.push_back(placed);
      } else {
        auto params = parameters(i);
        params.object_name = id(i);
        params.object_pose.at(0) = item.estimated_x;
        params.object_pose.at(1) = item.estimated_y;
        params.object_pose.at(2) = .150;
        diff.world.collision_objects.push_back(roarm_moveit_mtc_demo::createObject(params));
      }
      diff.object_colors[i].color.r = item.color == "red";
      diff.object_colors[i].color.b = item.color == "blue";
    }
    moveit::planning_interface::PlanningSceneInterface interface;
    if (reset_world) {
      // 场景重建仅写场景数据。先用当前关节状态验证待安装场景，避免切换后处于碰撞中。
      for (const auto& body : before.world.collision_objects) {
        if (std::none_of(diff.world.collision_objects.begin(), diff.world.collision_objects.end(),
              [&](const auto& next) { return next.id == body.id; })) {
          auto removed = body;
          removed.operation = moveit_msgs::msg::CollisionObject::REMOVE;
          diff.world.collision_objects.push_back(removed);
        }
      }
      if (experiment_ == 3 && obstacle_scene_ != 0) {
        diff.world.collision_objects.erase(std::remove_if(diff.world.collision_objects.begin(),
            diff.world.collision_objects.end(), [](const auto& o) { return o.id == "static_obstacle"; }),
            diff.world.collision_objects.end());
        diff.world.collision_objects.push_back(staticObstacle());
        moveit_msgs::msg::ObjectColor orange;
        orange.id = "static_obstacle";
        orange.color.r = 1.;
        orange.color.g = .47;
        orange.color.b = .05;
        orange.color.a = 1.;
        diff.object_colors.push_back(orange);
      }
      Task model;
      model.loadRobotModel(node_);
      planning_scene::PlanningScene test(model.getRobotModel());
      require(test.setPlanningSceneMsg(before) && test.setPlanningSceneDiffMsg(diff) &&
              test.getCurrentState().satisfiesBounds(1e-5) &&
              !test.isStateColliding(test.getCurrentState()), "New scene collides at current joints");
    }
    require(interface.applyPlanningScene(diff), "Cannot install perceived collision scene");
    expected_ = snapshot();
    verifyGeometry(expected_);
    std::ostringstream indexed;
    if (experiment_ == 2) {
      for (unsigned i=0; i<tracks.size(); ++i)
        indexed << "\n" << id(i) << " " << tracks[i].color << " XYZ ("
                << tracks[i].estimated_x << ", " << tracks[i].estimated_y << ", "
                << tracks[i].estimated_z << ") m";
    }
    std::lock_guard<std::mutex> lock(mutex_);
    indexed_tracks_ = indexed.str();
    ++scene_version_;
  }

  bool audit(const Solution& solution, const std::string& key, bool same_only = false, bool reset = false) {
    require(truth_audit_->wait_for_service(3s), "Independent truth auditor unavailable");
    auto request = std::make_shared<Audit::Request>();
    if (!same_only) {
      request->solution = solution;
      request->stages = description_;
    }
    request->target = id(targetIndex());
    request->obstacle = otherId();
    request->evidence_key = key;
    request->same_only = same_only;
    request->reset = reset;
    request->mock_obstacle_course = experiment_ == 3 && obstacle_scene_ == 1 && !reset;
    // 等待新的审计真值消息；审计端的 0.45 s 帧龄不变。
    for (int attempt=0; attempt<30 && !cancel_; ++attempt) {
      const auto reply = result(truth_audit_->async_send_request(request), 90000ms);
      if (reply->allowed || reply->status != "TRUTH_AUDIT_UNAVAILABLE") return reply->allowed;
      std::this_thread::sleep_for(70ms);
    }
    return false;
  }

  // 标识和抓取变换来自项目描述；颜色、几何与位姿由实时场景验证。
  TargetDescription describe(const Scene& scene, unsigned i) {
    verifyKnown(scene);
    const auto item = object(scene, id(i));
    const auto& solid = item.primitives.front();
    return {id(i), color(i), isSphere(i) ? "sphere" : "cylinder", std::vector<double>(solid.dimensions.begin(), solid.dimensions.end()),
            item.pose, parameters(i).grasp_frame_transform, placed_[i], scene_version_, i};
  }

  void requestText(const Command::Request& input, Command::Response& output) {
    std::unique_lock<std::mutex> lock(mutex_);
    if (input.operation == "start") {
      if (state_ != "SAFE" || input.scene_version != scene_version_ || input.text != instruction_.raw ||
          input.authorization != authorization_) {
        output.status = "STALE_COMMAND_OR_AUTHORIZATION";
        return;
      }
      lock.unlock();
      Trigger::Response response;
      request("start", response, true);
      output.accepted = response.success;
      output.status = response.message;
      return;
    }
    if (input.operation != "edit" && input.operation != "parse" && input.operation != "prepare" &&
        input.operation != "plan" && input.operation != "detect") {
      output.status = "UNSUPPORTED_OPERATION";
      return;
    }
    if (!(state_ == "READY" || state_ == "PLANNED" || state_ == "SAFE" || state_ == "COMPLETED")) {
      output.status = "BUSY_" + state_;
      log("COMMAND_REJECT " + input.operation + " " + output.status);
      return;
    }
    if (input.operation != "edit" && input.scene_version != scene_version_) {
      output.status = "STALE_SCENE_VERSION";
      log("COMMAND_REJECT " + input.operation + " " + output.status);
      return;
    }
    if (input.text.size() > 512 && input.operation == "edit") {
      output.status = "COMMAND_TOO_LONG";
      return;
    }
    const auto fallback = state_ == "COMPLETED" ? "COMPLETED" : "READY";
    ++authorization_;
    state_ = input.operation == "edit" ? "EDITING" : input.operation == "parse" ? "PARSING" : "PREPARING";
    message_ = input.operation;
    cancel_ = false;
    output.accepted = true;
    output.status = state_;
    lock.unlock();
    if (worker_.joinable()) worker_.join();
    worker_ = std::thread([this, input, fallback] {
      try { handleText(input, fallback); }
      catch (const VisionFailure& error) {
        clearApprovedPath();
        selected_ = Solution();
        { std::lock_guard<std::mutex> lock(mutex_); match_status_ = error.what(); }
        setState(fallback, error.what());
      }
      catch (const std::exception& error) {
        clearApprovedPath();
        selected_ = Solution();
        setState(cancel_ ? "STOPPED" : "ERROR", error.what());
      }
    });
  }

  void handleText(const Command::Request& input, const std::string& fallback) {
    // 每次文本操作都会撤销上一次筛选结果。
    clearApprovedPath();
    selected_ = Solution();
    task_.reset();
    if (experiment_ == 2) { handleSortText(input, fallback); return; }
    auto instruction = roarm_command::parse(input.text);
    auto status = instruction.status;
    std::vector<unsigned> matches;
    const auto frame = input.operation == "edit" ? visionFrame() : freshObservation();
    if (input.operation == "edit") {
      instruction = {input.text, "UNPARSED", {}, {}, {}};
      status = instruction.status;
    } else if (input.operation == "detect") {
      status = visionStatus(frame);
      if (status == "VISION_VALID") tracked(frame);
    } else if (status == "PARSED") {
      status = visionStatus(frame);
      if (status == "VISION_VALID") {
        const auto tracks = tracked(frame);
        for (unsigned i=0; i<tracks.size(); ++i) {
          const auto& item = tracks[i];
          if (!placed_[i] && (instruction.color.empty() || instruction.color == item.color) &&
              (instruction.shape.empty() || instruction.shape == item.shape)) matches.push_back(i);
        }
        status = matches.empty() ? "TARGET_NOT_FOUND" : matches.size() > 1 ? "AMBIGUOUS_TARGET" : "MATCHED";
      }
    }
    {
      std::lock_guard<std::mutex> lock(mutex_);
      instruction_ = std::move(instruction);
      matched_ = matches.size() == 1 ? id(matches.front()) : "";
      match_status_ = status;
      metrics_.clear();
      log("COMMAND " + input.operation + " version=" + std::to_string(scene_version_) + " " +
          status + " " + matched_ + " raw_b64=" +
          QByteArray::fromStdString(instruction_.raw).toBase64().toStdString() + " action=" + instruction_.action + " color=" + instruction_.color +
          " shape=" + instruction_.shape);
    }
    if ((input.operation != "prepare" && input.operation != "plan") || matches.size() != 1) {
      setState(cancel_ ? "STOPPED" : fallback, status);
      return;
    }
    if (cancel_) { setState("STOPPED", "Preparation canceled before planning"); return; }
    applyPerceived(frame);
    const auto target = describe(expected_, matches.front());
    prepared_frame_ = frame;
    {
      std::lock_guard<std::mutex> lock(mutex_);
      if (cancel_) {
        state_ = "STOPPED";
        message_ = "Preparation canceled before planning";
        return;
      }
      target_index_ = target.index;
      state_ = "PLANNING";
      message_ = "Planning matched target";
    }
    const bool prepare = input.operation == "prepare";
    const unsigned attempts = experiment_ == 1 ||
        (experiment_ == 3 && obstacle_scene_ != 2) ? 3 : 1;
    for (unsigned attempt = 0; attempt < attempts; ++attempt) {
      if (attempt > 0) {
        require(!cancel_, "Preparation canceled before replanning");
        const auto next = freshObservation();
        const auto tracks = tracked(next);
        for (unsigned i = 0; i < tracks.size(); ++i) {
          if (tracks[i].color != color(i) || !matchesPose(tracks[i], object(expected_, id(i)).pose))
            throw VisionFailure("Scene changed before replanning: " + id(i));
        }
        applyPerceived(next);
        prepared_frame_ = next;
        setState("PLANNING", "Replanning matched target");
      }
      try {
        plan(prepare, describe(expected_, matches.front()));
      } catch (const IncompletePlan&) {
        log(std::string(prepare ? "PREPARE_ATTEMPT " : "PLAN_ATTEMPT ") +
            std::to_string(attempt+1) + " No complete MTC solution");
        if (cancel_ || attempt+1 == attempts) throw;
        task_.reset();
        continue;
      }
      if (!prepare) return;
      if (cancel_) { setState("STOPPED", "Preparation canceled after planning"); return; }
      setState("CHECKING", "Checking planned trajectory");
      check(attempt+1 < attempts);
      if (!selected_.sub_trajectory.empty()) return;
      log("PREPARE_ATTEMPT " + std::to_string(attempt+1) + " No candidate passed safety");
    }
  }

  void request(const std::string& command, Trigger::Response& response, bool text_confirmed = false) {
    std::unique_lock<std::mutex> lock(mutex_);
    log("BUTTON " + command + " state=" + state_);
    auto reject = [&] {
      response.success = false;
      response.message = "Rejected in state " + state_;
      log(response.message);
    };
    if (command == "stop") {
      if (state_ != "EXECUTING" && state_ != "PLANNING" && state_ != "CHECKING" &&
          state_ != "PREPARING") return reject();
      state_ = "STOPPING";
      log("STOPPING software cancellation");
      message_ = "Canceling task";
      cancel_ = true;
      response.success = true;
      response.message = "Cancellation requested";
      return;
    }
    std::string busy;
    if (command == "plan" && (state_ == "READY" || state_ == "PLANNED" || state_ == "SAFE"))
      busy = "PLANNING";
    if (command == "check" && state_ == "PLANNED") busy = "CHECKING";
    if (command == "start" && state_ == "SAFE" && (text_confirmed || instruction_.raw.empty())) busy = "EXECUTING";
    if (command == "reset" && (state_ == "COMPLETED" || state_ == "STOPPED" || state_ == "ERROR" ||
                              state_ == "READY" || state_ == "PLANNED" || state_ == "SAFE"))
      busy = "RESETTING";
    const bool switching = command.rfind("select_", 0) == 0;
    const bool scene_request = command == "scene_01" || command == "scene_02" ||
                               (command == "scene_03" && experiment_ == 3);
    const bool experiment_request = command.rfind("exp_", 0) == 0;
    if (experiment_ == 2 && (switching || command == "plan" || (command == "start" && !text_confirmed))) return reject();
    if (experiment_request && idle() &&
        (state_ == "READY" || state_ == "PLANNED" || state_ == "SAFE" || state_ == "COMPLETED"))
      busy = "SWITCHING";
    if (switching && (state_ == "READY" || state_ == "COMPLETED") && target_valid_ && idle() &&
        !placed_[command.back()-'0']) busy = "SELECTING";
    if (scene_request && (state_ == "READY" || state_ == "COMPLETED" || state_ == "PLANNED" ||
                          state_ == "SAFE") && idle()) busy = "SWITCHING";
    if (command == "collision_probe" && state_ == "SAFE" && idle()) busy = "PROBING";
    if (busy.empty() || (!target_valid_ && command != "reset")) return reject();
    if (command == "plan" || command == "reset" || switching || scene_request || experiment_request) {
      ++authorization_;
      instruction_ = {};
      match_status_ = "UNPARSED";
      matched_.clear();
    }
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
        if (command == "plan") {
          prepared_frame_ = freshObservation();
          applyPerceived(prepared_frame_);
          plan();
        }
        else if (command == "check") check();
        else if (command == "start") { if (experiment_ == 2) runQueue(); else start(); }
        else if (command == "reset") reset();
        else if (command == "collision_probe") collisionProbe();
        else if (command.rfind("exp_", 0) == 0)
          switchExperiment(command.back()-'0', 0);
        else if (command.rfind("scene_", 0) == 0)
          switchExperiment(experiment_, command.back()-'1');
        else switchTarget(command.back()-'0');
      } catch (const VisionFailure& error) {
        clearApprovedPath();
        selected_ = Solution();
        { std::lock_guard<std::mutex> lock(mutex_); ++authorization_; match_status_ = error.what(); }
        const bool world_rebuild = command == "reset" || command.rfind("scene_", 0) == 0 ||
                                   command.rfind("exp_", 0) == 0;
        setState(world_rebuild ? "ERROR" : std::any_of(placed_.begin(), placed_.end(), [](bool placed){ return placed; }) ? "COMPLETED" : "READY",
                 error.what());
      } catch (const std::exception& error) {
        clearApprovedPath();
        selected_ = Solution();
        setState(cancel_ && (command == "plan" || command == "check") ? "STOPPED" : "ERROR", error.what());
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
    return !unresolved_execution_ && actionChannelsIdle();
  }

  bool actionChannelsIdle() {
    if (!executor_->action_server_is_ready() || !hand_->action_server_is_ready() ||
        !gripper_->action_server_is_ready()) return false;
    std::lock_guard<std::mutex> lock(goals_mutex_);
    return std::none_of(active_.begin(), active_.end(), [](const auto& item) { return item.second != 0; });
  }

  static const char* targetName(unsigned index) {
    return std::array{"Red Cylinder","Blue Sphere","Blue Cylinder","Red Sphere"}.at(index);
  }
  static unsigned catalogNumber(unsigned index) { return std::array{3u,2u,4u,1u}.at(index); }
  static std::string id(unsigned index) { return "OBJ-00" + std::to_string(catalogNumber(index)); }
  static bool isSphere(unsigned index) { return index%2 != 0; }
  static bool isRed(unsigned index) { return index == 0 || index == 3; }
  static const char* color(unsigned index) { return isRed(index) ? "red" : "blue"; }
  static unsigned objectCount() { return 4; }
  unsigned targetIndex() const { return target_index_; }
  std::string otherId() const { return id((targetIndex()+1)%objectCount()); }

  moveit_msgs::msg::CollisionObject staticObstacle() const {
    moveit_msgs::msg::CollisionObject box;
    box.id = "static_obstacle";
    box.header.frame_id = "world";
    box.operation = box.ADD;
    box.pose.orientation.w = 1.;
    shape_msgs::msg::SolidPrimitive shape;
    shape.type = shape.BOX;
    if (obstacle_scene_ == 1) {
      box.pose.position.x = .268;
      box.pose.position.y = .138;
      box.pose.position.z = .207;
      shape.dimensions = {.018,.024,.114};
    } else {
      box.pose.position.x = .200;
      box.pose.position.y = .200;
      box.pose.position.z = .235;
      shape.dimensions = {.075,.080,.170};
    }
    box.primitives = {shape};
    geometry_msgs::msg::Pose local;
    local.orientation.w = 1.;
    box.primitive_poses = {local};
    return box;
  }

  pick_place_task_demo::Params parameters(unsigned index) {
    auto params = listener_.get_params();
    const bool sphere = isSphere(index);
    params.object_name = id(index);
    if (experiment_ == 2) {
      params.place_pose.at(0) = slotX(index);
      params.place_pose.at(1) = slotY(index);
    } else if (experiment_ == 1) {
      params.place_pose.at(0) = index < 2 ? .200 : .223;
      params.place_pose.at(1) = std::array{.200, -.200, -.142, .142}.at(index);
    } else {
      params.place_pose.at(1) = .200;
    }
    params.object_dimensions = {sphere ? 0.0 : 0.050, 0.010};
    if (experiment_ == 3 && obstacle_scene_ == 1) {
      params.approach_object_min_dist = index >= 2 ? .010 : .030;
      params.return_clearance_m = .075;
    }
    // 外侧圆柱在感知通过的轨迹上曾被真值拒绝，给固定指增加 0.55 mm 位形余量。
    const double lateral = roarm_moveit_mtc_demo::cylinder_lateral_m -
        ((experiment_ == 2 && index == 2) ? .00055 : 0.);
    params.grasp_frame_transform = {-.030, sphere ? roarm_moveit_mtc_demo::sphere_lateral_m : lateral,
                                    sphere ? roarm_moveit_mtc_demo::sphere_vertical_m : 0., 0., 0., 0.};
    return params;
  }

  static moveit_msgs::msg::CollisionObject object(const Scene& scene, const std::string& id) {
    const auto& objects = scene.world.collision_objects;
    const auto it = std::find_if(objects.begin(), objects.end(), [&](const auto& item) { return item.id == id; });
    require(it != objects.end() && std::count_if(objects.begin(), objects.end(),
                [&](const auto& item) { return item.id == id; }) == 1, "Missing or duplicate " + id);
    auto value = *it;
    value.header.stamp = builtin_interfaces::msg::Time();
    return value;
  }

  void verifyGeometry(const Scene& scene) {
    require(scene.world.collision_objects.size() == objectCount()+1+(experiment_ == 3 && obstacle_scene_ != 0) && scene.robot_state.attached_collision_objects.empty() &&
            idle(), "Expected complete detached world");
    require(scene.allowed_collision_matrix == baseline_acm_, "Baseline ACM mismatch");
    for (unsigned i=0; i<objectCount(); ++i) {
      const auto id = Manager::id(i);
      const auto color = std::find_if(scene.object_colors.begin(), scene.object_colors.end(),
          [&](const auto& item) { return item.id == id; });
      require(color != scene.object_colors.end() &&
              std::count_if(scene.object_colors.begin(), scene.object_colors.end(),
                  [&](const auto& entry) { return entry.id == id; }) == 1 &&
              color->color.a == 1.0 &&
              color->color.r == (isRed(i) ? 1.0 : 0.0) && color->color.g == 0.0 &&
              color->color.b == (!isRed(i) ? 1.0 : 0.0), "Missing target color: " + id);
    }
    for (unsigned i=0; i<=objectCount(); ++i) {
      const auto item = object(scene, i == objectCount() ? "table" : id(i));
      require(item.primitives.size() == 1 && item.primitive_poses.size() == 1, "Missing geometry");
      using Primitive = shape_msgs::msg::SolidPrimitive;
      const bool table = i == objectCount(), sphere = isSphere(i);
      const auto kind = table ? Primitive::BOX : sphere ? Primitive::SPHERE : Primitive::CYLINDER;
      const auto dims = table ? std::vector<double>{.4,.5,.1} :
                        sphere ? std::vector<double>{.01} : std::vector<double>{.05,.01};
      const auto& solid = item.primitives.front();
      require(solid.type == kind && std::vector<double>(solid.dimensions.begin(), solid.dimensions.end()) == dims,
              "Geometry mismatch for " + item.id);
    }
  }

  void verifyInitial(const Scene& scene, bool) {
    verifyGeometry(scene);
    for (unsigned i=0; i<objectCount(); ++i) {
      const auto pose = object(scene, id(i)).pose.position;
      require(std::isfinite(pose.x) && std::isfinite(pose.y) && std::abs(pose.z-(isSphere(i)?.160:.175))<1e-6, "Initial position mismatch");
    }
    const auto table = object(scene, "table").pose.position;
    require(std::abs(table.x-.300)<1e-6 && std::abs(table.y)<1e-6 && std::abs(table.z-.100)<1e-6,
            "Table pose mismatch");
  }

  void verifyKnown(const Scene& scene) {
    verifyGeometry(scene);
    for (const auto& body : expected_.world.collision_objects)
      require(object(scene, body.id) == object(expected_, body.id), "Unexpected world change: " + body.id);
  }

  void invalidate() {
    clearApprovedPath();
    selected_ = Solution();
    task_.reset();
    description_ = moveit_task_constructor_msgs::msg::TaskDescription();
    std::lock_guard<std::mutex> lock(mutex_);
    target_valid_ = false;
    metrics_.clear();
  }

  void commitTarget(unsigned index, bool second) {
    {
      std::lock_guard<std::mutex> lock(goals_mutex_);
      current_ = "idle";
    }
    std::lock_guard<std::mutex> lock(mutex_);
    target_index_ = index;
    second_scene_ = second;
    target_valid_ = true;
    ++scene_version_;
    log("TARGET " + Manager::id(targetIndex()) + " scene=" + (second_scene_ ? "02" : "01") +
        " version=" + std::to_string(scene_version_));
  }

  Scene stationary(const fs::path& dir) {
    requireControllers();
    const auto before = snapshot();
    archive(dir/"before.cdr", before);
    verifyKnown(before);
    std::this_thread::sleep_for(250ms);
    const auto after = snapshot();
    archive(dir/"stationary.cdr", after);
    require(sameScene(before, after) && idle(), "Selection requires a stationary scene");
    return after;
  }

  void switchTarget(unsigned index) {
    const auto dir = newDirectory("select");
    const auto before = stationary(dir);
    invalidate();
    const auto after = snapshot();
    require(sameScene(before, after), "Target selection changed the scene");
    archive(dir/"after.cdr", after);
    requireControllers();
    commitTarget(index, second_scene_);
    setState("READY", "Target selected. Plan a new task.");
  }

  void switchExperiment(int experiment, int scene) {
    auto dir = newDirectory("scene");
    stationary(dir);
    invalidate();
    experiment_ = experiment;
    obstacle_scene_ = scene;
    restoreWorld(experiment != 3 && scene == 1);
    verifyInitial(expected_, false);
    {
      std::lock_guard<std::mutex> lock(mutex_);
      placed_ = {};
    }
    updateQueue(0, 0);
    publishSlots();
    commitTarget(false, experiment != 3 && scene == 1);
    archive(dir/"after.cdr", expected_);
    setState("READY", "Scene loaded. Prepare a new task.");
  }

  double slotX(unsigned index) const {
    // 只外移红球释放点。原点开爪时活动指对已归位圆柱的感知净空不足 2 mm。
    static constexpr std::array<double,4> positions{.223, .223, .200, .206};
    return positions.at(index);
  }

  double slotY(unsigned index) const {
    static constexpr std::array<double,4> positions{.142, -.142, -.226, .214};
    return positions.at(index);
  }

  void clearApprovedPath() {
    visualization_msgs::msg::Marker marker;
    marker.header.frame_id = "world";
    marker.action = marker.DELETEALL;
    visualization_msgs::msg::MarkerArray message;
    message.markers.push_back(marker);
    path_markers_->publish(message);
  }

  void publishApprovedPath(const moveit::core::RobotModelConstPtr& model) {
    moveit::core::RobotState state(model);
    moveit::core::robotStateMsgToRobotState(selected_.start_scene.robot_state, state);
    visualization_msgs::msg::Marker line;
    line.header.frame_id = "world";
    line.ns = "approved_tcp_path";
    line.type = line.LINE_STRIP;
    line.pose.orientation.w = 1.;
    line.scale.x = .004;
    line.color.r = .05;
    line.color.g = .95;
    line.color.b = .95;
    line.color.a = 1.;
    for (const auto& part : selected_.sub_trajectory) {
      const auto& path = part.trajectory.joint_trajectory;
      for (const auto& waypoint : path.points) {
        state.setVariablePositions(path.joint_names, waypoint.positions);
        state.update();
        const auto point = state.getGlobalLinkTransform("hand_tcp").translation().eval();
        geometry_msgs::msg::Point marker_point;
        marker_point.x = point.x();
        marker_point.y = point.y();
        marker_point.z = point.z();
        line.points.push_back(marker_point);
      }
    }
    visualization_msgs::msg::MarkerArray message;
    message.markers.push_back(line);
    path_markers_->publish(message);
  }

  void publishSlots() {
    using Marker = visualization_msgs::msg::Marker;
    visualization_msgs::msg::MarkerArray markers;
    Marker clear;
    clear.header.frame_id = "world";
    clear.action = Marker::DELETEALL;
    markers.markers.push_back(clear);
    auto rectangle = [&](int id, double x, double y, double half_x, double half_y,
                         double red, double green, double blue, const std::string& label) {
      Marker border;
      border.header.frame_id = "world";
      border.ns = "placement_regions";
      border.id = id;
      border.type = Marker::LINE_STRIP;
      border.pose.orientation.w = 1.;
      border.scale.x = .004;
      border.color.r = red;
      border.color.g = green;
      border.color.b = blue;
      border.color.a = 1.;
      for (const auto& offset : std::array<std::pair<int,int>,5>{{{-1,-1},{1,-1},{1,1},{-1,1},{-1,-1}}}) {
        geometry_msgs::msg::Point point;
        point.x = x + half_x*offset.first;
        point.y = y + half_y*offset.second;
        point.z = .153;
        border.points.push_back(point);
      }
      markers.markers.push_back(border);
      auto text = border;
      text.id += 20;
      text.type = Marker::TEXT_VIEW_FACING;
      text.pose.position.x = x - half_x - .014;
      text.pose.position.y = y;
      text.pose.position.z = .164;
      text.scale.z = .019;
      text.points.clear();
      text.text = label;
      markers.markers.push_back(text);
    };
    if (experiment_ == 3) {
      rectangle(0, listener_.get_params().place_pose.at(0), .200, .025, .025, .95,.95,.65,
                obstacle_scene_ == 2 ? "BLOCKED DROP" : "DROP");
      if (obstacle_scene_ != 0) {
        const auto box = staticObstacle();
        const auto c = box.pose.position;
        const auto d = box.primitives.front().dimensions;
        rectangle(1, c.x, c.y, d.at(0)/2 + .003, d.at(1)/2 + .003,
                  1., .58, .08, "OBSTACLE");
      }
    }
    if (experiment_ == 2) {
      rectangle(0, .212, .184, .041, .065, 1.,.18,.24, "RED ZONE");
      rectangle(1, .212,-.178, .041, .065, .20,.60,1., "BLUE ZONE");
      for (unsigned i=0; i<4; ++i) {
        Marker slot;
        slot.header.frame_id = "world";
        slot.ns = "sorting_slots";
        slot.id = i;
        slot.type = Marker::CYLINDER;
        slot.pose.position.x = slotX(i);
        slot.pose.position.y = slotY(i);
        slot.pose.position.z = .151;
        slot.pose.orientation.w = 1.;
        slot.scale.x = slot.scale.y = .043;
        slot.scale.z = .002;
        slot.color.r = isRed(i) ? .95 : .12;
        slot.color.g = isRed(i) ? .12 : .42;
        slot.color.b = isRed(i) ? .16 : 1.;
        slot.color.a = .90;
        markers.markers.push_back(slot);
        slot.id += 10;
        slot.type = Marker::TEXT_VIEW_FACING;
        slot.pose.position.z = .166;
        slot.scale.z = .012;
        slot.color.r = slot.color.g = slot.color.b = 1.;
        slot.text = id(i);
        markers.markers.push_back(slot);
      }
    }
    slot_markers_->publish(markers);
  }

  void updateQueue(unsigned failed, double elapsed) {
    const auto completed = std::count(placed_.begin(), placed_.end(), true);
    std::lock_guard<std::mutex> lock(mutex_);
    queue_metrics_ = "Total 4 / Completed " + std::to_string(completed) +
        " / Remaining " + std::to_string(std::max<long>(0, 4-completed-failed)) +
        " / Failed " + std::to_string(failed) + " / Elapsed " + std::to_string(elapsed) + " s";
    if (experiment_ == 2) log("SORT " + queue_metrics_);
  }

  void prepareSortTarget(unsigned i) {
    {
      std::lock_guard<std::mutex> lock(mutex_);
      target_index_ = i;
      matched_ = id(i);
    }
    log("CURRENT_SORT_TARGET " + id(i) + " drop=(" + std::to_string(slotX(i)) +
        ", " + std::to_string(slotY(i)) + ") m");
    for (unsigned attempt=0; attempt<2; ++attempt) {
      try {
        require(!cancel_, "Sorting preparation canceled");
        prepared_frame_ = freshObservation();
        applyPerceived(prepared_frame_);
        plan(true);
        check(true);
        require(!selected_.sub_trajectory.empty(), "No safety-approved sorting trajectory");
        return;
      } catch (const std::exception& error) {
        clearApprovedPath();
        selected_ = Solution();
        log("SORT_PREPARE_FAILED " + id(i) + " attempt=" + std::to_string(attempt+1) + " " + error.what());
        if (cancel_ || attempt == 1) throw;
      }
    }
  }

  void handleSortText(const Command::Request& input, const std::string& fallback) {
    std::string status = "UNPARSED";
    const auto text = QString::fromStdString(input.text).trimmed().toLower();
    const bool command_ok = text == "sort all objects by color." || text == "sort all objects by color" ||
                            text == QString::fromUtf8("按颜色分类所有物体。") ||
                            text == QString::fromUtf8("按颜色分类所有物体");
    if (input.operation != "edit") {
      if (input.operation != "prepare" || !command_ok) tracked(freshObservation());
      status = input.operation == "detect" ? "VISION_VALID" : command_ok ? "MATCHED_SORT_QUEUE" : "UNSUPPORTED_COMMAND";
    }
    {
      std::lock_guard<std::mutex> lock(mutex_);
      instruction_ = {input.text, status, command_ok ? "sort" : "", {}, {}};
      matched_.clear();
      match_status_ = status;
      metrics_.clear();
    }
    if (input.operation != "prepare" || !command_ok) {
      setState(cancel_ ? "STOPPED" : fallback, status);
      return;
    }
    const auto first = std::find(placed_.begin(), placed_.end(), false);
    require(first != placed_.end(), "All objects sorted. Reset the scene for a new queue.");
    try {
      prepareSortTarget(first-placed_.begin());
    } catch (...) {
      updateQueue(cancel_ ? 0 : 1, 0);
      throw;
    }
  }

  void runQueue() {
    const auto begin = std::chrono::steady_clock::now();
    auto elapsed = [&] { return std::chrono::duration<double>(std::chrono::steady_clock::now()-begin).count(); };
    queue_running_ = true;
    bool first = true;
    try {
      for (unsigned i=targetIndex(); i<4 && !cancel_; ++i) {
        if (placed_[i]) continue;
        if (!first) prepareSortTarget(i);
        first = false;
        try {
          start();
        } catch (const VisionFailure& error) {
          // start() 只在发送 Action 前抛出 VisionFailure。允许一次重新采集和筛选。
          log("SORT_START_REVALIDATION " + id(i) + " " + error.what());
          require(!cancel_, "Sorting canceled during Start validation");
          prepareSortTarget(i);
          start();
        }
        if (cancel_ && !placed_[i]) break;
        require(placed_[i], "Sorting subtask did not complete");
        updateQueue(0, elapsed());
      }
      if (!cancel_) {
        const auto final_frame = freshObservation();
        tracked(final_frame);
        const auto final_scene = snapshot();
        verifyKnown(final_scene);
        for (unsigned i=0; i<4; ++i) {
          const auto& position = object(final_scene, id(i)).pose.position;
          require(placed_[i] && std::hypot(position.x-slotX(i), position.y-slotY(i)) <= .010,
                  "Final sorted slot verification failed: " + id(i));
        }
        archive(dir_/"sort-final-vision.cdr", final_frame);
        archive(dir_/"sort-final-scene.cdr", final_scene);
      }
      queue_running_ = false;
      updateQueue(0, elapsed());
      setState(cancel_ ? "STOPPED" : "COMPLETED",
               cancel_ ? "Sorting stopped; reset before running again." : "All objects sorted.");
    } catch (const std::exception& error) {
      queue_running_ = false;
      updateQueue(cancel_ ? 0 : 1, elapsed());
      const auto detail = id(targetIndex()) + " " + error.what();
      log("SORT_TERMINAL " + detail);
      clearApprovedPath();
      selected_ = Solution();
      setState(cancel_ && idle() ? "STOPPED" : "ERROR", detail);
    }
  }

  void collisionProbe() {
    requireCurrent();
    auto dir = newDirectory("collision-probe");
    auto fixture = selected_;
    const auto other = otherId();
    auto& objects = fixture.start_scene.world.collision_objects;
    auto obstacle = std::find_if(objects.begin(), objects.end(), [&](const auto& item) { return item.id == other; });
    require(obstacle != objects.end(), "Fixture missing non-target");
    const auto model = task_->task().getRobotModel();
    moveit::core::RobotState robot(model);
    moveit::core::robotStateMsgToRobotState(fixture.start_scene.robot_state, robot);
    robot.update();
    const Eigen::Vector3d center = robot.getGlobalLinkTransform("link5") * Eigen::Vector3d(.01235,0,.035);
    obstacle->pose.position.x = center.x();
    obstacle->pose.position.y = center.y();
    obstacle->pose.position.z = center.z();
    archive(dir/"overlap-fixture.cdr", fixture);
    std::ostringstream trace;
    const bool accepted = official009::validate(model, fixture, description_, trace, id(targetIndex()), other).passed;
    std::ofstream file(dir/"review.txt");
    file << trace.str();
    require(bool(file) && !accepted && trace.str().find("unallowed collision") != std::string::npos &&
            trace.str().find(other) != std::string::npos, "Collision probe did not reject a non-target collision");
    requireCurrent();
    log("NON_TARGET_FIXTURE_REJECTED " + other);
    setState("SAFE", "Offline non-target collision fixture rejected; live plan unchanged.");
  }

  void requireCurrent() {
    require(target_valid_ && planned_version_ == scene_version_ && planned_index_ == targetIndex(),
            "Target version changed; replan required");
    requireControllers();
    require(idle(), "Unexpected active Action; plan invalidated");
    const auto scene = snapshot();
    verifyKnown(scene);
    require(sameScene(reference_, scene), "Scene or joints changed; replan required");
  }

  fs::path newDirectory(const std::string& label) {
    auto dir = session_ / (label + "-" + std::to_string(++counter_));
    require(fs::create_directory(dir), "Evidence directory already exists");
    std::lock_guard<std::mutex> lock(mutex_);
    display_dir_ = dir;
    return dir;
  }

  void plan(bool automatic = false, std::optional<TargetDescription> target = std::nullopt) {
    requireControllers();
    require(idle(), "Active controller target");
    dir_ = newDirectory("task");
    clearApprovedPath();
    selected_ = Solution();
    reference_ = snapshot();
    archive(dir_/"plan-start.cdr", reference_);
    archive(dir_/"vision-prepare.cdr", prepared_frame_);
    require(reference_.robot_state.attached_collision_objects.empty(), "Reset required: object attached");
    verifyKnown(reference_);
    require(!placed_[targetIndex()], "Target already placed; reset or select the other object");
    planned_version_ = scene_version_;
    planned_index_ = targetIndex();
    std::ofstream context(dir_/"target.txt");
    auto params = parameters(targetIndex());
    const auto drop = params.place_pose;
    drop_x_ = drop.at(0);
    drop_y_ = drop.at(1);
    context << id(targetIndex()) << " scene=" << (second_scene_ ? "02" : "01")
            << " scene_version=" << planned_version_ << " drop_y=" << drop_y_ << '\n';
    require(bool(context), "Cannot record target context");
    {
      const auto actual = object(reference_, id(targetIndex())).pose.position;
      params.object_pose.at(0) = actual.x;
      params.object_pose.at(1) = actual.y;
      context << std::setprecision(12) << "estimated_xyz=" << actual.x << ' ' << actual.y << ' ' << actual.z << '\n';
    }
    if (target) {
      const auto current = describe(reference_, targetIndex());
      require(current.object_id == target->object_id && current.color == target->color &&
              current.shape == target->shape && current.dimensions == target->dimensions &&
              current.pose == target->pose && current.grasp_frame_transform == target->grasp_frame_transform &&
              !current.placement_status && current.scene_version == target->scene_version, "Matched description changed");
      params.grasp_frame_transform = current.grasp_frame_transform;
      params.object_pose.at(0) = current.pose.position.x;
      params.object_pose.at(1) = current.pose.position.y;
      params.object_pose.at(2) = current.pose.position.z;
      std::lock_guard<std::mutex> lock(mutex_);
      context << "command=" << std::quoted(instruction_.raw) << " action=" << instruction_.action
              << " color=" << instruction_.color << " shape=" << instruction_.shape << '\n';
      require(bool(context), "Cannot record command context");
    }
    task_ = std::make_unique<roarm_moveit_mtc_demo::PickPlaceTask>("roarm_" + id(targetIndex()));
    const auto begin = std::chrono::steady_clock::now();
    require(task_->init(node_, params, experiment_ == 3 && obstacle_scene_ == 1), "MTC initialization failed");
    task_->task().setTimeout(20.0);
    require(!cancel_, "Planning canceled before MTC");
    task_->task().addTaskCallback([this](const Task&) {
      if (cancel_) task_->task().preempt();
    });
    const bool complete = task_->plan(params.max_solutions);
    require(!cancel_, "Planning canceled at MTC return");
    auto& task = task_->task();
    task.introspection().fillTaskDescription(description_);
    archive(dir_/"stages.cdr", description_);
    const auto elapsed = std::chrono::duration<double>(std::chrono::steady_clock::now()-begin).count();
    planning_seconds_ = elapsed;
    context << "planning_seconds=" << elapsed << '\n';
    if (!complete) {
      if (experiment_ == 3) {
        std::ofstream failure(dir_/"planning-failure.txt");
        task.explainFailure(failure);
      }
      throw IncompletePlan("No complete MTC solution");
    }
    requireCurrent();
    show("Planning Solutions: " + std::to_string(task.solutions().size()) + " in " +
         std::to_string(elapsed) + " s\nSafety Result: pending");
    if (!automatic) setState("PLANNED", "Select Check Safety");
  }

  void check(bool sorting_attempt = false) {
    requireCurrent();
    auto& task = task_->task();
    unsigned total = 0, passed = 0, rejected = 0, skipped = 0, chosen = 0;
    std::tuple<double, double, double> best;
    double min = 0;
    std::string failures;
    clearApprovedPath();
    selected_ = Solution();
    for (const auto& candidate : task.solutions()) {
      require(!cancel_, "Safety screening canceled");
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
      const auto key = dir_.filename().string()+"/candidate_"+std::to_string(total);
      // 单候选时两个独立场景可并行核查，结果均通过才可选中。
      std::future<bool> independent;
      if (task.solutions().size() == 1) {
        independent = std::async(std::launch::async, [this, &message, key] { return audit(message, key); });
      }
      const auto screening_start = std::chrono::steady_clock::now();
      std::ostringstream evidence;
      const bool mock_obstacle_course = experiment_ == 3 && obstacle_scene_ == 1;
      const double non_target_envelope = mock_obstacle_course && targetIndex() == 2 ? .004 : .005;
      auto checked = official009::validate(task.getRobotModel(), message, description_, evidence,
          id(targetIndex()), otherId(), false, &cancel_, non_target_envelope, mock_obstacle_course);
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
      const bool independently_approved = independent.valid() ? independent.get() : audit(message, key);
      out << "SCREENING_SECONDS " << std::chrono::duration<double>(
          std::chrono::steady_clock::now()-screening_start).count() << '\n';
      if (!independently_approved) {
        ++rejected;
        out << "TRUTH_AUDIT_REJECTED\n";
        continue;
      }
      ++passed;
      const auto rank = std::make_tuple(candidate->cost(), checked.length, checked.variation);
      if (chosen == 0 || rank < best) {
        selected_ = std::move(message);
        min = checked.clearance;
        best = rank;
        chosen = total;
        audit_key_ = key;
      }
    }
    show("Planning Solutions: " + std::to_string(total) + "\nSafety Result: " + std::to_string(passed) +
         " passed / " + std::to_string(rejected) + " rejected / " + std::to_string(skipped) + " untested\nSelected Solution: " + std::to_string(chosen) +
         "\nPlanning elapsed: " + std::to_string(planning_seconds_) + " s" +
         (chosen ? "\nJoint path L1 length: " + std::to_string(std::get<1>(best)) + " rad" +
                   "\nMinimum clearance: " + std::to_string(min*1000) + " mm (12 mm query cap)" : "") + failures);
    if (chosen) plan_metrics_ = "Planning elapsed: " + std::to_string(planning_seconds_) +
        " s; joint path L1: " + std::to_string(std::get<1>(best)) +
        " rad; minimum clearance: " + std::to_string(min*1000) + " mm (12 mm query cap)";
    if (chosen == 0) {
      clearApprovedPath();
      selected_ = Solution();
      task_.reset();
      log("SAFETY_REJECTED all candidates; no execution authorized");
      if (!sorting_attempt) setState("READY", "No candidate passed safety. Replan or reset.");
      return;
    }
    requireCurrent();
    require(!cancel_, "Safety screening canceled");
    archive(dir_/"selected.cdr", selected_);
    auto chosen_solution = task.solutions().begin();
    std::advance(chosen_solution, chosen-1);
    task.introspection().publishSolution(**chosen_solution);
    publishApprovedPath(task.getRobotModel());
    setState("SAFE", "Select Start Task");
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
      current_ = "Sending MTC Action";
    }
    Execute::Goal goal;
    goal.solution = solution;
    auto outgoing = [&] {
      std::lock_guard<std::mutex> lock(mutex_);
      if (cancel_) return decltype(executor_->async_send_goal(goal)){};
      unresolved_execution_ = true;
      return executor_->async_send_goal(goal);
    }();
    if (!outgoing.valid()) return false;
    auto handle = result(outgoing);
    if (!handle) {
      unresolved_execution_ = false;
      throw std::runtime_error("MTC Action rejected");
    }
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
    const bool successful = response.code == rclcpp_action::ResultCode::SUCCEEDED && code == 1;
    if (!successful && !sent && !actionChannelsIdle()) {
      auto h = result(hand_->async_cancel_all_goals(), 3000ms);
      auto g = result(gripper_->async_cancel_all_goals(), 3000ms);
      log("Fault controller cancel replies " + std::to_string(h->return_code) + "/" +
          std::to_string(g->return_code));
    }
    for (int i = 0; i < 30 && !actionChannelsIdle(); ++i) std::this_thread::sleep_for(100ms);
    require(actionChannelsIdle(), "Controller Action active or unavailable");
    if (sent || cancel_ || !successful) {
      for (unsigned window = 1; window <= 8; ++window) {
        const auto first = snapshot();
        std::this_thread::sleep_for(250ms);
        const auto second = snapshot();
        if (sameScene(first, second) && actionChannelsIdle()) {
          const bool stopped = accepted && response.code == rclcpp_action::ResultCode::CANCELED;
          const std::string prefix = stopped ? "stop" : "fault";
          archive(dir/(prefix+"-sample-a.cdr"), first);
          archive(dir/(prefix+"-sample-b.cdr"), second);
          log((stopped ? std::string("STOP") : std::string("FAULT")) +
              " VERIFIED stationary samples 250 ms, no active Action");
          unresolved_execution_ = false;
          if (stopped) return false;
          throw std::runtime_error("MTC execution failed or cancellation unconfirmed");
        }
        const auto sample = "fault-settling-" + std::to_string(window);
        archive(dir/(sample + "-a.cdr"), first);
        archive(dir/(sample + "-b.cdr"), second);
      }
      throw std::runtime_error("Execution fault: stationary check failed");
    }
    unresolved_execution_ = false;
    return true;
  }

  void start() {
    requireCurrent();
    requireFresh(dir_/"vision-start-check.cdr");
    if (!audit(selected_, audit_key_, true)) throw VisionFailure("TRUTH_WORLD_CHANGED");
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
    requireFresh(dir_/"vision-before-action.cdr");
    if (cancel_) { selected_ = Solution(); setState("STOPPED", "Canceled before sending goal"); return; }
    clearApprovedPath();
    const auto execution_begin = node_->now().nanoseconds();
    const bool completed = execute(selected_, dir_);
    clearApprovedPath();
    selected_ = Solution();
    const auto terminal = snapshot();
    archive(dir_/"execution-end.cdr", terminal);
    if (completed) {
      require(terminal.robot_state.attached_collision_objects.empty(), "Successful task still attached");
      for (const auto& body : reference_.world.collision_objects)
        if (body.id != id(targetIndex()))
          require(object(terminal, body.id) == object(reference_, body.id), "Non-target changed: " + body.id);
    }
    if (!completed) { setState("STOPPED", "MTC canceled; controllers idle"); return; }
    require(lifecycle_->wait_for_service(2s), "Mock release verifier unavailable");
    bool released = false;
    for (int i=0; !released && i<12; ++i) {
      const auto reply = result(lifecycle_->async_send_request(std::make_shared<Trigger::Request>()), 500ms);
      std::istringstream stream(reply->message);
      std::string track;
      int64_t stamp = 0;
      stream >> track >> stamp;
      released = reply->success && track == id(targetIndex()) && stamp > execution_begin;
      if (!released) std::this_thread::sleep_for(70ms);
    }
    require(released, "MOCK_RELEASE_UNVERIFIED");
    log("MOCK_RELEASE_VERIFIED " + id(targetIndex()));
    std::this_thread::sleep_for(500ms);
    const auto child = python(baseline_/"runtime_measure.py",
        {baseline_/"fk-model.urdf", dir_/"observe.jsonl", id(planned_index_), std::to_string(drop_y_), std::to_string(drop_x_)}, dir_/"runtime-fk.json");
    int status{};
    require(waitpid(child, &status, 0) == child && WIFEXITED(status) && WEXITSTATUS(status) == 0,
            "Action succeeded but FK or evidence verification failed");
    std::ifstream fk(dir_/"runtime-fk.json");
    std::stringstream data;
    data << fk.rdbuf();
    const auto placed_pose = object(terminal, id(targetIndex())).pose.position;
    const auto error_xy = std::hypot(placed_pose.x-drop_x_, placed_pose.y-drop_y_);
    log("PLACEMENT " + id(targetIndex()) + " xy_error_mm=" + std::to_string(1000*error_xy));
    require(error_xy <= .010, "Measured placement outside 10 mm");
    show(plan_metrics_ + "\nExecution Result: SUCCEEDED / SUCCESS\nLift Distance / Retreat Distance / Home Status\n"+data.str());
    restoreColorsAndRules();
    expected_ = snapshot();
    verifyGeometry(expected_);
    {
      std::lock_guard<std::mutex> lock(mutex_);
      placed_[targetIndex()] = true;
      ++scene_version_;
      matched_.clear();
      match_status_ = "STALE_SCENE_VERSION";
    }
    setState("COMPLETED", "Select the other target or reset the scene.");
  }

  Scene sceneDiff() {
    Scene diff;
    diff.is_diff = true;
    diff.robot_state.is_diff = true;
    diff.allowed_collision_matrix = baseline_acm_;
    for (unsigned i=0; i<objectCount(); ++i) {
      moveit_msgs::msg::ObjectColor color;
      color.id = id(i);
      color.color.r = isRed(i);
      color.color.b = !isRed(i);
      color.color.a = 1.;
      diff.object_colors.push_back(color);
    }
    return diff;
  }

  void restoreColorsAndRules() {
    require(idle(), "Action active during ACM restoration");
    moveit::planning_interface::PlanningSceneInterface interface;
    auto diff = sceneDiff();
    // MoveIt can discard a target's color when it leaves the world during attachment.
    // Apply the color alongside the released target at its measured, unchanged pose.
    diff.world.collision_objects = {object(snapshot(), id(targetIndex()))};
    require(interface.applyPlanningScene(diff), "Cannot restore colors and baseline ACM");
  }

  void restoreWorld(bool second, bool wait_for_detach = false) {
    require(idle(), "Cannot restore world while a goal is active");
    require(layout_reset_->wait_for_service(5s), "Mock layout service unavailable");
    auto req = std::make_shared<Command::Request>();
    req->operation = experiment_ == 2 ? "sort" :
        experiment_ == 3 && obstacle_scene_ == 1 ? "obstacle_b" :
        experiment_ == 3 && obstacle_scene_ == 2 ? "obstacle_c" : "pick";
    req->text = second ? "2" : "1";
    const auto deadline = std::chrono::steady_clock::now() + 5s;
    auto reset_reply = result(layout_reset_->async_send_request(req));
    unsigned detach_waits = 0;
    while (wait_for_detach && !reset_reply->accepted &&
           reset_reply->status == "Layout change requires detached Mock objects and a valid layout") {
      require(idle(), "Action became active while waiting for camera detach");
      std::this_thread::sleep_for(50ms);
      const auto remaining = std::chrono::duration_cast<std::chrono::milliseconds>(
          deadline - std::chrono::steady_clock::now());
      if (remaining <= 0ms) break;
      ++detach_waits;
      reset_reply = result(layout_reset_->async_send_request(req), remaining);
    }
    require(reset_reply->accepted, "Mock camera reset denied: " + reset_reply->status);
    if (detach_waits != 0) log("CAMERA_RESET_DETACH_WAIT " + std::to_string(detach_waits));
    const auto watermark = std::stoll(reset_reply->status);
    {
      std::lock_guard<std::mutex> lock(mutex_);
      image_epoch_ = watermark;
    }
    const auto since = std::max(node_->now(), rclcpp::Time(watermark, node_->get_clock()->get_clock_type()));
    for (int i=0; i<100; ++i) {
      const auto frame = visionFrame();
      if (rclcpp::Time(frame.source_header.stamp) > since && visionStatus(frame) == "VISION_VALID" &&
          frame.estimates.size() == objectCount()) {
        applyPerceived(frame, true);
        return;
      }
      std::this_thread::sleep_for(50ms);
    }
    throw VisionFailure("NO_FRESH_VISION_AFTER_RESET");
  }

  void reset(bool ready = true, std::optional<bool> destination = std::nullopt) {
    const bool second = destination.value_or(second_scene_);
    invalidate();
    requireControllers();
    require(idle(), "Controller Action active");
    auto dir = newDirectory("reset");
    auto original = snapshot();
    archive(dir/"before.cdr", original);
    const auto& attached = original.robot_state.attached_collision_objects;
    require(attached.empty() || (attached.size() == 1 && attached.front().object.id == id(targetIndex()) &&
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
      release->detachObject(id(targetIndex()), "hand_tcp");
      recover.add(std::move(release));
      require(bool(recover.plan(1)), "No safe attached-object recovery path");
      Solution recovery;
      recover.introspection().fillTaskDescription(description_);
      recover.solutions().front()->toMsg(recovery, &recover.introspection());
      archive(dir/"attachment-recovery.cdr", recovery);
      std::ofstream evidence(dir/"attachment-recovery.txt");
      require(official009::validate(recover.getRobotModel(), recovery, description_, evidence, id(targetIndex()), otherId(), true, nullptr, .005).passed &&
              bool(evidence), "Attached-object recovery rejected by safety screen");
      require(sameScene(original, snapshot()) && idle(), "Attachment recovery start changed");
      require(fs::create_directory(dir/"attachment"), "Attachment evidence path unavailable");
      require(audit(recovery, dir.filename().string()+"/attachment", false, true),
              "Recovery truth audit rejected");
      require(execute(recovery, dir/"attachment"), "Attachment recovery canceled");
      auto scene = snapshot();
      require(scene.robot_state.attached_collision_objects.empty() && idle(), "Recovery still attached or active");
      restoreWorld(second_scene_, true);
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
    require(official009::validate(reset.getRobotModel(), solution, description_, trace, id(targetIndex()), otherId(), true, nullptr, .005).passed && bool(trace),
            "Home path rejected by safety screen");
    require(sameScene(original, snapshot()) && idle(), "Reset start state changed");
    require(audit(solution, dir.filename().string()+"/reset", false, true), "Reset truth audit rejected");
    require(execute(solution, dir), "Reset execution canceled");
    restoreWorld(second);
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
    verifyInitial(after, second);
    expected_ = after;
    {
      std::lock_guard<std::mutex> lock(mutex_);
      placed_ = {};
    }
    commitTarget(false, second);
    updateQueue(0, 0);
    show("Home Status: home / gripper close\nScene objects restored");
    if (ready) setState("READY", "Scene reset. Ready to plan.");
  }

  rclcpp::Node::SharedPtr node_;
  fs::path session_, source_, baseline_, dir_, display_dir_;
  std::mutex vision_mutex_;
  Vision vision_, prepared_frame_;
  std::atomic<int> experiment_{1}, obstacle_scene_{0};
  bool queue_running_ = false;
  std::string queue_metrics_ = "Total 4 / Completed 0 / Remaining 4 / Failed 0 / Elapsed 0 s";
  std::string plan_metrics_, indexed_tracks_;
  double planning_seconds_ = 0., drop_x_ = 0., drop_y_ = 0.;
  rclcpp::Client<Command>::SharedPtr layout_reset_;
  std::string audit_key_;
  rclcpp::Subscription<Vision>::SharedPtr vision_sub_;
  rclcpp::Publisher<visualization_msgs::msg::MarkerArray>::SharedPtr slot_markers_, path_markers_;
  rclcpp::Client<Trigger>::SharedPtr lifecycle_;
  rclcpp::Client<Audit>::SharedPtr truth_audit_;
  pick_place_task_demo::ParamListener listener_;
  std::mutex mutex_, goals_mutex_, log_mutex_;
  std::thread worker_;
  std::string state_ = "RESETTING", message_ = "Checking controllers", metrics_, current_ = "idle";
  std::atomic<bool> cancel_{false}, controller_ok_{false}, unresolved_execution_{false};
  unsigned counter_ = 0;
  uint64_t authorization_ = 0;
  int64_t image_epoch_ = 0;
  unsigned scene_version_ = 0, planned_version_ = 0;
  unsigned target_index_ = 0, planned_index_ = 0;
  bool target_valid_ = false;
  std::size_t hand_index_ = 0, gripper_index_ = 0;
  std::vector<std::string> hand_stages_, gripper_stages_;
  std::map<std::string,unsigned> active_;
  std::set<std::array<uint8_t,16>> seen_goals_;
  std::unique_ptr<roarm_moveit_mtc_demo::PickPlaceTask> task_;
  Scene reference_, expected_;
  bool second_scene_ = false;
  std::array<bool, 4> placed_{};
  moveit_msgs::msg::AllowedCollisionMatrix baseline_acm_;
  Solution selected_;
  moveit_task_constructor_msgs::msg::TaskDescription description_;
  rclcpp::TimerBase::SharedPtr timer_;
  rclcpp::Publisher<std_msgs::msg::String>::SharedPtr pub_;
  rclcpp::Service<Command>::SharedPtr command_service_;
  roarm_command::Instruction instruction_{};
  std::string matched_, match_status_ = "UNPARSED";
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
