"""Count bilingual occurrences locally. Never publish article text."""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit
from .build import ROOT, encode
from .lookup import normalize

HOSTS = {"ru": {"hs-manacost.ru"}, "en": {"www.vicioussyndicate.com", "hearthstone.blizzard.com"}}


def public_url(url, lang):
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.netloc not in HOSTS[lang] or not parts.path:
        raise ValueError(f"Unexpected {lang} source")
    return parts._replace(query="", fragment="").geturl()


def tokens(text):
    return re.findall(r"[\w]+(?:[-'][\w]+)*|[^\w\s]", normalize(text))


def index_terms(terms, lang):
    index = defaultdict(list)
    for i, row in enumerate(terms):
        words = tokens(row[lang])
        index[words[0]].append((words, i, row["context"]))
    return index


def find(words, index):
    # A longer deck name takes precedence over its nested archetype.
    found = set()
    end = 0
    for pos, word in enumerate(words):
        matches = [(len(phrase), i, ctx) for phrase, i, ctx in index.get(word, ())
                   if words[pos:pos + len(phrase)] == phrase]
        for size, i, ctx in sorted(matches, reverse=True):
            if ctx == "archetype":
                if pos < end:
                    continue
                end = pos + size
            found.add(i)
    return found


def collect(terms, reports):
    indexes = {lang: index_terms(terms, lang) for lang in HOSTS}
    hits = [dict() for _ in terms]
    for report in reports:
        for pair in report["pairs"]:
            if pair["status"] != "aligned":
                continue
            words = {lang: tokens(pair[lang]) for lang in HOSTS}
            common = find(words["en"], indexes["en"]) & find(words["ru"], indexes["ru"])
            if not common:
                continue
            urls = {lang: public_url(report[lang + "_url"], lang) for lang in HOSTS}
            # Prefer short, unambiguous examples. Reposts count once per original.
            sample = (sum(map(len, words.values())), urls["en"], urls["ru"], pair["index"])
            for i in common:
                hits[i][urls["en"]] = min(sample, hits[i].get(urls["en"], sample))
    for term, matches in zip(terms, hits):
        examples = [dict(enUrl=en, ruUrl=ru, index=idx)
                    for _, en, ru, idx in sorted(matches.values())[:2]]
        yield dict(term, originals=len(matches), examples=examples)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    terms = json.loads((ROOT / "data/editorial.json").read_text(encoding="utf-8"))
    reports = (r for path in args.files for r in json.loads(path.read_text(encoding="utf-8"))["reports"])
    rows = list(collect(terms, reports))
    target = ROOT / "data/evidence.json"
    if args.check:
        if target.read_text(encoding="utf-8") != encode(rows):
            raise SystemExit("Evidence differs from snapshot")
    else:
        target.write_text(encode(rows), encoding="utf-8")
    print(len(rows), "terms,", sum(r["originals"] >= 2 for r in rows), "in multiple originals")


if __name__ == "__main__":
    main()
