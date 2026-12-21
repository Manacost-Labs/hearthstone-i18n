import unittest
from lookup import lookup, read


class DictionaryTest(unittest.TestCase):
    def test_entries(self):
        for name in ("glossary", "cards"):
            rows = read(name)
            self.assertTrue(rows)
            for row in rows:
                for key in ("en", "ru", "id" if name == "cards" else "context"):
                    self.assertIsInstance(row[key], str)
                    self.assertTrue(row[key].strip())
                    self.assertEqual(row[key].strip(), row[key])
            for key in (("id", "dbfId") if name == "cards" else ("en", "ru")):
                keys = {(r.get("context"), str(r[key]).casefold()) for r in rows}
                self.assertEqual(len(keys), len(rows), key)

    def test_lookup(self):
        for term in ("Fireball", "огненный шар"):
            self.assertIn("CS2_029", {r["id"] for r in lookup(term, "card")})
        self.assertEqual(next(lookup("CS2_029"))["ru"], "Огненный шар")
        self.assertEqual(next(lookup("combo", "keyword"))["ru"], "Серия приемов")
        self.assertEqual(next(lookup("combo", "article"))["ru"], "комбинация")
        self.assertEqual(next(lookup("Процент побед", "ui"))["en"], "Win Rate")
