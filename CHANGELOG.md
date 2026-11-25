# Changelog

## v1.2.4 — 2026-11-25

对照 `dsh-ultramath` 的 0.7.5 补修（`4e298d7`）：两个真 bug（段落规则在 CLI 路径上恒返回 0、混合语言假绿）+ 一处表述失实。A 题逐条核查，**结构上 2 条 N/A**，但"表述失实"这条本包也有，连带修掉一处同类误杀。

### 对照结论

| 4e298d7 的问题 | A 题判定 | 依据 |
|---|---|---|
| `extract_prose_en` 丢空行 → 段落规则在真实提取路径上永远返回 0 | 不适用（纪律已落地） | 本包没有段落统计/文风打分，`consistency` 的句子窗按句末标点切（`_sentences`），与段落边界无关。但"规则只在辅助函数里生效"的同类风险，已用 `test_all_six_criteria_fire_through_public_entry` 固化：六条判据必须都能从公开入口 `check_consistency()` 触发 |
| 中文优先 → 英文论文夹少量中文即被整体判中文、100 分假绿 | 不适用 | 本包无语言路由；中英模板共用同一套判据，`check_numbers` 的摘要锚点同时认 `Summary`/`摘要`/`Abstract`，不存在"某种语言优先"的整体误判 |
| "测完"说成已过真实语料验证 | **本包有同类** | v1.2.2 写"中英模板仍 3 页 0 error（模板未改）"——那是推断，未重跑。本轮实跑 Tectonic 0.17：`论文_en.tex` 3 页 0 error、`论文_zh.tex` 3 页 0 error，现为实测 |

### Fixed

- **绝对化措辞的技术搭配豁免不完整（同类误杀）** — 原豁免只有英文 12 个搭配，`完全发展湍流`、`完全匹配层`、`完全燃烧`、`完全弹性碰撞`、`满负荷`、`fully developed`、`perfectly matched`、`complete combustion` 这类工程惯用语一旦与 <95% 的数同句就误杀（如"完全发展湍流中换热效率提升 50.07%"）。现豁免表只收**多词固定搭配**：英文补 `fully developed/turbulent/mixed/resolved/coupled`、`perfectly matched/mixed/conducting`、`complete combustion/mixing/fusion`、`completely mixed/developed`、`full load/field/length/color`；中文补 `完全发展/完全湍流/完全混合/完全燃烧/完全弹性/完全非弹性/完全匹配层/完全二部图/完全图/完全偏振/完全相干/完全润湿/满负荷`。真断言（`fully electrified`、`完全电气化`）不豁免，测试成对守住。

### Added

- consistency 新增 4 项：中文技术搭配豁免 5 例、英文技术搭配豁免 3 例、真断言在豁免扩充后仍 FAIL 2 例、六判据公开入口齐发 1 项。

### Changed

- SKILL §5 ① 与 README consistency 段：豁免口径改为"只豁免多词固定搭配"并列出中英文清单，避免被当成"看到 full 就放行"。
- 版本 1.2.3 → 1.2.4；阈值数值未动。

### Verified（全部为本轮实跑）

- `python -m unittest discover -s scripts/tests` → **55 passed**（consistency 43 / 包级 8 / CLI 4）。
- Tectonic 0.17 实编译两套模板：`论文_en.tex` **3 页 0 error**、`论文_zh.tex` **3 页 0 error**（日志 `^!` 计数为 0）。
- 四阶段端到端夹具仍全 exit 0；11 组旧反例仍全 exit 1。
- 豁免扩充后回归确认：`完全发展湍流…50.07%` PASS、`完全匹配层…50.07%` PASS、`完全电气化…覆盖率 50.07%` 仍 FAIL。

## v1.2.3 — 2026-11-25

对照 `dsh-ultramath` 0.7.5（`49e9833`）的四项改动逐条核查本包：**4 条均不适用**（证据见下），但其中一条的**原则**在 A 题有对应缺口，已落地。

### 对照结论（4 条 N/A，写明依据以免下轮重查）

