## CODEX-CONFIG-001 / WSL-INTEROP-FIX-003 · 2026-12-17 22:45 KST

[零参数命令表、预期输出与退出码](../../vla_project/scripts/wsl_interop/fix003/README.md) · [策略检查与恢复命令](WSL-INTEROP-FIX-003.md)。

## DEMO-V1-FINAL-REFINEMENT-001 · 2026-12-07

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION。 DEVELOPMENT_VERIFIED，PENDING_USER_ACCEPTANCE。

本版使用 bash build.bash 编译 overlay，使用 bash start.bash 启动本机 Mock。运行与测量命令见交付 evidence/COMMANDS.md。

[交付报告](../../vla_project/outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/REPORT.md)

# 命令记录

## 用途

记录 Linux、Git、ROS2 等命令的作用、参数和实测结果。

## 记录模板

- 命令编号
- 类别
- 命令原文
- 用途
- 参数及含义
- 预期结果
- 实际输出
- 验证状态
- 关联实验

## MIG-001 WSL2 与 Ubuntu 历史档案

来源为用户此前的 ChatGPT 学习记录，时间范围为 2026 年 11 月 28 日及此前。本次 Codex 仅迁移档案，未重新执行历史操作。“已验证（历史）”表示用户提供的历史记录中已有对应结果。

类别为 Windows PowerShell / WSL 管理。下列六条命令的原始编号均待补充。

| 历史命令 | 用途与参数 | 预期结果 | 历史结果与验证状态 |
| --- | --- | --- | --- |
| `wsl --install -d Ubuntu-24.04 --location F:\WSL\Ubuntu-24.04 --web-download` | `--install` 安装，`-d` 指定发行版，`--location` 指定安装目录，`--web-download` 使用在线下载来源 | 在指定目录安装 Ubuntu 24.04 | 已验证，后续安装成功。原始终端输出未提供 |
| `wsl --install -d Ubuntu-22.04 --location F:\WSL\Ubuntu-22.04 --web-download` | 同上，目标为 Ubuntu 22.04 及其 F 盘目录 | 在指定目录安装 Ubuntu 22.04 | 已验证，安装成功，见 HUM-003 |
| `wsl -l -v` | `-l` 列出发行版，`-v` 显示名称、状态与 WSL 架构版本 | 看到两个 Ubuntu 发行版及其 WSL 版本 | 历史环境记录两者均为 WSL2。命令原始输出待补充 |
| `dir F:\WSL\Ubuntu-22.04` | 列出指定目录的条目及文件大小 | 看到 Ubuntu 22.04 的虚拟磁盘文件 | 已验证，`ext4.vhdx` 为 1,455,423,488 字节，约 1.36 GiB，见 HUM-003.1 |
| `wsl -d Ubuntu-22.04` | `-d` 指定要启动的发行版 | 进入 Ubuntu 22.04 | 命令原始输出待补充 |
| `wsl -s Ubuntu-22.04` | `-s` 设置默认发行版，后接目标名称 | Ubuntu 22.04 成为默认发行版 | 历史操作已进行，最终默认状态未验证，见 HUM-004.2 |

## MIG-002 Linux、Git 与 GitHub 历史档案

来源为用户此前的 ChatGPT 历史学习记录及补充知识整理。命令与结果按现有历史资料归档，本次迁移未重新执行历史配置或实验。

### 已找回原始编号的命令

| 原始编号 | 命令 | 作用与参数 | 预期结果及历史验证 |
| --- | --- | --- | --- |
| GIT-008 | `which git` | 按 `PATH` 查找 `git` 可执行文件 | 预期输出命令路径，历史输出为 `/usr/bin/git`，已验证（历史） |
| GIT-009 | `ls -lh /usr/bin/git` | `-l` 显示详情，`-h` 使用便于阅读的大小单位，末尾为目标文件 | 预期看到文件详情与大小，Ubuntu 24.04 历史结果约 3.9 MB，已验证（历史） |
| GIT-010 | `whereis git` | 查找 Git 的二进制、相关源码位置及手册，参数为程序名 | 预期列出可找到的位置，历史记录确认可执行文件和手册，已验证（历史） |

### 其他历史 Git 命令

原始编号待补充。`GIT-001` 至 `GIT-007` 的完整命令映射尚未找回。下表记录用途和参数，环境结果见 [学习进度](PROGRESS.md)，各命令的独立验证以对应历史记录为准。

