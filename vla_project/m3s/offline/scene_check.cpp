#include <moveit/planning_scene/planning_scene.h>
#include <geometric_shapes/shapes.h>
#include <srdfdom/model.h>
#include <urdf_parser/urdf_parser.h>
#include <yaml-cpp/yaml.h>
#include <algorithm>
#include <cmath>
#include <fstream>
#include <iostream>
#include <iterator>
#include <iomanip>
#include <limits>
#include <sstream>
#include <stdexcept>
#include <vector>

static std::string read(const char* path)
{
  std::ifstream file(path);
  if (!file)
    throw std::runtime_error("cannot open model file");
  return {std::istreambuf_iterator<char>(file), std::istreambuf_iterator<char>()};
}

// 参数仅接受 MoveIt 模型顺序的六维弧度，不接入原厂反馈坐标。
static std::vector<double> read_pose(char** argv, int offset)
{
  std::vector<double> position;
  for (int i = offset; i < offset + 6; ++i)
  {
    size_t consumed = 0;
    const std::string token(argv[i]);
    const double value = std::stod(token, &consumed);
    if (consumed != token.size() || !std::isfinite(value))
      throw std::runtime_error("nonfinite or malformed joint position");
    position.push_back(value);
  }
  return position;
}

struct WorkspaceSample
{
  Eigen::Vector3d tcp;
  double highest_z;
  bool tcp_inside;
  bool height_inside;
};

struct WorkspaceEnvelope
{
  const moveit::core::LinkModel* tcp_link;
  Eigen::Vector3d lower;
  Eigen::Vector3d upper;
  double ceiling;

  WorkspaceEnvelope(const YAML::Node& config, const moveit::core::RobotModel& model)
    : tcp_link(model.getLinkModel(config["tcp_link"].as<std::string>())),
      ceiling(config["max_robot_mesh_z_m"].as<double>())
  {
    const auto min = config["tcp_min_m"].as<std::vector<double>>();
    const auto max = config["tcp_max_m"].as<std::vector<double>>();
    if (!tcp_link || min.size() != 3 || max.size() != 3 || !std::isfinite(ceiling))
      throw std::runtime_error("invalid candidate workspace envelope");
    lower = Eigen::Map<const Eigen::Vector3d>(min.data());
    upper = Eigen::Map<const Eigen::Vector3d>(max.data());
    if (!lower.allFinite() || !upper.allFinite() || (lower.array() >= upper.array()).any())
      throw std::runtime_error("invalid TCP bounds");
    for (const auto* link : model.getLinkModelsWithCollisionGeometry())
      for (const auto& shape : link->getShapes())
        if (shape->type != shapes::MESH || static_cast<const shapes::Mesh&>(*shape).vertex_count == 0)
          throw std::runtime_error("workspace height check requires nonempty collision meshes");
  }

  WorkspaceSample inspect(const moveit::core::RobotState& state) const
  {
    const Eigen::Vector3d tcp = state.getGlobalLinkTransform(tcp_link).translation();
    double highest = -std::numeric_limits<double>::infinity();
    for (const auto* link : state.getRobotModel()->getLinkModelsWithCollisionGeometry())
      for (std::size_t i = 0; i < link->getShapes().size(); ++i)
      {
        const auto& mesh = static_cast<const shapes::Mesh&>(*link->getShapes()[i]);
        const Eigen::Isometry3d& transform = state.getCollisionBodyTransform(link, i);
        const double x = transform.matrix()(2, 0);
        const double y = transform.matrix()(2, 1);
        const double z = transform.matrix()(2, 2);
        for (std::size_t v = 0; v < 3 * mesh.vertex_count; v += 3)
          highest = std::max(highest, x * mesh.vertices[v] + y * mesh.vertices[v + 1] +
                                      z * mesh.vertices[v + 2] + transform.translation().z());
      }
    if (!tcp.allFinite() || !std::isfinite(highest))
      throw std::runtime_error("nonfinite workspace geometry");
    return {tcp, highest, (tcp.array() >= lower.array()).all() && (tcp.array() <= upper.array()).all(),
            highest <= ceiling};
  }
};