| 0.7.5 改动 | A 题判定 | 依据 |
|---|---|---|
| `check_ai_taste` 英文真正判定 | 不适用 | 本包 10 项检查里没有 `ai_taste`（`ALL_CHECKS` 无此项），无中英文语言路由可修 |
| `gates.py paper` 与 `verify_all` 同口径、非 paper 传 `--soft` → exit 2 | 不适用（原则适用） | 本包只有 `verify_a.py` 单一入口，`consistency.py` 无 CLI，不存在两套判定分歧；但"开关不得静默失效"已落到 `--allow-missing` |
| 文档/预设/版本同步 | 部分适用 | 本包无 `presets`；实际缺口是 `--allow-missing` 从未写进 SKILL/README → 本轮补齐 |
| bench 自检把 `find_spec("PIL")` 当依赖 | 不适用 | `verify_a.py` 用 `from PIL import Image` 真实 import（缺依赖 → SKIP + 退出码 3），`image_metrics.py` 同；无桩可骗过 |
| 顺带修的"按 `\n` 切句劈碎整句" | 不适用 | `consistency._sentences` 按句末标点切（`[。！？]|[.!?](?=\s+[A-Z0-9\\(])`），硬换行落在句内不影响判定 |

### Fixed

- **`--allow-missing` 在无效阶段静默** — 该开关四项各有生效阶段（`compile`/`numbers` 自 `paper`，`units`/`figures` 自 `solve`）；在更早阶段传入原本是空操作、无任何提示，容易误以为"已免除"。现给一条 `config` WARN：`--allow-missing compile has no effect at phase 'frame'; the exempted check starts at phase 'paper'`。不升级为 exit 2，因为跨阶段共用一条命令行是合理用法。
- **文档可执行性** — SKILL §5 里 `freeze_stamp.py` 示例多了一个引号（`...表5.csv"`），照抄会拼出错误路径；已删。

### Added

- `scripts/tests/test_verify_cli.py`（4 项）— 无效阶段 `--allow-missing` 必须留 WARN、有效阶段不多嘴、`--root` 指错层给 `did you mean`、`--seats 0` 拒绝。
- SKILL §5 补 `--allow-missing` / `--skip` 的语义与生效阶段（此前只在 `--help` 里）。

### Changed

- 版本 1.2.2 → 1.2.3（thresholds / SKILL metadata / README / 本文件）；阈值数值未动。
- README 测试项数改为 51（consistency 39 / 包级 8 / CLI 4）；`test_package.py` 必需文件清单加入 CLI 测试。

### Verified

- `python -m unittest discover -s scripts/tests` → **51 passed**。
- 端到端夹具四阶段仍全 exit 0；11 组旧反例仍全 exit 1。
- 阈值文件损坏、兄弟目录 claim 污染、`\input{0.摘要}` 等 v1.2.2 判据复跑无回归。

## v1.2.2 — 2026-11-25

拿 `dsh-ultramath` 0.7.4 的深度审查报告（P0 11 / P1 13 / P2 5 / P3 6，共 35 条）逐条对照本包：**13 条同构且真实存在（P0-9 只命中"源码编码"这半条），已修**；其余 22 条经核实不适用——本包没有证据白名单/仲裁（P0-1/2）、评审闭环账本（P0-3）、`check_ai_taste`（P0-5）、verifier-report（P1-14）、`auditSkillTree`（P1-15）、锁与 retire（P1-16/17）、`GIT_*` 子进程（P1-18）、`freeze_stamp` 迁移（P1-19）、`presets`（P1-21/22）、benchmarks（P2-28、P3-31）、`TROUBLESHOOTING`/`ARCHITECTURE`（P3-32/34）、Node 版 `validate-package.mjs`（P1-24 的机制，判据已由 `test_package.py` 覆盖）；另有几条 A 题本就满足（`--expect` 上限语义 P0-6、`\input` 递归 P1-13 前半、BOM/GBK 兼容 P1-20、测试用 `Path` P2-27、`__main__` 在末尾 P2-29）。不改设计意图、目录结构与阈值数值。

