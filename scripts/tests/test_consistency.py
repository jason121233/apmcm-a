"""A 题 consistency 检查回归：六个判据与 A 题冻结数字格式。"""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS_DIR))
from consistency import check_consistency  # noqa: E402


def write_paper(root: Path, body: str) -> Path:
    paper = root / "论文"
    paper.mkdir(parents=True, exist_ok=True)
    tex = paper / "论文.tex"
    tex.write_text(body, encoding="utf-8")
    return tex


def status(root: Path, thresholds: dict | None = None) -> tuple[str, str]:
    result = check_consistency(root / "论文", thresholds, root)
    return str(result["status"]), str(result["detail"])


class ConsistencyTests(unittest.TestCase):
    def test_clean_paper_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(root, "\\section*{Summary}\nPSNR is 24.31 dB; GCI is 1.3\\%.\n")
            self.assertEqual(status(root)[0], "PASS")

    def test_full_electrification_on_half_fleet_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(root, "We model one year of a fully electrified city at the 50.07\\% share.\n")
            state, detail = status(root)
            self.assertEqual(state, "FAIL")
            self.assertIn("绝对化", detail)
            self.assertIn("50.07", detail)

    def test_hundred_percent_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(root, "Buses reach 100\\% electrification; taxis reach 95\\%.\n")
            self.assertEqual(status(root)[0], "PASS")

    def test_absolute_word_without_percent_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(root, "The peak of 128.9 MW is fully shaveable by V2G.\n")
            self.assertEqual(status(root)[0], "PASS")

    def test_code_block_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(root, "\\begin{lstlisting}\nb = np.full(m, 10.0)  % 50\\% placeholder\n\\end{lstlisting}\n")
            self.assertEqual(status(root)[0], "PASS")

    def test_consistent_range_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(
                root,
                "It cuts CO$_2$ from 529\\,241.7 to 394\\,414.2 t/yr "
                "(134\\,827.6 t, 25.5\\%, 134.8 kg per person).\n",
            )
            self.assertEqual(status(root)[0], "PASS")

    def test_stale_endpoint_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(
                root,
                "It cuts CO$_2$ from 529\\,241.7 to 395\\,957.6 t/yr "
                "(134\\,827.6 t, 25.5\\%).\n",
            )
            state, detail = status(root)
            self.assertEqual(state, "FAIL")
            self.assertIn("区间算术不符", detail)

    def test_percent_mismatch_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(
                root,
                "It cuts CO$_2$ from 529\\,241.7 to 394\\,414.2 t/yr "
                "(134\\,827.6 t, 20.0\\%).\n",
            )
            state, detail = status(root)
            self.assertEqual(state, "FAIL")
            self.assertIn("降幅不符", detail)

    def test_chinese_variant_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(root, "全市碳排放从 529241.7 降至 395957.6（134827.6，25.5\\%）。\n")
            state, detail = status(root)
            self.assertEqual(state, "FAIL")
            self.assertIn("区间算术不符", detail)

    def test_matching_hash_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root / "表5.csv"
            data.write_text("2024,35.37\n", encoding="utf-8")
            digest = hashlib.sha256(data.read_bytes()).hexdigest()
            write_paper(
                root,
                f"% frozen-source: 表5.csv sha256:{digest}\n"
                "\\begin{table}\\begin{tabular}{cc}2024 & 35.37\\\\\\end{tabular}\\end{table}\n",
            )
            self.assertEqual(status(root)[0], "PASS")

    def test_changed_source_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root / "表5.csv"
            data.write_text("2024,33.12\n", encoding="utf-8")
            digest = hashlib.sha256(data.read_bytes()).hexdigest()
            write_paper(
                root,
                f"% frozen-source: 表5.csv sha256:{digest}\n"
                "\\begin{table}\\begin{tabular}{cc}2024 & 35.37\\\\\\end{tabular}\\end{table}\n",
            )
            data.write_text("2024,35.37\n", encoding="utf-8")
            state, detail = status(root)
            self.assertEqual(state, "FAIL")
            self.assertIn("未重新生成", detail)

    def test_missing_source_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(root, "% frozen-source: 不存在.csv sha256:" + "0" * 64 + "\n正文\n")
            state, detail = status(root)
            self.assertEqual(state, "FAIL")
            self.assertIn("不存在", detail)

    def test_hand_copied_quote_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(
                root,
                "\\begin{quote}\n"
                "One year saves 134,828 t of CO$_2$; that is 7,367,626 trees "
                "or 57,539 cars off the road.\n"
                "\\end{quote}\n",
            )
            state, detail = status(root)
            self.assertEqual(state, "FAIL")
            self.assertIn("手抄", detail)

    def test_stamped_quote_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            letter = root / "open_letter.md"
            letter.write_text("134,828 t; 7,367,626 trees; 57,539 cars.\n", encoding="utf-8")
            digest = hashlib.sha256(letter.read_bytes()).hexdigest()
            write_paper(
                root,
                f"% frozen-source: open_letter.md sha256:{digest}\n"
                "\\begin{quote}\n134,828 t; 7,367,626 trees; 57,539 cars.\n\\end{quote}\n",
            )
            self.assertEqual(status(root)[0], "PASS")

    def test_big_table_without_stamp_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(
                root,
                "\\begin{table}[H]\n\\centering\n\\begin{tabular}{cccccc}\n"
                "2024 & 35.37 & 26.1 & 47.1 & 1,085.7 & 3,295.2 \\\\\n"
                "2033 & 85.75 & 78.3 & 93.7 & 3,145.7 & 20,519.4 \\\\\n"
                "\\end{tabular}\n\\end{table}\n",
            )
            state, detail = status(root)
            self.assertEqual(state, "FAIL")
            self.assertIn("未声明 frozen-source", detail)

    def test_manual_stamp_is_explicit_escape(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(
                root,
                "% frozen-source: manual（手填，无 CSV）\n"
                "\\begin{table}[H]\n\\centering\n\\begin{tabular}{cccccc}\n"
                "2024 & 35.37 & 26.1 & 47.1 & 1,085.7 & 3,295.2 \\\\\n"
                "2033 & 85.75 & 78.3 & 93.7 & 3,145.7 & 20,519.4 \\\\\n"
                "\\end{tabular}\n\\end{table}\n",
            )
            self.assertEqual(status(root)[0], "PASS")

    def _claim_workspace(self, root: Path, claims: str, frozen: dict) -> None:
        results = root / "求解" / "问题6" / "结果"
        results.mkdir(parents=True, exist_ok=True)
        (root / "求解" / "冻结数字.json").write_text(json.dumps(frozen, ensure_ascii=False), encoding="utf-8")
        (results / "letter_claims.csv").write_text("信中数字,冻结键,说明\n" + claims, encoding="utf-8")
        write_paper(root, "\\section*{Summary}\nThe letter is 692 words.\n")

    def test_stale_claim_value_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._claim_workspace(
                root,
                '"133,284 t CO2",Q5.co2_saved_t,信\n',
                {"Q5": {"co2_saved_t": {"value": 134827.6, "unit": "t"}}},
            )
            state, detail = status(root)
            self.assertEqual(state, "FAIL")
            self.assertIn("133,284", detail)
            self.assertIn("134827.6", detail)

    def test_matching_claim_value_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._claim_workspace(
                root,
                '"134,828 t CO2",Q5.co2_saved_t,信\n',
                {"Q5": {"co2_saved_t": {"value": 134827.6, "unit": "t"}}},
            )
            self.assertEqual(status(root)[0], "PASS")

    def test_flat_a_frozen_key_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._claim_workspace(
                root,
                '"24.31 dB",psnr_ours,摘要\n',
                {"psnr_ours": {"value": 24.31, "unit": "dB", "where": "表2"}},
            )
            self.assertEqual(status(root)[0], "PASS")

    def test_unknown_frozen_key_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._claim_workspace(
                root,
                '"575 t CO",Q5.no_such_key,信\n',
                {"Q5": {"co2_saved_t": {"value": 134827.6}}},
            )
            state, detail = status(root)
            self.assertEqual(state, "FAIL")
            self.assertIn("冻结键不存在", detail)


if __name__ == "__main__":
    unittest.main()
