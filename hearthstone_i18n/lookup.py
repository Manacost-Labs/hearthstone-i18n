"""Exact bilingual lookup with explicit contexts and preserved ambiguity."""
import json
from functools import lru_cache
from pathlib import Path

TABLES = {"card": "cards", "bg": "battlegrounds", "related": "related"}
# Keep the raw spelling in JSON and accept both spellings during lookup.
SPELLINGS = {
    "VAC_413": "Следопыт Гилли",
    "BG22_HERO_007_SKIN_A": "Королева солнцеворота",
    "ICCA06_002p": "Срастание костей",
}


def normalize(s):
    return " ".join(s.casefold().replace("’", "'").replace("ё", "е").split())


def read(name):
    if name not in ("glossary", *TABLES.values()):
        raise ValueError(name)
    return json.loads(Path(__file__).resolve().parents[1].joinpath(name + ".json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def index():
    result = {}
    reviews = Path(__file__).resolve().parents[1] / "data" / "manacost.json"
    aliases = {(x["context"], x["en"]): x["previousRu"]
               for x in json.loads(reviews.read_text(encoding="utf-8")) if "previousRu" in x}
    for context, table in [(None, "glossary"), *TABLES.items()]:
        for row in read(table):
            keys = [row["en"], row["ru"]]
            if context:
                keys.extend([row["id"], str(row["dbfId"])])
                if row["id"] in SPELLINGS:
                    row["sourceRu"] = row["ru"]
                    row["ru"] = SPELLINGS[row["id"]]
                    keys.append(row["ru"])
            elif (row["context"], row["en"]) in aliases:
                keys.append(aliases[row["context"], row["en"]])
            for key in set(map(normalize, keys)):
                result.setdefault(key, []).append((context or row["context"], row))
    return result


def lookup(term, context=None):
    for category, row in index().get(normalize(str(term)), []):
        if context is None or category == context:
            yield row.copy()
