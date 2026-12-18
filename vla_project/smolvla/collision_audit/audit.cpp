#include <algorithm>
#include <array>
#include <cmath>
#include <fstream>
#include <iostream>
#include <memory>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

#include <geometric_shapes/shapes.h>
#include <moveit/planning_scene/planning_scene.h>
#include <srdfdom/model.h>
#include <urdf_parser/urdf_parser.h>

using Pose = std::array<double, 6>;
const std::array<std::string, 6> names{
  "base_link_to_link1", "link1_to_link2", "link2_to_link3", "link3_to_link4",
  "link4_to_link5", "link5_to_gripper_link"
};
constexpr double sample_rad = 0.002;

std::string read(const char* file)
{
  std::ifstream stream(file);
  if (!stream) throw std::runtime_error("Cannot open robot description");
  return {std::istreambuf_iterator<char>(stream), {}};
}

moveit::core::RobotState make_state(const planning_scene::PlanningScene& scene, const Pose& q)
{
  moveit::core::RobotState state(scene.getRobotModel());
  state.setToDefaultValues();
  for (size_t i = 0; i < names.size(); ++i) state.setVariablePosition(names[i], q[i]);
  state.update();
  return state;
}

bool collision(const planning_scene::PlanningScene& scene, const Pose& q, bool self)
{
  auto state = make_state(scene, q);
  collision_detection::CollisionRequest request;
  collision_detection::CollisionResult result;
  const auto& world = scene.getCollisionEnv();
  if (self) {
    world->checkSelfCollision(request, result, state, scene.getAllowedCollisionMatrix());
  } else {
    world->checkRobotCollision(request, result, state, scene.getAllowedCollisionMatrix());
  }
  return result.collision;
}

struct Result {
  std::string code;
  size_t samples;
};

Result audit(const planning_scene::PlanningScene& scene, const Pose& from, const Pose& to,
             double seconds)
{
  if (!std::isfinite(seconds) || seconds <= 0) return {"INVALID_DURATION", 0};
  double maximum = 0;
  for (size_t i = 0; i < names.size(); ++i) {
    const auto& bound = scene.getRobotModel()->getVariableBounds(names[i]);
    for (double value : {from[i], to[i]}) {
      if (!std::isfinite(value) || value < bound.min_position_ || value > bound.max_position_) {
        return {"JOINT_LIMIT", 0};
      }
    }
    maximum = std::max(maximum, std::abs(to[i] - from[i]));
  }
  // Offline diagnostic cap. The official ROS description supplies no calibrated maximum.
  if (maximum / seconds > 0.10) return {"VELOCITY_LIMIT", 0};
  const auto segments = std::max<size_t>(1, static_cast<size_t>(std::ceil(maximum / sample_rad)));
  for (size_t j = 0; j <= segments; ++j) {
    Pose q;
    for (size_t i = 0; i < q.size(); ++i) {
      q[i] = from[i] + (to[i] - from[i]) * static_cast<double>(j) / segments;
    }
    if (collision(scene, q, true)) return {"SELF_COLLISION", j + 1};
    if (collision(scene, q, false)) return {"WORLD_COLLISION", j + 1};
  }
  return {"SAMPLED_CLEAR_DIAGNOSTIC", segments + 1};
}

void box(planning_scene::PlanningScene& scene, const std::string& id, const Eigen::Vector3d& dimensions,
         const Eigen::Vector3d& center)
{
  auto pose = Eigen::Isometry3d::Identity();
  pose.translation() = center;
  scene.getWorldNonConst()->addToObject(id,
    std::make_shared<shapes::Box>(dimensions.x(), dimensions.y(), dimensions.z()), pose);
}

void expect(const std::string& label, const Result& result, const std::string& wanted)
{
  std::cout << label << ' ' << result.code << " samples=" << result.samples << '\n';
  if (result.code != wanted) throw std::runtime_error("Unexpected audit result: " + label);
}

Eigen::Vector3d gripper_fixture_point(const planning_scene::PlanningScene& scene, const Pose& home)
{
  const auto state = make_state(scene, home);
  const auto* tip = scene.getRobotModel()->getLinkModel("gripper_link");
  const auto pose = state.getCollisionBodyTransform(tip, 0);
  const auto* mesh = dynamic_cast<const shapes::Mesh*>(tip->getShapes().front().get());
  if (!mesh || !mesh->vertex_count) throw std::runtime_error("Missing gripper mesh vertices");
  return pose * Eigen::Vector3d(mesh->vertices[0], mesh->vertices[1], mesh->vertices[2]);
}

