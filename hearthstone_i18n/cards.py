"""Generate disjoint name tables from one pinned bilingual card build."""
import hashlib
import json
import re
from urllib.request import urlopen

BUILD = 260747
HASHES = {
    "enUS": "25e1ab24e5f1fb0da3a7a6259401700b6d585b5d6f2522a099d1f8e9ec116eba",
    "ruRU": "6d9ace4852514e41874d48ebd783cffa461b2f825ee9cc1fb3b058c21a34d010",
}
TYPES = {"HERO", "HERO_POWER", "MINION", "SPELL", "WEAPON", "LOCATION"}
INTERNAL = re.compile(r"[\[\]<>_{}]|\b(?:placeholder|dummy|debug|do not use)\b|Test BG|test card|TEMP -", re.I)


def load(locale, cache):
    path = cache / f"{BUILD}-{locale}.json"
    if path.exists():
        raw = path.read_bytes()
    else:
        url = f"https://api.hearthstonejson.com/v1/{BUILD}/{locale}/cards.json"
        with urlopen(url, timeout=60) as response:
            raw = response.read()
    if hashlib.sha256(raw).hexdigest() != HASHES[locale]:
        raise ValueError(f"{locale}: unexpected SHA-256 for build {BUILD}")
    if not path.exists():
        cache.mkdir(exist_ok=True)
        path.write_bytes(raw)
    cards = json.loads(raw)
    index = {x["id"]: x for x in cards}
    if not cards or len(cards) != len(index):
        raise ValueError(f"{locale}: invalid ID list")
    return index


def generate(en, ru):
    if en.keys() != ru.keys():
        raise ValueError("Locale ID sets differ")
    sets = {x["set"] for x in en.values() if x.get("collectible")}
    tables = {"cards": [], "battlegrounds": [], "related": []}
    for key in sorted(en):
        a, b = en[key], ru[key]
        if any(a.get(k) != b.get(k) for k in ("dbfId", "set", "type", "collectible")):
            raise ValueError(key)
        row = dict(id=key, dbfId=a["dbfId"], en=a["name"], ru=b["name"])
        if a.get("collectible"):
            tables["cards"].append(row)
            continue
        kind = a.get("type", "")
        if a["set"] == "BATTLEGROUNDS":
            if kind not in TYPES and not kind.startswith("BATTLEGROUND_"):
                continue
            table = "battlegrounds"
        elif (a["set"] in sets or key == "GAME_005") and kind in TYPES:
            table = "related"
        else:
            continue
        if (INTERNAL.search(row["en"] + " " + row["ru"])
                or not re.search("[a-zA-Z]", row["en"])
                or not re.search("[а-яА-ЯёЁ]", row["ru"])
                or any(row[k].strip() != row[k] or "\n" in row[k] for k in ("ru", "en"))):
            continue
        tables[table].append(dict(row, type=kind, set=a["set"]))
    return tables
