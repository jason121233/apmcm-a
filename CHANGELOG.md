# Changelog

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
