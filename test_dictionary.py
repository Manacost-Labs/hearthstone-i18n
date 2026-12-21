import json
import re
import unittest
from hearthstone_i18n.build import ROOT, glossary
from hearthstone_i18n.cards import generate
from hearthstone_i18n.library import pair
from hearthstone_i18n.lookup import TABLES, SPELLINGS, lookup, read


class DictionaryTest(unittest.TestCase):
    def test_sources(self):
        official, editorial = [
            json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))
            for name in ("library.json", "editorial.json")
        ]
        self.assertEqual(len({x["source"] for x in official}), len(official))
        self.assertEqual(glossary(official, editorial), read("glossary"))

    def test_integrity(self):
        ids, dbfs = set(), set()
        for table in TABLES.values():
            rows = read(table)
            self.assertTrue(rows)
            for row in rows:
                key = row["id"]
                self.assertNotIn(key.casefold(), ids, key)
                ids.add(key.casefold())
                self.assertIs(type(row["dbfId"]), int)
                self.assertNotIn(row["dbfId"], dbfs)
                dbfs.add(row["dbfId"])
                for field in ("en", "ru", "id"):
                    self.assertTrue(row[field].strip(), key)
                    self.assertEqual(row[field].strip(), row[field], key)
                self.assertNotIn("[DNT]", row["en"])
                if table != "cards":
                    self.assertRegex(row["ru"], "[а-яА-ЯёЁ]")
                    self.assertEqual(row["set"] == "BATTLEGROUNDS", table == "battlegrounds")
                if re.search("[а-яё][a-z]|[a-z][а-яё]", row["ru"], re.I):
                    self.assertIn(key, {*SPELLINGS, "BOT_700"})

    def test_lookup(self):
        for term in ("Fireball", "огненный шар", "CS2_029", 315):
            self.assertIn("CS2_029", {r["id"] for r in lookup(term, "card")})
        self.assertGreater(len(list(lookup("Fireball", "card"))), 1)
        self.assertEqual(next(lookup("BG20_GEM", "bg"))["ru"], "Кровавый самоцвет")
        self.assertEqual(next(lookup("CS2_101t", "related"))["ru"], "Паладин-рекрут")
        self.assertEqual(list(lookup("BG20_GEM", "card")), [])
        self.assertEqual(list(lookup("  ")), [])

    def test_context(self):
        for term, ctx, expected in [
            ("combo", "keyword", "Серия приемов"), ("combo", "article", "комбинация"),
            ("Location", "game", "Область"), ("Location", "article", "область"),
            ("matchup", "article", "матч-ап"),
            ("matchup spread", "article", "разброс матч-апов"),
            ("Discover Hunter", "archetype", "Охотник на раскопке"),
            ("Excavate Rogue", "archetype", "Разбойник на добыче"),
            ("late game", "article", "лейтгейм"),
            ("Discover", "keyword", "Раскопка"), ("Rush", "keyword", "Натиск"),
            ("Charge", "keyword", "Рывок"), ("Poisonous", "keyword", "Яд"),
            ("Venomous", "keyword", "Токсичность"), ("Questline", "keyword", "Задание"),
            ("Quest", "keyword", "Задача"), ("Win Rate", "ui", "Процент побед"),
            ("Journey to Un'Goro", "set", "Экспедиция в Ун'Горо"),
        ]:
            with self.subTest(term=term, context=ctx):
                self.assertEqual([x["ru"] for x in lookup(term, ctx)], [expected])
                self.assertIn(expected, [x["ru"] for x in lookup(expected, ctx)])
        self.assertEqual(next(lookup("загрузить еще", "ui"))["en"], "Load More")

    def test_corrections(self):
        for key, name in SPELLINGS.items():
            row = next(lookup(key))
            self.assertEqual(row["sourceRu"].translate(str.maketrans("Cc", "Сс")), name)
            for spelling in (name, row["sourceRu"]):
                self.assertIn(key, {x["id"] for x in lookup(spelling)})

    def test_reject_bad_inputs(self):
        term = {"context": "game", "en": "Minion", "ru": "Существо"}
        for ru in ["Cущество", "", "Minion", "Существо "]:
            with self.assertRaises(ValueError):
                glossary([], [dict(term, ru=ru)])
        with self.assertRaises(ValueError):
            glossary([term], [dict(term, en="minion")])
        with self.assertRaises(ValueError):
            list(pair({("sets", "1"): ("foo", "Foo")}, {("sets", "1"): ("bar", "Бар")}))
        with self.assertRaises(ValueError):
            generate({"A": {}}, {})
        with self.assertRaises(ValueError):
            generate({"A": {"dbfId": 1, "set": "CORE"}}, {"A": {"dbfId": 2}})
