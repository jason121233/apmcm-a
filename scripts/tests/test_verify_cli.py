"""verify_a CLI 行为：命令行开关不得静默失效（对照 ultramath 0.7.5 的 --soft）。"""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import verify_a  # noqa: E402

ALL_SKIPS = ["artifacts", "placeholders", "numbers", "figures", "latex",
             "units", "metrics", "evidence", "consistency", "review"]


def run(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = verify_a.main(argv)
    return code, out.getvalue(), err.getvalue()


class CliTests(unittest.TestCase):
    def test_inert_allow_missing_warns(self) -> None:
        """frame 阶段传 --allow-missing compile 是空操作：必须留 WARN，不能静默。"""
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "求解").mkdir()
            code, out, _ = run(["--root", tmp, "--phase", "frame", "--allow-missing", "compile"])
            self.assertIn("--allow-missing compile has no effect at phase 'frame'", out)
            self.assertEqual(code, 1)  # 空工程仍因缺产物 FAIL，WARN 不改变结论

    def test_applicable_allow_missing_is_quiet(self) -> None:
        """paper 阶段传 --allow-missing compile 是有效操作，不该多嘴。"""
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "论文").mkdir()
            code, out, _ = run(["--root", tmp, "--phase", "paper", "--allow-missing", "compile", "--skip", *ALL_SKIPS])
            self.assertNotIn("has no effect", out)
            self.assertEqual(code, 0)

    def test_root_hint_points_at_the_real_project(self) -> None:
        """--root 指到上一层时，错误信息要直接给出 did you mean。"""
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "2026A"
            (project / "求解").mkdir(parents=True)
            code, _, err = run(["--root", tmp, "--phase", "frame"])
            self.assertEqual(code, 2)
            self.assertIn("did you mean --root 2026A", err)

    def test_invalid_seats_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "求解").mkdir()
            code, _, err = run(["--root", tmp, "--phase", "review", "--seats", "0"])
            self.assertEqual(code, 2)
            self.assertIn("--seats must be >= 1", err)


if __name__ == "__main__":
    unittest.main()
