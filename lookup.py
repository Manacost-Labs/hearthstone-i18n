"""Look up a term, card ID or dbfId in both languages."""
import argparse
import json
from hearthstone_i18n.lookup import TABLES, lookup, read

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("term")
    parser.add_argument("--context", choices=sorted(set(TABLES) | {r["context"] for r in read("glossary")}))
    args = parser.parse_args()
    print(json.dumps(list(lookup(args.term, args.context)), indent=2, ensure_ascii=False))
