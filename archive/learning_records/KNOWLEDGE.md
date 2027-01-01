# 知识点与专业术语

## 用途

记录专业术语的中英文名称、基本原理以及来源。

## 记录模板

- 知识点编号
- 术语（中文 / English）
- 基本原理
- 解释或示例
- 源码或官方资料
- 关联实验

## MIG-001 WSL2 与 Ubuntu 历史档案

来源为用户此前的 ChatGPT 学习记录，时间范围为 2026 年 11 月 28 日及此前。本次 Codex 仅迁移档案，未重新执行历史操作。“已验证（历史）”表示用户提供的历史记录中已有对应结果。

以下为补充知识，所有知识点的原始编号均待补充。

| 术语 | 原理与解释 |
| --- | --- |
| WSL（Windows Subsystem for Linux） | Windows 的 Linux 子系统，用于运行 Linux 发行版和程序。 |
| WSL2 | 使用 Linux 内核的 WSL 架构。 |
| Ubuntu | Linux 发行版，包含 Linux 内核、系统工具与软件包管理环境。 |
| LTS（Long Term Support） | 长期支持版本，在其支持周期内提供维护更新。 |
| VHDX（Virtual Hard Disk v2） | 虚拟硬盘文件格式，宿主系统以文件保存虚拟磁盘。 |
| `ext4.vhdx` | WSL2 发行版使用的虚拟磁盘文件，保存该发行版的 ext4 文件系统。 |
| NVMe（Non-Volatile Memory Express） | 用于高速存储设备的通信协议。 |
| Linux 发行版隔离 | 每个 WSL 发行版拥有独立的文件系统、用户环境和软件安装状态。 |
| 虚拟磁盘容量与物理硬盘剩余容量 | 前者描述虚拟磁盘可提供的空间，后者描述 Windows 宿主盘还能分配的空间。VHDX 文件当时的字节数是另一项测量。 |
| ROS2 Humble 与 Ubuntu 22.04 | 本项目采用 Ubuntu 22.04 作为 ROS2 Humble 的学习环境。 |

## MIG-002 Linux、Git 与 GitHub 历史档案

来源为用户此前的 ChatGPT 历史学习记录及补充知识整理。命令与结果按现有历史资料归档，本次迁移未重新执行历史配置或实验。

### Linux 基础命令

原始编号待补充。以下是补充知识，独立实验及验证结果以对应历史记录为准。

| 命令 | 用途 |
| --- | --- |
| `pwd` | 显示当前工作目录。 |
| `ls` | 列出目录内容。 |
| `ls -la` | `-l` 使用详细格式，`-a` 包含隐藏条目。 |
| `ls -lh` | `-l` 使用详细格式，`-h` 以便于阅读的单位显示大小。 |
| `cd` | 切换到指定目录。 |
| `cd ~` | 切换到当前用户主目录，`~` 由 Shell 展开。 |
| `which` | 在 `PATH` 中查找可执行命令。 |
| `whereis` | 查找程序二进制、相关源码及手册文件。 |
| `cat` | 读取并输出文件内容。 |
| `cat -n` | `-n` 为输出加行号。 |
| `grep` | 在输入或文件中查找匹配模式的文本。 |
| `find` | 按路径及条件查找文件和目录。 |
| `cp` | 复制文件，`-r` 递归复制目录。 |
| `mkdir` | 创建目录，`-p` 按需创建父目录。 |
| `echo` | 输出文本或经 Shell 展开后的变量值。 |
| `export` | 将变量设为可由子进程继承的环境变量，可同时赋值。 |
| `source` | 在当前 Shell 中执行指定文件。 |
| `sudo` | 按系统权限规则以其他用户身份执行命令，默认通常为 root。 |
| `chmod` | 修改文件权限模式。 |
| `df -h` | 查看文件系统容量与可用空间，`-h` 使用便于阅读的单位。 |
| `free -h` | 显示内存使用情况，`-h` 使用便于阅读的单位。 |
| `nproc` | 显示当前进程可用的处理器数量。 |

