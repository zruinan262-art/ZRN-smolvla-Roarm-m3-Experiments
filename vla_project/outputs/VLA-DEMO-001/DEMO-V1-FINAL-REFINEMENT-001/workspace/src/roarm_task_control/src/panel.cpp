#include <map>
#include <rviz_common/panel.hpp>
#include <rviz_common/display_context.hpp>
#include <rviz_common/ros_integration/ros_node_abstraction_iface.hpp>
#include <pluginlib/class_list_macros.hpp>
#include <rclcpp/rclcpp.hpp>
#include <std_msgs/msg/string.hpp>
#include <sensor_msgs/msg/compressed_image.hpp>
#include <std_srvs/srv/trigger.hpp>
#include <roarm_task_control/srv/task_command.hpp>

#include <QLabel>
#include <QBuffer>
#include <QImage>
#include <QImageReader>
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
#include <QHeaderView>
#include <QFormLayout>
#include <QHelpEvent>
#include <QPainter>
#include <QPointer>
#include <QSplitter>
#include <QStyle>
#include <QToolTip>
#include <QTreeView>
#include <QScreen>
#include <QPlainTextEdit>
#include <QScrollBar>
#include <QScrollArea>
#include <QPushButton>
#include <QTimer>
#include <QVBoxLayout>
#include <array>
#include <mutex>
#include <sstream>

