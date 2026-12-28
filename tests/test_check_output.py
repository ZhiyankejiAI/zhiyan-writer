"""改稿检查器的回归测试。运行 python -m unittest discover -s tests -p test_check_output.py"""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "chinese-writing-director" / "scripts" / "check_output.py"
loader = importlib.util.spec_from_file_location("cwd_checker", SCRIPT)
checker = importlib.util.module_from_spec(loader)
loader.loader.exec_module(checker)


def codes(*args, **kwargs):
    return {r["code"] for r in checker.analyze(*args, **kwargs)}


class ComparisonTests(unittest.TestCase):
    def test_normal_verb(self):
        self.assertEqual(checker.analyze("本月验收通过。", "本月验收通过。"), [])

    def test_whole_number(self):
        self.assertIn("quantity_change", codes("上限为 18 人。", "上限为 8 人。"))

    def test_roles_and_authority(self):
        self.assertTrue({"party_change", "negation_change"} <= codes("乙方不可撤回申请。", "甲方可撤回申请。"))
        self.assertIn("negation_change", codes("甲方可签字，乙方不可签字。", "甲方不可签字，乙方可签字。"))

    def test_direction(self):
        self.assertIn("number_order", codes("已由 7 人增至 4 人。", "已由 4 人增至 7 人。"))
        self.assertIn("number_order", codes("甲站5班，乙站3班。", "甲站3班，乙站5班。"))

    def test_permission_is_not_an_obligation(self):
        original, changed = "经评估后才可扩点。", "经评估后必须扩点。"
        self.assertIn("modality_change", codes(changed, original))
        self.assertIn("modality_change", codes(original, changed))
        self.assertFalse(codes("候车时可以阅读。", "候车时可自行阅读。"))

    def test_units_and_precision(self):
        for old, new in [("6万人", "6人"), ("12%", "12个百分点"), ("-2", "2"),
                         ("3人次", "3人"), ("8公里/小时", "8公里"), ("1.5万元", "1.5元"),
                         ("9:30", "9:00"), ("1.20", "1.2"), ("3人，3人", "3人")]:
            with self.subTest(old=old, new=new):
                self.assertIn("quantity_change", codes(new, old))

    def test_equivalent_forms(self):
        self.assertEqual(codes("９：００有 2,000 人，比例 ３０％。", "9:00有2000人，比例30%。"), set())
        self.assertEqual(codes("一九八四年和二〇二四年", "1984年和2024年"), set())

    def test_terms_and_names(self):
        self.assertIn("term_change", codes("状态为 NOT_READY", "状态为 READY"))
        self.assertIn("protected_missing", codes("状态为 NOT_READY", protect="READY"))
        self.assertIn("protected_missing", codes("拆袖间", protect="折袖间"))
        self.assertFalse(codes("折袖间", protect=("折袖间",)))

    def test_spelled_out_duration(self):
        self.assertIn("quantity_change", codes("这间店要关了。", "这间店开了三十年，要关了。"))
        self.assertFalse(codes("30年、12个月、2天、20秒", "三十年、十二个月、两天、二十秒"))
        self.assertFalse(codes("第一天", "第一天"))

    def test_scope_and_limits(self):
        self.assertIn("certainty_change", codes("工程已经完成。", "工程预计下周完成。"))
        self.assertIn("limit_change", codes("至少5人。", "最多5人。"))
        self.assertNotIn("negation_change", codes("你能不能来？", "你能来吗？"))


class StyleTests(unittest.TestCase):
    def test_single_vocab_is_not_a_verdict(self):
        for s in ["赋能", "构建索引。", "不仅能读，还能写。", "他不是没去，而是去晚了。", "用水深度为3米。"]:
            with self.subTest(text=s):
                self.assertFalse(codes(s))

    def test_dialogue_ellipsis(self):
        self.assertFalse(codes("我：先做。\n他：好。\n我：明天呢？", genre="dialogue"))
        self.assertFalse(codes("吃了不烧心。"))
        self.assertIn("compression", codes("学徒：演过。新版没走。先做。", genre="dialogue"))
        self.assertIn("compression", codes("效率要提。成果要看。"))
        self.assertIn("compression", codes("地下要看。"))

    def test_frames_and_collocation(self):
        self.assertIn("parallel", codes("提升品质，提升效率，提升体验。"))
        self.assertIn("repeated_frame", codes("不仅能看，还能写。不仅能写，还能画。"))
        self.assertIn("translation", codes("通过终端的使用，使得等候时间获得了降低。"))

    def test_title_and_speech(self):
        self.assertIn("title_role", codes("先核实成本，再决定报价。", genre="title"))
        self.assertFalse(codes("请先选择地点，再查看车次", genre="title"))
        self.assertFalse(codes("拍手，拍腿，拍手，拍腿。", genre="spoken"))
        self.assertIn("spoken_length", codes("请在确认日期和班次后，核对乘客姓名和证件号码，再检查本次选择的上车站和下车站，所有信息确认无误后即可购票。", genre="spoken"))

    def test_empty_input(self):
        self.assertIn("empty", codes("   \n"))


class CliTests(unittest.TestCase):
    def test_utf8_bom_and_read_only_input(self):
        with tempfile.TemporaryDirectory() as base:
            old = Path(base) / "一 原文.txt"
            new = Path(base) / "二 改稿.txt"
            old.write_text("折袖间限8人。", encoding="utf-8-sig")
            new.write_text("折袖限18人。", encoding="utf-8")
            before = (old.read_bytes(), new.read_bytes())
            result = subprocess.run([sys.executable, "-B", str(SCRIPT), str(new),
                                     "--original", str(old), "--protect", "折袖间",
                                     "--protect", "袖里有明年", "--genre", "dialogue"],
                                    capture_output=True, check=True, cwd=base)
            data = json.loads(result.stdout.decode("utf-8"))
            self.assertEqual({i["evidence"] for i in data if i["code"] == "protected_missing"}, {"袖里有明年", "折袖间"})
            self.assertIn("quantity_change", {i["code"] for i in data})
            self.assertTrue(all(set(i) == {"code", "evidence", "message"} for i in data))
            self.assertEqual((old.read_bytes(), new.read_bytes()), before)

    def test_missing_input(self):
        with tempfile.TemporaryDirectory() as base:
            result = subprocess.run([sys.executable, "-B", str(SCRIPT), "missing.txt"], capture_output=True, cwd=base)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn(b"Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
