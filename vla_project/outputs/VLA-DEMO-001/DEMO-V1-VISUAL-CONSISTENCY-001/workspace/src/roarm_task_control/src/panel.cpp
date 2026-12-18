#include <map>
#include <rviz_common/panel.hpp>
#include <rviz_common/display_context.hpp>
#include <rviz_common/ros_integration/ros_node_abstraction_iface.hpp>
#include <pluginlib/class_list_macros.hpp>
#include <rclcpp/rclcpp.hpp>
#include <std_msgs/msg/string.hpp>
#include <sensor_msgs/msg/image.hpp>
#include <std_srvs/srv/trigger.hpp>
#include <roarm_task_control/srv/task_command.hpp>

#include <QLabel>
#include <QImage>
#include <QPixmap>
#include <QHBoxLayout>
#include <QLineEdit>
#include <QRegularExpression>
#include <QComboBox>
#include <QSignalBlocker>
#include <QJsonDocument>
#include <QJsonArray>
#include <QJsonObject>
#include <QDockWidget>
#include <QAbstractButton>
#include <QMainWindow>
#include <QPlainTextEdit>
#include <QScrollBar>
#include <QPushButton>
#include <QTimer>
#include <QVBoxLayout>
#include <array>
#include <mutex>
#include <sstream>