namespace roarm_ui {
using Command = roarm_task_control::srv::TaskCommand;

enum class ActionSymbol { Locate, Message, Shield };

QIcon actionIcon(ActionSymbol symbol) {
  QPixmap icon(32, 32);
  icon.setDevicePixelRatio(2.0);
  icon.fill(Qt::transparent);
  QPainter painter(&icon);
  painter.setRenderHint(QPainter::Antialiasing);
  painter.setPen(QPen(QColor("#425769"), 1.25, Qt::SolidLine, Qt::RoundCap, Qt::RoundJoin));
  switch (symbol) {
    case ActionSymbol::Locate:
      painter.drawEllipse(QRectF(3, 3, 10, 10));
      painter.drawLine(QPointF(8, 1), QPointF(8, 5));
      painter.drawLine(QPointF(8, 11), QPointF(8, 15));
      painter.drawLine(QPointF(1, 8), QPointF(5, 8));
      painter.drawLine(QPointF(11, 8), QPointF(15, 8));
      painter.drawPoint(QPointF(8, 8));
      break;
    case ActionSymbol::Message:
      painter.drawPolygon(QPolygonF({{2, 3}, {14, 3}, {14, 11}, {7, 11}, {3, 14}, {3, 11}, {2, 11}}));
      painter.drawLine(QPointF(5, 6), QPointF(11, 6));
      painter.drawLine(QPointF(5, 8), QPointF(10, 8));
      break;
    case ActionSymbol::Shield:
      painter.drawPolygon(QPolygonF({{8, 2}, {14, 4}, {13, 10}, {11, 13}, {8, 15}, {5, 13}, {3, 10}, {2, 4}}));
      painter.drawPolyline(QPolygonF({{5, 8}, {7, 10}, {11, 6}}));
      break;
  }
  return QIcon(icon);
}
class Panel : public rviz_common::Panel {
 public:
  explicit Panel(QWidget* parent = nullptr) : rviz_common::Panel(parent) {
    auto* layout = new QVBoxLayout(this);
    layout->setSpacing(6);
    auto* selectors = new QFormLayout;
    selectors->setFieldGrowthPolicy(QFormLayout::AllNonFixedFieldsGrow);
    selectors->setVerticalSpacing(6);
    layout->addLayout(selectors);
    experiment_ = new QComboBox(this);
    experiment_->addItems({"EXP-001 - Vision Pick and Place", "EXP-002 - Automatic Sorting",
                           "EXP-003 - Obstacle Avoidance"});
    experiment_->setCurrentIndex(-1);
    experiment_->setEnabled(false);
    selectors->addRow("Experiment", experiment_);
    connect(experiment_, QOverload<int>::of(&QComboBox::activated), this, [this](int index) {
      if (index < 0 || index == verified_experiment_) return;
      const QSignalBlocker blocked(experiment_);
      experiment_->setCurrentIndex(verified_experiment_);
      if (auto& client = experiment_clients_[index]; client && client->service_is_ready()) {
        experiment_->setEnabled(false);
        client->async_send_request(std::make_shared<std_srvs::srv::Trigger::Request>());
      }
    });
    scene_ = new QComboBox(this);
    scene_->addItems({"Scene 01", "Scene 02"});
    scene_->setCurrentIndex(-1);
    scene_->setEnabled(false);
    selectors->addRow("Scene", scene_);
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
    auto* images = new QHBoxLayout;
    for (std::size_t i = 0; i < previews_.size(); ++i) {
      auto* column = new QVBoxLayout;
      column->addWidget(new QLabel(i == 0 ? "RGB Image" : "Detection Image", this));
      previews_[i] = new QLabel("Waiting for image", this);
      previews_[i]->setFixedSize(preview_width_, preview_height_);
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
      connect(command_buttons_[i], &QPushButton::clicked, this,
          [this, i] { sendCommand(i == 0 ? "detect" : i == 1 ? "parse" : "prepare"); });
    }
    for (std::size_t i = 0; i < buttons_.size(); ++i) {
      buttons_[i] = new QPushButton(labels_[i], this);
      buttons_[i]->setEnabled(false);
      connect(buttons_[i], &QPushButton::clicked, this, [this, i] {
        if (i == 0 || i == 2) {
          if (!dirty_) sendCommand(i == 0 ? "plan" : "start");
          return;
        }
        auto& client = clients_[i];
        if (client && client->service_is_ready()) {
          buttons_[i]->setEnabled(false);
          client->async_send_request(std::make_shared<std_srvs::srv::Trigger::Request>());
        }
      });
    }
    command_buttons_[0]->setIcon(actionIcon(ActionSymbol::Locate));
    command_buttons_[1]->setIcon(actionIcon(ActionSymbol::Message));
    command_buttons_[2]->setIcon(style()->standardIcon(QStyle::SP_MediaPlay));
    buttons_[0]->setIcon(style()->standardIcon(QStyle::SP_FileDialogDetailedView));
    buttons_[1]->setIcon(actionIcon(ActionSymbol::Shield));
    buttons_[2]->setIcon(style()->standardIcon(QStyle::SP_MediaPlay));
    buttons_[3]->setIcon(style()->standardIcon(QStyle::SP_MediaStop));
    buttons_[4]->setIcon(style()->standardIcon(QStyle::SP_BrowserReload));
    const auto add_row = [layout](QPushButton* first, QPushButton* second = nullptr, int height = 31) {
      auto* row = new QHBoxLayout;
      row->setSpacing(6);
      for (auto* button : {first, second}) {
        if (!button) continue;
        button->setFixedHeight(height);
        button->setIconSize(QSize(16, 16));
        button->setSizePolicy(QSizePolicy::Ignored, QSizePolicy::Fixed);
        auto font = button->font();
        font.setPixelSize(13);
        button->setFont(font);
        row->addWidget(button, 1);
      }
      layout->addLayout(row);
    };
    command_buttons_[2]->setToolTip("Prepare the command. Review the current safety status before starting.");
    command_buttons_[2]->setStyleSheet(
        "QPushButton:enabled { background: #dfefdf; border: 1px solid #9cb59e; border-radius: 4px; }"
        "QPushButton:enabled:hover { background: #d0e6d0; }"
        "QPushButton:enabled:pressed { background: #c0dcc0; }"
        "QPushButton:focus { border-color: #46749e; }");
    buttons_[2]->setStyleSheet("QPushButton:enabled { color: #175747; }");
    buttons_[3]->setStyleSheet("QPushButton:enabled { color: #8d342b; }");
    add_row(command_buttons_[0], command_buttons_[1]);
    add_row(command_buttons_[2]);
    add_row(buttons_[0]);
    add_row(buttons_[1]);
    add_row(buttons_[2], buttons_[3], 34);
    add_row(buttons_[4]);
    auto* status_label = new QLabel("Task Status", this);
    auto status_font = status_label->font();
    status_font.setBold(true);
    status_label->setFont(status_font);
    layout->addWidget(status_label);
    status_ = new QPlainTextEdit(this);
    status_->setReadOnly(true);
    status_->setPlainText("Waiting for task manager");
    layout->addWidget(status_, 1);
    auto* timer = new QTimer(this);
    connect(timer, &QTimer::timeout, this, [this] { refresh(); });
    timer->start(100);
  }

  void load(const rviz_common::Config& config) override {
    rviz_common::Panel::load(config);
    config.mapGetInt("Left Dock Width", &left_dock_width_);
    config.mapGetInt("Right Dock Width", &right_dock_width_);
  }

