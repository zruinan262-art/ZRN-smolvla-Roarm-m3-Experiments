#pragma once

#include <QRegularExpression>
#include <QString>
#include <string>
#include <utility>

namespace roarm_command {
struct Instruction {
  std::string raw;
  std::string status;
  std::string action, color, shape;
};

inline Instruction parse(std::string raw) {
  Instruction result{std::move(raw), "INVALID_SYNTAX", {}, {}, {}};
  if (result.raw.size() > 512) {
    result.status = "COMMAND_TOO_LONG";
    return result;
  }
  // 统一全角字符、大小写、词间空白和句末标点，完整匹配单条指令。
  auto text = QString::fromStdString(result.raw).normalized(QString::NormalizationForm_KC)
      .toCaseFolded().simplified();
  text.remove(QRegularExpression(QStringLiteral("[.!?。！？]+$")));
  text = text.trimmed();
  if (text.isEmpty()) {
    result.status = "EMPTY_COMMAND";
    return result;
  }

  static const QRegularExpression english(QStringLiteral(
      "\\Apick(?: and place)? (?:the )?(?:(red|blue) )?(cylinder|sphere|ball|object)\\z"));
  static const QRegularExpression chinese(QStringLiteral(
      "\\A(抓取|把)(?:(红|蓝)色?)?(圆柱体|圆柱|球体|球|物体)(放到目标区域)?\\z"));
  auto match = english.match(text);
  if (match.hasMatch()) {
    result.color = match.captured(1).toStdString();
    result.shape = match.captured(2).toStdString();
    if (result.shape == "ball") result.shape = "sphere";
    if (result.shape == "object") result.shape.clear();
  } else {
    auto compact = text;
    compact.remove(' ');
    match = chinese.match(compact);
    if (!match.hasMatch() || (match.captured(1) == "把") != (match.capturedStart(4) >= 0))
      return result;
    const auto color = match.captured(2);
    if (!color.isEmpty()) result.color = color == "红" ? "red" : "blue";
    const auto shape = match.captured(3);
    if (shape.startsWith("圆柱")) result.shape = "cylinder";
    if (shape.startsWith("球")) result.shape = "sphere";
  }
  result.action = "PICK_AND_PLACE";
  result.status = "PARSED";
  return result;
}
}
