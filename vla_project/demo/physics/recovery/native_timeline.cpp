#include <gazebo/common/Events.hh>
#include <gazebo/gazebo.hh>
#include <gazebo/physics/physics.hh>

#include <chrono>
#include <iomanip>
#include <iostream>

namespace gazebo {
class NativeTimeline : public WorldPlugin {
 public:
  void Load(physics::WorldPtr world, sdf::ElementPtr) override {
    world_ = world;
    contacts_ = world->Physics()->GetContactManager();
    contacts_->SetNeverDropContacts(true);
    tick_ = event::Events::ConnectWorldUpdateEnd([this]() { Observe(); });
  }

 private:
  void Observe() {
    const auto model = world_->ModelByName("roarm_m3");
    if (!model) return;
    const double time = world_->SimTime().Double();
    if (start_ < 0) {
      start_ = time;
      std::cout << "NATIVE_MODEL_VISIBLE " << time << std::endl;
    }
    if (time - start_ > 0.12 && time < next_) return;
    next_ = time + 0.01;
    const char *joints[] = {"base_link_to_link1", "link1_to_link2", "link2_to_link3",
        "link3_to_link4", "link4_to_link5", "link5_to_gripper_link"};
    std::cout << std::setprecision(12) << "NATIVE_SAMPLE " << time;
    for (auto name : joints) {
      const auto joint = model->GetJoint(name);
      if (joint) std::cout << ' ' << joint->Position(0) << ' ' << joint->GetVelocity(0);
    }
    const auto wall = std::chrono::system_clock::now().time_since_epoch();
    std::cout << " wall_ns=" << std::chrono::duration_cast<std::chrono::nanoseconds>(wall).count() << std::endl;
    if (time - start_ <= .12) {
      for (unsigned k = 0; k < contacts_->GetContactCount(); ++k) {
        const auto c = contacts_->GetContact(k);
        double depth = 0;
        for (unsigned j = 0; j < c->count; ++j) depth = std::max(depth, c->depths[j]);
        std::cout << "NATIVE_CONTACT " << time << ' ' << c->collision1->GetScopedName()
                  << ' ' << c->collision2->GetScopedName() << ' ' << depth << std::endl;
      }
    }
  }

  double start_ = -1;
  double next_ = 0;
  physics::WorldPtr world_;
  physics::ContactManager *contacts_ = nullptr;
  event::ConnectionPtr tick_;
};
GZ_REGISTER_WORLD_PLUGIN(NativeTimeline)
}
