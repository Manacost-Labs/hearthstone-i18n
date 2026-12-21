import json
import unittest

from hearthstone_i18n.build import ROOT
from hearthstone_i18n.evidence import collect, public_url


class EvidenceTest(unittest.TestCase):
    def test_snapshot_matches_terms(self):
        def read(name):
            return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))

        rows = read("evidence.json")
        self.assertEqual([{k: r[k] for k in ("context", "en", "ru")} for r in rows],
                         read("editorial.json"))
        for row in rows:
            examples = row["examples"]
            self.assertGreaterEqual(row["originals"], 0)
            self.assertEqual(len(examples), min(row["originals"], 2))
            self.assertEqual(len({x["enUrl"] for x in examples}), len(examples))
            for example in examples:
                self.assertEqual(set(example), {"enUrl", "ruUrl", "index"})
                self.assertIsInstance(example["index"], int)
                for lang in ("en", "ru"):
                    url = example[lang + "Url"]
                    self.assertEqual(public_url(url, lang), url)
            if row["context"] == "archetype":
                self.assertGreaterEqual(row["originals"], 2, row["en"])

    def test_alignment_and_reposts(self):
        terms = [
            dict(context="archetype", en="Beast Hunter", ru="Бист Охотник"),
            dict(context="archetype", en="Big-Beast Hunter", ru="Биг Бист Охотник"),
            dict(context="article", en="matchup", ru="матч-ап"),
        ]
        report = dict(en_url="https://www.vicioussyndicate.com/report/",
                      ru_url="https://hs-manacost.ru/report/?a=1", pairs=[
                          dict(status="aligned", en="Big-Beast Hunter", ru="Биг Бист Охотник", index=1),
                          dict(status="uncertain", en="Beast Hunter", ru="Бист Охотник", index=2),
                          dict(status="aligned", en="matchups", ru="матч-ап", index=3),
                          dict(status="aligned", en="matchup", ru="иное", index=4),
                      ])
        rows = list(collect(terms, [report, dict(report, ru_url="https://hs-manacost.ru/other/")]))
        self.assertEqual([x["originals"] for x in rows], [0, 1, 0])
        self.assertEqual(public_url(report["ru_url"], "ru"), "https://hs-manacost.ru/report/")
        with self.assertRaises(ValueError):
            public_url("https://example.com/report/", "ru")
