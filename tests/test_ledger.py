import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from skills.predict.scripts import ledger as l

DATA = Path(__file__).resolve().parents[1] / "examples" / "museum"


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.a = l.read_case(DATA / "before.json")
        self.b = l.read_case(DATA / "update.json")
        self.out = l.load(DATA / "outcome.json")
        self.c = self.a["claims"][0]

    def test_repeat_and_opposition(self):
        text = l.brief(self.a, "C1")
        self.assertIn("支持 1 组 E1,E2", text)
        self.assertIn("反证 1 组 E3", text)
        self.assertEqual(text.count(self.a["evidence"][0]["fact"]), 1)
        self.assertNotIn("C2", text)
        self.assertIn("3/4", text)

    def test_same_origin_different_fact(self):
        self.a["evidence"][1]["fact"] = "补充了新的日期"
        text = l.brief(self.a)
        self.assertIn("补充了新的日期", text)
        self.assertIn(self.a["evidence"][0]["fact"], text)
        self.assertIn("支持 1 组", text)

    def test_shared_origin_and_unassigned(self):
        self.a["evidence"][2]["origin"] = self.a["evidence"][0]["origin"]
        text = l.brief(self.a)
        self.assertIn("正反同源，须核对原件 开馆预告", text)
        self.assertIn("未引用，请核对 E4", text)
        self.assertNotIn("正反同源", l.brief(self.a, blind=True))

    def test_change_set(self):
        text = l.diff(self.a, self.b)
        self.assertIn("C1 pro +E5 +E6", text)
        self.assertIn("C1 con -E3", text)
        self.b["claims"][1]["id"] = "C3"
        text = l.diff(self.a, self.b)
        self.assertIn("C2 移除", text)
        self.assertIn(self.b["claims"][1]["call"], text)

    def test_lookup_only_selected_sources(self):
        text = l.lookup(self.a, ["E2", "E2", "E4"])
        self.assertEqual(len(text.splitlines()), 2)
        self.assertIn(self.a["evidence"][1]["where"], text)
        self.assertNotIn(self.a["evidence"][2]["where"], text)
        with self.assertRaises(ValueError):
            l.lookup(self.a, ["X"])

    def test_blind(self):
        blind = l.brief(self.a, "C1", True)
        for hidden in (self.c["call"], self.c["change"], "0.4", "反证", "支持"):
            self.assertNotIn(hidden, blind)
        self.assertIn("E3", blind)
        self.assertIn(self.c["test"], blind)

    def test_cutoff_instant(self):
        row = self.a["evidence"][0]
        row["known"] = "2026-09-15T12:00:00Z"
        l.validate(self.a)
        for bad in ["2026-09-15T12:00:01Z", "2026-09-15T12:00:00"]:
            row["known"] = bad
            with self.assertRaises(ValueError):
                l.validate(self.a)

    def test_wrong_input(self):
        for field, value in [("p", True), ("p", 1.2), ("p", -1), ("p", float("nan")),
                             ("pro", ["E8"]), ("con", ["E1"]), ("pro", ["E1","E1"]),
                             ("id", "C2"), ("id", "E1"), ("test", " ")]:
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                case = copy.deepcopy(self.a)
                case["claims"][0][field] = value
                l.validate(case)

    def test_freeze_and_tamper(self):
        with TemporaryDirectory() as folder:
            p = Path(folder) / "snapshot.json"
            l.freeze(self.a, p)
            with self.assertRaises(FileExistsError):
                l.freeze(self.a, p)
            self.assertEqual(l.read_case(p, True), self.a)
            data = l.load(p)
            data["snapshot"]["claims"][0]["p"] = 1
            p.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(ValueError):
                l.read_case(p)
            with self.assertRaises(ValueError):
                l.read_case(DATA / "before.json", True)

    def test_duplicate_json_keys(self):
        with TemporaryDirectory() as folder:
            p = Path(folder) / "a.json"
            p.write_text('{"x":1, "x":2}', encoding="utf-8")
            with self.assertRaises(ValueError):
                l.load(p)

    def test_diff(self):
        text = l.diff(self.a, self.b)
        self.assertIn("+ E5", text)
        self.assertIn("0.4 → 0.75", text)
        self.assertNotIn("+ E1", text)
        self.assertIn("没有实质变化", l.diff(self.a, self.a))
        with self.assertRaises(ValueError):
            l.diff(self.b, self.a)
        for part, field in [("evidence", "fact"), ("claims", "test")]:
            with self.assertRaises(ValueError):
                other = copy.deepcopy(self.b)
                other[part][0][field] = "事后修改"
                l.diff(self.a, other)

    def test_result_counts(self):
        self.assertIn("0.3600", l.review(self.a, self.out))
        self.assertIn("0.0625", l.review(self.b, self.out))
        self.assertIn("可计分 1/2", l.review(self.b, self.out))
        self.out["results"][0]["outcome"] = "no"
        self.assertIn("0.1600", l.review(self.a, self.out))
        for status in ["pending", "void"]:
            self.out["results"][0]["outcome"] = status
            self.assertIn("可计分 0/2", l.review(self.b, self.out))
        self.out["results"] = []
        self.assertEqual(l.review(self.a, self.out).count("缺结果"), 2)

    def test_early_or_mismatched_outcome(self):
        for key, value in [("question", "其他"), ("due", self.a["as_of"]),
                           ("as_of", self.b["as_of"])]:
            with self.assertRaises(ValueError):
                l.review(self.a, dict(self.out, **{key:value}))


if __name__ == "__main__":
    unittest.main()
