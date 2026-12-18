#include <rviz_common/panel.hpp>
#include <rviz_common/display_context.hpp>
#include <rviz_common/ros_integration/ros_node_abstraction_iface.hpp>
#include <pluginlib/class_list_macros.hpp>
#include <rclcpp/rclcpp.hpp>
#include <std_msgs/msg/string.hpp>
#include <std_srvs/srv/trigger.hpp>

#include <QLabel>
#include <QComboBox>
#include <QSignalBlocker>
#include <QJsonDocument>
#include <QJsonArray>
#include <QJsonObject>
#include <QDockWidget>
#include <QAbstractButton>
#include <QMainWindow>
#include <QPlainTextEdit>
#include <QPushButton>
#include <QTimer>
#include <QVBoxLayout>
#include <array>
#include <mutex>
#include <sstream>

namespace roarm_ui {
class Panel : public rviz_common::Panel {
 public:
  explicit Panel(QWidget* parent = nullptr) : rviz_common::Panel(parent) {
    auto* layout = new QVBoxLayout(this);
    layout->addWidget(new QLabel("Scene", this));
    scene_ = new QComboBox(this);
    scene_->addItems({"Scene 01", "Scene 02"});
    scene_->setCurrentIndex(-1);
    scene_->setEnabled(false);
    layout->addWidget(scene_);
    connect(scene_, QOverload<int>::of(&QComboBox::activated), this, [this](int index) {
      if (index < 0 || index == verified_scene_) return;
      const QSignalBlocker blocked(scene_);
      scene_->setCurrentIndex(verified_scene_);
      auto& client = scene_clients_[index];
      if (client && client->service_is_ready()) {
        scene_->setEnabled(false);
        client->async_send_request(std::make_shared<std_srvs::srv::Trigger::Request>());
      }
    });
    layout->addWidget(new QLabel("Target Object", this));
    target_ = new QComboBox(this);
    target_->addItems({"Red Cylinder", "Blue Sphere"});
    target_->setCurrentIndex(-1);
    target_->setEnabled(false);
    layout->addWidget(target_);
    connect(target_, QOverload<int>::of(&QComboBox::activated), this, [this](int index) {
      if (index < 0 || index == verified_target_) return;
      {
        const QSignalBlocker blocked(target_);
        target_->setCurrentIndex(verified_target_);
      }
      auto& client = target_clients_[index];
      if (client && client->service_is_ready()) {
        target_->setEnabled(false);
        client->async_send_request(std::make_shared<std_srvs::srv::Trigger::Request>());
      }
    });
    for (std::size_t i = 0; i < buttons_.size(); ++i) {
      buttons_[i] = new QPushButton(labels_[i], this);
      buttons_[i]->setEnabled(false);
      layout->addWidget(buttons_[i]);
      connect(buttons_[i], &QPushButton::clicked, this, [this, i] {
        auto& client = clients_[i];
        if (client && client->service_is_ready()) {
          buttons_[i]->setEnabled(false);
          client->async_send_request(std::make_shared<std_srvs::srv::Trigger::Request>());
        }
      });
    }
    status_ = new QPlainTextEdit(this);
    status_->setReadOnly(true);
    status_->setPlainText("Waiting for task manager");
    layout->addWidget(status_);
    auto* timer = new QTimer(this);
    connect(timer, &QTimer::timeout, this, [this] { refresh(); });
    timer->start(100);
  }

  void onInitialize() override {
    // Keep both built-in planning docks visible on the left.
    QTimer::singleShot(300, this, [this] {
      QWidget* parent = parentWidget();
      while (parent && !qobject_cast<QDockWidget*>(parent)) parent = parent->parentWidget();
      auto* dock = qobject_cast<QDockWidget*>(parent);
      auto* window = dock ? qobject_cast<QMainWindow*>(dock->window()) : nullptr;
      if (window) {
        window->addDockWidget(Qt::RightDockWidgetArea, dock);
        window->resizeDocks({dock}, {320}, Qt::Horizontal);
        window->resizeDocks({dock}, {400}, Qt::Vertical);
      }
    });
    auto node = getDisplayContext()->getRosNodeAbstraction().lock()->get_raw_node();
    for (std::size_t i = 0; i < clients_.size(); ++i)
      clients_[i] = node->create_client<std_srvs::srv::Trigger>("/roarm_task/" + std::string(routes_[i]));
    target_clients_[0] = node->create_client<std_srvs::srv::Trigger>("/roarm_task/select_cylinder");
    target_clients_[1] = node->create_client<std_srvs::srv::Trigger>("/roarm_task/select_sphere");
    scene_clients_[0] = node->create_client<std_srvs::srv::Trigger>("/roarm_task/scene_01");
    scene_clients_[1] = node->create_client<std_srvs::srv::Trigger>("/roarm_task/scene_02");
    auto inbox = inbox_;
    subscription_ = node->create_subscription<std_msgs::msg::String>(
        "/roarm_task/state", rclcpp::QoS(1).transient_local(),
        [inbox](const std_msgs::msg::String& message) {
          std::lock_guard<std::mutex> lock(inbox->mutex);
          inbox->text = message.data;
          inbox->received = std::chrono::steady_clock::now();
        });
  }