### Fixed

- **claim 搜索越界（对照 C 的 P0-11）** — `consistency._check_claims` 原先在没有 `求解/` 时退回 `workspace.rglob("*.csv")`，论文放在 `%TEMP%` 或共享目录时会把**别的项目**残留的 `letter_claims.csv` / `冻结数字.json` 当本项目产物，报出并不存在的"冻结键不存在"。现只认 `<工作区>/求解/`，没有则只看论文目录本身；论文目录内的映射表照查。
- **`\input` 后缀误判（对照 C 的 P1-13）** — `candidate.with_suffix(".tex")` 会把 `\input{0.摘要}` 解析成 `0.tex`（把 `.摘要` 当成后缀），整章被跳过、判据静默漏检。改为按字符串补 `.tex`；`iter_tex_files()` 公开，供 `verify_a` 复用。
- **阈值静默回落（对照 C 的 P0-8）** — `_load_cfg` 遇到 JSON 解析失败/顶层非对象时静默用内置默认，改过 `awardScore=90` 也会被悄悄换回 85。现在约定位置**无文件**不报警，文件**存在但坏了**打 stderr `[WARN]` 并在报告加 `config` WARN，仍用默认值。
- **代码类假通过（对照 C 的 P0-4）** — `check_artifacts` 原先对 `求解/**/*.py` 只查文件在，语法都过不了也算过；现在 `compile()` 语法检查（`SyntaxError` → FAIL）、仍是 `raise NotImplementedError` 骨架（含"在此实现你的模型"）→ FAIL、结果 CSV 只有表头或全空 → FAIL。
- **评分卡校验缺口（对照 C 的 P0-10 / P1-23）** — 新增：三席维度名必须一致（不一致 → FAIL，否则"同维极差"无从比较）；award 档要求**该席无单维 < floor**（总分 88 但写作 50 只按 pass 计并告警）；两席评分向量完全相同 → WARN（核对独立性）；`seat` 字段与文件名不符 → WARN。`score` 为 NaN/Inf/字符串/布尔时由既有 0–100 判定拒绝（`0 <= nan <= 100` 为假），错误文案改为"finite number in 0-100"。
- **摘要锚点（对照 C 的 P1-12）** — 锚点扩为 `Summary|Abstract|摘要` 标题与 `abstract|summary` 环境；摘要块先剥掉 `\input`、`\vspace`、`\ref`、`\cite` 等"参数永不是数字"的命令再取数，避免 `0.摘要`、`1em` 被当数字做近似比对。
- **数字核对范围** — `check_numbers` 改为只扫主文件 + `\input` 链（无 `论文.tex` 时退回全部 `.tex`），旧草稿里残留的旧数不再能把缺失值"补"上。
- **编码与行尾（对照 C 的 P0-9 后半 / P2-25）** — `read_text` / `_read_text` 统一 `UTF-8(BOM) → GB18030 → GBK`，并归一化 `\r\n`/`\r` → `\n`；新增 `.gitattributes`（`* text=auto eol=lf` + 二进制标记），Windows 下 `core.autocrlf=true` 不再改写行尾。
- **证据目录空转** — `check_evidence` 把 `README.md` 排除在证据之外（模板 `templates/求解/验证/README.md` 自带说明，不能被当成"已有证据"而直接 PASS）。
- **LaTeX 日志** — 新增重复 label（`Label ... multiply defined`）WARN，避免 `\ref` 指错位置却全绿。
- **`--root` 误用提示** — 目录既无 `求解/` 又无 `论文/` 时，若子目录里有，报错信息直接给 `did you mean --root <子目录>`。

### Added