### Git 核心术语与原理

原始知识点编号待补充。

| 术语 | 解释 |
| --- | --- |
| Repository（仓库） | 保存 Git 对象、引用和项目版本历史。 |
| Working Tree（工作区） | 当前检出的文件及本地编辑所在的位置。 |
| Staging Area（暂存区） | 也称 index，记录下一次提交计划包含的文件内容。 |
| Commit（提交） | 记录项目快照、提交元数据及父提交关系。 |
| Branch（分支） | 指向分支末端提交的可移动引用。 |
| HEAD | 表示当前检出位置，通常指向当前分支；分离状态下直接指向提交。 |
| Remote（远程仓库） | 通过本地名称和地址配置的另一份仓库。 |
| origin | `git clone` 通常为来源仓库设置的远程名称。 |
| Clone（克隆） | 从已有仓库创建本地副本，并建立远程配置。 |
| Tag（标签） | 用于标记特定版本的引用，通常指向提交。 |
| Git 与 GitHub | Git 是版本控制工具，GitHub 是 Git 仓库托管和协作平台。 |
| 本地提交与远程上传 | `git commit` 写入本地历史，`git push` 与远程仓库通信并请求更新引用。 |
| 全局配置与仓库局部配置 | `--global` 对当前用户生效，`--local` 对当前仓库生效；同名配置通常由仓库局部值优先。 |
| PATH 与可执行文件搜索 | `PATH` 按顺序列出可执行文件搜索目录，Shell 在解析外部命令时按此搜索。 |
| WSL 发行版的软件环境 | 不同发行版分别安装软件和保存用户配置。本批记录中的 Git 版本与用户级配置按发行版分别归档。 |

## ROS2 历史知识与原始数据

