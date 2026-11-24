# Changelog

## v1.1.0 — 2026-11-24

针对"硬核 A 题"画像补齐机理/离散优化能力：原版偏图像与几何，流体、结构、路径规划、调度、通用拟合覆盖不足。

### Added

- `A15 流体力学与航空`：绕流/管网/翼型、阻力积分、边界层、薄翼理论、Breguet、CFD 与代理模型选型。
- `A16 结构与固体力学`：梁/桁架有限元、强度刚度屈曲三校核、SIMP 拓扑优化、手算与网格收敛基准。
- `A17 路径规划与调度优化`：A*/Dijkstra、TSP 2-opt、MTZ/big-M 整数规划、CP-SAT、LP 下界与 gap、甘特图。
- `A18 曲线拟合与数据建模`：多项式/加权/稳健 RANSAC/Ridge、R²_adj、AIC、K 折 CV、外推边界。
- `SKILL.md` §9 能力矩阵：逐项标注 16 个方向/模型的覆盖度与不承诺边界（SLAM、大模型训练、CFD-FEA 耦合等）。
- `verify_a.py` 新增 `evidence` 检查（`求解/验证/` 是否有验证证据），题型识别扩展到 A5。
- `values/thresholds.json` 新增 `optimization`（gap≤2%、多起点≥5、启发式≥10 种子、约束违背≤1e-6）与 `fitting`（5 折 CV、样本/参数≥5）。

### Changed

- 判型从 A1–A4 扩为 A1–A5：A2 增加流体/传热/结构子型，A5 为路径规划/调度/分配；必做清单同步扩为五类。
- `A05` 增加辐射、接触热阻、相变 Stefan、各向异性、肋片边界与对应陷阱。
- `A08` 增加整数规划建模模板（指派/背包/覆盖/big-M/MTZ）、LP 下界与 gap、多目标归一化与 hypervolume。
- `A11` 验证表增加 A5，补离散验证（暴力/LP 下界/gap/多种子）。
- `A12` 增加甘特图与路径图规范；`A14` 扣分点扩到 24 条（新增 A4/A5 与 A2 子领域）。
- `templates/求解/模型推导/框架设计.md` 增加子型与规模/验证基准；`问题X_数学推导.md` 增加 A5 决策变量/约束/gap 区块。
- `verify_a.py` 的 `units` 检查加严：每行单元格数须与表头一致，单位/量纲列不得为空。
- README 更新五类分型、能力覆盖表、9 项门禁与 OR-Tools 依赖。

### Verified

- 原 v1.0.0 全部回归通过：合成 A1 工程四阶段 exit 0；8 组反例 exit 1；两套论文模板 Tectonic 0.17 编译 0 error。
- 新增 A5 合成工程（题型 A5 + `求解/验证/`）在 `review` 阶段 exit 0，`metrics` 正确 SKIP，`evidence` PASS。
- 新文档代码抽测：桁架反力平衡、A* 绕障不穿墙、二次拟合 R²=0.998、RANSAC 抗离群、闭合轮廓常压合力为 0；RK4 步长减半误差约降 17 倍（四阶）；退火解二次目标到 3.5e−7。
- 单位表行校验反例（某行缺单位单元格）`solve` exit 1；合法符号表 `solve` exit 0。

## v1.0.0 — 2026-11-24

首个版本，针对 APMCM A 题（机理 / 图像 / 外形优化）从通用 UltraMath 流程中拆出 A 题专线。

### Added

- `SKILL.md`：A1/A2/A3/A4 四类判型、三类必做清单、五阶段门禁、2026 英文赛 4 天时间表、7 条降级路径。
- `模型库/`：A01–A14 共 14 篇，覆盖分型、图像退化与复原、特征与几何测量、量纲分析、PDE、参数辨识、参数化与外形优化、优化器、评价指标、敏感性、验证、图表、英文写作、评审对照。
- `templates/论文/`：英文赛与中文赛项两套 LaTeX 模板（摘要第一页、无目录、图下表上）。
- `templates/审稿/评分卡.md`：六维权重、85/70 阈值、三席盲评 JSON 结构。
- `templates/求解/`：框架设计、符号与单位表、参数来源表、冻结数字、进度、推导模板、可运行脚本骨架。
- `scripts/verify_a.py`：8 项确定性门禁（产物/占位/数字/图 DPI/LaTeX 日志/单位表/A1 指标表/评分卡），退出码 0–3。
- `scripts/image_metrics.py`：PSNR/SSIM/信息熵/平均梯度/对比度/色彩丰富度批处理，支持多样本聚合与 Wilcoxon。
- `values/thresholds.json`：阈值唯一来源。

### Verified

- `verify_a.py`：合成样例工程（A1、10 行符号表、7 个冻结数字、3 行指标表、300 dpi 图、三席评分卡）在 `frame/solve/paper/review` 四阶段均退出 0；直接拷贝 `templates/求解` 的新工程在 `frame` 阶段 0 fail；`\ph{}` 残留、LaTeX `!` 错误、指标表不足 3 行、缺 seat、数字不一致、缺图、符号表缺单位列、符号表不足 8 行等反例均退出 1 并命中预期检查项。
- `image_metrics.py`：单图与 `--ref/--methods` 批处理均通过，CSV/JSON 正常；`--max-val 1` 与 `255` 的 PSNR 一致；尺寸不一致时自动对齐。DSH runtime 无 scipy 时 Wilcoxon 降级为提示文本。
- `templates/论文/`：`论文_en.tex`、`论文_zh.tex` 用 Tectonic 0.17 实测编译通过（各 3 页、0 error、0 Overfull hbox）。
- `templates/求解/问题X_求解.py`：有/无 matplotlib 两种环境均能产出 `结果/指标.csv` 与 300 dpi `图片/曲线.png`。
