# apmcm-a

APMCM（亚太杯）**A 题专用**求解技能：图像 / 物理机理（流体、传热、结构、航空）/ 几何外形优化 / 混合 / 离散调度五类判型，配套指标口径、验证方式、英文论文模板与确定性门禁。

私有仓库：<https://gitee.com/james-w/apmcm-a>（`master` 分支）。

给 DSH（DeepSeek Harness）用；与通用技能 `ultramath` 互补——`ultramath` 管全竞赛通用流程，本技能管 A 题专属的判型、指标、验证与写作。

## 安装

```powershell
# Windows
Copy-Item -Recurse -Force .\apmcm-a "$env:USERPROFILE\.dsh\skills\apmcm-a"
```

安装后在 DSH 会话里应能看到 `apmcm-a` 技能；触发词：APMCM / 亚太杯 / A 题 / 图像增强 / 外形优化 / 机理建模 / 流体 / 传热 / 结构 / 路径规划 / 调度优化。

## 目录

```
apmcm-a/
├── SKILL.md               # 入口：判型、必做清单、五阶段门禁、降级策略
├── 模型库/                # A01–A18，按需读 1–3 篇
├── templates/
│   ├── 论文/              # 英文赛 / 中文赛项 LaTeX 模板 + 编译说明
│   ├── 审稿/              # 三席盲评评分卡（含 JSON 结构）
│   └── 求解/              # 工程骨架：模型推导/、符号表、数据核检、claim映射、参数来源、冻结数字、问题X/求解.py
├── scripts/
│   ├── verify_a.py        # 确定性门禁（10 项检查，退出码 0/1/2/3）
│   ├── consistency.py     # 跨位置一致性六判据（绝对化/区间/溯源/引文/大表/claim）
│   ├── freeze_stamp.py    # 生成 frozen-source 溯源戳
│   ├── image_metrics.py   # PSNR/SSIM/熵/AG/对比度/色彩丰富度 批处理
│   └── tests/             # consistency 20 项回归
└── values/thresholds.json # 阈值唯一来源
```

## 快速开始

```powershell
# 1. 复制模板到赛题目录
Copy-Item -Recurse templates\求解, templates\论文, templates\审稿 <项目目录>\

# 2. 判型后先做门禁（Phase 0）
python "$env:USERPROFILE\.dsh\skills\apmcm-a\scripts\verify_a.py" --root <项目目录> --phase frame

# 3. 编码完成后
python "$env:USERPROFILE\.dsh\skills\apmcm-a\scripts\verify_a.py" --root <项目目录> --phase solve

# 4. 论文写完（最严格）
python "$env:USERPROFILE\.dsh\skills\apmcm-a\scripts\verify_a.py" --root <项目目录> --phase paper
```

## 门禁查什么

| 检查 | 内容 | 阻断 |
|---|---|---|
| artifacts | 各阶段必备产物是否齐全 | 是 |
| placeholders | `\ph{}`、TODO、模板示例数字残留 | 是 |
| numbers | 论文数字与 `求解/冻结数字.json` 一致 | 是（缺失）/ 接近不等给 WARN |
| figures | PNG 有效 DPI ≥300；无 DPI 时按宽度 ≥1800 px 折算（<900 px 给 WARN） | 是 |
| latex | `论文.log` 中 `!` 错误行 = 0、交叉引用无 undefined | 是 |
| units | 符号表 ≥8 行、含单位/量纲列；每行单元格数与表头一致且单位列非空 | 是 |
| metrics | A1/A4 必须有 PSNR+SSIM 的 ≥3 方法指标表 | 是 |
| evidence | `求解/验证/` 是否有验证证据（网格/解析/暴力最优/gap/消融） | 否（WARN） |
| consistency | 绝对化措辞、区间算术、frozen-source 哈希、引文/大表溯源、claim 映射表 | 是 |
| review | 三席权重和=1、单席 <70 不通过 | 是（review 阶段） |

退出码：`0` 全过 / `1` 阻断 / `2` 参数或目录错误 / `3` 缺依赖（结果未验证，**不算通过**）。

检查按 `--phase` 逐级启用：`frame` 查产物与占位；`solve` 加查符号表、指标表、图片；`paper` 加查数字一致、LaTeX 日志、验证证据与跨位置一致性；`review` 加查三席评分卡；未到阶段的项记 SKIP。

`consistency` 的六个判据：绝对化措辞不得与 0–95% 的百分数同句；`from A to B (C, P%)` 须满足 `C≈A−B`、`P≈C/A`；`% frozen-source: <path> sha256:<64hex>` 必须与源文件一致；含 ≥3 个数的 `quote` 必须声明溯源；含 ≥12 个数的表必须写 `frozen-source`（可带 sha256）或 `frozen-source: manual`；claim 映射表的“信中数字”必须等于冻结键。溯源戳用 `python "$env:USERPROFILE\.dsh\skills\apmcm-a\scripts\freeze_stamp.py" 求解\问题2\结果\表5.csv` 生成，粘在表/引文上一行。

## 能力覆盖

| 方向 | 篇目 | 说明 |
|---|---|---|
| 图像/视觉 | A02/A03/A09 | 复原、分割、测量、指标与显著性 |
| 物理机理 | A04/A05/A06 | 量纲、PDE、参数辨识与不确定性 |
| 流体/航空 | A15 | 绕流、管网、翼型、Breguet、CFD 选型 |
| 传热/结构 | A05/A16 | 三类边界/辐射/相变；梁/桁架/屈曲/SIMP |
| 几何优化 | A07/A08 | CST/Bezier/等距偏移 + 连续优化器 |
| 路径/调度 | A17/A08 | A*、TSP/VRP、车间调度、MILP/CP-SAT、gap |
| 曲线拟合 | A18/A06 | OLS/加权/稳健/正则、CV、外推边界 |

不承诺：三维 SLAM、深度学习大模型训练、CFD-FEA 强耦合、实时闭环控制、超大规模整数规划精确解（见 `SKILL.md` §9）。

## 图像指标批处理

```powershell
python scripts\image_metrics.py --ref data\gt --methods dcp=out\dcp ours=out\ours --csv 指标.csv --json 指标.json
```

## 环境

- Python ≥3.10；`numpy`、`Pillow` 必需；`matplotlib`（画图，缺失时模板脚本用 Pillow 兜底）、`scipy`（优化/拟合/统计）、`sympy`（量纲）、`opencv-python`（图像算子）、`ortools`（CP-SAT 调度）按需安装：
  `pip install numpy pillow matplotlib scipy sympy opencv-python ortools`
- DSH 自带运行时可直接用：`%USERPROFILE%\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe`（自带 numpy/Pillow，无 matplotlib/scipy）。
- LaTeX：xelatex（TeX Live / MiKTeX / Tectonic 均可）；中文模板需 ctex + 中文字体。两套模板已用 Tectonic 0.17 实测编译通过（英文 3 页、中文 3 页，0 error）。

## 许可

MIT，见 `LICENSE`。
