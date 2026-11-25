"""包级自检（对照 dsh-ultramath 0.7.4 的 validate-package）：
版本载体一致、必需文件齐全、模型库编号连续、模板占位宏闭合、文档路径不指向已迁移/不存在的脚本。
"""

from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = SKILL_ROOT / "templates"

REQUIRED = [
    "SKILL.md", "README.md", "CHANGELOG.md", "LICENSE", ".gitignore", ".gitattributes",
    "values/thresholds.json",
    "scripts/verify_a.py", "scripts/consistency.py", "scripts/freeze_stamp.py", "scripts/image_metrics.py",
    "scripts/tests/test_consistency.py", "scripts/tests/test_package.py", "scripts/tests/test_verify_cli.py",
    "templates/论文/论文_en.tex", "templates/论文/论文_zh.tex", "templates/论文/README.md",
    "templates/审稿/评分卡.md",
    "templates/求解/数据核检表.md", "templates/求解/符号与单位表.md", "templates/求解/参数来源表.csv",
    "templates/求解/冻结数字.json", "templates/求解/进度.md", "templates/求解/claim映射表.csv",
    "templates/求解/验证/README.md",
    "templates/求解/模型推导/框架设计.md", "templates/求解/模型推导/问题X_数学推导.md",
    "templates/求解/问题X/问题X_求解.py",
]


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


class PackageTests(unittest.TestCase):
    def test_required_files_exist(self) -> None:
        missing = [name for name in REQUIRED if not (SKILL_ROOT / name).is_file()]
        self.assertEqual(missing, [], f"missing files: {missing}")

    def test_model_library_is_complete_and_continuous(self) -> None:
        files = sorted((SKILL_ROOT / "模型库").glob("A*.md"))
        self.assertEqual(len(files), 18, f"model library has {len(files)} files, expected 18")
        numbers = []
        for path in files:
            m = re.match(r"A(\d{2})-", path.name)
            self.assertIsNotNone(m, f"bad model-library file name: {path.name}")
            numbers.append(int(m.group(1)))
            self.assertGreater(path.stat().st_size, 1000, f"{path.name} looks empty")
        self.assertEqual(numbers, list(range(1, 19)), "model library numbering must be A01..A18")

    def test_version_carriers_agree(self) -> None:
        version = json.loads(read(SKILL_ROOT / "values" / "thresholds.json"))["version"]
        skill = read(SKILL_ROOT / "SKILL.md")
        m = re.search(r"^metadata:\s*\n(?:\s+.*\n)*?\s+version:\s*\"?([0-9.]+)\"?", skill, re.M)
        self.assertIsNotNone(m, "SKILL.md metadata.version missing")
        self.assertEqual(m.group(1), version, "SKILL.md metadata.version != thresholds.json version")
        changelog = read(SKILL_ROOT / "CHANGELOG.md")
        first = re.search(r"^## v([0-9.]+)", changelog, re.M)
        self.assertIsNotNone(first)
        self.assertEqual(first.group(1), version, "CHANGELOG top entry != thresholds.json version")
        self.assertIn(f"v{version}", read(SKILL_ROOT / "README.md"), "README does not carry the current version")

    def test_placeholder_macros_are_balanced(self) -> None:
        """模板注释里出现 ``\\ph{`` 就必须在文件内闭合（v1.2.0 曾有一个未闭合的 ``\\ph{）``）。"""
        for tex in TEMPLATES.rglob("*.tex"):
            text = read(tex)
            index = 0
            while True:
                start = text.find("\\ph{", index)
                if start < 0:
                    break
                depth, cursor = 0, start + 3
                while cursor < len(text):
                    if text[cursor] == "{":
                        depth += 1
                    elif text[cursor] == "}":
                        depth -= 1
                        if depth == 0:
                            break
                    cursor += 1
                self.assertLess(cursor, len(text), f"{tex.name}: unclosed \\ph{{ at offset {start}")
                index = cursor + 1

    def test_docs_point_at_existing_scripts(self) -> None:
        """文档里写的 $SKILL_ROOT/scripts/<x>.py 必须真实存在（防止脚本迁移后文档指旧路径）。"""
        scripts_dir = SKILL_ROOT / "scripts"
        for doc in [SKILL_ROOT / "SKILL.md", SKILL_ROOT / "README.md", TEMPLATES / "论文" / "README.md",
                    TEMPLATES / "求解" / "数据核检表.md", TEMPLATES / "求解" / "验证" / "README.md"]:
            for name in re.findall(r"scripts[/\\]([A-Za-z_]+\.py)", read(doc)):
                self.assertTrue((scripts_dir / name).is_file(), f"{doc.name} references missing scripts/{name}")

    def test_templates_do_not_trip_the_placeholder_gate(self) -> None:
        """模板正文/注释不得含门禁的残留词（否则用户替换完 \\ph 仍 FAIL）。"""
        banned = ("待补", "待填", "待定", "占位", "TODO", "TBD", "FIXME")
        for path in TEMPLATES.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in {".md", ".tex", ".py", ".csv", ".json"}:
                continue
            text = read(path)
            hits = [word for word in banned if word in text]
            self.assertEqual(hits, [], f"{path.relative_to(SKILL_ROOT)} contains placeholder markers {hits}")

    def test_test_files_call_unittest_at_the_end(self) -> None:
        """``if __name__ == "__main__"`` 若被夹在文件中间，直接运行该文件会漏掉后半段用例。"""
        for path in (SKILL_ROOT / "scripts" / "tests").glob("test_*.py"):
            lines = [ln for ln in read(path).splitlines() if ln.strip()]
            self.assertIn('if __name__ == "__main__":', lines[-2:], f"{path.name}: main block is not at the end")

    def test_gitattributes_normalizes_text(self) -> None:
        text = read(SKILL_ROOT / ".gitattributes")
        self.assertIn("text=auto", text)
        self.assertIn("eol=lf", text)


if __name__ == "__main__":
    unittest.main()
