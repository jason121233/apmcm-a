# apmcm-a

APMCM（亚太杯）**A 题专用**求解技能：图像 / 物理机理（流体、传热、结构、航空）/ 几何外形优化 / 混合 / 离散调度五类判型，配套指标口径、验证方式、英文论文模板与确定性门禁。

私有仓库：<https://gitee.com/james-w/apmcm-a>（`master` 分支）。

给 DSH（DeepSeek Harness）用；与通用技能 `ultramath` 互补——`ultramath` 管全竞赛通用流程，本技能管 A 题专属的判型、指标、验证与写作。当前版本 **v1.2.4**（变更见 `CHANGELOG.md`）。

## 安装

```powershell
# Windows（在仓库父目录执行；robocopy 返回码 < 8 即成功，/MIR 会清掉安装副本里的多余文件）
robocopy .\apmcm-a "$env:USERPROFILE\.dsh\skills\apmcm-a" /MIR /XD .git __pycache__
```

> 不要用 `Copy-Item -Recurse .\apmcm-a <目标>`：目标目录已存在时 PowerShell 会把源文件夹整个套进目标里，变成 `apmcm-a\apmcm-a\`。

安装后在 DSH 会话里应能看到 `apmcm-a` 技能；触发词：APMCM / 亚太杯 / A 题 / 图像增强 / 外形优化 / 机理建模 / 流体 / 传热 / 结构 / 路径规划 / 调度优化。

## 目录

```
apmcm-a/
├── SKILL.md               # 入口：判型、必做清单、五阶段门禁、降级策略
├── 模型库/                # A01–A18，按需读 1–3 篇
├── templates/
│   ├── 论文/              # 英文赛 / 中文赛项 LaTeX 模板 + 编译说明
│   ├── 审稿/              # 三席盲评评分卡（含 JSON 结构）
│   └── 求解/              # 工程骨架：模型推导/、符号表、数据核检、claim映射、参数来源、冻结数字、验证/（证据骨架）、问题X/求解.py
├── scripts/
│   ├── verify_a.py        # 确定性门禁（10 项检查，退出码 0/1/2/3）
│   ├── consistency.py     # 跨位置一致性六判据（绝对化/区间/溯源/引文/大表/claim）
│   ├── freeze_stamp.py    # 生成 frozen-source 溯源戳
│   ├── image_metrics.py   # PSNR/SSIM/熵/AG/对比度/色彩丰富度 批处理
│   └── tests/             # 55 项回归（consistency 43 / 包级 8 / CLI 4）
└── values/thresholds.json # 阈值唯一来源
```

## 快速开始

```powershell
# 1. 复制模板到赛题目录（只拷要用的那一份论文模板并改名：整目录拷会把未填的 论文_en/zh.tex 一起带进 论文/，门禁必 FAIL）
New-Item -ItemType Directory -Force "<项目目录>\论文" | Out-Null
$s = "$env:USERPROFILE\.dsh\skills\apmcm-a\templates"
Copy-Item -Recurse "$s\求解", "$s\审稿" "<项目目录>\"
Copy-Item "$s\论文\论文_en.tex" "<项目目录>\论文\论文.tex"      # 中文赛项改用 论文_zh.tex

# 2. 判型后先做门禁（Phase 0）
python "$env:USERPROFILE\.dsh\skills\apmcm-a\scripts\verify_a.py" --root <项目目录> --phase frame

# 3. 编码完成后
python "$env:USERPROFILE\.dsh\skills\apmcm-a\scripts\verify_a.py" --root <项目目录> --phase solve

# 4. 论文写完（最严格）
python "$env:USERPROFILE\.dsh\skills\apmcm-a\scripts\verify_a.py" --root <项目目录> --phase paper