  void onInitialize() override {
    // Keep the task controls visible within the local desktop work area.
    QTimer::singleShot(300, this, [this] {
      QWidget* parent = parentWidget();
      while (parent && !qobject_cast<QDockWidget*>(parent)) parent = parent->parentWidget();
      auto* dock = qobject_cast<QDockWidget*>(parent);
      auto* window = dock ? qobject_cast<QMainWindow*>(dock->window()) : nullptr;
      if (window) {
        window->addDockWidget(Qt::RightDockWidgetArea, dock);
        if (auto* views = window->findChild<QDockWidget*>("Views")) {
          window->tabifyDockWidget(views, dock);
          dock->raise();
        }
        auto* displays = window->findChild<QDockWidget*>("Displays");
        auto* motion = window->findChild<QDockWidget*>("Motion Planning");
        if (displays && motion) {
          window->tabifyDockWidget(displays, motion);
          displays->raise();
        }
        auto* tasks = window->findChild<QDockWidget*>("Motion Planning Tasks");
        if (tasks) configureTaskTree(tasks);
        if (displays && left_dock_width_ > 0) {
          for (auto* panel : {displays, motion, tasks}) {
            if (!panel || !panel->widget()) continue;
            if (std::max(panel->minimumWidth(), panel->minimumSizeHint().width()) <= left_dock_width_)
              continue;
            // 保留完整的面板内容。在窄视口中用滚动条访问超出的控件。
            auto* scroll = new QScrollArea(panel);
            scroll->setFrameShape(QFrame::NoFrame);
            scroll->setWidgetResizable(true);
            scroll->setWidget(panel->widget());
            panel->setWidget(scroll);
          }
        }
        const auto area = window->screen()->availableGeometry();
        window->move(area.topLeft() + QPoint(8, 28));
        window->resize(std::min(window->width(), area.width() - 76),
                       std::min(window->height(), area.height() - 114));
        if (displays && left_dock_width_ > 0)
          window->resizeDocks({displays, dock}, {left_dock_width_, right_dock_width_}, Qt::Horizontal);
        else
          window->resizeDocks({dock}, {right_dock_width_}, Qt::Horizontal);
        if (displays && tasks)
          window->resizeDocks({displays, tasks}, {320, 575}, Qt::Vertical);
      }
    });
    auto node = getDisplayContext()->getRosNodeAbstraction().lock()->get_raw_node();
    for (std::size_t i = 0; i < clients_.size(); ++i)
      clients_[i] = node->create_client<std_srvs::srv::Trigger>("/roarm_task/" + std::string(routes_[i]));
    command_client_ = node->create_client<Command>("/roarm_task/task_command");
    scene_clients_[0] = node->create_client<std_srvs::srv::Trigger>("/roarm_task/scene_01");
    scene_clients_[1] = node->create_client<std_srvs::srv::Trigger>("/roarm_task/scene_02");
    scene_clients_[2] = node->create_client<std_srvs::srv::Trigger>("/roarm_task/scene_03");
    for (std::size_t i=0; i<experiment_clients_.size(); ++i)
      experiment_clients_[i] = node->create_client<std_srvs::srv::Trigger>("/roarm_task/exp_" + std::to_string(i+1));
    auto inbox = inbox_;
    const std::array<const char*,2> topics{"/roarm_vision/camera/image_raw/compressed","/roarm_vision/annotated/compressed"};
    for (std::size_t i=0; i<topics.size(); ++i) {
      images_[i] = node->create_subscription<sensor_msgs::msg::CompressedImage>(
          topics[i], rclcpp::SensorDataQoS().keep_last(2),
          [inbox,i](const sensor_msgs::msg::CompressedImage& image) {
            if (image.format != "bgr8; png compressed bgr8" ||
                image.data.empty() || image.data.size() > 4 * 1024 * 1024) return;
            const auto bytes = QByteArray::fromRawData(
                reinterpret_cast<const char*>(image.data.data()), image.data.size());
            QBuffer source;
            source.setData(bytes);
            if (!source.open(QIODevice::ReadOnly)) return;
            QImageReader reader(&source, "PNG");
            const auto size = reader.size();
            if (!size.isValid() || size.width() > 4096 || size.height() > 4096) return;
            auto buffer = reader.read();
            if (buffer.isNull()) return;
            const int64_t stamp = int64_t(image.header.stamp.sec)*1000000000 + image.header.stamp.nanosec;
            std::lock_guard<std::mutex> lock(inbox->mutex);
            auto& queue = inbox->frames[i];
            queue[stamp] = {image.header.frame_id, std::move(buffer)};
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

 protected:
  bool eventFilter(QObject* object, QEvent* event) override {
    if (task_tree_ && object == task_tree_->viewport() && event->type() == QEvent::ToolTip) {
      const auto* help = static_cast<QHelpEvent*>(event);
      const auto index = task_tree_->indexAt(help->pos());
      if (index.isValid() && index.column() == 0) {
        const auto label = index.data(Qt::DisplayRole).toString();
        if (!label.isEmpty()) {
          QToolTip::showText(help->globalPos(), label, task_tree_->viewport(), task_tree_->visualRect(index));
          return true;
        }
      }
    }
    return rviz_common::Panel::eventFilter(object, event);
  }

 private:
  void configureTaskTree(QDockWidget* dock) {
    task_tree_ = dock->findChild<QTreeView*>("tasks_view");
    if (!task_tree_) return;
    task_tree_->setIndentation(10);
    task_tree_->setTextElideMode(Qt::ElideRight);
    task_tree_->viewport()->installEventFilter(this);
    auto* header = task_tree_->header();
    header->setMinimumSectionSize(24);
    header->setCascadingSectionResizes(false);
    if (header->count() >= 4) {
      header->setSectionResizeMode(0, QHeaderView::Stretch);
      header->resizeSection(1, 26);
      header->resizeSection(2, 26);
      header->resizeSection(3, 54);
    }
    if (auto* split = dock->findChild<QSplitter*>("tasks_solutions_splitter")) {
      split->setOrientation(Qt::Vertical);
      split->setSizes({380, 75});
    }
    if (auto* split = dock->findChild<QSplitter*>("tasks_property_splitter"))
      split->setSizes({470, 125});
  }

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
    int64_t pair_stamp = 0;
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
          pair_stamp = frame->first;
          pair = {frame->second.second, peer->second.second};
          break;
        }
      }
    }
    if (pair_stamp != displayed_pair_stamp_) {
      displayed_pair_stamp_ = pair_stamp;
      for (std::size_t i=0; i<previews_.size(); ++i) {
        if (!pair[i].isNull())
          previews_[i]->setPixmap(QPixmap::fromImage(pair[i]).scaled(preview_width_, preview_height_, Qt::KeepAspectRatio, Qt::SmoothTransformation));
        else
          previews_[i]->setText("Waiting for paired frame");
      }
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
    const auto mask = [state, this](std::size_t i) {
      if (i == 0) return verified_experiment_ != 1 && (state == "READY" || state == "PLANNED" || state == "SAFE");
      if (i == 1) return state == "PLANNED";
      if (i == 2) return state == "SAFE";
      if (i == 3) return state == "EXECUTING" || state == "PLANNING" || state == "CHECKING" || state == "PREPARING";
      return state == "COMPLETED" || state == "STOPPED" || state == "ERROR" ||
             state == "READY" || state == "PLANNED" || state == "SAFE";
    };
    for (std::size_t i = 0; i < buttons_.size(); ++i)
      buttons_[i]->setEnabled(mask(i) && (i == 0 || i == 2 ? command_ready && !dirty_ && !pending && !awaiting_echo_ :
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
    // 将实时字段移到日志首段，余下日志仍可滚动查看。
    QString overview;
    for (const auto* key : {"Current Stage", "Scene", "Experiment", "Selected Target", "Vision Status",
                            "Image Age", "Match Status", "Safety Status", "Parsed Action"}) {
      const auto line = QRegularExpression(QString("\n%1: [^\n]*").arg(key)).match(text);
      if (line.hasMatch()) {
        overview += line.captured();
        text.remove(line.capturedStart(), line.capturedLength());
      }
    }
    static const QRegularExpression detection_line("\n(?:red|blue) (?:sphere|cylinder) pixel [^\n]*");
    for (auto line = detection_line.match(text); line.hasMatch(); line = detection_line.match(text)) {
      overview += line.captured();
      text.remove(line.capturedStart(), line.capturedLength());
    }
    const auto first_line = text.indexOf('\n');
    text.insert(first_line < 0 ? text.size() : first_line, overview);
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
  QLineEdit* command_ = nullptr;
  std::array<QPushButton*, 3> command_buttons_{};
  QPointer<QTreeView> task_tree_;
  int left_dock_width_ = 0, right_dock_width_ = 550;
  static constexpr int preview_width_ = 252, preview_height_ = 170;
  std::array<QLabel*,2> previews_{};
  int64_t displayed_pair_stamp_ = -1;
  std::array<rclcpp::Subscription<sensor_msgs::msg::CompressedImage>::SharedPtr,2> images_;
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
