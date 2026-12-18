#include <gazebo/common/Events.hh>
#include <gazebo/gazebo.hh>
#include <gazebo/physics/physics.hh>

namespace gazebo {
class RollingPulse : public WorldPlugin {
 public:
  void Load(physics::WorldPtr world, sdf::ElementPtr) override {
    tick_ = event::Events::ConnectWorldUpdateBegin([world](const common::UpdateInfo &info) {
      const auto t = info.simTime.Double();
      if (t < 1.4 || t >= 1.45) return;
      const auto ball = world->ModelByName("ball_left");
      if (ball) ball->GetLink("sphere")->AddForce({0.03, 0, 0});
    });
  }

 private:
  event::ConnectionPtr tick_;
};
GZ_REGISTER_WORLD_PLUGIN(RollingPulse)
}
