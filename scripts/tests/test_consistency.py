"""A 题 consistency 检查回归：六个判据、A 题冻结数字格式，以及 v1.2.1 修复的边界。"""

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


BIG_TABLE = (
    "\\begin{table}[H]\n\\centering\n\\begin{tabular}{cccccc}\n"
    "2024 & 35.37 & 26.1 & 47.1 & 1,085.7 & 3,295.2 \\\\\n"
    "2033 & 85.75 & 78.3 & 93.7 & 3,145.7 & 20,519.4 \\\\\n"
    "\\end{tabular}\n\\end{table}\n"
)


class ConsistencyTests(unittest.TestCase):
    # ── 判据 1：绝对化措辞 ──────────────────────────────────────────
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

    def test_hundred_percent_with_lower_percent_fails(self) -> None:
        """100% 本身就是绝对化措辞；同句再有 <95% 的数即命中（与 C 题口径一致）。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(root, "We achieve 100\\% coverage while the baseline reaches 80\\%.\n")
            state, detail = status(root)
            self.assertEqual(state, "FAIL")
            self.assertIn("100", detail)

    def test_absolute_word_without_percent_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(root, "The peak of 128.9 MW is fully shaveable by V2G.\n")
            self.assertEqual(status(root)[0], "PASS")

    def test_technical_collocations_exempt(self) -> None:
        """full rank / full width / fully connected / entire domain 不是完整性断言。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(
                root,
                "The Jacobian keeps full rank at the 50\\% sparsity level. "
                "The full width at half maximum is 3.2 mm. "
                "A fully connected head is used for 30\\% of the samples. "
                "Over the entire domain the error stays below 1\\%.\n",
            )
            self.assertEqual(status(root)[0], "PASS")

    def test_chinese_absolute_word_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(root, "全市公交实现全面电动化，占比 50\\%。\n")
            state, detail = status(root)
            self.assertEqual(state, "FAIL")
            self.assertIn("全面", detail)

    def test_thin_space_percent_detected(self) -> None:
        """LaTeX 的 ``50\\,\\%`` 以前被 \\, → , 的替换吃掉，导致百分数认不出。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(root, "The city is fully electrified at 50\\,\\% share.\n")
            state, detail = status(root)
            self.assertEqual(state, "FAIL")
            self.assertIn("50", detail)

    def test_chinese_technical_collocations_exempt(self) -> None:
        """工程惯用语里的"完全"不是完整性断言（同句出现 <95% 也不该 FAIL）。"""
        for phrase in ("完全发展湍流中，换热效率提升 50.07\\%。",
                       "完全匹配层吸收了 50.07\\% 的反射波。",
                       "完全燃烧工况下锅炉热效率为 50.07\\%。",
                       "完全弹性碰撞后动能损失 50.07\\%。",
                       "满负荷运行时耗油率下降 50.07\\%。"):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                write_paper(root, phrase + "\n")
                state, detail = status(root)
                self.assertEqual(state, "PASS", f"{phrase} -> {detail}")

    def test_english_technical_collocations_exempt(self) -> None:
        for phrase in ("Fully developed flow raises the Nusselt number by 50.07\\%.",
                       "A perfectly matched layer absorbs 50.07\\% of the reflection.",
                       "Complete combustion at 50.07\\% excess air is assumed."):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                write_paper(root, phrase + "\n")
                state, detail = status(root)
                self.assertEqual(state, "PASS", f"{phrase} -> {detail}")

    def test_true_positive_survives_exemptions(self) -> None:
        """豁免只针对技术搭配：真正的"完整性断言 + 未达标百分数"仍必须 FAIL。"""
        for phrase in ("该系统已实现完全电气化，但覆盖率仅 50.07\\%。",
                       "The fleet is fully electrified at 50.07\\% coverage."):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                write_paper(root, phrase + "\n")
                state, detail = status(root)
                self.assertEqual(state, "FAIL", f"{phrase} -> {detail}")

    def test_code_block_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(root, "\\begin{lstlisting}\nb = np.full(m, 10.0)  % 50\\% placeholder\n\\end{lstlisting}\n")
            self.assertEqual(status(root)[0], "PASS")

    # ── 判据 2：区间算术 ────────────────────────────────────────────
    def test_consistent_range_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(
                root,
                "It cuts CO$_2$ from 529\\,241.7 to 394\\,414.2 t/yr "
                "(134\\,827.6 t, 25.5\\%, 134.8 kg per person).\n",
            )
            self.assertEqual(status(root)[0], "PASS")

    def test_brace_thousands_range_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(
                root,
                "It cuts CO$_2$ from 529{,}241.7 to 394{,}414.2 t/yr (134{,}827.6 t, 25.5\\%).\n",
            )
            self.assertEqual(status(root)[0], "PASS")

    def test_rounded_integer_range_passes(self) -> None:
        """整数端点四舍五入后的差值允许 ±0.5 的舍入误差。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(root, "Emissions fall from 100.0 to 66.7 (33.3, 33.3\\%).\n")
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

    # ── 判据 3：生成物溯源 ──────────────────────────────────────────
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

    def test_path_with_spaces_resolves(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root / "my table.csv"
            data.write_text("2024,35.37\n", encoding="utf-8")
            digest = hashlib.sha256(data.read_bytes()).hexdigest()
            write_paper(root, f"% frozen-source: my table.csv sha256:{digest}\n正文\n")
            self.assertEqual(status(root)[0], "PASS")

    # ── 判据 4：手抄引文 ────────────────────────────────────────────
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

    # ── 判据 5：数字表格 ────────────────────────────────────────────
    def test_big_table_without_stamp_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(root, BIG_TABLE)
            state, detail = status(root)
            self.assertEqual(state, "FAIL")
            self.assertIn("未声明 frozen-source", detail)

    def test_manual_stamp_is_explicit_escape(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(root, "% frozen-source: manual（手填，无 CSV）\n" + BIG_TABLE)
            self.assertEqual(status(root)[0], "PASS")

    def test_stamp_inside_table_counts(self) -> None:
        """戳写在 \\begin{table} 之后（表体内部）同样有效；以前只看表前 8 行会误报。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            body = BIG_TABLE.replace("\\begin{table}[H]\n", "\\begin{table}[H]\n% frozen-source: manual\n")
            write_paper(root, body)
            self.assertEqual(status(root)[0], "PASS")

    def test_small_table_needs_no_stamp(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(root, "\\begin{table}\\begin{tabular}{ccc}1.1 & 2.2 & 3.3\\\\\\end{tabular}\\end{table}\n")
            self.assertEqual(status(root)[0], "PASS")

    # ── 判据 6：claim 映射表 ────────────────────────────────────────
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

    def test_over_precise_claim_fails(self) -> None:
        """信中写 134,827.61（两位小数）而冻结值是 134827.6：精度对不上也算不符。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._claim_workspace(
                root,
                '"134,827.61 t CO2",Q5.co2_saved_t,信\n',
                {"Q5": {"co2_saved_t": {"value": 134827.6, "unit": "t"}}},
            )
            state, detail = status(root)
            self.assertEqual(state, "FAIL")
            self.assertIn("不符", detail)

    def test_flat_a_frozen_key_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._claim_workspace(
                root,
                '"24.31 dB",psnr_ours,摘要\n',
                {"psnr_ours": {"value": 24.31, "unit": "dB", "where": "表2"}},
            )
            self.assertEqual(status(root)[0], "PASS")

    def test_dollar_keys_ignored_in_frozen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._claim_workspace(
                root,
                '"24.31 dB",psnr_ours,摘要\n',
                {"$comment": "说明", "psnr_ours": {"value": 24.31, "unit": "dB"}},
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

    # ── 文件范围：只查主文件及其 \input ─────────────────────────────
    def test_unreferenced_draft_not_checked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(root, "\\section*{Summary}\nAll numbers are consistent.\n")
            (root / "论文" / "old_draft.tex").write_text(
                "fully electrified at 50.07\\%\n", encoding="utf-8")
            self.assertEqual(status(root)[0], "PASS")

    def test_input_file_is_checked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(root, "\\documentclass{article}\n\\begin{document}\n\\input{chapters/intro}\n\\end{document}\n")
            (root / "论文" / "chapters").mkdir()
            (root / "论文" / "chapters" / "intro.tex").write_text(
                "fully electrified at 50.07\\%\n", encoding="utf-8")
            state, detail = status(root)
            self.assertEqual(state, "FAIL")
            self.assertIn("intro.tex", detail)

    def test_no_main_file_falls_back_to_all_tex(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "论文").mkdir()
            (root / "论文" / "paper.tex").write_text("fully electrified at 50.07\\%\n", encoding="utf-8")
            self.assertEqual(status(root)[0], "FAIL")

    def test_result_carries_issue_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(root, BIG_TABLE + "\nfully electrified at 50.07\\%\n")
            result = check_consistency(root / "论文", None, root)
            self.assertEqual(result["status"], "FAIL")
            self.assertGreaterEqual(len(result["issues"]), 2)

    # ── claim 搜索范围：不能越界到兄弟目录（C 题 0.7.4 的同类问题）──────────
    def test_claim_sibling_directory_not_polluted(self) -> None:
        """没有 <工作区>/求解/ 时只看论文目录；兄弟目录里别人的 claim 表与冻结数字必须忽略。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(root, "\\section*{Summary}\nThe letter is 692 words.\n")
            other = root / "别的项目"
            other.mkdir()
            (other / "letter_claims.csv").write_text('信中数字,冻结键\n"575 t",Q5.co2_saved_t\n', encoding="utf-8")
            (other / "冻结数字.json").write_text('{"Q5": {"co2_saved_t": {"value": 134827.6}}}', encoding="utf-8")
            state, detail = status(root)
            self.assertEqual(state, "PASS", detail)

    def test_claim_in_paper_dir_still_checked(self) -> None:
        """论文目录自身的 claim 表仍要核对（没有 求解/ 的布局下）。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paper = root / "论文"
            paper.mkdir(parents=True)
            (paper / "论文.tex").write_text("\\section*{Summary}\nThe letter is 692 words.\n", encoding="utf-8")
            (paper / "冻结数字.json").write_text('{"Q5": {"co2_saved_t": {"value": 134827.6}}}', encoding="utf-8")
            (paper / "letter_claims.csv").write_text('信中数字,冻结键\n"133,284 t",Q5.co2_saved_t\n', encoding="utf-8")
            state, detail = status(root)
            self.assertEqual(state, "FAIL")
            self.assertIn("133,284", detail)

    # ── \input 文件解析：带点号的文件名不能靠 with_suffix ──────────────────
    def test_dotted_input_filename_resolved(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(root, "\\documentclass{article}\n\\begin{document}\n\\input{0.摘要}\n\\end{document}\n")
            (root / "论文" / "0.摘要.tex").write_text("fully electrified at 50.07\\%\n", encoding="utf-8")
            state, detail = status(root)
            self.assertEqual(state, "FAIL")
            self.assertIn("0.摘要.tex", detail)

    def test_iter_tex_files_public(self) -> None:
        from consistency import iter_tex_files
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_paper(root, "\\input{chapters/intro}\n")
            (root / "论文" / "chapters").mkdir()
            (root / "论文" / "chapters" / "intro.tex").write_text("intro\n", encoding="utf-8")
            names = [p.name for p in iter_tex_files(root / "论文")]
            self.assertEqual(names, ["论文.tex", "intro.tex"])

    def test_all_six_criteria_fire_through_public_entry(self) -> None:
        """六条判据必须都能从公开入口触发：只在辅助函数里生效的规则等于死规则。

        （对应 ultramath 0.7.5 的教训：段落规则在 CLI 路径上永远返回 0。）
        """
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paper = root / "论文"
            paper.mkdir(parents=True)
            (paper / "数据.csv").write_text("x,y\n1,2\n", encoding="utf-8")
            body = (
                "fully electrified at 50.07\\%\n"
                "from 529,241.7 to 395,957.6 (134,827.6, 25.5\\%)\n"
                "% frozen-source: 数据.csv sha256:" + "0" * 64 + "\n"
                + "\n" * 10
                + BIG_TABLE
                + "\\begin{quote}\n123.4  567.8  901.2\n\\end{quote}\n"
            )
            (paper / "论文.tex").write_text(body, encoding="utf-8")
            (paper / "冻结数字.json").write_text('{"Q5": {"co2_saved_t": {"value": 134827.6}}}', encoding="utf-8")
            (paper / "letter_claims.csv").write_text('信中数字,冻结键\n"133,284 t",Q5.co2_saved_t\n', encoding="utf-8")
            result = check_consistency(paper, None, root)
            joined = "\n".join(str(i) for i in result["issues"])
            for marker in ("绝对化措辞", "区间算术不符", "sha256 不匹配", "引文含", "表格含", "不符"):
                self.assertIn(marker, joined, f"criterion missing: {marker}\n{joined}")


if __name__ == "__main__":
    unittest.main()
