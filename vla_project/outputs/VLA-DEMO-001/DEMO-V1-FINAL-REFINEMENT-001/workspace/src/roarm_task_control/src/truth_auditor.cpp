// 独立审计进程：物体真值仅在此处覆盖轨迹副本，返回准入布尔值。
#include "validate.hpp"
#include <roarm_task_control/srv/truth_audit.hpp>
#include <geometry_msgs/msg/pose_array.hpp>
#include <moveit/robot_model_loader/robot_model_loader.h>
#include <rclcpp/rclcpp.hpp>
#include <filesystem>
#include <fstream>
#include <map>
#include <mutex>
#include <regex>

using Audit = roarm_task_control::srv::TruthAudit;
using Poses = geometry_msgs::msg::PoseArray;

int main(int argc, char** argv) {
  rclcpp::init(argc, argv);
  auto node = rclcpp::Node::make_shared("independent_truth_auditor",
      rclcpp::NodeOptions().automatically_declare_parameters_from_overrides(true));
  robot_model_loader::RobotModelLoader loader(node, "robot_description", false);
  const auto model = loader.getModel();
  if (!model || !std::getenv("ROARM_UI_EVIDENCE")) return 2;
  const auto evidence = std::filesystem::path(std::getenv("ROARM_UI_EVIDENCE"));
  Poses latest;
  std::mutex truth_mutex;
  auto truth_group = node->create_callback_group(rclcpp::CallbackGroupType::MutuallyExclusive);
  rclcpp::SubscriptionOptions options;
  options.callback_group = truth_group;
  std::map<std::string, std::vector<geometry_msgs::msg::Pose>> approvals;
  auto stream = node->create_subscription<Poses>("/roarm_evaluation/mock_truth", 8,
      [&](const Poses& msg){
        std::lock_guard<std::mutex> guard(truth_mutex);
        latest = msg;
      }, options);
  auto service = node->create_service<Audit>("/roarm_evaluation/audit",
      [&](const std::shared_ptr<Audit::Request> req, std::shared_ptr<Audit::Response> res) {
        res->status = "TRUTH_AUDIT_REJECTED";
        if (!std::regex_match(req->evidence_key, std::regex("[a-z0-9-]+/[a-z0-9_-]+"))) return;
        const auto path = evidence/(req->evidence_key+(req->same_only ? "-recheck.txt" : "-truth.txt"));
        std::ofstream trace(path, std::ios::app);
        Poses truth;
        {
          std::lock_guard<std::mutex> guard(truth_mutex);
          truth = latest;
        }
        auto deny = [&](const std::string& reason) { trace << "AUDIT_REJECT " << reason << '\n'; };
        const auto age = (node->now()-rclcpp::Time(truth.header.stamp)).seconds();
        if (!trace || truth.header.frame_id != "world" || truth.poses.size()!=4 || age < 0 || age > .45) {
          res->status = "TRUTH_AUDIT_UNAVAILABLE";
          deny("missing or stale independent world age="+std::to_string(age)); return;
        }
        auto key = approvals.find(req->evidence_key);
        if (req->same_only) {
          res->allowed = key != approvals.end() && key->second == truth.poses;
          trace << "TRUTH_RECHECK " << res->allowed << '\n';
          return;
        }
        const std::vector<std::string> ids{"OBJ-003", "OBJ-002", "OBJ-004", "OBJ-001"};
        const auto end = ids.begin() + truth.poses.size();
        if (req->target == req->obstacle || std::find(ids.begin(), end, req->target) == end ||
            std::find(ids.begin(), end, req->obstacle) == end) return;
        auto replica = req->solution;
        unsigned replaced = 0;
        for (auto& body : replica.start_scene.world.collision_objects) {
          const auto found = std::find(ids.begin(), end, body.id);
          if (found == end) continue;
          const auto& actual = truth.poses.at(found - ids.begin());
          const auto& before = body.pose.position;
          double error = std::hypot(before.x-actual.position.x, before.y-actual.position.y);
          trace << body.id << " truth=" << actual.position.x << ' ' << actual.position.y << ' '
                << actual.position.z << " perceived=" << before.x << ' ' << before.y << ' ' << before.z
                << " xy_error_mm=" << error*1000 << '\n';
          if (!std::isfinite(error) || error > .005 ||
              std::abs(before.z-actual.position.z) > .001) { deny("outside 5 mm world envelope"); return; }
          body.pose = actual;
          ++replaced;
        }
        const auto& bodies = replica.start_scene.robot_state.attached_collision_objects;
        const bool attached_recovery = req->reset && replaced + 1 == truth.poses.size() && bodies.size() == 1 &&
            bodies.front().object.id == req->target && bodies.front().link_name == "hand_tcp";
        if (replaced != truth.poses.size() && !attached_recovery) { deny("incomplete world for audit"); return; }
        // 准确真值只用于抓取前和非目标世界对象；附着后的 Mock 约束来自实际计划消息。
        auto review = official009::validate(model, replica, req->stages, trace,
                                           req->target, req->obstacle, req->reset, nullptr, 0.,
                                           req->mock_obstacle_course);
        res->allowed = bool(trace) && review.passed;
        if (res->allowed) {
          approvals[req->evidence_key] = truth.poses;
          res->status = "TRUTH_AUDIT_PASSED";
        }
      });
  rclcpp::executors::MultiThreadedExecutor executor(rclcpp::ExecutorOptions(), 2);
  executor.add_node(node);
  executor.spin();
  rclcpp::shutdown();
}
