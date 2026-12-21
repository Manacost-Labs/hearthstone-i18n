"""Rebuild the collectible card dictionary from a pinned HearthstoneJSON build."""
import json
from pathlib import Path
from urllib.request import urlopen

BUILD = 260747
ROOT = Path(__file__).parent


def read_locale(locale):
    url = f"https://api.hearthstonejson.com/v1/{BUILD}/{locale}/cards.collectible.json"
    with urlopen(url, timeout=60) as response:
        cards = json.load(response)
    indexed = {card["id"]: card for card in cards}
    if not indexed or len(indexed) != len(cards):
        raise ValueError(f"Empty or duplicate card IDs in {locale}")
    return indexed


def main():
    en, ru = read_locale("enUS"), read_locale("ruRU")
    if en.keys() != ru.keys():
        raise ValueError("Locale ID sets differ")
    rows = []
    for key in sorted(en):
        a, b = en[key], ru[key]
        if a["dbfId"] != b["dbfId"] or not all(c["name"].strip() for c in (a, b)):
            raise ValueError(key)
        rows.append(dict(id=key, dbfId=a["dbfId"], en=a["name"], ru=b["name"]))
    lines = [json.dumps(row, ensure_ascii=False) for row in rows]
    (ROOT / "cards.json").write_text("[\n  " + ",\n  ".join(lines) + "\n]\n", encoding="utf-8")


if __name__ == "__main__":
    main()
