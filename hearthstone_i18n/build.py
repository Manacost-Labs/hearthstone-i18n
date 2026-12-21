import argparse
import json
import re
from pathlib import Path
from . import cards, library
from .lookup import normalize

ROOT = Path(__file__).resolve().parents[1]


def encode(rows):
    return "[\n  " + ",\n  ".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n]\n"


def glossary(official, editorial):
    seen = set()
    rows = []
    for item in official + editorial:
        row = {k: item[k] for k in ("context", "en", "ru")}
        for lang, pattern in (("en", "[a-zA-Z]"), ("ru", "[а-яА-ЯёЁ]")):
            value = row[lang]
            key = (row["context"], lang, normalize(value))
            if (not re.search(pattern, value) or value.strip() != value or key in seen
                    or re.search(r"[а-яё][a-z]|[a-z][а-яё]", value, re.I)):
                raise ValueError(item)
            seen.add(key)
        rows.append(row)
    return sorted(rows, key=lambda x: (x["context"], x["en"]))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="compare without rewriting")
    parser.add_argument("--refresh-library", action="store_true")
    parser.add_argument("--terms-only", action="store_true")
    args = parser.parse_args()
    snapshot = ROOT / "data/library.json"
    if args.refresh_library:
        official = list(library.pair(library.fetch("en-us"), library.fetch("ru-ru")))
    else:
        official = json.loads(snapshot.read_text(encoding="utf-8"))
    editorial = json.loads((ROOT / "data/editorial.json").read_text(encoding="utf-8"))
    files = {snapshot: official, ROOT / "glossary.json": glossary(official, editorial)}
    if not args.terms_only:
        tables = cards.generate(*(cards.load(loc, ROOT / ".cache") for loc in ("enUS", "ruRU")))
        files.update({ROOT / (name + ".json"): rows for name, rows in tables.items()})
    for path, rows in files.items():
        print(path.name, len(rows))
        content = encode(rows)
        if args.check:
            if path.read_text(encoding="utf-8") != content:
                raise SystemExit(f"Out of date: {path.name}")
        else:
            path.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