AI-001.8.2.1 恢复的 TF 数值与编号见下方。节点、话题和六个关节的实测数据集中见 [批次记录](EXPERIMENTS.md#批次记录)，其余原始数据缺口按对应批次保留。

### TF 历史数据

四元数列严格按 x、y、z、w，平移单位为 m。TF-001/TF-002 静态时间戳为 sec 1795850885、nanosec 859356318。HUM-028.7.4.7 动态时间戳为 sec 1795948499、nanosec 877462528。

| 记录 | Parent → Child | Translation (m) | Quaternion |
| --- | --- | --- | --- |
| TF-001 | link5 → hand_tcp | (0, 0, 0.115428) | (0.4999999999966269, -0.4999999999966269, 0.5000018366025517, 0.49999816339744835) |
| TF-002 | world → base_link | (0, 0, 0.0701) | (0, 0, 0, 1) |
| 动态 | base_link → link1 | (0, 0, 0) | (0, 0, 0, 1) |
| 动态 | link1 → link2 | (0, 0, 0.051959) | (0.4999999999966269, 0.4999999999966269, 0.5000018366025517, -0.49999816339744835) |
| 动态 | link2 → link3 | (0.236815, 0.030002, 0) | (0, 0, 0.7070179181632349, 0.7071956330437325) |
| 动态 | link3 → link4 | (0, -0.144586, 0) | (0, 0, 0, 1) |
| 动态 | link4 → link5 | (0.015147, -0.053653, 0) | (-0.4999999999966269, -0.4999999999966269, 0.5000018366025517, -0.49999816339744835) |
| 动态 | link5 → gripper_link | (0, 0.018821, 0.052035) | (0.4999999999966269, 0.4999999999966269, 0.5000018366025517, -0.49999816339744835) |

TF-013 坐标系编号：F-001 world、F-002 base_link、F-003 link1、F-004 link2、F-005 link3、F-006 link4、F-007 link5、F-008 hand_tcp、F-009 gripper_link。主链为 world → base_link → link1 → link2 → link3 → link4 → link5。link5 分到静态 hand_tcp 与动态 gripper_link。

### ROS2 知识点原编号

下表解释用于知识归档。ROS-K-022 至 ROS-K-055 原始映射待补充。

| 原编号 | English | 中文解释 |
| --- | --- | --- |
| ROS-K-001 | Transform | 表达两个坐标系之间的平移和旋转关系。 |
| ROS-K-002 | Dynamic Transform | 随时间更新的坐标变换，例如由关节角决定的连杆位姿。 |
| ROS-K-003 | Static Transform | 视为不随时间变化的固定坐标关系。 |
| ROS-K-004 | Forward Kinematics | 由关节状态计算末端位姿。 |
| ROS-K-005 | Inverse Kinematics | 由目标末端位姿求可行关节状态，可能无解或多解。 |
| ROS-K-006 | End Effector | 装在机械臂末端用于执行任务的装置，例如夹爪。 |
| ROS-K-007 | Point | 参考坐标系中的几何点，可用三个坐标描述。 |
| ROS-K-008 | Position | 物体或参考点相对指定坐标系的位置。 |
| ROS-K-009 | Orientation | 物体坐标轴相对参考坐标轴的朝向。 |
| ROS-K-010 | Pose | 组合位置与朝向。 |
| ROS-K-011 | Timestamp | 描述数据采样或事件发生的时间。 |
| ROS-K-012 | Frame ID | 标识消息数据采用的参考坐标系。 |
| ROS-K-013 | Quaternion | 用四个分量表达旋转，ROS 消息采用 x、y、z、w 顺序。 |
| ROS-K-014 | Euler Angles | 按约定轴和顺序表示旋转的三个角，特定姿态会出现奇异性。 |
| ROS-K-015 | Covariance | 描述测量各分量的方差及分量之间如何共同变化。 |
| ROS-K-016 | Hand-Eye Calibration | 估计相机坐标系与机器人特定坐标系之间的外参变换。 |
| ROS-K-017 | Broadcaster | 向 TF 网络发布坐标变换的组件。 |
| ROS-K-018 | Listener | 订阅并接收 TF 数据的组件，通常将数据写入 Buffer。 |
| ROS-K-019 | Buffer | 保存一定时间范围内的变换并支持按时间和坐标系查询。 |
| ROS-K-020 | Time Synchronization | 让不同来源的数据在可比较的时间基准下对齐。 |
| ROS-K-021 | rqt_graph | 可视化 ROS 节点和话题连接关系的工具。 |
| ROS-K-056 | TCP | Tool Center Point，工具中心点及其参考坐标系。 |
| ROS-K-057 | Local Coordinates | 以对象自身或局部参考系表达的坐标。 |
| ROS-K-058 | World Coordinates | 以 world 等全局参考系表达的坐标。 |
| ROS-K-059 | Unit Quaternion | 范数为 1 的四元数，可表示三维旋转。 |
| ROS-K-060 | Identity Quaternion | 表示无旋转的单位四元数，按 x、y、z、w 为 (0, 0, 0, 1)。 |
| ROS-K-061 | TF Tree | 以父子关系组织坐标系，由连续边组合出跨坐标系的变换。 |
| ROS-K-062 | XML | 使用元素和属性表达结构化数据的标记语言。 |
| ROS-K-063 | XML Schema | 定义 XML 文档允许的结构、元素和数据类型等约束。 |
| ROS-K-064 | Package Manifest | 如 package.xml，声明包元数据、依赖及导出配置。 |
| ROS-K-065 | Semantic Versioning | 使用主版本、次版本和补丁版本表达发布变化，遵循语义版本规则。 |
| ROS-K-066 | Dependency | 构建、执行或测试所依赖的软件包或组件。 |
| ROS-K-067 | Test Dependency | 用于执行测试的依赖，例如 pytest。 |
| ROS-K-068 | Build Type | 指定 ROS 构建工具应采用的包构建方式。 |
| ROS-K-069 | ament_python | 通过 Python 打包工具构建 ROS2 Python 包的类型。 |
| ROS-K-070 | ament_cmake | 通过 ament 的 CMake 扩展构建 ROS2 包的类型。 |
| ROS-K-071 | Unit Testing | 隔离验证较小代码单元的行为。 |
| ROS-K-072 | setuptools | Python 包的构建和分发工具。 |
| ROS-K-073 | find_packages | setuptools 中用于发现符合条件的 Python 包的函数。 |
| ROS-K-074 | setup | 接收包元数据和打包配置的 setuptools 函数。 |
| ROS-K-075 | Keyword Argument | 在调用时用参数名显式传值。 |
| ROS-K-076 | Resource Index | ament 索引通过安装后的注册标记帮助定位软件包资源。 |
| ROS-K-077 | Entry Point | 声明可由外部工具发现并调用的 Python 对象。 |
| ROS-K-078 | Console Scripts | 安装时根据入口声明生成命令行启动脚本。 |
| ROS-K-079 | Python Package | 可组织一组模块和子包的导入命名空间。 |
| ROS-K-080 | Python Module | Python 的导入单元，常以单个 .py 文件实现。 |
| ROS-K-081 | Executable | 可由操作系统或启动工具执行的程序或脚本。 |
| ROS-K-082 | Configuration File | 供程序或工具读取的配置文件，如 setup.cfg。 |
| ROS-K-083 | Develop Mode | 便于直接使用开发树中的代码进行迭代的安装方式。 |
| ROS-K-084 | Install Mode | 把构建结果和相关文件布置到安装位置的方式。 |
| ROS-K-085 | Installation Prefix | 安装目录树的根路径。 |
| ROS-K-086 | Symbolic Link | 保存另一路径引用的特殊文件。 |

## ROS-K-087 至 ROS-K-100 编号核对

在 HUM-028.8.2.5.1 中检索本地项目 Markdown 和学习档案，未发现这 14 个编号已有条目。上一课拟定的编号与术语映射待补充，逐项登记状态为**待完成**。

### 已登记的 ROS-K-087 至 ROS-K-110

按用户提供的原编号映射补齐。087 至 100 为上一课补录，101 至 110 为本课知识点。写入前未发现占用。

| 原编号 | English | 中文解释 |
| --- | --- | --- |
| ROS-K-087 | Shebang | 解释器声明，位于可执行脚本首行，例如 #!/usr/bin/python3。 |
| ROS-K-088 | File Permission | 文件权限，规定所有者、组和其他用户可读、写或执行的范围。 |
| ROS-K-089 | Launcher Script | 启动包装脚本，负责定位并调用应用入口。 |
| ROS-K-090 | Regular Expression | 正则表达式，用模式匹配或替换文本。 |
| ROS-K-091 | Exception Handling | 异常处理，用 try/except 等结构处理指定异常。 |
| ROS-K-092 | ImportError | 导入异常，表示导入模块或名称失败。 |
| ROS-K-093 | Distribution Metadata | Python 发行包元数据，包括发行名、版本和入口点等信息。 |
| ROS-K-094 | String Partition | 字符串拆分，str.partition 按首个分隔符返回前缀、分隔符和后缀。 |
| ROS-K-095 | Generator Expression | 生成器表达式，按需生成值。 |
| ROS-K-096 | Iterator | 迭代器，逐项提供值，耗尽时触发 StopIteration。 |
| ROS-K-097 | Global Namespace | 全局命名空间，保存模块级名称与对象的绑定。 |
| ROS-K-098 | Command-line Arguments | 命令行参数，Python 程序可从 sys.argv 取得。 |
| ROS-K-099 | Exit Status | 退出状态，供调用方判断进程执行结果，通常 0 表示成功。 |
| ROS-K-100 | Main Guard | 主程序入口判断，if __name__ == '__main__' 区分直接运行时执行的代码。 |
| ROS-K-101 | Script | 脚本，可由解释器运行以完成任务的代码文件。 |
| ROS-K-102 | Library | 库，为其他程序提供可复用功能的代码集合。 |
| ROS-K-103 | Package Initialization | 包初始化，导入常规包时执行其 __init__.py，空文件无自定义初始化语句。 |
| ROS-K-104 | Regular Package | 常规包，典型文件系统形式为包含 __init__.py 的目录。 |
| ROS-K-105 | Namespace Package | 命名空间包，可在多个路径上组成同名包，隐式形式没有 __init__.py。 |
| ROS-K-106 | Module Search Path | 模块搜索路径，sys.path 参与顶层模块发现，包的 __path__ 用于其子模块发现。 |
| ROS-K-107 | Module Cache | 模块缓存，sys.modules 保存已加载模块，可供后续导入复用。 |
| ROS-K-108 | Module Specification | 模块规格信息，ModuleSpec 描述名称、加载器、来源及子模块搜索路径等。 |
| ROS-K-109 | Bytecode | 字节码，解释器可执行的编译结果，Python 可将其缓存为 .pyc。 |
| ROS-K-110 | Here Document | Shell 多行输入机制，将终止标记前的多行文本送入命令标准输入。 |

## ROS-K-111 至 ROS-K-122 驱动依赖与结构

| 原编号 | English | 中文解释 |
| --- | --- | --- |
| ROS-K-111 | SDK | 软件开发工具包，提供调用设备或平台的 API 和配套工具。 |
| ROS-K-112 | Device Driver | 设备驱动程序，将上层请求转接给设备接口。 |
| ROS-K-113 | Serial Port | 串口，用于串行传输数据的接口。 |
| ROS-K-114 | Baud Rate | 波特率，每秒传输的符号数。 |
| ROS-K-115 | ROS Parameter | ROS 参数，节点可声明和读取的配置值。 |
| ROS-K-116 | Callback Function | 回调函数，由框架在特定事件发生时调用。 |
| ROS-K-117 | Class Inheritance | 类继承，子类复用或扩展父类的行为。 |
| ROS-K-118 | Constructor | 构造相关方法，本课指初始化方法 __init__，用于初始化已创建的实例。 |
| ROS-K-119 | Dictionary Dispatch | 字典分派机制，使用键选择对应的可调用对象。 |
| ROS-K-120 | Hardware Feedback | 硬件反馈，设备返回的状态或响应。 |
| ROS-K-121 | Static Analysis | 静态分析，通过阅读源代码或结构检查程序。 |
| ROS-K-122 | Runtime Behavior | 运行时行为，程序实际执行时观察到的行为。 |

## ROS-K-123 至 ROS-K-138 导入与依赖术语

| 原编号 | English | 中文解释 |
| --- | --- | --- |
| ROS-K-123 | Client Library | 客户端库，为调用服务或框架提供接口。 |
| ROS-K-124 | Standard Library | 标准库，随 Python 发行版提供的常用模块集合。 |
| ROS-K-125 | Third-party Library | 第三方库，由语言标准库之外的项目提供。 |
| ROS-K-126 | Python Distribution | Python 发行包，可安装的发布单元，包含代码及元数据。 |
| ROS-K-127 | Import Name | 导入名称，Python import 使用的模块或包名称。 |
| ROS-K-128 | Parent Class | 父类，提供可被子类继承的属性或方法。 |
| ROS-K-129 | Child Class | 子类，继承并可扩展或覆写父类行为。 |
| ROS-K-130 | Serial Communication | 串行通信，按时序逐位传输数据。 |
| ROS-K-131 | SerialException | 串口异常，pyserial 用于报告串口相关错误的异常类型。 |
| ROS-K-132 | Float32 | 32 位浮点数，本课也是包含 data 字段的 ROS2 消息类型。 |
| ROS-K-133 | Environment Variable | 环境变量，由进程环境提供的键值配置。 |
| ROS-K-134 | KeyError | 键不存在异常，按键直接查询映射时可能抛出。 |
| ROS-K-135 | Package Metadata | 软件包元数据，记录名称、版本、依赖等信息。 |
| ROS-K-136 | Cache | 缓存，保存可复用结果以减少重复工作。 |
| ROS-K-137 | HTTP | 超文本传输协议，用于客户端和服务器交换请求与响应。 |
| ROS-K-138 | JSON | JavaScript 对象表示法，一种文本数据交换格式。 |

## SDK 入口静态检查知识点

| 原编号 | English | 中文解释 |
| --- | --- | --- |
| ROS-K-139 | Re-export | 重新导出，从其他模块引入名称并通过本包对外提供。 |
| ROS-K-140 | Class | 类，定义实例的行为与结构。 |
| ROS-K-141 | Instance | 实例，由类创建的具体对象。 |
| ROS-K-142 | Object | 对象，Python 中有身份、类型和值的实体。 |
| ROS-K-143 | Attribute | 属性，可通过点号访问的对象成员。 |
| ROS-K-144 | Nested Message | 嵌套消息，消息字段本身是另一种消息。 |
| ROS-K-145 | Sequence | 序列，按顺序排列的元素集合。 |
| ROS-K-146 | Default Value | 默认值，在未显式提供值时采用的初始值。 |
| ROS-K-147 | Single Precision | 单精度，IEEE 754 binary32 使用 32 位。 |
| ROS-K-148 | Double Precision | 双精度，IEEE 754 binary64 使用 64 位。 |
| ROS-K-149 | IEEE 754 | 规定浮点数表示与运算等行为的标准。 |
| ROS-K-150 | Sign Bit | 符号位，表示浮点数的正负符号。 |
| ROS-K-151 | Exponent | 指数，决定浮点数有效数的缩放量。 |
| ROS-K-152 | Fraction | 尾数字段，参与编码浮点数的有效数。 |
| ROS-K-153 | Pipefail | 管道失败状态机制，使 Bash 管道返回最右侧失败命令的状态，全部成功时返回 0。 |
| ROS-K-154 | Sandbox | 沙箱，为进程的文件、网络等操作设置边界。 |

## GZ-FAST · Gazebo 物理反馈

GazeboSystem 负责单一 controller_manager；joint_state_broadcaster 发布位置与速度；MoveIt 通过两个 Action 复用控制器。关节反馈以 Gazebo 父子链路相对旋转独立比较。真实夹持需要方块随手爪升高并保持，夹爪 Action 成功只证明到达命令位置。

## GZ-FAST-008

开口需比较目标截面的两侧几何。用积木接触传感器和桌面正对照区分接触缺失与无遥测。动作请求、状态反馈和夹持物的持续相对位姿分别验收。

## GZ-FAST-009

GazeboSystem 直接 position 写入和 URDF 限速可以同时存在，须用时间轨迹与实测反馈验证。静态双侧接触不保证抬升。SIMULATION_DATA 的 measured state 与 requested action 分别记录。

## VLA-DEV-011

仿真采样纳秒、实际控制时钟及 TCP 墙钟有效期相互区分。正式服务只接收标记的 REAL_DATA degree。Gazebo CancelGoal 需核对目标 ID、应答和终态。


## DAY-CLOSE-20261203 · 收尾与暂停

OFFICIAL-007、008 已完成且经用户验收。OFFICIAL-009.1–.6 和 UI-001.1–.7 已完成。OFFICIAL-009.7 程序验收通过，完整抓放视觉确认待明确反馈。 HUM-029 系列仅登记已讲解理论，未完成实操待验证。

PAUSED_BY_USER / GPU_PAUSED_BY_USER。恢复点 OFFICIAL-009-UI-001.8，WAITING_USER_VERIFICATION。OFFICIAL-009-B NOT_RUN，XY 专项仍 OPEN。[收尾记录](../../vla_project/outputs/VLA-DEMO-001/DAY-CLOSE-20261203/PROGRESS.md)。

## OFFICIAL-009-UI-002-FAST-TRACK-001 · 2026-12-04

球体 OFFICIAL-009-B.7 已按 run-JU7cby 登记 COMPLETED / USER_VERIFIED。[球体验收归档](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-B.7-CLOSE/REPORT.md)。圆柱 UI-001.8 仍为 EVIDENCE_INCOMPLETE。

UI-002.1–.4 完成，在独立域 96 的同一 RViz、管理器和 Mock 中通过 T01–T14 与四轮交替抓放。UI-002.5 已准备统一入口，当前暂停等待用户独立验收。正式 A/B 延期，GPU_PAUSED_BY_USER。保留 XY 偏差、Reset 偶发超时、关停异常与 DDS 权限问题。[统一实验归档](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-UI-002/REPORT.md)。

HUM-030.1–.5 为理论初步学习，HUM-030.6–.10 后续。[学习与实现依据](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-UI-002/HUM-030.md)。

HUM-030.1 Frame、HUM-030.2 Pose、HUM-030.3 TCP、HUM-030.4 Grasp Frame、HUM-030.5 Transform。实现使用 T·Rx·Ry·Rz，手端局部的虚拟框架通过 ComputeIK 表达到规划参考系，再转换到 IK 连杆目标。中心高度差不能单独推出 TCP 位移。HUM-030.6 TF2、.7 四元数、.8 逆变换、.9 ComputeIK 精读、.10 运行反馈复算仍待学。

## DAY-CLOSE-20261204 · KST 12 月 3 日夜间至 12 月 4 日凌晨

现行状态 PAUSED_BY_USER，暂停在 OFFICIAL-010.7 COMPLETED / DEVELOPMENT_VERIFIED。OFFICIAL-009-UI-001.8 保持 EVIDENCE_INCOMPLETE，OFFICIAL-009-B.7 为 COMPLETED / USER_VERIFIED，UI-002.1–.4 开发通过，UI-002.5 USER_ACCEPTANCE_SKIPPED_BY_USER。OFFICIAL-011 仅登记计划，GPU_PAUSED_BY_USER。HUM-030.1–.5 初步理论完成，.6–.10 待学。[收尾总览](../../vla_project/outputs/VLA-DEMO-001/DAY-CLOSE-20261204/SUMMARY.md) · [实验及失败记录](../../vla_project/outputs/VLA-DEMO-001/DAY-CLOSE-20261204/EXPERIMENTS.md) · [下一阶段](../../vla_project/outputs/VLA-DEMO-001/DAY-CLOSE-20261204/NEXT_TASK.md)。

## OFFICIAL-013-FAST-TRACK-001 · 2026-12-04

从 OFFICIAL-012.8 COMPLETED / DEVELOPMENT_VERIFIED 恢复。OFFICIAL-013.1–.8
COMPLETED / DEVELOPMENT_VERIFIED。最终 L01–L15 全通过，147 张正式评分图像、
289 个有效世界中心估计、5 个预期 UNKNOWN，漏定位和误定位均为 0。
整体 XY 均值 0.526 mm、RMSE 0.655 mm、P95 1.070 mm、最大 1.235 mm。
实际证据在 `vla_project/outputs/VLA-DEMO-001/OFFICIAL-013/run-AX2ORh/`。
首次失败与修复保存在同阶段 ERRORS.md。VIS-001.1–.8 为工程知识条目，
个人学习进度仍未登记。项目暂停于 OFFICIAL-013.8，PAUSED_BY_USER /
GPU_PAUSED_BY_USER，OFFICIAL-014 未启动。历史独立界面验收状态保留。

## DAY-CLOSE-20261204-PM · 2026-12-04

用户明确要求下午收尾。OFFICIAL-011.1–.7、012.1–.8、013.1–.8、014.1–.8
保留 COMPLETED / DEVELOPMENT_VERIFIED。OFFICIAL-010–014 共 8,295 项冻结证据
重新核验通过；014 三会话十轮指定抓放及 S01–S18 已离线逐项核实。
保留历史用户验收状态、失败与关停问题。VIS-001.1–.8 与 HUM-030 原编号保留，
工程验证与个人学习分别登记。域 98–101 未发现业务端点；目标状态 UNKNOWN。
暂停点 OFFICIAL-014.8，PAUSED_BY_USER / GPU_PAUSED_BY_USER。
NEXT_TASK 为 DEMO-V1 最终验收准备。最终验收、录制和 π0 VLA 推理未启动。
收尾证据 `vla_project/outputs/VLA-DEMO-001/DAY-CLOSE-20261204-PM/`。
