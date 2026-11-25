"""跨位置一致性检查（A 题版）— 把"表/引文/措辞与最新产物不同步"变成可判定规则。

六个判据（编号与 SKILL.md / README / CHANGELOG 一致）：
1. **绝对化措辞**：``full/fully/complete/completely/entire/entirely/100%/全部/完全/彻底/全面``
   与 0<p<95 的百分数同句 → FAIL（"full electrification" 标在 50.07% 上就是这一类）。
   技术搭配不算绝对化：``full rank / full width / fully connected / complete graph /
   entire domain`` 等（见 ``_ABSOLUTE_EXEMPT``），避免机理与优化论文被误杀。
2. **区间算术**：``from A to B (C, P%)`` 必须满足 ``C≈A−B`` 且 ``P≈C/A``；
   旧数、手改单个端点都会在这里露出来。
3. **生成物溯源**：``% frozen-source: <path> sha256:<64hex>`` 的哈希必须与
   源文件当前内容一致——表/引文是旧副本时源文件已变、哈希不匹配。
4. **手抄引文**：``quote`` 块里出现 ≥3 个"带千分位/小数"的数却没有
   ``frozen-source`` 声明 → FAIL（提醒改用 ``\\lstinputlisting`` 或补戳）。
5. **数字表格**：``table`` / ``table*`` / ``longtable`` 内含 ≥12 个数时必须
   写 ``frozen-source``（可带 sha256）或显式 ``manual``，否则 FAIL；
   戳写在表前 8 行内或表体内部都算。
6. **claim 映射表**：``letter_claims.csv`` / ``表18_信函数字核对.csv`` /
   ``claim映射表.csv`` 的"信中数字"必须与冻结键一致；``133,284 t CO2``
   对 ``Q5.co2_saved_t=134827.6`` 会直接报不符。

只读论文主文件及其 ``\\input``/``\\include`` 引用的分章文件，不改任何文件；
未被主文件引用的旧草稿不参与检查。
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path
from typing import Any

# ── 判据 1：绝对化措辞 ────────────────────────────────────────────────
_ABSOLUTE = re.compile(
    r"(?<![A-Za-z])(?:full|fully|complete|completely|entire|entirely)(?![A-Za-z])"
    r"|100\s*\\?%"
    r"|全部|完全|彻底|全面",
    re.IGNORECASE,
)
# 技术搭配豁免：这些短语里的 full/complete/entire/完全 不是"完整性断言"。
# 只收多词固定搭配（不收 robust/holistic 这类合法单字），中文侧收工程惯用语，
# 否则"完全发展湍流"、"完全匹配层"、"完全燃烧工况"这类句子会因同句有 <95% 的数而误杀。
_ABSOLUTE_EXEMPT = re.compile(
    r"(?<![A-Za-z])full[- ]?(?:rank|width|order|resolution|scale|sample|batch|sweep|space"
    r"|field[- ]?of[- ]?view|field|load|length|color)(?![A-Za-z])"
    r"|(?<![A-Za-z])fully[- ]?(?:connected|convolutional|differentiable|implicit|developed"
    r"|turbulent|mixed|resolved|coupled)(?![A-Za-z])"
    r"|(?<![A-Za-z])complete[- ]?(?:graph|basis|square|pivot|convergence|link|combustion"
    r"|mixing|fusion)(?![A-Za-z])"
    r"|(?<![A-Za-z])completely[- ]?(?:mixed|developed)(?![A-Za-z])"
    r"|(?<![A-Za-z])perfectly[- ]?(?:matched|mixed|conducting)(?![A-Za-z])"
    r"|(?<![A-Za-z])entire[- ]?(?:domain|grid|interval|dataset)(?![A-Za-z])"
    r"|完全发展|完全湍流|完全混合|完全燃烧|完全弹性|完全非弹性|完全匹配层|完全二部图|完全图"
    r"|完全偏振|完全相干|完全润湿|满负荷",
    re.IGNORECASE,
)
_PERCENT = re.compile(r"([0-9]+(?:\.[0-9]+)?)\s*\\?%")

# ── 判据 2：区间算术 ──────────────────────────────────────────────────
_NUM = r"[0-9][0-9,]*(?:\.[0-9]+)?"
_FROM_TO_EN = re.compile(
    rf"from\s+({_NUM})\s+(?:down\s+)?to\s+({_NUM})\s*[^\n(]{{0,40}}\(\s*({_NUM})\s*[^\n,)]{{0,25}},\s*({_NUM})\s*\\?%",
    re.IGNORECASE,
)
_FROM_TO_CN = re.compile(
    rf"从\s*({_NUM})\s*(?:降至|降到|减少到|下降至)\s*({_NUM})\s*[（(]\s*({_NUM})\s*[^，,)]{{0,25}}[，,]\s*({_NUM})\s*\\?%"
)

# ── 判据 3/4/5：溯源与表格/引文 ──────────────────────────────────────
# 路径允许含空格（Windows 中文目录常见），以 " sha256:" 作终止符
_SOURCE_STAMP = re.compile(r"%\s*frozen-source:\s*(.+?)\s+sha256:([0-9a-fA-F]{64})")
_MANUAL_STAMP = re.compile(r"%\s*frozen-source:\s*manual\b", re.IGNORECASE)
_RICH_NUMBER = re.compile(r"\d{1,3}(?:,\d{3})+|\d+\.\d+")
_CODE_BLOCK = re.compile(
    r"\\begin\{(?:lstlisting|minted|verbatim)\}.*?\\end\{(?:lstlisting|minted|verbatim)\}",
    re.DOTALL,
)
_QUOTE_BLOCK = re.compile(r"\\begin\{quote\}(.*?)\\end\{quote\}", re.DOTALL)
_TABLE_BLOCK = re.compile(
    r"\\begin\{(?:table\*?|longtable)\}(.*?)\\end\{(?:table\*?|longtable)\}",
    re.DOTALL,
)
_INPUT_CMD = re.compile(r"\\(?:input|include)\s*\{([^}]+)\}")

# ── 判据 6：claim 映射表 ──────────────────────────────────────────────
_CLAIM_NUMBER = re.compile(r"[0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?")
_DEFAULT_CLAIM_NAMES = (
    "letter_claims.csv",
    "表18_信函数字核对.csv",
    "claim映射表.csv",
    "claims.csv",
    "信中数字核对.csv",
)


def _read_text(path: Path) -> str:
    """UTF-8（兼容 BOM）→ GB18030 → GBK；行尾统一为 \\n（CRLF 会让锚点/逐字节比较跨机器分叉）。"""
    for enc in ("utf-8", "utf-8-sig", "gb18030", "gbk"):
        try:
            text = path.read_text(encoding=enc)
        except (UnicodeDecodeError, LookupError):
            continue
        return text.replace("\r\n", "\n").replace("\r", "\n")
    return path.read_text(encoding="utf-8", errors="ignore").replace("\r\n", "\n").replace("\r", "\n")


def _threshold(thresholds: dict[str, Any] | None, key: str, default: Any) -> Any:
    if isinstance(thresholds, dict):
        section = thresholds.get("consistency", {})
        if isinstance(section, dict) and key in section:
            return section[key]
    return default


def _strip_comment(line: str) -> str:
    """去掉未转义的 ``%`` 之后的内容（``\\%`` 是正文里的百分号）。"""
    index = 0
    while True:
        index = line.find("%", index)
        if index < 0:
            return line
        backslashes = 0
        cursor = index - 1
        while cursor >= 0 and line[cursor] == "\\":
            backslashes += 1
            cursor -= 1
        if backslashes % 2 == 0:
            return line[:index]
        index += 1


def _clean(text: str) -> str:
    """剥注释与代码块，保留行数（便于报行号）。"""
    text = _CODE_BLOCK.sub(lambda match: "\n" * match.group(0).count("\n"), text)
    return "\n".join(_strip_comment(line) for line in text.splitlines())


def _normalize(text: str) -> str:
    """把 LaTeX 的千分位写法换成普通字符（行数不变）。

    ``529{,}241.7`` / ``529\\,241.7`` → ``529,241.7``；``20\\,\\%`` → ``20\\%``
    （先处理这一种，否则 ``\\,`` 变逗号后百分号就认不出来了）；``~`` → 空格。
    """
    return (
        text.replace("{,}", ",")
        .replace("\\,\\%", "\\%")
        .replace("\\,", ",")
        .replace("~", " ")
    )


def _line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _to_float(literal: str) -> float:
    return float(literal.replace(",", "").replace("\\,", "").replace(" ", ""))


def iter_tex_files(paper_dir: Path) -> list[Path]:
    """主文件（论文.tex）优先，沿 ``\\input``/``\\include`` 追踪分章文件。

    没有论文.tex 时退回目录下全部 .tex（兼容自定义主文件名）。
    ``\\input{0.摘要}`` 这类带点号的文件名不能用 ``Path.with_suffix``（会把
    ``0.摘要`` 的后缀误判成 ``.摘要`` 并拼出 ``0.tex``），这里按字符串补 ``.tex``。
    """
    main = paper_dir / "论文.tex"
    if not main.is_file():
        return [p for p in sorted(paper_dir.rglob("*.tex")) if p.is_file()]
    ordered, queue = [], [main]
    while queue:
        path = queue.pop(0)
        if path in ordered or not path.is_file():
            continue
        ordered.append(path)
        for name in _INPUT_CMD.findall(_read_text(path)):
            name = name.strip()
            target = None
            for base in (paper_dir, path.parent):
                for option in (base / name, Path(str(base / name) + ".tex")):
                    if option.is_file():
                        target = option
                        break
                if target is not None:
                    break
            if target is not None:
                queue.append(target)
    return ordered


def _sentences(text: str):
    """按句号切句；小数点后的点不算句末（后面紧跟数字或空白+小写不算）。"""
    start = 0
    for match in re.finditer(r"[。！？]|[.!?](?=\s+[A-Z0-9\\(])", text):
        yield start, match.end()
        start = match.end()
    if start < len(text):
        yield start, len(text)


def _check_absolute(text: str, filename: str, maximum: float) -> list[str]:
    issues: list[str] = []
    for start, end in _sentences(text):
        sentence = _ABSOLUTE_EXEMPT.sub("", text[start:end])
        word = _ABSOLUTE.search(sentence)
        if not word:
            continue
        for percent_match in _PERCENT.finditer(sentence):
            value = float(percent_match.group(1))
            if 0 < value < maximum:
                line = _line_of(text, start + word.start())
                issues.append(
                    f"{filename}:{line} 绝对化措辞「{word.group(0)}」与 {value:g}% 同句（<{maximum:g}%）"
                )
                break
    return issues


def _check_arithmetic(text: str, filename: str, tolerance: float) -> list[str]:
    issues: list[str] = []
    for pattern in (_FROM_TO_EN, _FROM_TO_CN):
        for match in pattern.finditer(text):
            begin, end, saved, percent = (_to_float(item) for item in match.groups())
            line = _line_of(text, match.start())
            delta = abs((begin - end) - saved)
            allowed = max(0.5, abs(saved) * tolerance / 100.0)
            if delta > allowed:
                issues.append(
                    f"{filename}:{line} 区间算术不符: {begin:g} → {end:g} 之差应为 {begin - end:g}，文中写 {saved:g}"
                )
                continue
            if begin:
                expected = saved / begin * 100.0
                if abs(expected - percent) > tolerance:
                    issues.append(
                        f"{filename}:{line} 降幅不符: {saved:g}/{begin:g} = {expected:.2f}%，文中写 {percent:g}%"
                    )
    return issues


def _check_sources(paper_dir: Path, text: str, filename: str) -> list[str]:
    """text 必须是原文（含注释），否则 frozen-source 会被注释剥离吃掉。"""
    issues: list[str] = []
    roots = [paper_dir, paper_dir.parent]
    for match in _SOURCE_STAMP.finditer(text):
        raw_path, digest = match.group(1).strip(), match.group(2).lower()
        line = _line_of(text, match.start())
        target = None
        for root in roots:
            candidate = (root / raw_path).resolve()
            if candidate.is_file():
                target = candidate
                break
        if target is None:
            issues.append(f"{filename}:{line} frozen-source 指向的文件不存在: {raw_path}")
            continue
        actual = hashlib.sha256(target.read_bytes()).hexdigest()
        if actual != digest:
            issues.append(
                f"{filename}:{line} 源文件已更新但本段未重新生成（sha256 不匹配）: {raw_path}"
            )
    return issues


def _check_quotes(text: str, filename: str, minimum: int) -> list[str]:
    """text 必须是原文：溯源戳写在注释里，剥注释后就看不到。"""
    issues: list[str] = []
    for match in _QUOTE_BLOCK.finditer(text):
        body = match.group(1)
        rich = _RICH_NUMBER.findall(body)
        if len(rich) < minimum:
            continue
        line = _line_of(text, match.start())
        # 溯源戳允许写在 \begin{quote} 前 5 行内，或块内首行
        prefix = text[: match.start()].splitlines()[-5:]
        if any("frozen-source" in item for item in prefix) or "frozen-source" in body:
            continue
        issues.append(
            f"{filename}:{line} 引文含 {len(rich)} 个数字但未声明 frozen-source（手抄易与生成文件分叉）"
        )
    return issues


def _flatten_numbers(node: Any, prefix: str, out: dict[str, float]) -> None:
    """把冻结数字 JSON 摊平成 ``Q5.co2_saved_t -> 134827.6``。

    A 题模板的格式是 ``key -> {value, unit, where}``；遇到带 ``value`` 的对象
    时把值归到父键，而不是 ``key.value``，这样 claim 表可以直接写
    ``psnr_ours`` / ``Q5.co2_saved_t``。``$`` 开头的键是注释，不参与。
    """
    if isinstance(node, bool):
        return
    if isinstance(node, (int, float)):
        out[prefix] = float(node)
        return
    if isinstance(node, dict):
        value = node.get("value")
        if isinstance(value, bool):
            return
        if isinstance(value, (int, float)):
            if prefix:
                out[prefix] = float(value)
            return
        if isinstance(value, str) and _CLAIM_NUMBER.fullmatch(value.strip()):
            if prefix:
                out[prefix] = float(value.strip().replace(",", ""))
            return
        for key, child in node.items():
            if str(key).startswith("$"):
                continue
            _flatten_numbers(child, f"{prefix}.{key}" if prefix else str(key), out)
        return
    if isinstance(node, str):
        text = node.strip()
        if _CLAIM_NUMBER.fullmatch(text):
            if prefix:
                out[prefix] = float(text.replace(",", ""))


def _check_table_stamps(text: str, filename: str, minimum: int) -> list[str]:
    """数字表格必须声明来源：要么 frozen-source + sha256，要么显式 manual。

    表格是"重算后最容易忘"的产物——q2.py 重跑、表没重新生成，旧行就留在
    论文里。要求作者对大表做一次显式选择：可溯源（哈希会校验）或承认手填。
    溯源戳在注释里，所以判"有没有戳"必须看原文（表前 8 行或表体内部）；
    判"有几个数"才用剥过注释的正文。
    """
    issues: list[str] = []
    for match in _TABLE_BLOCK.finditer(text):
        raw_body = match.group(1)
        count = len(_CLAIM_NUMBER.findall(_clean(raw_body)))
        if count < minimum:
            continue
        line = _line_of(text, match.start())
        prefix = text[: match.start()].splitlines()[-8:]
        has_hash = any(_SOURCE_STAMP.search(item) for item in prefix) or bool(_SOURCE_STAMP.search(raw_body))
        has_manual = any(_MANUAL_STAMP.search(item) for item in prefix) or bool(_MANUAL_STAMP.search(raw_body))
        if not (has_hash or has_manual):
            issues.append(
                f"{filename}:{line} 表格含 {count} 个数字但未声明 frozen-source（重算后易残留旧行）"
            )
    return issues


def _claim_columns(header: list[str]) -> tuple[int, int]:
    """找 claim 表的"信中数字"和"冻结键"列；兼容中英文表头。"""
    label_idx = -1
    key_idx = -1
    for index, cell in enumerate(header):
        name = cell.strip()
        low = name.lower()
        if label_idx < 0 and ("信中" in name or "数字" in name or "claim" in low):
            label_idx = index
        if key_idx < 0 and ("冻结" in name or "键" in name or "key" in low or "来源" in name):
            key_idx = index
    if label_idx < 0:
        label_idx = 0
    if key_idx < 0 or key_idx == label_idx:
        key_idx = 1 if label_idx == 0 else 0
    return label_idx, key_idx


def _check_claims(paper_dir: Path, thresholds: dict[str, Any] | None) -> list[str]:
    """claim 映射表的数值必须与冻结值一致（信中印旧数、产物是新数）。

    搜索范围只认 ``<工作区>/求解/``；没有 ``求解/`` 时只看论文目录本身。
    不能退回 ``workspace.rglob``——论文放在 %TEMP% 或共享目录时，会把机器上
    别的项目残留的 ``letter_claims.csv`` / ``冻结数字.json`` 当本项目产物，
    报出并不存在的"冻结键不存在"。
    """
    workspace = paper_dir.parent
    solve_dir = workspace / "求解"
    search_root = solve_dir if solve_dir.is_dir() else paper_dir
    frozen: dict[str, float] = {}
    for path in sorted(search_root.rglob("冻结数字.json")):
        try:
            payload = json.loads(_read_text(path))
        except (OSError, ValueError):
            continue
        if isinstance(payload, dict):
            _flatten_numbers(payload, "", frozen)
    if not frozen:
        return []

    configured = _threshold(thresholds, "claimFiles", _DEFAULT_CLAIM_NAMES)
    allowed_names = {str(name) for name in configured} if isinstance(configured, (list, tuple, set)) else set(_DEFAULT_CLAIM_NAMES)

    issues: list[str] = []
    for path in sorted(search_root.rglob("*.csv")):
        if path.name not in allowed_names:
            continue
        try:
            rows = list(csv.reader(_read_text(path).splitlines()))
        except OSError:
            continue
        if not rows:
            continue
        label_idx, key_idx = _claim_columns(rows[0])
        for row in rows[1:]:
            if len(row) <= max(label_idx, key_idx):
                continue
            label, key = row[label_idx].strip(), row[key_idx].strip()
            literals = _CLAIM_NUMBER.findall(label)
            if not literals or not key:
                continue
            expected = frozen.get(key)
            if expected is None:
                issues.append(f"{path.name} 冻结键不存在: {key}")
                continue
            literal = literals[0]
            decimals = len(literal.split(".")[1]) if "." in literal else 0
            if abs(round(expected, decimals) - float(literal.replace(",", ""))) > 1e-9:
                issues.append(f"{path.name} 「{label}」与 {key}={expected} 不符")
    return issues


def check_consistency(
    paper_dir: Path,
    thresholds: dict[str, Any] | None = None,
    workspace: Path | None = None,
) -> dict[str, Any]:
    """跑六个判据，返回 ``{"id", "status", "detail", "issues"}``。"""
    files = iter_tex_files(paper_dir)
    if not files:
        return {"id": "consistency", "status": "N/A", "detail": "无 .tex 主文件", "issues": []}

    maximum = float(_threshold(thresholds, "absoluteMaxPercent", 95))
    tolerance = float(_threshold(thresholds, "arithmeticTolerancePct", 0.5))
    quote_minimum = int(_threshold(thresholds, "quoteNumberThreshold", 3))
    table_minimum = int(_threshold(thresholds, "tableStampMinNumbers", 12))

    issues: list[str] = []
    for path in files:
        raw = _read_text(path)
        text = _normalize(_clean(raw))
        issues += _check_absolute(text, path.name, maximum)
        issues += _check_arithmetic(text, path.name, tolerance)
        issues += _check_sources(paper_dir, raw, path.name)
        issues += _check_quotes(raw, path.name, quote_minimum)
        issues += _check_table_stamps(raw, path.name, table_minimum)
    issues += _check_claims(paper_dir, thresholds)

    status = "FAIL" if issues else "PASS"
    detail = f"跨位置一致性 {len(issues)} 处冲突" if issues else "绝对化措辞/区间算术/生成物溯源/引文/表格/claim 六类均未命中"
    if issues:
        detail += ": " + "; ".join(issues[:3])
        if len(issues) > 3:
            detail += f" …(+{len(issues) - 3})"
    return {"id": "consistency", "status": status, "detail": detail, "issues": issues}
