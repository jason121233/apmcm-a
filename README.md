# apmcm-a · 亚太杯 A 题求解技能

**给 DSH 的 A 题专用技能（当前版本 v1.2.4）。** 先判型——图像 / 物理机理 / 几何外形优化 / 混合 / 离散调度——再按「框架 → 求解 → 论文 → 评审」推进；每一阶段都有确定性脚本检查产物、数字、图表和论文，而不是靠"看起来差不多"。

> [!WARNING]
> **不能直接用于竞赛提交。** 本技能是流程、模板与检查工具，不生产可直接提交的参赛作品。生成的文字、代码、图表与论文必须由参赛者独立理解、复核、重算并改写完善；直接提交生成内容可能违反竞赛规则与学术诚信要求。各赛事对 AI 工具的规定不同，**使用前请以当届官方规则为准**。

[快速开始](#快速开始) · [English](#english)

## 为什么 A 题需要单独一套

A 题通常带机理公式、约束优化、工程图或图像数据，常见失分点很固定：判型错、指标口径不一致、没有验证证据、论文里的数字和代码对不上。这个技能把这些要求写成清单和门禁，按题型自动加严。

## 功能

| 模块 | 内容 |
| --- | --- |
| 判型 | A1 图像 / A2 物理机理 / A3 几何优化 / A4 混合 / A5 离散调度，先判型再选必做项 |
| 18 篇模型库 | A01–A18：量纲与 PDE、参数辨识、流体与航空、传热与结构、外形优化、路径与调度、曲线拟合、图像指标 |
| 求解骨架 | `templates/求解/`：框架设计、推导、符号表、参数来源、数据核检、claim 映射、冻结数字、验证证据 |
| 论文模板 | 中文赛 / 英文赛 LaTeX 模板，含编译说明 |
| 确定性门禁 | `verify_a.py` 10 项检查，按 `--phase frame/solve/paper/review` 逐级启用 |
| 一致性检查 | 绝对化措辞、区间算术、`frozen-source` 哈希、引文与大表溯源、claim 映射 |
| 图像指标 | `image_metrics.py` 批量计算 PSNR / SSIM / 熵 / AG / 对比度 / 色彩丰富度 |
| 回归测试 | 55 项（一致性 43 / 包级 8 / CLI 4） |

## 快速开始

**环境**：DSH（技能机制）；Python ≥3.10；`numpy`、`Pillow` 必需；LaTeX（`xelatex`，中文字体按模板要求）。Windows 用 PowerShell / `pwsh`。

**安装**

```bash
git clone https://github.com/jason121233/apmcm-a.git
mkdir -p ~/.dsh/skills
cp -r apmcm-a ~/.dsh/skills/apmcm-a
```

Windows：

```powershell
robocopy .\apmcm-a "$env:USERPROFILE\.dsh\skills\apmcm-a" /MIR /XD .git __pycache__
```

新建 DSH 会话后，技能 `apmcm-a` 应可见。触发词：APMCM / 亚太杯 / A 题 / 图像增强 / 外形优化 / 机理建模 / 流体 / 传热 / 结构 / 路径规划 / 调度优化。

**第一次使用**

```bash
# 1. 复制骨架到赛题目录（论文模板只拷要用的那一份，改名为 论文.tex）
cp -r ~/.dsh/skills/apmcm-a/templates/求解 ./求解
cp -r ~/.dsh/skills/apmcm-a/templates/审稿 ./审稿
mkdir -p 论文 && cp ~/.dsh/skills/apmcm-a/templates/论文/论文_en.tex 论文/论文.tex

# 2. 判型后跑框架门禁
python ~/.dsh/skills/apmcm-a/scripts/verify_a.py --root . --phase frame

# 3. 编码完成后
python ~/.dsh/skills/apmcm-a/scripts/verify_a.py --root . --phase solve

# 4. 论文写完
python ~/.dsh/skills/apmcm-a/scripts/verify_a.py --root . --phase paper

# 5. 三席盲评后（单智能体自评用 --seats 1 显式声明）
python ~/.dsh/skills/apmcm-a/scripts/verify_a.py --root . --phase review --json
```

## 判型与能力覆盖

| 判型 | 典型题目 | 主要篇目 |
| --- | --- | --- |
| A1 图像 / 视觉 | 复原、分割、测量、指标对比 | A02 / A03 / A09 |
| A2 物理机理 | 量纲分析、PDE、参数辨识、不确定性 | A04 / A05 / A06 |
| A3 几何外形优化 | CST / Bezier / 等距偏移 + 连续优化 | A07 / A08 |
| A4 混合 | 机理 + 优化 / 图像 + 优化 | 组合上述篇目 |
| A5 离散调度 | A*、TSP / VRP、车间调度、MILP / CP-SAT | A17 / A08 |

辅助方向：流体与航空（A15）、传热与结构（A16）、曲线拟合（A18）。

## 门禁查什么

| 组 | 检查 |
| --- | --- |
| 产物 | 各阶段必备文件；`solve` 起要数据核检表；`paper` 起要 `论文.log` |
| 占位 | `\ph{}`、TODO、模板示例数字残留 |
| 数字 | 论文数字与 `求解/冻结数字.json` 一致；缺失阻断，接近不等告警 |
| 图表 | PNG 有效 DPI ≥300（无 DPI 按宽度折算） |
| LaTeX | `论文.log` 中 `!` 错误行 = 0、交叉引用无 undefined |
| 符号 | 符号表 ≥8 行，含单位 / 量纲列 |
| 指标 | A1 / A4 必须有 ≥3 种方法的 PSNR + SSIM 表 |
| 验证 | `求解/验证/` 是否有网格、解析、暴力最优、gap 或消融证据（缺失仅告警） |
| 一致性 | 绝对化措辞、区间算术、溯源哈希、引文与大表、claim 映射 |
| 评审 | 三席权重和 = 1、任一席 <70 或有阻断项即不通过 |

退出码：`0` 全过 / `1` 阻断 / `2` 参数或目录错误 / `3` 缺依赖（**未验证，不算通过**）。

## 目录

```
apmcm-a/
├─ SKILL.md              # 入口：判型、必做清单、阶段门禁、降级策略
├─ 模型库/               # A01–A18，按需读 1–3 篇
├─ templates/
│  ├─ 求解/              # 工程骨架与各类表格模板
│  ├─ 论文/              # 中文赛 / 英文赛 LaTeX 模板
│  └─ 审稿/              # 三席盲评评分卡
├─ scripts/
│  ├─ verify_a.py        # 阶段门禁
│  ├─ consistency.py     # 跨位置一致性六判据
│  ├─ freeze_stamp.py    # 生成 frozen-source 溯源戳
│  ├─ image_metrics.py   # 图像指标批处理
│  └─ tests/             # 55 项回归
└─ values/thresholds.json
```

## 环境与依赖

- Python ≥3.10；必需 `numpy`、`Pillow`；按需 `matplotlib`、`scipy`、`sympy`、`opencv-python`、`ortools`。
- LaTeX：xelatex（TeX Live / MiKTeX / Tectonic）；中文模板需 ctex + 中文字体。用 Tectonic 时加 `--keep-logs`，门禁要读 `论文.log`。
- 技能核心是 Markdown + Python，脚本可脱离 DSH 单独运行；`模型库/` 也可以直接当资料读。

## 已知边界

不承诺三维 SLAM、大模型训练、CFD–FEA 强耦合、实时闭环控制、超大规模整数规划精确解。具体见 `SKILL.md` §9。

## 合规使用与免责声明

- **仅限非商业用途。** 采用 PolyForm Noncommercial 1.0.0：个人学习、教学、科研与非营利组织内部使用均可；任何商业用途需事先获得作者书面授权。
- **不得直接提交竞赛。** 生成内容必须经过独立复核与完善，作者不对直接提交、伪造数据或违反赛规的后果负责。
- **遵守赛事规则。** 请核对当届 APMCM 关于 AI 工具、原创性与引用规范的要求，需要声明时如实声明。
- **第三方版权。** 赛题、附件、获奖论文与 LaTeX 模板归各自权利人；本仓库不附带受版权保护的赛题与论文。

## 许可

源码公开，非商业使用。完整条款见 [LICENSE](LICENSE)（PolyForm Noncommercial 1.0.0）。

> 禁止商用的许可证不属于 OSI 定义的"开源许可证"，更准确的说法是 **source-available（源码公开）**。如需商用，请先联系作者获取商业授权。

## English

**apmcm-a** is an APMCM (Asia-Pacific Mathematical Contest in Modeling) Problem A skill for DeepSeek Harness. It classifies the task into image / physical mechanism / shape optimization / mixed / discrete scheduling, then drives a four-stage workflow (frame → solve → paper → review) with templates, metric conventions, verification evidence and a deterministic Python gate (`verify_a.py`). The 18 method notes and gate scripts can also be used standalone without DSH. **Do not submit generated work directly to a contest** — outputs must be independently reviewed and rewritten. Source-available under the PolyForm Noncommercial License 1.0.0; commercial use requires a separate license.
