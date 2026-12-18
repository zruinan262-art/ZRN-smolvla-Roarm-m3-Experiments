# 历史证据复核

追加前逐项通过

- vla_project/outputs/VLA-DEMO-001/OFFICIAL-FIRST-001/SHA256SUMS: 61/61 PASS, 快照 5 项, 清单 SHA256 891b227f375e6b6d41d47ccf85f04788d2c890653f5bccc51d80ba9d945daac3
- vla_project/outputs/VLA-DEMO-001/OFFICIAL-FIRST-001/OFFICIAL-007-CLOSE/SHA256SUMS: 22/22 PASS, 快照 12 项, 清单 SHA256 36f84bfe02c55b2ea1da346e6a3b423ea97e13b7fb52e3861a2afe1e440eaa24
- vla_project/outputs/VLA-DEMO-001/OFFICIAL-008/SHA256SUMS: 98/98 PASS, 快照 0 项, 清单 SHA256 d811190ce17de4b0be2249b359b4429d4409e997bf288aff256655454e03aead

追加后逐项通过

- vla_project/outputs/VLA-DEMO-001/OFFICIAL-FIRST-001/SHA256SUMS: 61/61 PASS, 快照 5 项, 清单 SHA256 891b227f375e6b6d41d47ccf85f04788d2c890653f5bccc51d80ba9d945daac3
- vla_project/outputs/VLA-DEMO-001/OFFICIAL-FIRST-001/OFFICIAL-007-CLOSE/SHA256SUMS: 22/22 PASS, 快照 12 项, 清单 SHA256 36f84bfe02c55b2ea1da346e6a3b423ea97e13b7fb52e3861a2afe1e440eaa24
- vla_project/outputs/VLA-DEMO-001/OFFICIAL-008/SHA256SUMS: 98/98 PASS, 快照 14 项, 清单 SHA256 d811190ce17de4b0be2249b359b4429d4409e997bf288aff256655454e03aead

原三份清单保留原字节。每份快照均通过当前档案的字节前缀检查。OFFICIAL-008 的原清单以工作区为基准，若本目录 original/ 下有同路径文件，使用该原件复核历史摘要。更早的两份清单继续沿用其各自快照。

本轮清单从 roarm_ws 根目录执行 sha256sum -c。