- `templates/求解/验证/README.md` — Phase 2.5 证据的目录骨架与各型数据列（A1/A2/A3/A5），补上"交付清单要求 `求解/验证/` 但没人生产"的断链。
- `.gitattributes` — LF 归一 + 二进制标记。
- `scripts/tests/test_package.py`（8 项，对照 C 的 P1-24 / P3-35 / P1-15 的判据）— 版本三载体一致（thresholds/SKILL/CHANGELOG/README）、必需文件齐全、模型库 A01–A18 连续且非空、`\ph{}` 闭合、文档里的 `scripts/*.py` 路径真实存在、模板不含门禁残留词、测试文件的 `__main__` 在末尾、`.gitattributes` 生效。
- `test_consistency.py` 新增 4 项 — 兄弟目录 claim 污染必须忽略、论文目录内 claim 照查、`\input{0.摘要}` 点号文件名可解析、`iter_tex_files` 追踪 `\input` 链。

### Changed

- `SKILL.md` §3：Phase 2 门禁写清"`compile()` 语法检查 + 产物非空"，Phase 4 写清"award 要求该席无单维 <70 + 三席维度名一致"；§7 交付清单指向 `templates/求解/验证/README.md`；阈值加载行为、数字核对范围、claim 搜索范围同步。
- `README.md`：门禁表 review 行、`solve` 阶段说明、阈值损坏行为、claim/`\input` 解析细节、测试项数（39 + 8）。
- `templates/审稿/评分卡.md` §3：award 条件补"该席无单维 <70"，补维度名一致与"两席同分核对独立性"。
- 版本号 1.2.1 → 1.2.2（`values/thresholds.json`、`SKILL.md` metadata、`README.md`、本文件）；阈值数值一个未改。

### Verified

- `python -m unittest discover -s scripts/tests` → **47 passed**（39 consistency + 8 package）。
- 端到端夹具 `%TEMP%\apmcm_a_e2e`（四阶段）：`frame/solve/paper/review` 全 exit 0；本轮新增的 award 细分只把 seat-c 的 `model=60` 从"award 档"降为"pass 档 + WARN"，仍 exit 0。
- 反例复跑：兄弟目录 claim 污染旧版 FAIL / 新版 PASS；`\input{0.摘要}` 旧版漏检 / 新版 FAIL 并指到 `0.摘要.tex`；坏阈值文件新版多 `config` WARN；语法错/骨架桩/空结果 CSV 均 FAIL。
- 中英模板 Tectonic 0.17 仍 3 页 0 error（模板未改）。

## v1.2.1 — 2026-11-25

对 v1.2.0 的 42 个文件做全量深审，修规则冲突、实现与文档不一致、误报/漏报、模板示例数字不自洽。不改设计意图与目录结构。

### Fixed

- **门禁与规则不一致**
  - `check_review` 原先比的是三席**加权总分**极差，而 SKILL/评分卡写的是"同维席间极差 >20"；改为逐维度比对极差。原先完全不看 `blocking`，现 `blocking` 非空直接 FAIL（评分卡 §3 的规定终于落地）。新增 `weighted_total` 与按权重重算差 >0.05、`verdict` 与档位不符、某维缺证据三条 WARN。
  - 单席自评原来无合规出口（门禁固定要 3 份 seat）；新增 `--seats N`，`--seats 1` 显式声明单席自评并留 WARN，权重/阈值/blocking 照查。
  - `数据核检表.md` 文档写"A1 与 A2/A5 都不能跳过"，门禁却不查、交付清单又写"附件多时必填"；统一为 `solve` 阶段起必查，文档同步。
  - SKILL A3 写"≥3 组初值"，`thresholds.optimization.multistart=5`；统一为 ≥5。
  - `SKILL.md` §9 航空一行标"完整"却排除 6-DOF/控制律，改为"部分"，与能力声明一致。
