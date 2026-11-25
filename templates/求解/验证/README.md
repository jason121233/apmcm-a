# 验证证据（Phase 2.5 与论文第 5 章共用）

按题型放对应证据。文件名随意，但内容必须是**可核对的数值**，不是"已验证"这类结论口号：

| 题型 | 必放 | 建议数据形式 |
|---|---|---|
| A1 图像 | 消融表 + 失败案例 ≥2 例 | `消融.csv`（variant,psnr_db,ssim,entropy_bit）；`失败案例.md`（图名、现象、归因） |
| A2 机理/物理 | 网格/步长无关性 + 解析或守恒对照 | `网格无关性.csv`（h,key_quantity,rel_change,gci_pct）；`解析对照.csv`（x,num,exact,err） |
| A3 几何优化 | 小实例穷举或独立算法对照 + 约束可行性 | `小实例.csv`（n,z_brute,z_ours）；`可行性.md`（最大约束违背量） |
| A5 离散优化 | 暴力最优或 LP 下界 + 多种子统计 | `下界.csv`（n,z_lb,z_ub,gap_pct）；`种子统计.csv`（seed,obj,feasible） |

口径以 `values/thresholds.json` 的 `verification.*` 与 `optimization.*` 为准：网格/步长相对变化 ≤2%；两路独立复算分歧 <10% 判 PASS、10–30% 进证据仲裁、>30% 回退 Phase 2；A5 的 gap ≤2%，或明确写"未证明最优"；约束违背量 = 0。

`verify_a.py` 的 `evidence` 项只查本目录是否有 `README.md` 之外的文件（WARN 级，不阻断）；把这里的数值同步进论文第 5 章，论文才有"验证"而不是"声称"。
