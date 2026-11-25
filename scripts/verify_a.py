#!/usr/bin/env python3
"""apmcm-a :: verify_a.py

APMCM A 题确定性门禁：产物齐全、占位残留、数字一致、跨位置一致性、图片 DPI、
LaTeX 日志、符号单位表、A1 指标表、验证证据、三席评分卡。

用法（--root 指向"直接包含 求解/ 与 论文/ 的那一层"）：
  python verify_a.py --root . --phase paper                 # 在项目目录内执行
  python verify_a.py --root <题号> --phase review --json   # 在 PROJECT_ROOT 执行、产物下沉到 <题号>/
  python verify_a.py --root . --phase solve --allow-missing units

退出码：0 全过 / 1 有阻断项 / 2 参数或工作区错误 / 3 缺依赖（结果未验证，不算通过）
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from consistency import check_consistency as _check_consistency, iter_tex_files as _iter_tex_files
except ImportError:  # 单文件运行且 consistency.py 缺失时仍能给出可读失败
    _check_consistency = None
    _iter_tex_files = None

PHASES = {"frame": 1, "solve": 2, "paper": 3, "review": 4}
ALL_CHECKS = ["artifacts", "placeholders", "numbers", "figures", "latex", "units", "metrics", "evidence", "consistency", "review"]
MIN_PHASE = {"artifacts": "frame", "placeholders": "frame", "units": "solve", "metrics": "solve",
             "figures": "solve", "numbers": "paper", "latex": "paper", "evidence": "paper",
             "consistency": "paper", "review": "review"}

# --allow-missing 的每一项只在某个阶段起效；在更早的阶段传进来是空操作，
# 必须说一声，不能让人以为"已免除"（同 ultramath 0.7.5 的 --soft 不得静默忽略）
ALLOW_MISSING_PHASE = {"compile": "paper", "numbers": "paper", "units": "solve", "figures": "solve"}

TEXT_SUFFIX = {".md", ".tex", ".csv", ".json", ".py", ".txt"}
SKIP_DIRS = {".git", "__pycache__", "templates", "模型库", "scripts", "values", "node_modules"}

PLACEHOLDER_PATTERNS = [
    (r"\\ph\{", "unreplaced \\ph{...} macro"),
    (r"\bTODO\b|\bTBD\b|\bFIXME\b", "TODO/TBD/FIXME marker"),
    (r"待补|待填|待定|占位", "Chinese placeholder marker"),
    (r"lorem ipsum", "lorem ipsum sample text"),
]
# 论文模板摘要里的示例数字（假的）：出现在项目里且不在 冻结数字.json 中 → 判为模板残留。
# 只收摘要级数字，不收表格行里的基线值（0.812/7.05 这类数在真实结果里太常见，会误杀）。
SAMPLE_NUMBERS = ["24.31", "25.02", "29.07", "0.872", "7.42", "5.89", "4.76", "4.05"]


CFG_WARNING: str | None = None


def _load_cfg(path: Path | None = None) -> dict:
    """读取 values/thresholds.json；文件缺失用默认值（不报警），文件坏了用默认值并报警。

    阈值文件是判定的唯一口径：解析失败却静默回落，会把 user 改过的
    `awardScore=90` 悄悄换回 85，三席 88 分照样判 award。这里把失败写进
    stderr 与报告（`config` 项），不再无声。
    """
    global CFG_WARNING
    path = path or (Path(__file__).resolve().parent.parent / "values" / "thresholds.json")
    cfg = {
        "compile": {"maxErrorLines": 0, "maxOverfull": 10},
        "numbers": {"nearTolerance": 0.01},
        "figures": {"minDpi": 300, "minWidthPx": 900, "minWidthPxNoDpi": 1800},
        "images": {"minMethods": 3},
        "review": {"awardScore": 85, "floor": 70, "spreadRecheck": 20, "seats": 3},
        "units": {"minSymbolRows": 8},
    }
    if not path.is_file():
        return cfg
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        CFG_WARNING = f"thresholds.json 无法解析（{exc.__class__.__name__}），已用内置默认值: {path}"
        print(f"[WARN] {CFG_WARNING}", file=sys.stderr)
        return cfg
    if not isinstance(data, dict):
        CFG_WARNING = f"thresholds.json 顶层必须是对象，实际是 {type(data).__name__}，已用内置默认值: {path}"
        print(f"[WARN] {CFG_WARNING}", file=sys.stderr)
        return cfg
    for group, values in data.items():
        if group.startswith("$") or not isinstance(values, dict):
            continue
        cfg.setdefault(group, {}).update({k: v for k, v in values.items()
                                          if not k.startswith("$") and not k.startswith("note")})
    return cfg


CFG = _load_cfg()


def read_text(path: Path) -> str:
    """UTF-8（兼容 BOM）→ GB18030 → GBK；行尾统一为 \\n（Windows 的 CRLF 不让断言/哈希分叉）。"""
    for enc in ("utf-8", "utf-8-sig", "gb18030", "gbk"):
        try:
            text = path.read_text(encoding=enc)
        except (UnicodeDecodeError, LookupError):
            continue
        return text.replace("\r\n", "\n").replace("\r", "\n")
    return path.read_text(encoding="utf-8", errors="ignore").replace("\r\n", "\n").replace("\r", "\n")


def rel(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


class Report:
    def __init__(self) -> None:
        self.items: list[dict] = []
        self.dep_missing = False

    def add(self, check: str, level: str, message: str, path: str = "", extra: Any = None) -> None:
        item: dict = {"check": check, "level": level, "message": message, "path": path}
        if extra:
            item["extra"] = extra
        self.items.append(item)

    def fails(self) -> list[dict]:
        return [i for i in self.items if i["level"] == "FAIL"]

    def warns(self) -> list[dict]:
        return [i for i in self.items if i["level"] == "WARN"]


def project_files(root: Path, pattern: str) -> list[Path]:
    out = []
    for p in root.glob(pattern):
        if p.is_file() and not any(part in SKIP_DIRS for part in p.parts):
            out.append(p)
    return sorted(out)


# ---------------------------------------------------------------- checks
def check_artifacts(root: Path, phase: str, allow_missing: list[str], rep: Report) -> None:
    def need_any(patterns: list[str], label: str, check: str = "artifacts") -> None:
        hits = sorted({p for pat in patterns for p in project_files(root, pat)})
        if hits:
            rep.add(check, "PASS", f"{label}: {len(hits)} file(s), e.g. {rel(hits[0], root)}")
        else:
            rep.add(check, "FAIL", f"missing required artifact: {label} ({' / '.join(patterns)})")

    need_any(["求解/模型推导/框架设计.md", "求解/框架设计.md"], "phase0 framework")
    if PHASES[phase] >= PHASES["solve"]:
        need_any(["求解/模型推导/问题*_数学推导.md", "求解/问题*_数学推导.md"], "per-problem derivation")
        need_any(["求解/数据核检表.md"], "data check table")
        need_any(["求解/符号与单位表.md"], "symbol & unit table")
        need_any(["求解/参数来源表.csv"], "parameter source table")
        need_any(["求解/冻结数字.json"], "frozen numbers")
        need_any(["求解/问题*/问题*_求解.py", "求解/问题*/*_求解.py"], "solver script")
        need_any(["求解/问题*/结果/*.csv", "求解/问题*/结果/**/*.csv"], "result CSV")
        need_any(["求解/问题*/图片/*.png", "求解/问题*/图片/**/*.png"], "result figure")
        # 代码类门禁：只查"文件在"会让语法都过不了、或根本没实现的骨架也算过
        for py_path in project_files(root, "求解/**/*.py"):
            text = read_text(py_path)
            if "在此实现你的模型" in text:
                rep.add("artifacts", "FAIL", "solver is still the untouched skeleton (NotImplementedError stub)",
                        rel(py_path, root))
                continue
            try:
                compile(text, str(py_path), "exec")
            except SyntaxError as exc:
                rep.add("artifacts", "FAIL", f"Python syntax error at line {exc.lineno}: {exc.msg}", rel(py_path, root))
        for csv_path in project_files(root, "求解/**/结果/*.csv"):
            rows = [ln for ln in read_text(csv_path).splitlines() if ln.strip()]
            if len(rows) < 2:
                rep.add("artifacts", "FAIL", "result CSV has no data row (empty or header only)", rel(csv_path, root))
        if not project_files(root, "求解/进度.md"):
            rep.add("artifacts", "WARN", "求解/进度.md missing (not scored, but loses traceability)")
    if PHASES[phase] >= PHASES["paper"]:
        need_any(["论文/*.tex"], "paper .tex")
        if "compile" in allow_missing:
            rep.add("artifacts", "WARN", "compile exempted by --allow-missing compile")
        else:
            need_any(["论文/*.pdf"], "paper .pdf")
            need_any(["论文/*.log"], "compile log (Tectonic: add --keep-logs)")
    if PHASES[phase] >= PHASES["review"]:
        seats = project_files(root, "审稿/seat-*.json")
        need = int(CFG["review"]["seats"])
        if len(seats) >= need:
            rep.add("artifacts", "PASS", f"review scorecards: {len(seats)}" +
                   (" (single-seat mode)" if need < 2 else ""))
        else:
            rep.add("artifacts", "FAIL", f"need {need} seat scorecards, found {len(seats)}")
        need_any(["审稿/修复记录.md", "审稿/*修复*.md"], "fix log")


def check_placeholders(root: Path, rep: Report) -> None:
    frozen = load_frozen(root)
    frozen_vals = {round(float(v), 6) for v in frozen.values()}
    found = 0
    for p in project_files(root, "**/*"):
        if p.suffix.lower() not in TEXT_SUFFIX:
            continue
        text = read_text(p)
        for pat, label in PLACEHOLDER_PATTERNS:
            for m in re.finditer(pat, text, flags=re.MULTILINE):
                found += 1
                rep.add("placeholders", "FAIL", f"{label} at line {text[:m.start()].count(chr(10)) + 1}", rel(p, root))
        for token in SAMPLE_NUMBERS:
            if token in text and round(float(token), 6) not in frozen_vals:
                found += 1
                rep.add("placeholders", "FAIL",
                        f"template sample number {token} still present (not in 冻结数字.json)", rel(p, root))
    if found == 0:
        rep.add("placeholders", "PASS", "no placeholder or sample number left")


def load_frozen(root: Path) -> dict[str, float]:
    """读 求解/冻结数字.json：key -> number 或 key -> {value, unit, where}。"""
    path = root / "求解" / "冻结数字.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(read_text(path))
    except json.JSONDecodeError:
        return {}
    if not isinstance(data, dict):
        return {}
    out = {}
    for k, v in data.items():
        if str(k).startswith("$"):
            continue
        if isinstance(v, dict) and "value" in v:
            try:
                out[k] = float(v["value"])
            except (TypeError, ValueError):
                continue
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            out[k] = float(v)
    return out


def _numeric_tokens(text: str) -> list[float]:
    """抽出正文里的数字；先剥千分位逗号（134,827.6 → 134827.6），再剥 LaTeX 注释行尾。"""
    text = "\n".join(re.sub(r"(?<!\\)%.*$", "", line) for line in text.splitlines())
    text = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", text)
    return [float(t) for t in re.findall(r"[+-]?\d+(?:\.\d+)?", text)]


def _strip_inert_args(text: str) -> str:
    """去掉参数永远不是数字的命令（\\input/\\vspace/\\ref/\\cite...），避免摘要里混进 0.摘要、1em 这类假数字。"""
    pattern = (r"\\(?:input|include|vspace|hspace|label|ref|eqref|cite|url|includegraphics"
               r"|bibliography|bibliographystyle)\*?(?:\[[^\]]*\])?\{[^{}]*\}")
    return re.sub(pattern, " ", text)


def check_numbers(root: Path, rep: Report, allow_missing: list[str]) -> None:
    if "numbers" in allow_missing:
        rep.add("numbers", "WARN", "numbers check exempted by --allow-missing numbers")
        return
    frozen = load_frozen(root)
    if not frozen:
        rep.add("numbers", "FAIL", "求解/冻结数字.json missing or empty")
        return
    paper_dir = root / "论文"
    if _iter_tex_files is not None:
        tex_files = _iter_tex_files(paper_dir)
    else:
        tex_files = project_files(root, "论文/**/*.tex")
    if not tex_files:
        rep.add("numbers", "FAIL", "no .tex under 论文/ to compare numbers")
        return
    corpus = "\n".join(read_text(p) for p in tex_files)
    summary = corpus
    m = re.search(r"\\section\*\{\s*(?:Summary|Abstract|摘要)\s*\}(.*?)(?:\\section|\\newpage)",
                  corpus, flags=re.S | re.I)
    if not m:
        m = re.search(r"\\begin\{(?:abstract|summary)\}(.*?)\\end\{(?:abstract|summary)\}",
                      corpus, flags=re.S | re.I)
    if m:
        summary = _strip_inert_args(m.group(1))
    tokens = _numeric_tokens(corpus)
    summary_tokens = _numeric_tokens(summary)
    missing, near = [], []
    for key, val in frozen.items():
        if val == 0:
            ok = any(abs(t) < 1e-9 for t in tokens)
        else:
            ok = any(abs(t - val) <= max(abs(val) * 1e-4, 1e-6) for t in tokens)
        if not ok:
            missing.append(f"{key}={val:g}")
    for t in summary_tokens:
        if "." not in str(t) or abs(t) < 0.05:
            continue
        for key, val in frozen.items():
            if val == 0 or abs(t - val) < 1e-9:
                continue
            if 0 < abs(t - val) / abs(val) <= float(CFG["numbers"]["nearTolerance"]):
                near.append(f"summary {t:g} vs frozen {key}={val:g}")
    if missing:
        rep.add("numbers", "FAIL", "values missing from paper: " + "; ".join(missing[:8])
                + (f" …(+{len(missing) - 8})" if len(missing) > 8 else ""))
    else:
        rep.add("numbers", "PASS", f"{len(frozen)} frozen values all found in paper")
    if near:
        rep.add("numbers", "WARN", "near-but-unequal numbers (possible edit): " + "; ".join(near[:8]))


def check_figures(root: Path, rep: Report, allow_missing: list[str]) -> None:
    if "figures" in allow_missing:
        rep.add("figures", "WARN", "figure DPI check exempted by --allow-missing figures")
        return
    try:
        from PIL import Image
    except ImportError:
        rep.dep_missing = True
        rep.add("figures", "SKIP", "Pillow not installed; figure DPI unverified")
        return
    figs = [p for pat in ("求解/**/图片/*.png", "论文/**/*.png") for p in project_files(root, pat)]
    if not figs:
        rep.add("figures", "FAIL", "no PNG figure found")
        return
    bad_dpi, narrow = [], []
    for p in figs:
        try:
            with Image.open(p) as im:
                w, h = im.size
                dpi_info = im.info.get("dpi")
                dpi = float(dpi_info[0]) if isinstance(dpi_info, (tuple, list)) else float(dpi_info or 0)
        except Exception as exc:  # noqa: BLE001
            rep.add("figures", "FAIL", f"cannot open figure: {exc}", rel(p, root))
            continue
        if w < int(CFG["figures"]["minWidthPx"]):
            narrow.append(f"{rel(p, root)} ({w}px)")
        if float(dpi or 0) + 0.5 < float(CFG["figures"]["minDpi"]) and w < int(CFG["figures"]["minWidthPxNoDpi"]):
            bad_dpi.append(f"{rel(p, root)} (dpi={dpi or 'none'}, w={w})")
    if narrow:
        rep.add("figures", "WARN", f"narrow figures (<{CFG['figures']['minWidthPx']}px): " + "; ".join(narrow[:5]))
    if bad_dpi:
        rep.add("figures", "FAIL",
                f"figures below {CFG['figures']['minDpi']} dpi / {CFG['figures']['minWidthPxNoDpi']} px: "
                + "; ".join(bad_dpi[:5]))
    if not bad_dpi and not narrow:
        rep.add("figures", "PASS", f"{len(figs)} figures meet DPI/width rule")
    elif not bad_dpi:
        rep.add("figures", "PASS", f"{len(figs)} figures meet DPI rule (some narrow)")


def check_latex(root: Path, rep: Report, allow_missing: list[str]) -> None:
    if "compile" in allow_missing:
        rep.add("latex", "WARN", "LaTeX log check exempted by --allow-missing compile")
        return
    logs = sorted(project_files(root, "论文/*.log"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not logs:
        rep.add("latex", "FAIL", "no compile log under 论文/ (xelatex 论文.tex twice; Tectonic needs --keep-logs)")
        return
    text = read_text(logs[0])
    errors = [ln for ln in text.splitlines() if ln.startswith("!")]
    undefined = re.findall(r"(Reference|Citation).*?undefined", text)
    overfull = len(re.findall(r"Overfull \\hbox", text))
    if len(errors) > int(CFG["compile"]["maxErrorLines"]):
        rep.add("latex", "FAIL", f"{len(errors)} error line(s) starting with '!': {errors[0][:100]}")
    else:
        rep.add("latex", "PASS", f"{len(errors)} error line(s) starting with '!'")
    if undefined:
        rep.add("latex", "FAIL", f"{len(undefined)} undefined reference/citation")
    if re.search(r"Rerun to get cross-references right|Label\(s\) may have changed", text):
        rep.add("latex", "WARN", "log asks for a rerun: compile once more so references settle")
    duplicate = re.findall(r"Label [`'][^']+['] multiply defined", text)
    if duplicate:
        rep.add("latex", "WARN", f"{len(duplicate)} label(s) defined more than once; \\ref may point to the wrong place")
    if overfull > int(CFG["compile"]["maxOverfull"]):
        rep.add("latex", "WARN", f"{overfull} overfull hboxes; check column widths")


def check_units(root: Path, rep: Report, allow_missing: list[str]) -> None:
    if "units" in allow_missing:
        rep.add("units", "WARN", "units check exempted")
        return
    path = root / "求解" / "符号与单位表.md"
    if not path.is_file():
        rep.add("units", "FAIL", "求解/符号与单位表.md missing")
        return
    lines = [ln for ln in read_text(path).splitlines() if ln.strip().startswith("|")]
    header = lines[0] if lines else ""
    rows = [ln for ln in lines if not re.fullmatch(r"\|[-:\s|]+\|", ln.strip())]
    data_rows = rows[1:] if rows else []
    if not ("单位" in header or "量纲" in header):
        rep.add("units", "FAIL", "symbol table header lacks 单位/量纲 column")
        return
    hdr_cells = [c.strip() for c in header.strip().strip("|").split("|")]
    unit_idx = next((i for i, c in enumerate(hdr_cells) if "单位" in c or "量纲" in c), -1)
    malformed = []
    for ln in data_rows:
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) != len(hdr_cells) or not cells[unit_idx]:
            malformed.append(ln)
    if malformed:
        rep.add("units", "FAIL", f"{len(malformed)} symbol row(s) have wrong cell count or empty unit, e.g. {malformed[0][:80]}")
        return
    if len(data_rows) < int(CFG["units"]["minSymbolRows"]):
        rep.add("units", "FAIL", f"symbol table has {len(data_rows)} rows, need >= {CFG['units']['minSymbolRows']}")
    else:
        rep.add("units", "PASS", f"symbol table rows: {len(data_rows)}")


def detect_type(root: Path) -> str:
    path = root / "求解" / "模型推导" / "框架设计.md"
    if not path.is_file():
        path = root / "求解" / "框架设计.md"
    if not path.is_file():
        return ""
    m = re.search(r"题型\s*[:：]\s*(A[1-5])", read_text(path))
    return m.group(1) if m else ""


def check_metrics(root: Path, rep: Report) -> None:
    kind = detect_type(root)
    if kind not in ("A1", "A4"):
        rep.add("metrics", "SKIP", f"problem type is {kind or 'unknown'}; image metrics table not required")
        return
    csvs = project_files(root, "求解/**/结果/*.csv")
    good = []
    for p in csvs:
        lines = read_text(p).splitlines()
        if not lines:
            continue
        header = lines[0].lower().replace("\ufeff", "")
        if "psnr" in header and "ssim" in header:
            rows = [ln for ln in lines[1:] if ln.strip()]
            if len(rows) >= int(CFG["images"]["minMethods"]):
                good.append((p, len(rows)))
    if good:
        rep.add("metrics", "PASS", f"image metric table found: {rel(good[0][0], root)} ({good[0][1]} rows)")
    else:
        rep.add("metrics", "FAIL", f"A1/A4 requires a 指标.csv with PSNR+SSIM header and >={CFG['images']['minMethods']} method rows")


def check_evidence(root: Path, rep: Report) -> None:
    files = [p for p in project_files(root, "求解/验证/**/*")
             if p.is_file() and p.name.lower() not in ("readme.md", "readme.txt")]
    if files:
        rep.add("evidence", "PASS", f"validation evidence: {len(files)} file(s)")
    else:
        rep.add("evidence", "WARN",
                "求解/验证/ has no validation evidence "
                "(A2: grid/analytic; A3: small-instance/feasibility; A5: brute-force/LP bound; A1: ablation)")


def check_consistency(root: Path, rep: Report) -> None:
    """跨位置一致性：绝对化措辞/区间算术/溯源哈希/引文/表格/claim 表。"""
    if _check_consistency is None:
        rep.add("consistency", "FAIL", "consistency.py 缺失，无法执行跨位置一致性检查")
        return
    paper_dir = root / "论文"
    if not paper_dir.is_dir():
        rep.add("consistency", "SKIP", "no 论文/ directory")
        return
    try:
        result = _check_consistency(paper_dir, CFG, root)
    except Exception as exc:  # noqa: BLE001 - 门禁要给出可读错误而不是崩栈
        rep.add("consistency", "FAIL", f"consistency crashed: {exc}")
        return
    status = str(result.get("status", "FAIL"))
    detail = str(result.get("detail", ""))
    issues = result.get("issues") or []
    if status == "N/A":
        rep.add("consistency", "SKIP", detail)
    elif status == "FAIL":
        rep.add("consistency", "FAIL", detail, extra=issues)
    else:
        rep.add("consistency", "PASS", detail)


def _as_float(value: Any) -> float | None:
    try:
        if isinstance(value, bool):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def check_review(root: Path, rep: Report) -> None:
    """三席评分卡：权重和=1、分数 0–100、单席阈值、blocking 直接 fail、维度集一致、同维席间极差。

    判定口径与 templates/审稿/评分卡.md §3 一致：
    - 任一席 blocking 非空 → FAIL（科学错误不因分数豁免）；
    - 任一席 weighted_total < floor → FAIL；
    - award 档还要求该席**无单维 < floor**：总分高但某一维崩了（如写作 50）只按 pass 计；
    - 声明的 weighted_total 与按权重重算差 >0.05 → WARN（评分卡自身数字要自洽）；
    - 三席维度名必须一致（否则"同维极差"无从比较，也说明有人改了评分卡）；与标准七维不同 → WARN；
    - 两席评分向量完全相同 → WARN（核对是否独立评审）；
    - 同一维度席间极差 > spreadRecheck → WARN，带证据重评、不取平均。
    """
    seats = project_files(root, "审稿/seat-*.json")
    need = int(CFG["review"]["seats"])
    floor = float(CFG["review"]["floor"])
    award = float(CFG["review"]["awardScore"])
    spread_limit = float(CFG["review"]["spreadRecheck"])
    if len(seats) < need:
        rep.add("review", "FAIL", f"need {need} seat scorecards, found {len(seats)}")
        return
    if need < 2:
        rep.add("review", "WARN", "single-seat mode declared on the command line (--seats 1): "
                                  "three-seat blind review is downgraded to self-review; record this in 审稿/修复记录.md")
    standard = ("summary", "assumptions", "model", "results", "validation", "novelty", "writing")
    totals: list[float] = []
    per_dim: dict[str, list[float]] = {}
    key_sets: list[tuple[str, ...]] = []
    vectors: dict[tuple[float, ...], str] = {}
    for p in seats[:need]:
        try:
            data = json.loads(read_text(p))
        except json.JSONDecodeError as exc:
            rep.add("review", "FAIL", f"invalid JSON: {exc}", rel(p, root))
            continue
        if not isinstance(data, dict):
            rep.add("review", "FAIL", "seat file must be a JSON object", rel(p, root))
            continue
        seat = str(data.get("seat", p.stem))
        if data.get("seat") is not None and seat != p.stem.removeprefix("seat-"):
            rep.add("review", "WARN", f"seat field '{seat}' does not match file name '{p.stem}' (cards may be swapped)",
                    rel(p, root))
        dims = data.get("dimensions", {})
        if not isinstance(dims, dict) or not dims:
            rep.add("review", "FAIL", "dimensions missing", rel(p, root))
            continue
        weights = [_as_float(d.get("weight", 0)) if isinstance(d, dict) else None for d in dims.values()]
        scores = [_as_float(d.get("score", -1)) if isinstance(d, dict) else None for d in dims.values()]
        if any(w is None or s is None for w, s in zip(weights, scores)):
            rep.add("review", "FAIL", f"seat {seat}: every dimension needs numeric score and weight", rel(p, root))
            continue
        wsum = sum(weights)
        if abs(wsum - 1.0) > 0.01:
            rep.add("review", "FAIL", f"seat {seat}: weights sum to {wsum:.2f}, need 1.00", rel(p, root))
        if any(not 0 <= s <= 100 for s in scores):
            rep.add("review", "FAIL", f"seat {seat}: score must be a finite number in 0-100", rel(p, root))
        key_set = tuple(str(name) for name in dims)
        key_sets.append(key_set)
        if tuple(name.lower() for name in key_set) != standard:
            rep.add("review", "WARN", f"seat {seat}: dimension names differ from the scorecard's seven "
                                      f"({', '.join(key_set)})", rel(p, root))
        total = sum(s * w for s, w in zip(scores, weights))
        totals.append(total)
        vector = tuple(scores)
        if vector in vectors:
            rep.add("review", "WARN", f"seat {seat} and seat {vectors[vector]} gave identical scores; "
                                      f"confirm they were reviewed independently")
        else:
            vectors[vector] = seat
        for name, s in zip(dims, scores):
            per_dim.setdefault(str(name), []).append(s)
        for name, d in dims.items():
            if isinstance(d, dict) and not str(d.get("evidence", "")).strip():
                rep.add("review", "WARN", f"seat {seat}: dimension '{name}' has no evidence (评分卡要求每维一条)")

        blocking = data.get("blocking") or []
        if blocking:
            rep.add("review", "FAIL", f"seat {seat}: blocking issue present -> fail regardless of score: "
                                      f"{str(blocking[0])[:80] if isinstance(blocking, list) else str(blocking)[:80]}")
        declared = _as_float(data.get("weighted_total"))
        if declared is not None and abs(declared - total) > 0.05:
            rep.add("review", "WARN", f"seat {seat}: declared weighted_total {declared:.1f} != recomputed {total:.1f}")
        weakest = min(scores)
        if total < floor:
            band = "fail"
            rep.add("review", "FAIL", f"seat {seat} weighted total {total:.1f} < {floor:g}")
        elif total >= award and weakest >= floor:
            band = "award"
            rep.add("review", "PASS", f"seat {seat} weighted total {total:.1f} (award band)")
        elif total >= award:
            band = "pass"
            rep.add("review", "WARN", f"seat {seat} total {total:.1f} reaches the award band but its weakest "
                                      f"dimension is {weakest:.0f} < {floor:g}; counted as pass")
        else:
            band = "pass"
            rep.add("review", "PASS", f"seat {seat} weighted total {total:.1f} (pass band)")
        verdict = data.get("verdict")
        if isinstance(verdict, str) and verdict.strip().lower() != band:
            rep.add("review", "WARN", f"seat {seat}: verdict '{verdict}' does not match band '{band}'")
    if len(key_sets) >= 2 and len(set(key_sets)) > 1:
        rep.add("review", "FAIL", "seat scorecards use different dimension sets: "
                                  + " | ".join(",".join(ks) for ks in dict.fromkeys(key_sets)))
    if len(totals) >= 2:
        for name, vals in per_dim.items():
            if len(vals) >= 2 and max(vals) - min(vals) > spread_limit:
                rep.add("review", "WARN", f"dimension '{name}' seat spread {max(vals) - min(vals):.1f} > {spread_limit:g}; "
                                          f"recheck with evidence, do not average")


# ---------------------------------------------------------------- main
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="APMCM A-problem deterministic gates")
    ap.add_argument("--root", default=".", help="project root: the directory that directly contains 求解/ and 论文/")
    ap.add_argument("--phase", default="paper", choices=list(PHASES))
    ap.add_argument("--json", nargs="?", const="-", default=None, help="write JSON report; no value = stdout")
    ap.add_argument("--allow-missing", nargs="*", default=[], choices=["compile", "numbers", "units", "figures"])
    ap.add_argument("--skip", nargs="*", default=[], choices=ALL_CHECKS, help="checks to skip")
    ap.add_argument("--seats", type=int, default=None,
                    help="override review.seats; use --seats 1 ONLY for a declared single-agent self-review "
                         "(weights/floor/blocking checks still apply to that seat)")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"[ERROR] root not found: {root}", file=sys.stderr)
        return 2
    if args.seats is not None:
        if args.seats < 1:
            print("[ERROR] --seats must be >= 1", file=sys.stderr)
            return 2
        CFG["review"]["seats"] = args.seats
    if not (root / "求解").is_dir() and not (root / "论文").is_dir():
        hint = ""
        try:
            candidates = [p.name for p in sorted(root.iterdir())
                          if p.is_dir() and ((p / "求解").is_dir() or (p / "论文").is_dir())]
        except OSError:
            candidates = []
        if candidates:
            hint = f"; did you mean --root {candidates[0]} ?"
        print(f"[ERROR] {root} does not look like a project (no 求解/ or 论文/). "
              f"--root must point at the directory that directly contains 求解/ and 论文/ "
              f"(use --root <题号> when products live one level down){hint}", file=sys.stderr)
        return 2

    rep = Report()
    if CFG_WARNING:
        rep.add("config", "WARN", CFG_WARNING)
    for item in args.allow_missing:
        needed = ALLOW_MISSING_PHASE.get(item)
        if needed and PHASES[args.phase] < PHASES[needed]:
            rep.add("config", "WARN", f"--allow-missing {item} has no effect at phase "
                                      f"'{args.phase}'; the exempted check starts at phase '{needed}'")
    phase = args.phase
    checks = [
        ("artifacts", lambda: check_artifacts(root, phase, args.allow_missing, rep)),
        ("placeholders", lambda: check_placeholders(root, rep)),
        ("numbers", lambda: check_numbers(root, rep, args.allow_missing)),
        ("figures", lambda: check_figures(root, rep, args.allow_missing)),
        ("latex", lambda: check_latex(root, rep, args.allow_missing)),
        ("units", lambda: check_units(root, rep, args.allow_missing)),
        ("metrics", lambda: check_metrics(root, rep)),
        ("evidence", lambda: check_evidence(root, rep)),
        ("consistency", lambda: check_consistency(root, rep)),
        ("review", lambda: check_review(root, rep) if PHASES[phase] >= PHASES["review"] else rep.add("review", "SKIP", "phase < review")),
    ]
    for name, fn in checks:
        if name in args.skip:
            rep.add(name, "SKIP", "skipped by --skip")
            continue
        if PHASES[phase] < PHASES[MIN_PHASE[name]]:
            rep.add(name, "SKIP", f"phase < {MIN_PHASE[name]}")
            continue
        fn()

    report = {
        "root": str(root),
        "phase": phase,
        "type": detect_type(root),
        "summary": {"total": len(rep.items), "fail": len(rep.fails()), "warn": len(rep.warns())},
        "items": rep.items,
    }
    payload = json.dumps(report, ensure_ascii=False, indent=2)
    json_to_stdout = args.json == "-"
    if json_to_stdout:
        print(payload)
    elif args.json:
        Path(args.json).write_text(payload, encoding="utf-8")
        print(f"[OK] report -> {args.json}")

    if not args.quiet and not json_to_stdout:
        print(f"\nAPMCM-A verify | root={root} | phase={phase} | type={report['type'] or '?'}")
        for item in rep.items:
            path = f"  ({item['path']})" if item["path"] else ""
            print(f"[{item['level']}] {item['check']}: {item['message']}{path}")
        print(f"summary: {len(rep.items)} checks, {len(rep.fails())} fail, {len(rep.warns())} warn")

    if rep.fails():
        return 1
    if rep.dep_missing:
        return 3
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