# 5. 三席盲评后（单智能体自评用 --seats 1 显式声明）
python "$env:USERPROFILE\.dsh\skills\apmcm-a\scripts\verify_a.py" --root <项目目录> --phase review --json
```

## 门禁查什么

| 检查 | 内容 | 阻断 |
|---|---|---|
| artifacts | 各阶段必备产物是否齐全（`solve` 起含 `数据核检表.md`；`paper` 起含 `论文.log`） | 是 |
| placeholders | `\ph{}`、TODO、模板示例数字残留 | 是 |
| numbers | 论文数字与 `求解/冻结数字.json` 一致（比对前剥千分位逗号与 LaTeX 注释） | 是（缺失）/ 接近不等给 WARN |
| figures | PNG 有效 DPI ≥300；无 DPI 时按宽度 ≥1800 px 折算（<900 px 给 WARN） | 是 |
| latex | `论文.log` 中 `!` 错误行 = 0、交叉引用无 undefined | 是 / 日志要求 Rerun 给 WARN |
| units | 符号表 ≥8 行、含单位/量纲列；每行单元格数与表头一致且单位列非空 | 是 |
| metrics | A1/A4 必须有 PSNR+SSIM 的 ≥3 方法指标表 | 是 |
| evidence | `求解/验证/` 是否有验证证据（网格/解析/暴力最优/gap/消融） | 否（WARN） |
| consistency | 绝对化措辞、区间算术、frozen-source 哈希、引文/大表溯源、claim 映射表 | 是 |
| review | 三席权重和=1、分数 0–100、任一席 <70 或 `blocking` 非空不通过、三席维度名一致 | 是（review 阶段） |

`review` 另有只告警不阻断的几条：同一维度席间极差 >20（带证据重评，不取平均）；评分卡里声明的 `weighted_total` 与按权重重算差 >0.05；`verdict` 与档位不符；某维缺证据；总分≥85 但该席有一维 <70（按 pass 计）；两席评分向量完全相同（核对独立性）；`seat` 字段与文件名不符。分数线只发 award 档的**提示**，不代填分数。

退出码：`0` 全过 / `1` 阻断 / `2` 参数或目录错误 / `3` 缺依赖（结果未验证，**不算通过**）。

检查按 `--phase` 逐级启用：`frame` 查产物与占位；`solve` 加查数据核检表、符号表、指标表、图片，并对解算脚本做语法检查（`求解/**/*.py` 用 `compile()` 编译，语法错或仍是 `raise NotImplementedError` 骨架即 FAIL）、要求结果 CSV 至少有一行数据；`paper` 加查数字一致、LaTeX 日志、验证证据与跨位置一致性；`review` 加查三席评分卡；未到阶段的项记 SKIP。

阈值文件缺失时用内置默认值（不报警）；文件存在但 JSON 坏了，会打 `[WARN]` 并在报告里加一条 `config` 告警，仍然用默认值——不会因为写错一个逗号就悄悄换掉判定口径。

`consistency` 的六个判据：`full/fully/complete/completely/entire/entirely/100%/全部/完全/彻底/全面` 不得与 0–95% 的百分数同句（只豁免多词技术搭配：`full rank`/`full width`/`fully connected`/`fully developed`/`perfectly matched`/`entire domain`、`完全发展`/`完全匹配层`/`完全燃烧`/`满负荷` 等；`fully electrified`、`完全电气化` 不豁免）；`from A to B (C, P%)` 须满足 `C≈A−B`、`P≈C/A`（容差 0.5%）；`% frozen-source: <path> sha256:<64hex>` 必须与源文件一致；含 ≥3 个数的 `quote` 必须声明溯源；含 ≥12 个数的表必须写 `frozen-source`（可带 sha256）或 `frozen-source: manual`，戳在表前 8 行内或表体内部皆可；claim 映射表的"信中数字"必须等于冻结键（只在 `求解/` 内找表，没有 `求解/` 时只看 `论文/`，不向兄弟目录递归）。数字核对只扫 `论文.tex` 及其 `\input`/`\include` 引用的分章文件，未被引用的旧草稿不参与（`\input{0.摘要}` 这类带点号的文件名按字符串补 `.tex`，不会被 `with_suffix` 误解析成 `0.tex`）。溯源戳在项目根目录执行 `python "$env:USERPROFILE\.dsh\skills\apmcm-a\scripts\freeze_stamp.py" 求解\问题2\结果\表5.csv` 生成，粘在表/引文上一行。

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
- LaTeX：xelatex（TeX Live / MiKTeX / Tectonic 均可）；中文模板需 ctex + 中文字体。两套模板已用 Tectonic 0.17 实测编译通过（英文 3 页、中文 3 页，0 error）。**门禁要读 `论文.log`，用 Tectonic 时加 `--keep-logs`**：`tectonic -X compile 论文.tex --keep-logs`。

## 许可

MIT，见 `LICENSE`。