void review_fixture_path(planning_scene::PlanningScene& scene, const std::string& world)
{
  const Pose home{0, 0, 1.5708, 0, 0, 0.2};
  if (world == "table") {
    box(scene, "table", {1.2, 1.2, .04}, {0, 0, -.04});
  } else if (world == "center-obstacle") {
    box(scene, "obstacle", {.018, .018, .018}, gripper_fixture_point(scene, home));
  } else {
    throw std::runtime_error("Unknown diagnostic scene");
  }
  size_t count = 0;
  if (!(std::cin >> count) || count < 2 || count > 100) throw std::runtime_error("Bad path size");
  std::vector<Pose> points(count);
  std::vector<double> durations(count - 1);
  for (auto& point : points) {
    for (double& value : point) {
      if (!(std::cin >> value)) throw std::runtime_error("Malformed path waypoint");
    }
  }
  for (double& duration : durations) {
    if (!(std::cin >> duration)) throw std::runtime_error("Malformed path timing");
  }
  std::string trailing;
  if (std::cin >> trailing) throw std::runtime_error("Unexpected trailing path data");
  size_t samples = 0;
  for (size_t segment = 0; segment + 1 < count; ++segment) {
    const auto result = audit(scene, points[segment], points[segment + 1], durations[segment]);
    samples += result.samples;
    if (result.code != "SAMPLED_CLEAR_DIAGNOSTIC") {
      std::cout << result.code << ' ' << samples << ' ' << segment << '\n';
      return;
    }
  }
  std::cout << "SAMPLED_CLEAR_DIAGNOSTIC " << samples << ' ' << count - 1 << '\n';
}

int main(int argc, char** argv)
{
  try {
    if (argc != 3 && argc != 4) throw std::runtime_error("Usage: audit URDF SRDF [fixture]");
    const auto urdf = urdf::parseURDF(read(argv[1]));
    auto srdf = std::make_shared<srdf::Model>();
    if (!urdf || !srdf->initString(*urdf, read(argv[2]))) throw std::runtime_error("Invalid descriptions");
    planning_scene::PlanningScene scene(urdf, srdf);
    size_t geometry_links = 0;
    for (const auto* link : scene.getRobotModel()->getLinkModels()) {
      if (!link->getShapes().empty()) ++geometry_links;
    }
    if (geometry_links < 7 || scene.getRobotModel()->getLinkModel("gripper_link")->getShapes().empty()) {
      throw std::runtime_error("Missing collision meshes");
    }
    if (argc == 4) {
      review_fixture_path(scene, argv[3]);
      return 0;
    }
    std::cout << "collision_geometry_links=" << geometry_links << " sample_rad=" << sample_rad << '\n';

    const Pose home{0, 0, 1.5708, 0, 0, 0.2};
    Pose near = home;
    near[0] = .04;
    box(scene, "table", {1.2, 1.2, .04}, {0, 0, -.04});
    expect("small_path_over_table", audit(scene, home, near, 1), "SAMPLED_CLEAR_DIAGNOSTIC");
    expect("too_fast", audit(scene, home, near, .1), "VELOCITY_LIMIT");
    Pose bad = home;
    bad[2] = 3.25;
    expect("position_outside", audit(scene, home, bad, 1), "JOINT_LIMIT");

    const auto middle = gripper_fixture_point(scene, home);
    box(scene, "table", {1.2, 1.2, .04}, {0, 0, middle.z()});
    expect("raised_table_hits_gripper", audit(scene, home, home, 1), "WORLD_COLLISION");
    scene.getWorldNonConst()->removeObject("table");

    Pose left = home, right = home;
    left[0] = -.5;
    right[0] = .5;
    box(scene, "obstacle", {.018, .018, .018}, middle);
    if (collision(scene, left, false) || collision(scene, right, false)) {
      throw std::runtime_error("World fixture endpoints unexpectedly collide");
    }
    expect("clear_endpoints_obstacle_inside", audit(scene, left, right, 12), "WORLD_COLLISION");
    scene.getWorldNonConst()->removeObject("obstacle");

    std::mt19937 rng(2002);
    Pose folded;
    bool found = false;
    for (size_t j = 0; j < 300 && !found; ++j) {
      for (size_t i = 0; i < names.size(); ++i) {
        const auto& bound = scene.getRobotModel()->getVariableBounds(names[i]);
        const auto fraction = static_cast<double>(rng()) / std::mt19937::max();
        folded[i] = bound.min_position_ + fraction * (bound.max_position_ - bound.min_position_);
      }
      found = collision(scene, folded, true);
    }
    if (!found) throw std::runtime_error("No deterministic self-collision fixture found");
    std::cout << "self_fixture=";
    for (double value : folded) std::cout << ' ' << value;
    std::cout << '\n';
    expect("folded_self_collision", audit(scene, folded, folded, 1), "SELF_COLLISION");
    std::cout << "controller_commands=0\n";
  } catch (const std::exception& error) {
    std::cerr << error.what() << '\n';
    return 1;
  }
}
