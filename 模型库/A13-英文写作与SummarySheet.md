---
name: 英文写作与 Summary Sheet
code: A13
description: "APMCM 英文论文写作：章节骨架、Summary Sheet 写法、时态与术语统一、常见中式英语、数字与单位、图注与参考文献格式。"
tags: [英文写作, Summary Sheet, 时态, 术语, 图注, 参考文献]
updated: 2026-11
---

# 英文写作与 Summary Sheet

## 1. 适用场景

Phase 3 起。APMCM 英文赛默认英文；中文赛项可中文，但术语表仍要有英文对照。目标读者是"快速扫读的评委"，写作第一原则是**结论前置、数字说话**。

## 2. 数学形式（论文骨架）

| 章节 | 写什么 | 常见篇幅 |
|---|---|---|
| Summary（第一页） | 问题 → 方法 → 关键数值 → 验证 → 结论 | 1 页 |
| 1 Introduction | 背景 2 段、问题重述 1 段、我们的工作 3–5 条 | 0.75 页 |
| 2 Assumptions & Notation | 假设 4–6 条（每条一句合理性）、符号表 | 0.75 页 |
| 3 Model | 每问一节：假设 → 方程/算法 → 求解 | 4–6 页 |
| 4 Results | 表 + 图 + 解读（每图至少 2 句） | 3–4 页 |
| 5 Validation & Sensitivity | 解析/消融/网格/敏感性 | 2 页 |
| 6 Discussion | 优点 2 条、局限 2 条、推广 | 0.75 页 |
| References / Appendix | 8–15 条；代码全文 | 不限 |

**Summary Sheet 骨架（1 页，无图也可）**：

```
Title
Problem: one sentence.
Method: model name + why (one sentence each for P1/P2/P3).
Key results: P1 ... (25.02 dB → 29.07 dB, +4.05 dB over the strongest baseline); P2 ...; P3 ...
Validation: synthetic degradation test (PSNR/SSIM), ablation (3 variants),
            grid independence (GCI = 1.3%).
Sensitivity: ±20% in beta changes output by 7.3%, ranking unchanged.
Conclusion: one sentence + one application sentence.
Keywords: 4-6 terms.
```

## 3. 求解与实现（写作规则）

- **时态**：模型与算法用一般现在时（"The model assumes..."）；实验与结果用一般过去时（"We trained... The PSNR increased..."）；结论用现在时。
- **术语统一**：全文一个词表。例：`image enhancement`（不用 `image boosting`）、`transmission map`（不用 `transmission figure`）、`design variable`（不用 `design parameter` 混用）。
- **数字**：`12.3%`、`24.31 dB`、`0.872`；数字与单位之间空格（除 `%`、`°`）；千位分隔用 `,`；同一量有效位数全文一致。`from A to B (C, P%)` 必须满足 `C=A−B`、`P=C/A`，不能只改一个端点；`50.07%` 不能写成 `full/fully/complete/completely/entire/entirely/100%`（中文同理：全部/完全/彻底/全面；`full rank`、`fully connected` 这类技术搭配不算）。
- **溯源**：含 ≥12 个数的表、含 ≥3 个数的 `quote` 上方写 `% frozen-source: <path> sha256:<64hex>`；纯手填写 `% frozen-source: manual`。用 `scripts/freeze_stamp.py` 生成，别手抄哈希。
- **图注**：`Figure 3: Comparison of dehazing results on the test set. (a) Input; (b) DCP; (c) Ours. The red box marks the enlarged region.`——先说什么图，再说子图，再说标记。
- **表注**：表题在上（Table 1），图题在下（Figure 1）。
- **引用**：正文 `[3]` 或 `Author et al. [3]`；参考文献统一一种风格（IEEE 或 APA），不混用。

## 4. 参数与调优

| 项 | 建议 |
|---|---|
| 句长 | 平均 18–22 词，超过 30 词拆句 |
| 段落 | 每段 3–5 句，一段一个论点 |
| 被动语态 | 不超过 30%，方法与步骤可用被动 |
| 模糊词 | `very, quite, obviously, significantly` 慎用；`significantly` 只在有统计检验时用 |
| 缩写 | 首次出现给全称：`dark channel prior (DCP)` |
| 页数 | 全文 15–22 页（含附录），摘要必须第一页 |

## 5. 常见陷阱（中式英语清单）

- `This paper studies...` 全文每段都用，改成 `We model / We solve / The model ...`。
- `The result is very good` → 给数字：`PSNR improves by 4.05 dB over the strongest baseline`。
- `Firstly... Secondly... Finally...` 堆砌，改用 `We first / then / finally` 或分句。
- `can be seen from the figure that` 反复用，直接说现象：`Contrast is restored in (c)`。
- 主谓不一致：`The results shows` → `The results show`。
- 冠词缺失：`we propose model` → `a model`。
- 术语混用：`precision/accuracy`、`parameter/variable`、`simulate/emulate`。
- 直译"综上所述" → `In summary` 可以，但别每节都收尾。
- 单位中文残留：`米`、`秒`、`℃`（英文用 `m, s, °C`）。

## 6. 小结与延伸

交付前用三条自检：① 只看 Summary 能否复述方法与三个数字；② 全文术语是否唯一；③ 每个图是否在正文被引用且解释。延伸：A14（评审视角）、A12（图注与配色）、模板 `templates/论文/论文_en.tex`。