| 命令 | 用途与基本参数 |
| --- | --- |
| `git --version` | `--version` 显示 Git 版本。 |
| `git config --global user.name` | `--global` 读取用户级配置，`user.name` 指定提交作者名称配置键。 |
| `git config --global user.email` | `user.email` 指定提交作者邮箱配置键，`--global` 读取用户级值。 |
| `git config --global init.defaultBranch` | 读取用户级 `init.defaultBranch`，即新仓库默认初始分支。 |
| `git config --global --list` | `--list` 列出配置，`--global` 限定为用户级。 |
| `git status` | 显示工作区和暂存区状态。`--short` 简化输出。 |
| `git branch` | 列出本地分支。`-a` 同时列出远程跟踪分支。 |
| `git remote -v` | `-v` 显示远程名称及抓取、推送 URL。 |
| `git log` | 查看提交历史。`--oneline` 对每个提交显示一行摘要。 |
| `git diff` | 默认查看工作区与暂存区之间的差异。`--staged` 查看已暂存差异。 |
| `git init` | 初始化仓库。`-b <分支>` 指定初始分支名。 |
| `git clone` | 用 `<URL>` 克隆仓库。`-b <分支>` 指定检出分支。 |
| `git add` | 用 `<路径>` 将指定内容加入暂存区。 |
| `git commit` | 将暂存内容保存为本地提交。`-m <说明>` 提供提交说明。 |
| `git restore` | 用 `<路径>` 恢复指定文件。`--staged` 将恢复目标设为暂存区。 |
| `git tag` | 无参数时列出标签。`-a <名称> -m <说明>` 创建附注标签。 |
| `git show` | 显示指定对象，例如 `git show <提交>` 显示提交信息和补丁。 |
| `git rev-parse` | 解析引用。`--verify HEAD` 验证并输出 `HEAD` 对应的对象 ID。 |

## MIG-003 至 MIG-015 命令证据

