"""Extract a minimal, reviewable snapshot of Blizzard's bilingual card filters."""
import html
import json
import re
from urllib.request import urlopen

GROUPS = {
    "sets": "set", "classes": "class", "keywords": "keyword",
    "types": "game", "rarities": "game", "minionTypes": "game",
    "spellSchools": "school", "bgGameModes": "battlegrounds",
    "mercenaryRoles": "role", "mercenaryFactions": "faction",
    "setGroups": "year",
}


def extract(page):
    result = {}
    decoded = html.unescape(page)
    for group in GROUPS:
        tail = decoded.split(f'"{group}":', 1)[1].lstrip()
        items, _ = json.JSONDecoder(strict=False).raw_decode(tail)
        if not items:
            raise ValueError(group)
        for item in items:
            slug = item["slug"].strip()
            key = (group, str(item.get("id", slug)))
            if key in result:
                raise ValueError(key)
            result[key] = (slug, item["name"].strip())
    return result


def pair(en, ru):
    if en.keys() != ru.keys():
        raise ValueError("Blizzard metadata keys differ")
    for group, key in sorted(en):
        slug, a = en[group, key]
        other, b = ru[group, key]
        if slug != other or not a or not re.search("[А-Яа-яЁё]", b):
            raise ValueError((group, key, a, b))
        if group == "setGroups" and not a.startswith("Year of"):
            continue
        if group == "sets" and not key.isdecimal():
            continue
        if group == "spellSchools" and a in ("Lesser", "Greater"):
            continue
        if group == "types" and a == "HeroPower":
            a = "Hero Power"
        yield dict(source=f"{group}/{key}", context=GROUPS[group], en=a, ru=b)


def fetch(locale):
    with urlopen(f"https://hearthstone.blizzard.com/{locale}/cards/", timeout=40) as f:
        return extract(f.read().decode())