 private:
  struct Inbox {
    std::mutex mutex;
    std::string text;
    std::chrono::steady_clock::time_point received{};
  };
  void refresh() {
    std::string value;
    {
      std::lock_guard<std::mutex> lock(inbox_->mutex);
      if (std::chrono::steady_clock::now() - inbox_->received < std::chrono::seconds(3))
        value = inbox_->text;
    }
    std::istringstream lines(value);
    std::string state;
    std::getline(lines, state);
    verified_target_ = value.find("\nSelected Target: Red Cylinder\n") != std::string::npos ? 0 :
                       value.find("\nSelected Target: Blue Sphere\n") != std::string::npos ? 1 : -1;
    {
      const QSignalBlocker blocked(target_);
      target_->setCurrentIndex(verified_target_);
    }
    verified_scene_ = value.find("\nScene: Scene 01\n") != std::string::npos ? 0 :
                      value.find("\nScene: Scene 02\n") != std::string::npos ? 1 : -1;
    {
      const QSignalBlocker blocked(scene_);
      scene_->setCurrentIndex(verified_scene_);
    }
    scene_->setEnabled(state == "READY" && verified_scene_ >= 0 &&
        scene_clients_[0] && scene_clients_[1] &&
        scene_clients_[0]->service_is_ready() && scene_clients_[1]->service_is_ready());
    target_->setEnabled((state == "READY" || state == "COMPLETED") && verified_target_ >= 0 &&
        target_clients_[0] && target_clients_[1] &&
        target_clients_[0]->service_is_ready() && target_clients_[1]->service_is_ready());
    const auto mask = [state](std::size_t i) {
      if (i == 0) return state == "READY" || state == "PLANNED" || state == "SAFE";
      if (i == 1) return state == "PLANNED";
      if (i == 2) return state == "SAFE";
      if (i == 3) return state == "EXECUTING";
      return state == "COMPLETED" || state == "STOPPED" || state == "ERROR" ||
             state == "READY" || state == "PLANNED" || state == "SAFE";
    };
    for (std::size_t i = 0; i < buttons_.size(); ++i)
      buttons_[i]->setEnabled(mask(i) && clients_[i] && clients_[i]->service_is_ready());
    for (auto* button : window()->findChildren<QAbstractButton*>()) {
      const auto label = QString(button->text()).remove('&').simplified();
      if (label == "Exec" || label == "Execute" || label == "Plan Execute")
        button->setEnabled(false);
    }
    QString text = value.empty() ? "Task manager unavailable" : QString::fromStdString(value);
    const auto json_start = text.indexOf("{\n");
    const auto json_end = text.indexOf("\nController Status:", json_start);
    if (json_start >= 0 && json_end > json_start) {
      const auto data = QJsonDocument::fromJson(text.mid(json_start, json_end-json_start).toUtf8()).object();
      if (!data.isEmpty()) {
        auto dz = [&data](const QString& key) {
          return 1000.0*data[key].toObject()["delta"].toArray().at(2).toDouble();
        };
        text.replace(json_start, json_end-json_start,
            QString("Lift Distance: %1 mm\nRetreat Distance: %2 mm\nHome Status: %3")
                .arg(dz("lift"), 0, 'f', 3).arg(dz("retreat"), 0, 'f', 3)
                .arg(data["home_ok"].toBool() ? "home" : "unverified"));
      }
    }
    if (status_->toPlainText() != text) status_->setPlainText(text);
  }
  std::shared_ptr<Inbox> inbox_ = std::make_shared<Inbox>();
  const std::array<const char*, 5> labels_{"Plan Task", "Check Safety", "Start Task", "Stop Task", "Reset Scene"};
  const std::array<const char*, 5> routes_{"plan", "check", "start", "stop", "reset"};
  std::array<QPushButton*, 5> buttons_{};
  std::array<rclcpp::Client<std_srvs::srv::Trigger>::SharedPtr, 5> clients_{};
  rclcpp::Subscription<std_msgs::msg::String>::SharedPtr subscription_;
  QComboBox* scene_ = nullptr;
  int verified_scene_ = -1;
  std::array<rclcpp::Client<std_srvs::srv::Trigger>::SharedPtr, 2> scene_clients_{};
  QComboBox* target_ = nullptr;
  int verified_target_ = -1;
  std::array<rclcpp::Client<std_srvs::srv::Trigger>::SharedPtr, 2> target_clients_{};
  QPlainTextEdit* status_ = nullptr;
};
}
PLUGINLIB_EXPORT_CLASS(roarm_ui::Panel, rviz_common::Panel)
