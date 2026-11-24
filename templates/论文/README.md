# 论文模板使用说明（apmcm-a）

## 1. 选哪个模板

| 赛项 | 模板 | 编译 |
|---|---|---|
| APMCM 英文赛（11 月） | `论文_en.tex` | `xelatex 论文.tex` 两遍 |
| APMCM 中文赛项（6 月） | `论文_zh.tex` | `xelatex 论文.tex` 两遍（需 ctex + 中文字体） |

复制到 `PROJECT_ROOT/论文/` 后再改，**不要直接改技能目录里的模板**。

两套模板均已用 Tectonic 0.17 实测编译：英文 3 页、中文 3 页，`!` 错误 0 处、Overfull hbox 0 处；中文模板在 Tectonic 下自动回退 Fandol 字体。

## 2. 硬规则

- 摘要必须在第一页；**不设目录**（模板已无 `\tableofcontents`）。
- 图题在下、表题在上；图内不放标题（标题只写 `\caption`）。
- 正文用 `\ref` / `\eqref` 做交叉引用，编号交给 LaTeX（模板未加载 `cleveref`；要用 `\cref` 需自行在 `hyperref` 之后加 `\usepackage{cleveref}`）。
- 红色方括号 `\ph{...}` 一律替换；`verify_a.py` 会检测残留并判 FAIL。
- 模板里的示例数字（29.07 / 25.02 / 0.872 / 7.42 / +4.05 / 1.3%）是**假的**，必须换成 `求解/冻结数字.json` 里的真实值；模板示例与模板冻结文件彼此自洽，是为了让你看清"摘要数字 = 冻结键"的对应关系。
- 含 ≥12 个数的表、含 ≥3 个数的 `quote`，上方写 `% frozen-source: <path> sha256:<64hex>`；纯手填写 `% frozen-source: manual`。用 `python "$SKILL_ROOT/scripts/freeze_stamp.py" 源文件` 生成，不能手算哈希。

## 3. 编译

```bash
xelatex 论文.tex
xelatex 论文.tex      # 第二遍补齐交叉引用与页码
```

没有 xelatex 时可用 Tectonic（单文件、自动拉包）。**门禁要读 `论文.log`，必须加 `--keep-logs`**：

```bash
tectonic -X compile 论文.tex --keep-logs
```

检查日志：`论文.log` 中以 `!` 开头的错误行必须为 0：

```bash
python "$SKILL_ROOT/scripts/verify_a.py" --root . --phase paper
```

## 4. 没有 TeX 怎么办

按 SKILL.md §8 降级：交 `.tex` + 编译命令 + 在 `运行说明.md` 写明"本机未安装 TeX，未编译"。禁止伪造 PDF。

推荐安装方式（任选其一）：TeX Live（完整）、MiKTeX（Windows 图形安装）、Tectonic（单文件，首次编译自动拉包但需要网络）。

中文字体缺失时：`ctexart` 加 `fontset=fandol` 用 TeX Live 自带字体：

```latex
\documentclass[11pt,a4paper,UTF8,fontset=fandol]{ctexart}
```

## 5. 图表

- 图片放 `论文/figures/`，命名用英文小写下划线（`dehaze_compare.png`），不要中文名。
- 生成图时 `dpi=300, bbox_inches="tight"`，图内不写 `set_title`。
- 对比拼图统一裁同一区域，缩放框要在原图中画出来。
- 每个 `\includegraphics` 的宽度不要超过 `\linewidth`。

## 6. 参考文献

英文赛用 IEEE 或 APA（全文统一一种）；中文赛项用 GB/T 7714-2015。正文必须真引用，禁止堆未引用文献。
