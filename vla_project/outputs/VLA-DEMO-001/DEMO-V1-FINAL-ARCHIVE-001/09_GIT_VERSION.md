# Git 版本冻结

| 项目 | 值 |
| --- | --- |
| 验收功能版本 | DEMO-V1-BUGFIX-002 |
| 功能提交 | ceeda4f440eba004cb675a566b88c5091695d7a4 |
| 本地发布 Tag | DEMO-V1-FINAL-20261208 |
| 前一界面基准 | 782ca6dbcc381b4aa8a6eae8f61ef477785d72a5 / OPT-010 |
| 文档归档提交 | 功能提交之后独立创建，发布 Tag 固定在功能提交 |

开始归档时 HEAD 与功能提交相同，已跟踪文件无工作区差异。历史未跟踪和忽略文件保留。大视频、模型权重、数据集以及构建目录留在本地原有存储。Git 操作限于本地。

[归档前 Git 状态](evidence/git-status-before.txt) · [跟踪文件清单](evidence/tracked-at-freeze.txt) · [基准提交](evidence/baseline-commit.txt)