- **consistency 判据缺陷**
  - 表格溯源戳写在 `\begin{table}` 之后（表体内部）时认不出来 → 误报 FAIL：原先只看表前 8 行，且用来兜底的 `body` 已被剥掉注释，分支是死代码。现按原文表体判"有无戳"，按剥注释正文数"有几个数"。
  - `50\,\%` 这类 LaTeX 细空格百分数认不出（`\,` 先被换成逗号）；`529{,}241.7` 这种大括号千分位也认不出。`_normalize` 先处理 `\,\%`，再处理 `\,` 与 `{,}`。
  - `frozen-source` 的路径含空格时 `(\S+)` 截断 → 报"文件不存在"；改为以 ` sha256:` 作终止符。
  - `full rank / full width / fully connected / entire domain` 等技术搭配与百分数同句会被判"绝对化措辞"；新增技术搭配豁免表 `_ABSOLUTE_EXEMPT`，判据本身的词表与文档对齐为 `full/fully/complete/completely/entire/entirely/100%/全部/完全/彻底/全面`（原先文档漏了 completely/entire/entirely/全面）。
  - 原来 `rglob("*.tex")` 会把 `论文/` 下的旧草稿、备份一起检查 → 旧稿误报；现只查 `论文.tex` 及其 `\input`/`\include` 引用链，无主文件时才退回全部 `.tex`。
  - 返回值新增 `issues` 完整列表，`verify_a.py --json` 把它放进 `extra`（原先 `detail` 只截前 3 条）。
- **verify_a 其他**
  - `check_numbers` 不剥千分位逗号：论文写 `134,827.6` 会被拆成 `134` 和 `827.6`，冻结值 `134827.6` 被误判"缺失"；也不剥 LaTeX 注释，注释里的数字能冒充正文。现两者都剥。摘要匹配补 `\section*{摘要}` 与 `abstract` 环境（中文模板原先退化为全文）。
  - 模板残留数字表加入新示例值并移除只在表格行出现的基线值（`0.812/7.05` 等在真实结果 CSV 里太常见，会把正常的熵值判成模板残留）。
  - `check_latex`：日志要求 `Rerun` / `Label(s) may have changed` 给 WARN。
  - 用法说明里 `--root ..` 是错的（指向的是上一层，没有 `求解/`）；改为"`--root` 指向直接含 `求解/` 与 `论文/` 的那一层"。
- **image_metrics.py**：`json.dumps` 把 PSNR=inf 写成非法的 `Infinity` → 递归清洗为 `null` 且 `allow_nan=False`；`--max-val<=0`、`--win<3`、`--methods` 缺名/重名现在报参数错误而不是崩或静默；尺寸不一致缩放前打印 `[WARN]`；`load_rgb` 用 `with` 关闭文件句柄；`Image.Resampling.BILINEAR`（Pillow ≥9.1）并兼容旧版；Wilcoxon 按图片名配对并剔除非有限值。
- **模板示例数字不自洽**：英文摘要写"24.31 dB、+4.76 dB over the strongest baseline"，表格里最强基线却是 25.02、Ours 是 29.07，冻结文件 `psnr_ours` 又是 24.31。统一为 25.02 → 29.07、`psnr_gain=4.05`；冻结文件补 `psnr_baseline_a/psnr_baseline_best`，`claim映射表.csv`、论文 README、A11 消融示例、A13 示例同步。
- **评分卡示例算错**：按权重重算 88/82/90/86/78/80/84 得 84.8，JSON 写的是 84.9；改正并附算式。
- **模型库**
  - A01：仍写"三类模板"、两张表缺 A4 行、"去 A02–A11" → 五类、补 A4、A02–A18。
  - A08：`differential_evolution(constraints=(lambda ...))` 传裸函数在 scipy 里会报 `AttributeError`，改为 `NonlinearConstraint`；SA 段落"每个温度 ≥100 次扰动"与代码（每个温度一次扰动）不符，改为与代码一致的口径。
  - A15：平板摩阻层流写 `C_f=1.328/√Re_x`（那是平板平均值），湍流却是局部值，口径混用；层流局部改为 `0.664/√Re_x`，文字注明平均值为 1.328。
  - A04：sympy 零空间输出的"示例"加了"基向量顺序可能不同"；A04/A10/SKILL 的参数来源分级统一加入"手册"。
  - A06：`bootstrap_ci` 全部拟合失败时 `np.percentile` 对空列表崩，加保护。
  - A11：Richardson 的 f1/f2/f3 指代不清、"理论阶（显式 1/2）"含糊，改写；A12 `panel()` 的 `zoom` 参数未实现却写在文档里，补上放大行；A13 "The results shows → shows/show" 笔误改为 `show`。