AI-001.8.2.1 补录的命令仅供历史归档。未找回的命令及日志见 [各批次记录](EXPERIMENTS.md#批次记录)。

### ROS2 命令原编号

| 原编号 | 命令 | 用途与参数 | 历史结果 |
| --- | --- | --- | --- |
| ROS-CMD-001 | `ros2 --help` | --help 显示 CLI 帮助 | MIG-003 执行成功。 |
| ROS-CMD-002 | `ros2 pkg list` | 列出环境可发现的包 | AI-001.6.2 确认工作区 14 包，完整列表输出待补充。 |
| ROS-CMD-003 | `ros2 pkg prefix` | 加 <包名> 查询安装前缀 | MIG-005 历史核验 14 包，当前 roarm_driver 复查待执行。 |
| ROS-CMD-004 | `ros2 interface package` | 加 <包名> 列出接口 | HUM-023.3 确认 roarm_msgs 接口，原命令输出待补充。 |
| ROS-CMD-005 | `ros2 launch` | 加包名和 launch 文件，--show-args 只展示参数 | HUM-028.2～3 查到 gui=True 并启动模型。 |
| ROS-CMD-006 | `ros2 node list` | 列出可发现节点 | HUM-028.5.3 观察到 N1～N4。 |
| ROS-CMD-007 | `ros2 node info` | 加 <节点名> 查接口详情 | HUM-028.5.4.1～4 的订阅与发布已归档。 |
| ROS-CMD-008 | `rqt_graph` | 打开节点与话题关系图 | HUM-028.5.5 系列核对核心通信。 |
| ROS-CMD-009 | `ros2 topic list` | 列出话题 | 原始 9 项，清理后恢复。 |
| ROS-CMD-010 | `ros2 topic list -t` | -t 同时显示消息类型 | HUM-028.6.3 类型已归档。 |
| ROS-CMD-011 | `ros2 topic info` | 加 <话题> 查端点数量，--verbose 显示端点与 QoS | /joint_states 为 1 个发布者、1 个订阅者。 |
| ROS-CMD-012 | `ros2 topic echo` | 加 <话题> 读取消息，--once 读取一次，可指定 QoS | 取得 JointState 和静态 TF，首次静态读取等待见错误档案。 |
| ROS-CMD-013 | `ros2 topic hz` | 加 <话题> 测量接收频率 | /joint_states 最终 9.999 Hz，/learning_topic 最终 2.000 Hz。 |
| ROS-CMD-014 | `ros2 topic bw` | 加 <话题> 估算接收带宽 | /joint_states 为 2.20～2.24 KB/s。 |
| ROS-CMD-015 | `ros2 topic pub` | 给定话题、类型及 YAML，--once 单次，-t 控制条数，-r 设置 Hz | MSG-001、MSG-002 分别接收 1 条和 5 条。 |
| ROS-CMD-016 | `ros2 topic type` | 加 <话题> 查询消息类型 | 独立终端输出待补充。 |
| ROS-CMD-017 | `ros2 interface show` | 加完整接口名显示字段 | JointState 结构已归档，独立命令原文及输出待补充。 |
| ROS-CMD-018 | `待核实` | 原编号映射待核实 | 待补充。 |
| ROS-CMD-019 | `ros2 run tf2_tools view_frames` | 运行 TF 树采样和导出工具 | TF-013 获得 9 帧、8 条边，生成 PDF。 |

### 已恢复的历史命令实例

| 批次 | 命令 | 用途与记录 |
| --- | --- | --- |
| MIG-003 | `sudo apt update`、`sudo apt upgrade`、`lsb_release -cs`、`echo $ROS_DISTRO` | 更新索引、升级软件包、查看代号、查看发行版变量，见实验结果 |
| MIG-004 | `git clone -b ros2-humble https://github.com/waveshareteam/roarm_ws.git` | -b 指定分支，历史克隆成功 |
| MIG-004 | `cp build_first.sh build_first.sh.bak` | 复制构建脚本生成备份 |
| MIG-004 | `python3 -m pip install --user -r requirements.txt`、`pip check` | -m 运行模块，--user 安装到用户环境，-r 指定依赖表。check 校验兼容性 |
| MIG-004 | `rosdep init`、`rosdep update`、`rosdep install`、`apt-cache search` | 初始化、更新依赖索引、尝试安装、搜索可用包。安装和搜索的完整参数待补充 |
| MIG-004 | `rosdep check --from-paths src --ignore-src --rosdistro humble` | 检查 src 下包依赖，忽略源码树已有包，指定 Humble，历史检查通过 |
| MIG-005 | `colcon build --packages-select roarm_description roarm_driver roarm_moveit --symlink-install --executor sequential` | 只选三包，尽可能链接安装文件，顺序构建，约 13.4 秒 |
| MIG-006 | `source /opt/ros/humble/setup.bash` → `cd ~/roarm_ws` → `source install/setup.bash` → `export ROARM_MODEL=roarm_m3` → `ros2 launch roarm_description display.launch.py` | 依次加载基础和本地环境、选择模型并启动。另以 `--show-args` 确认 gui 默认为 True，echo 和 printenv 确认模型变量 |
| MIG-008 | `ros2 topic hz /joint_states`、`ros2 topic bw /joint_states` | 分别测量接收频率与带宽 |
| MIG-009 | `ros2 topic echo /tf_static --qos-reliability reliable --qos-durability transient_local --once` | 指定可靠性及持久性，成功获取一次静态 TF |
| MIG-009 | `ros2 run tf2_ros tf2_echo base_link link1`、`ros2 run tf2_ros tf2_echo base_link hand_tcp` | 查询基座到 link1 和 TCP 的变换 |
| MIG-010 | `ros2 topic echo /joint_states --once` | JS-001 单次获取消息 |
| MIG-011 | `ros2 topic pub --once /learning_topic std_msgs/msg/String "{data: 'Hello ROS2'}"` | MSG-001 单次发布 |
| MIG-011 | `ros2 topic pub -t 5 -r 1 /learning_topic std_msgs/msg/String "{data: 'Learning ROS2'}"` | MSG-002 发布 5 条，配置 1 Hz |
| MIG-011 | `ros2 topic hz /learning_topic` | MSG-003 测得最终 2.000 Hz |
| MIG-013 | `python3 -c "from setuptools import find_packages; print(find_packages(exclude=['test']))"` | -c 执行短 Python 代码，查找包并排除 test，输出 `['roarm_driver']` |
| MIG-013 | `ros2 pkg executables roarm_driver` | 枚举可执行入口，输出 `roarm_driver roarm_driver` |
| MIG-014 | `nvm install 24`、`npm install -g @openai/codex@latest`、`codex login status` | 安装 Node.js 24、全局安装当时最新版 Codex、查看登录状态。结果见实验记录 |

### MIG-015 档案框架历史命令

来源 C。以下只归档已找回的过程。

| 原编号 | 命令与作用 | 历史实际结果 |
| --- | --- | --- |
| AI-001.8.1-01 | `git --no-optional-locks status --short --branch` 跳过可选锁定，显示分支和简洁状态。 `ls -ld -- AGENTS.md learning_records` 查看路径本身。 `rg --files --hidden -g '!/.git' learning_records` 枚举文件，含隐藏项并排除 Git 元数据 | Git 状态可读，后两条报告档案目录不存在 |
| AI-001.8.1-02 | `python3 -` 从标准输入运行创建脚本。 `date +%F` 输出年月日 | 创建 9 文件，日期 2026-11-29 |
| AI-001.8.1-03 | `python3 -` 运行验证脚本，预期核对文件、章节及链接。随后再次查询 Git 状态 | 文件和章节 9/9、链接 8/8 |
| AI-001.8.1-04 | `find learning_records -maxdepth 1 -type f -printf '%f\\t%s\\n' \| sort` 列举直属普通文件，输出名称与字节数并排序 | 输出 9 行，大小见 [实验记录](EXPERIMENTS.md#ai-00181-档案框架历史验收) |

创建与验证脚本全文待补充。

## HUM-028.8.2.4.3 本次验证命令

环境加载见 [实验记录](EXPERIMENTS.md#hum-0288243-安装路径和可执行脚本验证)。

- HUM-028.8.2.4.3-02 使用 `ros2 pkg prefix roarm_driver`。从当前 ROS2 环境查询 `roarm_driver` 的安装前缀，预期返回本地工作空间的包前缀。实测退出状态为 0。
- HUM-028.8.2.4.3-03 使用 `ls -lh ~/roarm_ws/install/roarm_driver/lib/roarm_driver`。`-l` 显示类型、权限与所有者，`-h` 使用便于阅读的大小单位，预期列出启动脚本。实测退出状态为 0。
- HUM-028.8.2.4.3-04 使用 `cat -n ~/roarm_ws/install/roarm_driver/lib/roarm_driver/roarm_driver`。`-n` 给每行加行号，预期读取启动脚本及其入口加载逻辑。实测退出状态为 0。

## HUM-028.8.2.5.1 读取 RD-005 的命令

- HUM-028.8.2.5.1-01 使用 `cd ~/roarm_ws/src/roarm_main/roarm_driver/roarm_driver`。切换到 Python 软件包目录。成功时通常无输出。 实测退出状态为 0。
- HUM-028.8.2.5.1-02 使用 `pwd`。显示当前目录的绝对路径，预期为上一步的目标目录。 实测退出状态为 0。
- HUM-028.8.2.5.1-03 使用 `ls -lh __init__.py`。`-l` 显示详细属性，`-h` 使用便于阅读的大小单位，预期显示文件类型、权限和大小。 实测退出状态为 0。
- HUM-028.8.2.5.1-04 使用 `cat -n __init__.py`。`-n` 为输出的每行编号，预期读取文件内容。空文件无输出。 实测退出状态为 0。

## HUM-028.8.2.5.3 软件包发现命令

- HUM-028.8.2.5.3-01 使用 `cd ~/roarm_ws` 进入工作空间。
- HUM-028.8.2.5.3-02 使用 `source /opt/ros/humble/setup.bash` 在当前 Shell 加载 Humble 环境。
- HUM-028.8.2.5.3-03 使用 `source install/setup.bash` 在同一 Shell 加载工作空间安装环境。
- HUM-028.8.2.5.3-04 使用 `python3 -B -`，`-B` 禁止写出字节码缓存，`-` 从标准输入读取程序。带引号的 Here Document 传入原始 Python 文本。预期取得包的 ModuleSpec、来源和子模块搜索路径。
- 四条命令均退出 0，前三条无输出。完整代码和输出见 [实验记录](EXPERIMENTS.md#hum-0288253-python-软件包发现实验)。

## HUM-028.8.2.5.4 路径验证命令

- HUM-028.8.2.5.4-01 使用 `ls -ld ~/roarm_ws/build/roarm_driver/roarm_driver`。`-l` 显示详细属性，`-d` 检查目录项本身，预期可识别目录项类型及链接目标。 实测退出 0。
- HUM-028.8.2.5.4-02 使用 `readlink -f ~/roarm_ws/build/roarm_driver/roarm_driver/__init__.py`。`-f` 逐级解析符号链接，预期输出初始化文件的规范绝对路径。 实测退出 0。
- HUM-028.8.2.5.4-03 使用 `python3 -B - <<'PY'`。`-B` 禁止写出字节码缓存，`-` 从标准输入执行 Here Document，预期按索引列出 `sys.path`。 实测退出 0。
- HUM-028.8.2.5.4-04 使用 `printenv PYTHONPATH`。`printenv PYTHONPATH` 输出已导出的 Python 搜索路径，预期可对照工作空间路径。 实测退出 0。

完整命令与输出见 [实验记录](EXPERIMENTS.md#hum-0288254-验证-python-包与-symlink-install-路径)。

## HUM-028.8.2.6.1 读取 RD-006 的命令

- HUM-028.8.2.6.1-01 执行 `cd ~/roarm_ws/src/roarm_main/roarm_driver/roarm_driver`。切换到源码包目录，成功时无输出。退出状态为 0。
- HUM-028.8.2.6.1-02 执行 `ls -lh roarm_driver.py`。`-l` 显示文件属性，`-h` 用便于阅读的单位显示大小，预期列出文件。退出状态为 0。
- HUM-028.8.2.6.1-03 执行 `wc -l roarm_driver.py`。`-l` 统计换行符，预期输出计数和文件名。退出状态为 0。
- HUM-028.8.2.6.1-04 执行 `cat -n roarm_driver.py`。`-n` 给每行编号，预期输出全部源码。退出状态为 0。
- HUM-028.8.2.6.1-05 执行 `grep -nE '^[[:space:]]*(class|def|async def)[[:space:]]' roarm_driver.py`。`-n` 显示匹配行号，`-E` 使用扩展正则，匹配行首缩进后的类或函数声明。退出状态为 0。

## HUM-028.8.2.7.1 依赖检查命令

- HUM-028.8.2.7.1-01 用 sed 的 `-n` 关闭默认打印，`1,7p` 输出前七行，预期显示依赖导入声明。 实测命令退出 0。
- HUM-028.8.2.7.1-02 用 `--version` 查询当前 Python 版本。 实测命令退出 0。
- HUM-028.8.2.7.1-03 用 `-B` 禁止写出字节码缓存、用 `-` 从标准输入执行，查询六个顶层规格及位置。 实测命令退出 0。
- HUM-028.8.2.7.1-04 用 `-m pip show` 查询两项已安装的发行包元数据。 实测命令退出 0。
- HUM-028.8.2.7.1-05 用 `ros2 pkg prefix` 分别查询三项 ROS2 软件包的安装前缀。 实测三条命令均退出 0。

完整命令及输出见 [实验记录](EXPERIMENTS.md#hum-0288271-驱动依赖查找)。

## HUM-028.8.2.7.3 依赖导入和接口命令

- HUM-028.8.2.7.3-00 切换工作目录，使用 source 在当前 Bash 依次加载 Humble 和工作空间。 组内命令均退出 0。
- HUM-028.8.2.7.3-01 导入前六项依赖，打印文件位置或类对象。 组内命令均退出 0。
- HUM-028.8.2.7.3-02 调用消息类型的 get_fields_and_field_types()，预期返回字段及类型。 组内命令均退出 0。
- HUM-028.8.2.7.3-03 实例化消息并打印默认内容。 组内命令均退出 0。
- HUM-028.8.2.7.3-04 export 为当前会话及子进程设置环境变量，随后读取直接索引、get 和缺省值。 组内命令均退出 0。
- HUM-028.8.2.7.3-05 ls -la 显示全部项目及属性，find 用 -type f 与 -name 筛选 Python 普通文件，sort 排序。 组内命令均退出 0。
- HUM-028.8.2.7.3-06 id 显示 UID、GID 和所属组，ls -ld 查看目录项本身的属性。 组内命令均退出 0。

完整命令与输出见 [实验记录](EXPERIMENTS.md#hum-0288273-依赖模块导入与接口验证)。

## HUM-028.8.2.7.5 SDK 静态读取命令

- HUM-028.8.2.7.5-01 `cd ~/.local/lib/python3.10/site-packages/roarm_sdk`，`pwd`。切换 SDK 目录并用 pwd 核对绝对路径。退出状态均为 0。
- HUM-028.8.2.7.5-02 `wc -l __init__.py common.py generate.py logger.py roarm.py utils.py`。-l 统计六个文件的换行数。退出状态均为 0。
- HUM-028.8.2.7.5-03 `cat -n __init__.py`。-n 完整读取 SDK-001 并加行号。退出状态均为 0。
- HUM-028.8.2.7.5-04 `cat -n roarm.py`。-n 完整读取 SDK-005 并加行号。退出状态均为 0。
- HUM-028.8.2.7.5-05 `grep -nE '^[[:space:]]*(class|def|async def)[[:space:]]' roarm.py`。-nE 使用行号与扩展正则查找声明。退出状态均为 0。
- HUM-028.8.2.7.5-06 `grep -nE 'joints_radian_ctrl|feedback_get|led_ctrl' roarm.py common.py generate.py utils.py`。-nE 定位三项接口的声明和引用。退出状态均为 0。
- HUM-028.8.2.7.5-07 `grep -nE '^[[:space:]]*(import|from)[[:space:]]' __init__.py roarm.py common.py generate.py logger.py utils.py`。-nE 查找六个文件的 import/from 行。退出状态均为 0。

## HUM-028.8.2.7.7 SDK 综合静态读取

- 01 用 `cd` 切换到已安装的 SDK 目录，退出 0。
- 02 对四个文件使用 `cat -n --`，完整输出带行号源码，退出 0。
- 03 使用 `grep -nE` 列出类与函数声明及行号，退出 0。
- 完整命令和原始输出保存在 EXPERIMENTS.md。

## GH-008.6 GitHub CLI 只读验证命令

- GH-008.6-01 `gh --version` 读取 CLI 版本，退出 0。
- GH-008.6-03 对 `waveshareteam/roarm_ws`、`waveshareteam/lerobot`、`huggingface/lerobot` 分别执行 `gh repo view <owner/repo> --json nameWithOwner,url,isPrivate,defaultBranchRef`，仅请求公开仓库元数据。默认沙箱三条均退出 1，单独批准后均退出 0。

## SBX-005 · 2026-11-30

- `curl -fsSL --max-time 15 -o /dev/null -w '%{http_code} %{url_effective}\n' URL` 检查公开 HTTPS，跟随重定向，仅输出状态和公共地址。PyPI、PyTorch CPU、Hugging Face、GitHub、Ubuntu Jammy 均返回 200。
- 用 `tempfile.NamedTemporaryFile(dir=Path.home() / "vla_envs/waveshare")` 写入、回读并退出上下文，检查路径已清理。退出 0。
- `~/vla_envs/waveshare/bin/python -I -m pip --isolated install --no-cache-dir -i https://pypi.org/simple --upgrade pip setuptools wheel` 隔离 Python、指定公共索引并实际升级构建工具。退出 0。
- `env -u PYTHONPATH -u PYTHONHOME ~/vla_envs/waveshare/bin/python -B -m unittest discover -s tests -v` 清除继承的 Python 路径，关闭字节码写入，详细运行工程测试和 TCP 回环。第一轮 29 项全部通过，退出 0。

VLA 恢复命令、版本约束和 FFmpeg PATH 见 [运行环境](../../vla_project/RUNTIME_SETUP.md)。固定配置通过 `curl -fLsS --max-filesize 32768 URL -o /tmp/vla-sbx005-pi0-config.json` 下载，限制响应体大小并在 HTTP 失败时返回错误。随后以官方 `PreTrainedConfig.from_pretrained` 在本地离线解析。数据集用 `ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,nb_frames,r_frame_rate -of json VIDEO` 独立核实视频流。

## VID-007 与 VLA-DEV-003 · 2026-11-30

`bash scripts/with_ffmpeg.sh MODE COMMAND` 为子进程选编码器并传递退出状态。MODE 为 auto、env002、btbn、system 或 cloud。使用 `command -v`、`readlink -f`、`ffmpeg -version` 和 `ffprobe -version` 核验工具来源。`sha256sum -c SHA256.local.txt` 对比 BtbN 本地记录。 `curl -I` 只检查门控文件 HTTP 状态。`python -B -m scripts.check_pi0 --storage PATH` 检查模型配置、缓存、磁盘和 CUDA，`--require-ready` 门槛为授权 tokenizer、空间及原生 BF16。`python -B -m scripts.load_model --device cpu --preflight` 只检查本地文件。完整方案见 [部署](../../vla_project/DEPLOYMENT.md)。

## VLA-DEV-003.8–005 · 2026-11-30

`git -C ~/lerobot_waveshare rev-parse HEAD` 核对源码提交。Hub 固定 revision API 用 `?blobs=true` 查看 LFS 元数据，`curl -sSI` 只发 HEAD。`scripts.fetch_pi0 --plan` 无写入检查，`--verify-only` 对现有文件验大小、SHA256 和张量头。`scripts.check_tokenizer` 离线校验专用缓存及两个抓取指令。实际退出和命令见 [项目实验](../../vla_project/EXPERIMENTS.md)。

## VLA-DEV-003.8–006 下载与回归

`df -B1 /mnt/f vla_project/models` 比较 Windows 挂载和 WSL 虚拟文件系统。`stat -c '%n %s' /mnt/f/WSL/Ubuntu-22.04/ext4.vhdx` 核对实际 WSL 存储路径。`fetch_pi0 --download-weights` 固定 revision 单文件，`--verify-only` 流式哈希并检视张量头；参数见 [运行环境](../../vla_project/RUNTIME_SETUP.md)。`python -I -m pip check` 检查依赖，`python -B -m unittest discover -s tests -v` 验收工程。AutoDL 停止、归档、恢复脚本的命令见 [部署](../../vla_project/DEPLOYMENT.md)。

## VLA-DEV-007

`python -B -m scripts.rehearse DIR --width 6|12` 在回环运行连续 MOCK，`--mode teleop` 使用命名 Leader。
`scripts.check_hardware --config config/device_calibration.json` 仅枚举与权限探测。
`scripts.check_camera_file FILE --sample PNG` 离线读帧，`scripts.check_data_quality ROOT` 读 v2.1。
`scripts.train_one_step --preflight` 只验证输入。`project_backup.sh ARCHIVE` 仅白名单归档，`cloud_artifacts.sh restore NEW_DIR ARCHIVE` 校验后恢复。

## VLA-DEV-003.9 · 审核通过后恢复（2026-11-30）

在 `~/roarm_ws/vla_project` 执行。下列路径使用 ENV-002 解释器。

- `HF_HUB_DISABLE_XET=1 ~/vla_envs/waveshare/bin/python -B -` 调用 `hf_hub_download(repo, name, revision=TOKENIZER_REVISION, cache_dir=cache, token=True)`，限定 tokenizer.json 与 tokenizer_config.json，记录大小、SHA256、路径和耗时，写固定 refs/main；退出 0。
- `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONPATH="$HOME/lerobot_waveshare" ~/vla_envs/waveshare/bin/python -B -m scripts.check_tokenizer models/tokenizer_cache/hub`，独立进程核对固定源码、真实四句编码、tensor 和缓存，退出 0。
- `tar -cf "$RESTORE/tokenizer.tar" -C models/tokenizer_cache/hub "$PKG/blobs" "$PKG/snapshots" "$PKG/refs/main"`，保留相对链接。用 `tar -tf` 检查清单，用 `tar -xf "$RESTORE/tokenizer.tar" -C "$RESTORE/hub"` 解包，均退出 0。RESTORE 为临时新目录，PKG 为对应仓库缓存目录名。对恢复目录复跑专项并比较 JSON（忽略 snapshot 路径），退出 0。
- `bash scripts/with_ffmpeg.sh auto ~/vla_envs/waveshare/bin/python -B -m unittest discover -s tests -v` 首次退出 1。重试前用 `mktemp -d /tmp/vla-dev-0039-hf.XXXXXX` 建临时目录，并为同一命令设置 HF_HOME，退出 0，50 通过。
- `~/vla_envs/waveshare/bin/python -I -m pip check` 核对依赖，退出 0。ENV-003 的 `python -I -m pip list --format=freeze` 核对原环境，退出 0。
- 两官方参考仓库执行 `git -C PATH rev-parse HEAD` 和 `git -C PATH status --porcelain`，均退出 0，固定提交一致且工作树干净。工作空间执行 `git diff --exit-code b792457 -- src`、`git diff --check`，均退出 0。

## VLA-DEV-004.2 · Vast.ai 停机准备（2026-11-30）

本地执行入口检查、逐脚本 bash -n、git archive/ls-tree 统计固定源码、sha256sum -c 校验 A/D、tar -xzf 到隔离目录、实际缓存 scripts.check_tokenizer 和三个 CLI --help，均退出 0。五轮显存报告使用 CPU/替身专项，退出 0。云端完整命令见 [部署](../../vla_project/DEPLOYMENT.md)。

## VLA-DEV-004.2.1 · 正式实验门控（2026-11-30）


## SSH-006–008 · 00000000 与正式 GPU 暂停点


## VLA-DEV-004.2.1 · 新预算预检结果（2026-11-30）

新累计上限为 6 h、GPU $10、总额 $15，限继续 00000000。CODEX_VERIFIED：Windows BatchMode SSH 在线，远端 A 24741 B 与哈希匹配，退出 0（4.05 秒）。PowerShell 仅查配置文件与该项目备份文件名，退出 0，配置存在、匹配备份 0。A/D 本地哈希与 A 的 SSH-007 回传对照通过。证据见 vla_project/outputs/VLA-DEV-004.2/budget-preflight/004.2.1.txt。缺少累计时长、费率与最新账单，部署 BLOCKED。已请求用户核实，并在不能立即核账时先停机保留。当前 Inactive 未确认。

## VLA-DEV-004.2 · FAST 实际验收（2026-11-30）

按用户当轮指示跳过等待控制台数据，复用在线 00000000；6 h/$10/$15 上限未调整，实际账单未核实。FAST-001：A 解包、B 干净固定 worktree、D 校验及恢复、独立 Python 3.10.12 venv、68 B 持久化标记完成。FAST-002：固定依赖安装、pip check、CUDA 实算 14、同步后 BF16 矩阵全部 16、FFmpeg/libsvtav1、π0 导入和离线 Tokenizer 已通过。FAST-003：Windows SCP 实测约 0.368 MB/s，按采样估计尚需约 10.55 h，超过累计 6 h 上限。已停止对应 Windows SCP，保留 82378752 B 部分文件。FAST-004 未执行。FAST-005 环境证据和依赖锁回传、SHA256 校验与恢复通过，已请用户控制台 Stop 并保留磁盘，Inactive 待确认。证据见 outputs/VLA-DEV-004.2/fast-20261130/。

## VLA-DEV-004.2.3 · FAST-003B/004 实际验收

实际命令、退出码及性能见 vla_project/outputs/VLA-DEV-004.2/fast-003b/execution-summary.txt。原始日志与四份依赖锁已在 restored/ 独立验收。

## GZ-FAST-002–007

在 ~/gazebo_learning/roarm_m3_sim 中，gz sdf -p / -k 检查模型/世界，scripts/test_session.sh 启动隔离 Gazebo 并检查控制器与动作。ROARM_TEST_MOVEIT=1 验收 MoveGroup，ROARM_TEST_GRASP=1 验收相机和接触任务，退出 3 表示任务未通过。完整命令和版本见独立工程 records/EXPERIMENTS.md。

## GZ-FAST-008

独立工程中执行 scripts/run_grasp_trial.sh VARIANT NEW_LOG_DIR。ROARM_CAPTURE=1 采集 RGB、实际关节和命令事件。使用 /usr/bin/python3 和 scripts/validate_sim_capture.py 复核隔离数据。

## GZ-FAST-009

独立工程下 scripts/run_sim009.sh NEW_DIR limits-mock 执行控制与采集。用 ENV-002 运行 scripts/export_sim_lerobot.py，再用 scripts/run_sim009.sh NEW_DIR replay PLAN 回放。命令详见独立工程 QUICK_START。

## VLA-DEV-011

本地 Gazebo 验收用 scripts/run_route_c.sh 输出目录。ENV-002 用 scripts.route_c_preflight 清点资源，scripts.route_c_pi0_probe 测已固定源码。详见 VLA QUICK_START。

## OFFICIAL-011 · 2026-12-04

`bash vla_project/outputs/VLA-DEMO-001/OFFICIAL-011/build.bash` 构建独立 overlay，最终退出 0。
`bash vla_project/outputs/VLA-DEMO-001/OFFICIAL-011/start.bash` 启动本机 Mock 与 RViz。
`bash vla_project/outputs/VLA-DEMO-001/OFFICIAL-011/run-matrix.bash` 启动完整矩阵，
最终控制目录 matrix-iUH2VT/status 为 0，历史首轮 matrix-lObqLF/status 为 1。

## OFFICIAL-012-FAST-TRACK-001 · 2026-12-04

从 OFFICIAL-011.7 恢复，前一阶段用户独立界面验收仍未执行。采用独立透视软件渲染
和 OpenCV 二维检测。OFFICIAL-012.1–.8 COMPLETED / DEVELOPMENT_VERIFIED。
V01–V14 通过，最终证据为
`vla_project/outputs/VLA-DEMO-001/OFFICIAL-012/run-BIFYRb/`。
178 张评分图像、316 次匹配、零漏检、零误检。首轮证据不齐与关停异常已归档。
本轮无运动、实机、Gazebo 或云端 GPU。现停在 OFFICIAL-012.8，
PAUSED_BY_USER / GPU_PAUSED_BY_USER，OFFICIAL-013 未启动。

## OFFICIAL-013-FAST-TRACK-001 · 2026-12-04

从 OFFICIAL-012.8 COMPLETED / DEVELOPMENT_VERIFIED 恢复。OFFICIAL-013.1–.8
COMPLETED / DEVELOPMENT_VERIFIED。最终 L01–L15 全通过，147 张正式评分图像、
289 个有效世界中心估计、5 个预期 UNKNOWN，漏定位和误定位均为 0。
整体 XY 均值 0.526 mm、RMSE 0.655 mm、P95 1.070 mm、最大 1.235 mm。
实际证据在 `vla_project/outputs/VLA-DEMO-001/OFFICIAL-013/run-AX2ORh/`。
首次失败与修复保存在同阶段 ERRORS.md。VIS-001.1–.8 为工程知识条目，
个人学习进度仍未登记。项目暂停于 OFFICIAL-013.8，PAUSED_BY_USER /
GPU_PAUSED_BY_USER，OFFICIAL-014 未启动。历史独立界面验收状态保留。

## OFFICIAL-014-FAST-TRACK-001 · 2026-12-04

从 OFFICIAL-013.8 恢复。OFFICIAL-014.1–.8 COMPLETED / DEVELOPMENT_VERIFIED。
合成视觉引导本机 Mock 完成十次指定抓放和 S01–S18；第一、第二连续顺序、独立新位置、
量化误差和安全拒绝记录见 `vla_project/outputs/VLA-DEMO-001/OFFICIAL-014/REPORT.md`。
分批证据、失败和修复记录悉数保留。视觉释放位置使用实际附着变换与具时序的反馈 FK。
最终 ROS 域 101 清空，关停异常及历史用户验收缺项保留。项目暂停于 OFFICIAL-014.8，
PAUSED_BY_USER / GPU_PAUSED_BY_USER。DEMO-V1 仅准备计划，未开始最终验收或 π0 推理。

## DAY-CLOSE-20261204-PM · 2026-12-04

用户明确要求下午收尾。OFFICIAL-011.1–.7、012.1–.8、013.1–.8、014.1–.8
保留 COMPLETED / DEVELOPMENT_VERIFIED。OFFICIAL-010–014 共 8,295 项冻结证据
重新核验通过；014 三会话十轮指定抓放及 S01–S18 已离线逐项核实。
保留历史用户验收状态、失败与关停问题。VIS-001.1–.8 与 HUM-030 原编号保留，
工程验证与个人学习分别登记。域 98–101 未发现业务端点；目标状态 UNKNOWN。
暂停点 OFFICIAL-014.8，PAUSED_BY_USER / GPU_PAUSED_BY_USER。
NEXT_TASK 为 DEMO-V1 最终验收准备。最终验收、录制和 π0 VLA 推理未启动。
收尾证据 `vla_project/outputs/VLA-DEMO-001/DAY-CLOSE-20261204-PM/`。
