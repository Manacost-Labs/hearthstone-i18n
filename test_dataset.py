import json
import unittest
from collections import Counter
from tempfile import TemporaryDirectory
from pathlib import Path

from hearthstone_i18n.dataset import ROOT, chat, export, reject, select


class DatasetTest(unittest.TestCase):
    def test_english_sources(self):
        def read(name):
            return json.loads((ROOT / "data" / (name + ".json")).read_text(encoding="utf-8"))
        sources = read("english")
        def key(row):
            return row["context"], row["en"], row["ru"]
        self.assertCountEqual(map(key, sources), [key(x) for x in read("manacost") if x.get("reviewedGap")])
        for x in sources:
            self.assertTrue(x["url"].startswith("https://") and x["note"])
            self.assertIn(x["kind"], {"interface", "original", "usage", "adapted"})
            if "github.com" in x["url"]:
                self.assertRegex(x["url"], r"/blob/[a-f0-9]{40}/.+#L[0-9]+$")

    def test_filters(self):
        en = "You deal 3 damage to the enemy hero."
        ru = "Вы наносите 3 единицы урона герою противника."
        self.assertIsNone(reject(en, ru))
        self.assertEqual(reject(en, ru.replace("3", "7")), "numbers")
        self.assertEqual(reject(en, en), "language")
        self.assertEqual(reject(en, ru + " <b>"), "markup")
        self.assertEqual(reject("Attack", "Атака"), "short")
        self.assertEqual(chat(ru, en, "English")["messages"][1]["content"], en)

    def test_selection(self):
        rows = [((f"deal {i}", f"урон {i}"), dict(series="a", enUrl=str(i))) for i in range(4)]
        counts = Counter()
        scores = dict(zip([r[0] for r in rows], [.72, .90, .64]))
        result = list(select(rows, scores, counts, .70))
        self.assertEqual([x[1] for x in result], [rows[1][0]])
        self.assertEqual(counts, {"duplicate": 1, "long": 1, "low_similarity": 1})

    def test_shared_translation_is_rejected(self):
        rows = [(s, (s, "слово " + s), dict(enUrl=s, ruUrl="shared")) for s in ("train", "test")]
        with TemporaryDirectory() as d, self.assertRaisesRegex(ValueError, "overlap"):
            export(rows, Path(d)/"out", Counter(), .7)