int main(int argc, char** argv)
{
  try
  {
    const bool batch = argc == 5 && std::string(argv[4]) == "--audit-stdin";
    if (!batch && argc != 4 && argc != 10 && argc != 16)
      throw std::runtime_error("usage: scene_check URDF SRDF WORKSPACE [--audit-stdin | six start radians [six end radians]]");
    const auto urdf = urdf::parseURDF(read(argv[1]));
    auto srdf = std::make_shared<srdf::Model>();
    if (!urdf || !srdf->initString(*urdf, read(argv[2])))
      throw std::runtime_error("cannot parse URDF/SRDF");
    const auto workspace = YAML::LoadFile(argv[3]);
    if (const auto support = workspace["base_support"])
    {
      // 桌面和障碍保持 world 实测基准；只对齐固定安装高度，不改 ACM。
      auto mount = urdf->joints_.at("world_to_base_link");
      double roll, pitch, yaw;
      auto& origin = mount->parent_to_joint_origin_transform;
      origin.rotation.getRPY(roll, pitch, yaw);
      const double sole = support["mesh_support_plane_z_in_base_m"].as<double>();
      if (mount->type != urdf::Joint::FIXED || mount->parent_link_name != workspace["frame"].as<std::string>() ||
          mount->child_link_name != "base_link" || roll != 0.0 || pitch != 0.0 || !std::isfinite(sole))
        throw std::runtime_error("invalid base support reference");
      const auto surface = support["surface"].as<std::string>();
      size_t supports = 0;
      for (const auto& box : workspace["boxes"])
        if (box["id"].as<std::string>() == surface)
        {
          const double top = box["center_m"][2].as<double>() + 0.5 * box["size_m"][2].as<double>();
          if (!std::isfinite(top))
            throw std::runtime_error("invalid support top");
          origin.position.z = top - sole;
          ++supports;
        }
      if (supports != 1)
        throw std::runtime_error("base support must identify exactly one tabletop");
    }
    auto model = std::make_shared<moveit::core::RobotModel>(urdf, srdf);
    planning_scene::PlanningScene scene(model);
    if (model->getModelFrame() != workspace["frame"].as<std::string>() ||
        model->getVariableCount() != 6 || model->getLinkModelsWithCollisionGeometry().size() != 7)
      throw std::runtime_error("unexpected robot model frame or geometry");
    for (const auto& box : workspace["boxes"])
    {
      auto size = box["size_m"].as<std::vector<double>>();
      auto center = box["center_m"].as<std::vector<double>>();
      if (size.size() != 3 || center.size() != 3)
        throw std::runtime_error("invalid box");
      for (size_t axis = 0; axis < 3; ++axis)
        if (!std::isfinite(size[axis]) || size[axis] <= 0 || !std::isfinite(center[axis]))
          throw std::runtime_error("invalid box dimensions");
      Eigen::Isometry3d pose = Eigen::Isometry3d::Identity();
      pose.translation() = Eigen::Vector3d(center[0], center[1], center[2]);
      scene.getWorldNonConst()->addToObject(box["id"].as<std::string>(),
                                           std::make_shared<shapes::Box>(size[0], size[1], size[2]), pose);
    }
    auto state = scene.getCurrentState();
    const WorkspaceEnvelope envelope(workspace["candidate_envelope"], *model);
    if (batch)
    {
      // 诊断中额外复核 SRDF 标为 Never 的自碰撞对，保留相邻部件默认接触设置。
      auto strict_self = scene.getAllowedCollisionMatrix();
      for (const auto& pair : srdf->getDisabledCollisionPairs())
        if (pair.reason_ == "Never")
          strict_self.setEntry(pair.link1_, pair.link2_, false);
      collision_detection::CollisionRequest request;
      request.contacts = true;
      request.max_contacts = 256;
      request.max_contacts_per_pair = 4;
      std::string line;
      size_t index = 0;
      while (std::getline(std::cin, line))
      {
        std::istringstream row(line);
        std::vector<double> values(model->getVariableCount());
        for (auto& value : values)
          if (!(row >> value) || !std::isfinite(value))
            throw std::runtime_error("audit row requires six finite model angles");
        std::string extra;
        if (row >> extra)
          throw std::runtime_error("unexpected trailing audit column");
        // 越限状态也执行几何诊断，保留真实越限值并独立报告拒绝。
        state.setVariablePositions(values);
        state.update();
        std::cout << "sample\t" << index++ << '\t' << state.satisfiesBounds() << '\n';
        const auto spatial = envelope.inspect(state);
        std::cout << std::setprecision(16) << "workspace\t" << spatial.tcp.x() << '\t' << spatial.tcp.y()
                  << '\t' << spatial.tcp.z() << '\t' << spatial.highest_z << '\t' << spatial.tcp_inside
                  << '\t' << spatial.height_inside << '\n';
        collision_detection::CollisionResult actual;
        collision_detection::CollisionResult strict;
        scene.checkCollision(request, actual, state);
        scene.checkSelfCollision(request, strict, state, strict_self);
        for (const auto& result : {std::make_pair("scene", &actual), std::make_pair("strict_self", &strict)})
        {
          if (result.second->collision && result.second->contacts.empty())
            throw std::runtime_error("audit collision lacks contact pairs");
          for (const auto& entry : result.second->contacts)
            std::cout << "contact\t" << result.first << '\t' << entry.first.first << '\t'
                      << entry.first.second << '\n';
        }
      }
      if (!std::cin.eof() || index == 0)
        throw std::runtime_error("expected at least one audit row");
      return 0;
    }
    if (argc == 16)
    {
      const auto start = read_pose(argv, 4);
      const auto end = read_pose(argv, 10);
      for (const auto& endpoint : {start, end})
      {
        state.setVariablePositions(endpoint);
        if (!state.satisfiesBounds())
        {
          std::cout << "segment=REJECTED reason=joint_bounds\n";
          return 2;
        }
      }
      double max_delta = 0.0;
      for (size_t j = 0; j < start.size(); ++j)
        max_delta = std::max(max_delta, std::abs(end[j] - start[j]));
      // 离线按每关节最大 0.02 rad 步长插值检查，包含两个端点。
      const int steps = std::max(1, static_cast<int>(std::ceil(max_delta / .02)));
      std::vector<double> point(start.size());
      for (int i = 0; i <= steps; ++i)
      {
        for (size_t j = 0; j < start.size(); ++j)
          point[j] = start[j] + (end[j] - start[j]) * (static_cast<double>(i) / steps);
        state.setVariablePositions(point);
        state.update();
        const auto spatial = envelope.inspect(state);
        if (!spatial.tcp_inside || !spatial.height_inside)
        {
          std::cout << "segment=REJECTED reason=workspace_boundary sample=" << i << " of " << steps + 1 << '\n';
          return 2;
        }
        collision_detection::CollisionRequest request;
        collision_detection::CollisionResult result;
        scene.checkCollision(request, result, state);
        if (result.collision)
        {
          std::cout << "segment=REJECTED reason=collision sample=" << i
                    << " of " << steps + 1 << '\n';
          return 2;
        }
      }
      std::cout << "segment=OFFLINE_CLEAR samples=" << steps + 1 << '\n';
      return 0;
    }
    if (argc == 10)
      state.setVariablePositions(read_pose(argv, 4));
    state.update();
    const bool in_bounds = state.satisfiesBounds();
    collision_detection::CollisionRequest request;
    request.contacts = true;
    request.max_contacts = 100;
    collision_detection::CollisionResult actual;
    scene.checkCollision(request, actual, state);
    std::cout << "frame=" << model->getModelFrame() << " links_with_geometry="
              << model->getLinkModelsWithCollisionGeometry().size() << " scene_objects="
              << scene.getWorld()->size() << " in_bounds=" << in_bounds
              << " collision=" << actual.collision << '\n';
    for (const auto& entry : actual.contacts)
      std::cout << "contact " << entry.first.first << " " << entry.first.second << '\n';
    if (argc == 10)
    {
      const auto spatial = envelope.inspect(state);
      std::cout << "tcp_inside=" << spatial.tcp_inside << " all_link_height_inside=" << spatial.height_inside
                << " highest_z_m=" << spatial.highest_z << '\n';
      return in_bounds && spatial.tcp_inside && spatial.height_inside && !actual.collision ? 0 : 2;
    }

    // 测试障碍贴到活动连杆，验证请求确实覆盖非末端的几何。
    scene.getWorldNonConst()->addToObject("offline_test_link2",
        std::make_shared<shapes::Box>(.30, .30, .30), state.getGlobalLinkTransform("link2"));
    collision_detection::CollisionResult blocked;
    scene.checkCollision(request, blocked, state);
    bool link2_contact = false;
    for (const auto& entry : blocked.contacts)
      link2_contact |= (entry.first.first == "link2" && entry.first.second == "offline_test_link2") ||
                       (entry.first.second == "link2" && entry.first.first == "offline_test_link2");
    std::cout << "injected_link2_contact=" << link2_contact << '\n';
    return in_bounds && link2_contact ? 0 : 3;
  }
  catch (const std::exception& error)
  {
    std::cerr << error.what() << '\n';
    return 1;
  }
}