- **README 安装与快速开始**：`Copy-Item -Recurse .\apmcm-a <已存在目录>` 会套出 `apmcm-a\apmcm-a\`，改用 `robocopy /MIR /XD .git __pycache__`；"快速开始"原先把整个 `templates\论文` 拷进项目，两份未填的 `论文_en/zh.tex`（满屏 `\ph{}` 与示例数字）会落进 `论文/` 导致门禁必 FAIL，改为只拷要用的那一份并改名；论文 README 写 `\cref` 但模板没加载 `cleveref`，改为 `\ref`/`\eqref`。
- **论文模板注释自伤门禁**（端到端测试抓到，v1.2.0 即存在）：头部说明里写"占位宏 / 占位符"，而门禁把"占位"列为残留词——用户规规矩矩替换完所有 `\ph{}` 仍会 FAIL；改为"红色方括号 / 红字宏"。英文模板注释里还有一个未闭合的 `\ph{）`，任何按括号配平做批量替换的脚本都会从这里吞掉后面一整段，改为 `\ph{...}`。
- **求解脚本骨架**：`指标.csv` 的单位列恒为空，与"表头一律带单位"冲突；现在支持 `x` / `(x, "dB")` / `{"value", "unit"}` 三种写法并写入单位；轴标签可由 `out["xlabel"/"ylabel"]` 给出并要求带单位；无曲线时不再调用空 `legend()`。
- **SKILL.md frontmatter**：dsh 规范只允许 `name/description/license/allowed-tools/metadata`，`version/updated/tags` 原先平铺在顶层会被校验器判 "Unexpected key(s)"；移入 `metadata:`，并补全 tags。

### Changed

- `values/thresholds.json`：`$comment` 说明 `[gate]` 键由门禁执行、其余为写作口径（`optimization.*`、`fitting.*`、`verification.*` 等原先声明了却没人读，现在明说）；各段 `note` 与实现对齐。
- `templates/求解/数据核检表.md` §5 与 `SKILL.md` §3 的 consistency 说明按代码行为重写（戳的位置、豁免词、`\input` 范围、Tectonic `--keep-logs`）。
- 两套论文模板加溯源戳示范注释与 `--keep-logs` 编译说明。

### Verified

- `python -m unittest discover -s scripts/tests -p test_consistency.py`：35/35 PASS（新增 15 项：技术搭配豁免、`\,\%`、`{,}` 千分位、表内戳、含空格路径、`\input` 引用链、旧草稿不查、整数舍入、11 个数边界、精度不符等）。
- 端到端：按"快速开始"从**新模板**搭工程 → 跑求解骨架（无 matplotlib，走 Pillow 兜底出图）→ Tectonic `--keep-logs` 编译 → `verify_a.py` 四阶段全部 exit 0。反例按预期：`blocking` 非空 → exit 1；同维极差 30 与声明的 `weighted_total` 偏 0.5 → 两条 WARN、exit 0；冻结 `134827.6` 而论文写 `134,827.6` → PASS，删掉该句 → FAIL；`fully … 50.07%` → consistency FAIL；单席不带 `--seats 1` → FAIL，带 → exit 0 + WARN。
- 两套模板用 Tectonic 0.17 编译：英文（替换占位后）exit 0，中文 3 页、`!` 错误 0 行、Overfull 0。
- `image_metrics.py`：单图、批处理（完全相同图 PSNR=inf → JSON `null`，不含 `Infinity`）、尺寸不一致给 WARN、`--max-val 255` 与 `--max-val 1` 结果逐位相等；`--max-val 0` / `--win 1` / `--methods` 缺 `=` 均 exit 2。
- 模型库 18 篇的全部 ```python 代码块 `compile()` 语法检查 0 错误；A15 层流局部摩阻实跑 `C_f=6.64e-4 @ Re_x=1e6`。
- 旧合成工程 A1 / A5 / A2（补上现已必查的 `数据核检表.md`）`review` 阶段 exit 0；原 9 组反例（log/num/metrics/nofig/sym1/sym2/units2/ph/seat）仍全部 exit 1 且原因不变。
- `SKILL.md` frontmatter 顶层键为 `name, description, metadata`，符合 dsh 技能校验器的白名单（本机无 PyYAML，按 `quick_validate.py` 的规则手工核对）。

## v1.2.0 — 2026-11-25

同步 C 题 `verify_all` 的 `consistency` 规则到 A 题；`verify_a.py` 由九项扩为十项（新增 `consistency`）。

### Added

- `scripts/consistency.py`：六个判据——① 绝对化措辞（`full/fully/complete/100%/全部/完全/彻底`）与 0–95% 百分数同句即 FAIL；② `from A to B (C, P%)` 须满足 `C≈A−B`、`P≈C/A`（容差 0.5%）；③ `% frozen-source: <path> sha256:<64hex>` 哈希须与源文件一致；④ `quote` 含 ≥3 个带千分位/小数的数且无溯源即 FAIL；⑤ `table` / `table*` / `longtable` 含 ≥12 个数必须写 `frozen-source` 或 `frozen-source: manual`；⑥ claim 映射表（`letter_claims.csv` / `表18_信函数字核对.csv` / `claim映射表.csv` 等）的“信中数字”须等于冻结键。
- `scripts/freeze_stamp.py`：生成 `% frozen-source: <path> sha256:<64hex>` 溯源戳，粘在表/引文上一行。
- `scripts/tests/test_consistency.py`：20 项回归（绝对化、区间算术、哈希、引文、大表、claim、A 题 `{value,unit,where}` 冻结格式）。
- `templates/求解/claim映射表.csv`：claim 表骨架（信中/摘要数字 → 冻结键）。
- `values/thresholds.json` 新增 `consistency` 段：`absoluteMaxPercent=95`、`arithmeticTolerancePct=0.5`、`quoteNumberThreshold=3`、`tableStampMinNumbers=12`、`claimFiles` 列表。

### Changed

- `verify_a.py` 的 `ALL_CHECKS` / `MIN_PHASE` 增加 `consistency`（`paper` 阶段启用）；`--skip consistency` 可显式跳过。
- A 题冻结数字是 `key -> {value, unit, where}`：`_flatten_numbers` 识别 `value` 并把值归到父键，claim 表可直接写 `psnr_ours` / `Q5.co2_saved_t`；同时兼容 C 题的嵌套数值格式。
- `SKILL.md` 门禁说明与 `README` 门禁表补 `consistency` 六判据、`freeze_stamp.py` 用法；`templates/求解/数据核检表.md` 增加跨位置一致性登记段。
- 版本号 `1.1.0 → 1.2.0`。

### Verified

- `python -m unittest discover -s scripts/tests -p test_consistency.py`：20/20 PASS。
- A1 合成工程 `paper/review` exit 0；A5、A2 合成工程 `review` exit 0；模板工程 `frame` exit 0。
- 集成反例：12 个数字的大表无戳 → `paper` exit 1，`consistency` 报“表格含 12 个数字但未声明 frozen-source”；加 `% frozen-source: manual` 后 exit 0。
- 集成反例：`frozen-source` 指向 `求解/问题1/结果/表5.csv`，哈希匹配时 exit 0；改源文件后 exit 1，报“源文件已更新但本段未重新生成”。
- 集成反例：`letter_claims.csv` 的 `133,284 t CO2` 对 `co2_saved_t=134827.6` → exit 1，报“不符”；改为 `134,828` 后 exit 0。
- 原有 8 组反例仍全部 exit 1；单位表行校验反例仍 exit 1。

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