namespace roarm_ui {
using Command = roarm_task_control::srv::TaskCommand;
class Panel : public rviz_common::Panel {
 public:
  explicit Panel(QWidget* parent = nullptr) : rviz_common::Panel(parent) {
    auto* layout = new QVBoxLayout(this);
    layout->addWidget(new QLabel("Experiment", this));
    experiment_ = new QComboBox(this);
    experiment_->addItems({"EXP-001 - Vision Pick and Place", "EXP-002 - Automatic Sorting",
                           "EXP-003 - Obstacle Avoidance"});
    experiment_->setCurrentIndex(-1);
    experiment_->setEnabled(false);
    layout->addWidget(experiment_);
    connect(experiment_, QOverload<int>::of(&QComboBox::activated), this, [this](int index) {
      if (index < 0 || index == verified_experiment_) return;
      const QSignalBlocker blocked(experiment_);
      experiment_->setCurrentIndex(verified_experiment_);
      if (auto& client = experiment_clients_[index]; client && client->service_is_ready()) {
        experiment_->setEnabled(false);
        client->async_send_request(std::make_shared<std_srvs::srv::Trigger::Request>());
      }
    });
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
    for (const auto* name : target_names_) target_->addItem(name);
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
    auto* images = new QHBoxLayout;
    for (std::size_t i = 0; i < previews_.size(); ++i) {
      auto* column = new QVBoxLayout;
      column->addWidget(new QLabel(i == 0 ? "RGB Image" : "Detection Image", this));
      previews_[i] = new QLabel("Waiting for image", this);
      previews_[i]->setMinimumSize(114, 85);
      previews_[i]->setAlignment(Qt::AlignCenter);
      column->addWidget(previews_[i]);
      images->addLayout(column);
    }
    layout->addLayout(images);
    layout->addWidget(new QLabel("Task Command", this));
    command_ = new QLineEdit(this);
    command_->setMaxLength(160);
    command_->setEnabled(false);
    layout->addWidget(command_);
    connect(command_, &QLineEdit::textEdited, this, [this] {
      dirty_ = true;
      buttons_[2]->setEnabled(false);
    });
    for (std::size_t i = 0; i < command_buttons_.size(); ++i) {
      command_buttons_[i] = new QPushButton(i == 0 ? "Detect && Localize" : i == 1 ? "Parse Command" : "Prepare Task", this);
      command_buttons_[i]->setEnabled(false);
      layout->addWidget(command_buttons_[i]);
      connect(command_buttons_[i], &QPushButton::clicked, this,
          [this, i] { sendCommand(i == 0 ? "detect" : i == 1 ? "parse" : "prepare"); });
    }
    for (std::size_t i = 0; i < buttons_.size(); ++i) {
      buttons_[i] = new QPushButton(labels_[i], this);
      buttons_[i]->setEnabled(false);
      layout->addWidget(buttons_[i]);
      connect(buttons_[i], &QPushButton::clicked, this, [this, i] {
        if (i == 2) {
          if (!dirty_) sendCommand("start");
          return;
        }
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
    command_client_ = node->create_client<Command>("/roarm_task/task_command");
    for (std::size_t i=0; i<target_clients_.size(); ++i)
      target_clients_[i] = node->create_client<std_srvs::srv::Trigger>("/roarm_task/select_" + std::to_string(i));
    scene_clients_[0] = node->create_client<std_srvs::srv::Trigger>("/roarm_task/scene_01");
    scene_clients_[1] = node->create_client<std_srvs::srv::Trigger>("/roarm_task/scene_02");
    scene_clients_[2] = node->create_client<std_srvs::srv::Trigger>("/roarm_task/scene_03");
    for (std::size_t i=0; i<experiment_clients_.size(); ++i)
      experiment_clients_[i] = node->create_client<std_srvs::srv::Trigger>("/roarm_task/exp_" + std::to_string(i+1));
    auto inbox = inbox_;
    const std::array<const char*,2> topics{"/roarm_vision/camera/image_raw","/roarm_vision/annotated"};
    for (std::size_t i=0; i<topics.size(); ++i) {
      images_[i] = node->create_subscription<sensor_msgs::msg::Image>(
          topics[i], rclcpp::SensorDataQoS().keep_last(2),
          [inbox,i](const sensor_msgs::msg::Image& image) {
            if ((image.encoding != "rgb8" && image.encoding != "bgr8") ||
                image.width == 0 || image.height == 0 || image.width > 4096 || image.height > 4096 ||
                image.step < image.width*3 || image.data.size() != image.step*image.height) return;
            QImage buffer(image.data.data(), image.width, image.height, image.step, QImage::Format_RGB888);
            std::lock_guard<std::mutex> lock(inbox->mutex);
            const int64_t stamp = int64_t(image.header.stamp.sec)*1000000000 + image.header.stamp.nanosec;
            auto& queue = inbox->frames[i];
            queue[stamp] = {image.header.frame_id, image.encoding == "bgr8" ? buffer.rgbSwapped() : buffer.copy()};
            while (queue.size() > 12) queue.erase(queue.begin());
          });
    }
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
    std::array<std::map<int64_t,std::pair<std::string,QImage>>,2> frames;
    bool command_pending = false;
    bool command_done = false;
    bool command_accepted = false;
    std::string command_response;
    std::chrono::steady_clock::time_point received{};
  };
  void sendCommand(const std::string& operation) {
    if (!command_client_ || !command_client_->service_is_ready()) return;
    const auto text = command_->text();
    auto input = std::make_shared<Command::Request>();
    input->operation = operation;
    input->scene_version = version_;
    input->authorization = authorization_;
    input->text = text.toStdString();
    auto inbox = inbox_;
    {
      std::lock_guard<std::mutex> lock(inbox->mutex);
      if (inbox->command_pending || inbox->command_done) return;
      inbox->command_pending = true;
    }
    sent_text_ = text;
    sent_operation_ = operation;
    buttons_[2]->setEnabled(false);
    command_client_->async_send_request(input, [inbox](rclcpp::Client<Command>::SharedFuture future) {
      const auto response = future.get();
      std::lock_guard<std::mutex> lock(inbox->mutex);
      inbox->command_response = response->status;
      inbox->command_accepted = response->accepted;
      inbox->command_done = true;
      inbox->command_pending = false;
    });
  }

  void refresh() {
    std::string value;
    bool pending;
    {
      std::lock_guard<std::mutex> lock(inbox_->mutex);
      if (inbox_->command_done) {
        inbox_->command_done = false;
        reply_ = QString::fromStdString(inbox_->command_response);
        if (sent_operation_ != "start" && command_->text() == sent_text_) {
          dirty_ = false;
          // 在状态消息确认服务端文本前，保留当前输入。
          awaiting_echo_ = inbox_->command_accepted;
        }
      }
      pending = inbox_->command_pending;
    }
    {
      std::lock_guard<std::mutex> lock(inbox_->mutex);
      if (std::chrono::steady_clock::now() - inbox_->received < std::chrono::seconds(3))
        value = inbox_->text;
    }
    std::istringstream lines(value);
    std::string state;
    std::getline(lines, state);
    QString text = value.empty() ? "Task manager unavailable" : QString::fromStdString(value);
    // 一次刷新只展示同一帧的两个版本，并屏蔽上一个布局的缓存。
    static const QRegularExpression epoch_pattern("\nImage Epoch: (\\d+)");
    const auto epoch = epoch_pattern.match(text);
    const auto watermark = epoch.captured(1).toLongLong();
    if (epoch.hasMatch()) text.remove(epoch.capturedStart(), epoch.capturedLength());
    std::array<QImage,2> pair;
    if (epoch.hasMatch() && state != "SWITCHING" && state != "RESETTING") {
      std::lock_guard<std::mutex> lock(inbox_->mutex);
      const auto now = rclcpp::Clock(RCL_SYSTEM_TIME).now().nanoseconds();
      const auto& raw = inbox_->frames[0];
      const auto& annotated = inbox_->frames[1];
      for (auto frame=raw.rbegin(); frame!=raw.rend(); ++frame) {
        if (frame->first <= watermark || now-frame->first > 450000000) break;
        const auto peer = annotated.find(frame->first);
        if (frame->first <= now && peer != annotated.end() && peer->second.first == frame->second.first &&
            peer->second.second.size() == frame->second.second.size()) {
          pair = {frame->second.second, peer->second.second};
          break;
        }
      }
    }
    for (std::size_t i=0; i<previews_.size(); ++i) {
      if (!pair[i].isNull())
        previews_[i]->setPixmap(QPixmap::fromImage(pair[i]).scaled(126, 85, Qt::KeepAspectRatio));
      else
        previews_[i]->setText("Waiting for paired frame");
    }
    static const QRegularExpression version_pattern("\nScene Version: (\\d+)");
    static const QRegularExpression command_pattern("\nCommand Data: ([^\n]*)");
    version_ = version_pattern.match(text).captured(1).toULongLong();
    static const QRegularExpression auth_pattern("\nAuthorization: (\\d+)");
    const auto auth = auth_pattern.match(text);
    authorization_ = auth.captured(1).toULongLong();
    if (auth.hasMatch()) text.remove(auth.capturedStart(), auth.capturedLength());
    const auto command_match = command_pattern.match(text);
    const auto backend_text = QString::fromUtf8(QByteArray::fromBase64(command_match.captured(1).toLatin1()));
    if (backend_text == sent_text_) awaiting_echo_ = false;
    if (!dirty_ && !pending && !awaiting_echo_ && command_match.hasMatch())
      command_->setText(backend_text);
    if (command_match.hasMatch()) text.remove(command_match.capturedStart(), command_match.capturedLength());
    const bool editable = state == "READY" || state == "PLANNED" || state == "SAFE" || state == "COMPLETED";
    const bool command_ready = command_client_ && command_client_->service_is_ready();
    command_->setEnabled(editable && command_ready);
    if (dirty_ && !pending && editable && command_ready) sendCommand("edit");
    for (auto* button : command_buttons_) button->setEnabled(editable && command_ready && !pending && !dirty_);
    verified_target_ = -1;
    for (std::size_t i=0; i<target_names_.size(); ++i)
      if (value.find(std::string("\nSelected Target: ") + target_names_[i] + "\n") != std::string::npos)
        verified_target_ = i;
    {
      const QSignalBlocker blocked(target_);
      target_->setCurrentIndex(verified_target_);
    }
    static const QRegularExpression experiment_pattern("\nExperiment: ([123])");
    verified_experiment_ = experiment_pattern.match(text).captured(1).toInt()-1;
    {
      const QSignalBlocker blocked(experiment_);
      experiment_->setCurrentIndex(verified_experiment_);
    }
    experiment_->setEnabled(editable && verified_experiment_ >= 0 && !pending);
    verified_scene_ = value.find("\nScene: Scene 01\n") != std::string::npos ? 0 :
                      value.find("\nScene: Scene 02\n") != std::string::npos ? 1 : -1;
    if (verified_experiment_ == 2)
      for (int i=0; i<3; ++i)
        if (value.find(std::string("\nScene: Scene ") + char('A'+i) + "\n") != std::string::npos)
          verified_scene_ = i;
    {
      const QSignalBlocker blocked(scene_);
      const QStringList names = verified_experiment_ == 2 ? QStringList{"Scene A", "Scene B", "Scene C"}
                                                         : QStringList{"Scene 01", "Scene 02"};
      if (scene_->count() != names.size()) {
        scene_->clear();
        scene_->addItems(names);
      }
      scene_->setCurrentIndex(verified_scene_);
    }
    scene_->setEnabled(editable && verified_scene_ >= 0 &&
        scene_clients_[0] && scene_clients_[1] &&
        scene_clients_[0]->service_is_ready() && scene_clients_[1]->service_is_ready());
    target_->setEnabled(verified_experiment_ != 1 && (state == "READY" || state == "COMPLETED") && verified_target_ >= 0 &&
        std::all_of(target_clients_.begin(), target_clients_.end(),
            [](const auto& client){ return client && client->service_is_ready(); }));
    const auto mask = [state, this](std::size_t i) {
      if (i == 0) return verified_experiment_ != 1 && (state == "READY" || state == "PLANNED" || state == "SAFE");
      if (i == 1) return state == "PLANNED";
      if (i == 2) return state == "SAFE";
      if (i == 3) return state == "EXECUTING" || state == "PLANNING" || state == "CHECKING" || state == "PREPARING";
      return state == "COMPLETED" || state == "STOPPED" || state == "ERROR" ||
             state == "READY" || state == "PLANNED" || state == "SAFE";
    };
    for (std::size_t i = 0; i < buttons_.size(); ++i)
      buttons_[i]->setEnabled(mask(i) && (i == 2 ? command_ready && !dirty_ && !pending && !awaiting_echo_ :
                                                      clients_[i] && clients_[i]->service_is_ready()));
    for (auto* button : window()->findChildren<QAbstractButton*>()) {
      const auto label = QString(button->text()).remove('&').simplified();
      if (label == "Exec" || label == "Execute" || label == "Plan Execute")
        button->setEnabled(false);
    }
    if (!reply_.isEmpty()) text += "\nCommand Request: " + reply_;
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
    const auto vision = text.indexOf("\nVision Status:");
    const auto current = text.indexOf("\nCurrent Stage:", vision);
    const auto geometry = text.indexOf("\nGeometry:");
    if (geometry >= 0 && vision > geometry && current > vision) {
      const auto line = text.mid(vision, current-vision);
      text.remove(vision, current-vision);
      text.insert(geometry, line);
    }
    // 将实时阶段置于进度区上端。保留详情的滚动位置，避免新视觉帧把视图拉回开头。
    const auto stage_line = QRegularExpression("\nCurrent Stage: [^\n]*").match(text);
    if (stage_line.hasMatch()) {
      const auto line = stage_line.captured();
      text.remove(stage_line.capturedStart(), stage_line.capturedLength());
      const auto scene_line = text.indexOf("\nScene:");
      if (scene_line >= 0) text.insert(scene_line, line);
      else text += line;
    }
    text.remove(QRegularExpression("\n(?:Task Status|Non-target Object|Geometry|Grasp Frame): [^\n]*"));
    if (status_->toPlainText() != text) {
      auto* scroll = status_->verticalScrollBar();
      const auto previous = scroll->value();
      status_->setPlainText(text);
      scroll->setValue(previous);
    }
  }
  std::shared_ptr<Inbox> inbox_ = std::make_shared<Inbox>();
  const std::array<const char*, 5> labels_{"Plan Task", "Check Safety", "Start Task", "Stop Task", "Reset Scene"};
  const std::array<const char*, 5> routes_{"plan", "check", "start", "stop", "reset"};
  std::array<QPushButton*, 5> buttons_{};
  std::array<rclcpp::Client<std_srvs::srv::Trigger>::SharedPtr, 5> clients_{};
  rclcpp::Subscription<std_msgs::msg::String>::SharedPtr subscription_;
  QComboBox* experiment_ = nullptr;
  int verified_experiment_ = -1;
  std::array<rclcpp::Client<std_srvs::srv::Trigger>::SharedPtr, 3> experiment_clients_{};
  QComboBox* scene_ = nullptr;
  int verified_scene_ = -1;
  std::array<rclcpp::Client<std_srvs::srv::Trigger>::SharedPtr, 3> scene_clients_{};
  QComboBox* target_ = nullptr;
  int verified_target_ = -1;
  const std::array<const char*,4> target_names_{"Red Cylinder","Blue Sphere","Blue Cylinder","Red Sphere"};
  std::array<rclcpp::Client<std_srvs::srv::Trigger>::SharedPtr, 4> target_clients_{};
  QLineEdit* command_ = nullptr;
  std::array<QPushButton*, 3> command_buttons_{};
  std::array<QLabel*,2> previews_{};
  std::array<rclcpp::Subscription<sensor_msgs::msg::Image>::SharedPtr,2> images_;
  rclcpp::Client<Command>::SharedPtr command_client_;
  uint64_t version_ = 0, authorization_ = 0;
  bool dirty_ = false;
  bool awaiting_echo_ = false;
  QString sent_text_, reply_;
  std::string sent_operation_;
  QPlainTextEdit* status_ = nullptr;
};
}
PLUGINLIB_EXPORT_CLASS(roarm_ui::Panel, rviz_common::Panel)
