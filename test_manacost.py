import json
import unittest
from urllib.parse import urlsplit

from hearthstone_i18n.build import ROOT
from hearthstone_i18n.lookup import lookup, read


class ManacostTest(unittest.TestCase):
    def test_review_sources(self):
        terms = {(x["context"], x["en"]): x["ru"] for x in read("glossary")}
        reviews = json.loads((ROOT / "data/manacost.json").read_text(encoding="utf-8"))
        keys = set()
        for row in reviews:
            key = row["context"], row["en"]
            self.assertNotIn(key, keys)
            keys.add(key)
            self.assertEqual(terms[key], row["ru"])
            self.assertIn(row["source"], ("theme", "interface", "article"))
            for link in ("url", "articleUrl"):
                if link not in row:
                    continue
                url = urlsplit(row[link])
                self.assertEqual(url.scheme, "https")
                self.assertFalse(url.query)
                if link == "articleUrl" or row["source"] == "article" or url.netloc != "github.com":
                    self.assertEqual(url.netloc, "hs-manacost.ru")
                else:
                    self.assertRegex(url.path, r"^/Manacost-Labs/hs-manacost.ru/blob/[0-9a-f]{40}/wordpress/")
                    self.assertRegex(url.fragment, r"^L[1-9][0-9]*$")
            self.assertTrue(row["url"])
            if "previousRu" in row:
                self.assertEqual([x["en"] for x in lookup(row["previousRu"], row["context"])],
                                 [row["en"]])
        self.assertEqual(sum(r.get("reviewedGap", False) for r in reviews), 56)
        paired = json.loads((ROOT / "data/evidence.json").read_text(encoding="utf-8"))
        for row in paired:
            if not row["originals"]:
                self.assertIn((row["context"], row["en"]), keys, row)

    def test_editorial_choices(self):
        for context, en, ru in [
            ("game", "Arcane Dust", "Чародейная пыль"),
            ("article", "decklist", "деклист"),
            ("article", "sample size", "объём выборки"),
            ("ui", "Dust Cost", "Стоимость в пыли"),
            ("ui", "Copy Link", "Копировать ссылку"),
            ("card_text", "at the end of your turn", "в конце вашего хода"),
        ]:
            self.assertEqual([r["ru"] for r in lookup(en, context)], [ru])
            self.assertEqual([r["en"] for r in lookup(ru, context)], [en])
