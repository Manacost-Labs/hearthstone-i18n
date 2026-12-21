"""Look up an exact English or Russian term, preserving ambiguous matches."""
import argparse
import json
from pathlib import Path


def read(name):
    return json.loads(Path(__file__).with_name(name + ".json").read_text(encoding="utf-8"))


def lookup(term, context=None):
    query = term.strip().casefold()
    for name in ("glossary", "cards"):
        for row in read(name):
            if context and row.get("context", "card") != context:
                continue
            if query in (row["en"].casefold(), row["ru"].casefold(), row.get("id", "").casefold()) and query:
                yield row


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("term")
    parser.add_argument("--context")
    args = parser.parse_args()
    print(json.dumps(list(lookup(args.term, args.context)), indent=2, ensure_ascii=False))
