"""Build private, bilingual Hearthstone SFT data outside the public repository."""
import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from .build import ROOT
from .lookup import normalize
from .score import similarities, MODEL, REVISION

FILES = (("patch-notes", "official-en"), ("vs-meta-reports", "original-en"))
SPLITS = ("train", "valid", "test")


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def key(s):
    return " ".join(re.findall(r"\w+", normalize(s)))


def numbers(s):
    return sorted(re.findall(r"\d+(?:[.,]\d+)?", s.replace(",", ".")))


def reject(en, ru):
    if min(len(s.split()) for s in (en, ru)) < 6:
        return "short"
    if not 0.60 <= len(ru) / len(en) <= 1.65:
        return "length"
    if (re.search("[а-яё]", en, re.I) or len(re.findall("[а-яё]", ru, re.I)) < len(ru)*0.55
            or re.search("[а-яё][a-z]|[a-z][а-яё]", ru, re.I)):
        return "language"
    if numbers(en) != numbers(ru):
        return "numbers"
    if re.search(r"https?://|www\.|<[^>]+>|\{\{|AAECA|\ufffd|\[/?(?:deck|card)\b", en+ru, re.I):
        return "markup"
    return None


def records(folder, counts, scoring_pool=None):
    def read(name):
        return json.loads((folder / (name+".json")).read_text(encoding="utf-8"))["reports"]
    for series, suffix in FILES:
        raw = [{r["url"]: normalize(r["text"]) for r in read(series+"-"+s)}
               for s in (suffix, "hs-manacost")]
        for report in read(series+"-parallel-ru-en"):
            for p in report["pairs"]:
                if p["status"] != "aligned":
                    continue
                counts["aligned"] += 1
                pair = (p["en"].strip(), p["ru"].strip())
                if scoring_pool is not None and min(len(t.split()) for t in pair) >= 6:
                    scoring_pool.append(pair)
                urls = (report["en_url"], report["ru_url"])
                reason = reject(*pair)
                if reason:
                    counts[reason] += 1
                    continue
                if any(normalize(t) not in source[url] for t, source, url in zip(pair, raw, urls)):
                    raise ValueError(f"Untraceable pair in {urls}")
                yield pair, dict(series=series, enUrl=urls[0], ruUrl=urls[1], index=p["index"])


def partition(rows):
    # Balance each genre by usable pair count while keeping source documents whole.
    sizes = defaultdict(Counter)
    for _, meta in rows:
        sizes[meta["series"]][meta["enUrl"]] += 1
    owners = {}
    for series, documents in sizes.items():
        loads = Counter()
        weights = {"train": 8, "valid": 1, "test": 1}
        for url in sorted(documents, key=lambda u: (-documents[u], digest(u))):
            split = min(SPLITS, key=lambda k: ((loads[k]+documents[url]/2)/weights[k], digest(k+url)))
            owners[url] = split
            loads[split] += documents[url]
    return owners


def template(text):
    return re.sub(r"\d+", "#", key(text))


def select(rows, scores, counts, threshold):
    good = []
    for pair, meta in rows:
        score = scores.get(pair)
        if score is None or score < threshold:
            counts["long" if score is None else "low_similarity"] += 1
        else:
            good.append((pair, dict(meta, similarity=score)))
    owners = partition(good)
    seen = set()
    for pair, meta in sorted(good, key=lambda x: (-x[1]["similarity"], x[1]["enUrl"])):
        keys = {template(t) for t in pair}
        if seen & keys:
            counts["duplicate"] += 1
            continue
        seen.update(keys)
        yield owners[meta["enUrl"]], pair, meta


def chat(source, target, lang):
    return {"messages": [
        {"role": "user", "content": f"Translate this Hearthstone text into {lang}. Preserve names in their localized form, numbers and paragraph breaks. Output only the translation.\n\n{source}"},
        {"role": "assistant", "content": target}]}


def export(rows, out, counts, threshold):
    data = defaultdict(list)
    owners = {}
    for split, (en, ru), meta in rows:
        for ident in (meta["enUrl"], meta["ruUrl"], key(en), key(ru)):
            if owners.setdefault(ident, split) != split:
                raise ValueError("Split overlap")
        data[split].append((en, ru, meta))
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    def write(path, items):
        with path.open("x", encoding="utf-8") as f:
            for item in items:
                print(json.dumps(item, ensure_ascii=False), file=f)
    summary = dict(model=MODEL, revision=REVISION, threshold=threshold, counts=counts, splits={})
    for split in SPLITS:
        items = sorted(data[split], key=lambda x: digest(x[0]))
        if not items:
            raise ValueError(f"Empty {split}")
        examples, provenance = [], []
        for en, ru, meta in items:
            examples.extend([chat(en, ru, "Russian"), chat(ru, en, "English")])
            provenance.append(dict(meta, en=en, ru=ru))
        write(out / (split+".jsonl"), examples)
        write(out / (split+".pairs.jsonl"), provenance)
        summary["splits"][split] = dict(pairs=len(items), examples=len(examples),
                                        originals=len({x[2]["enUrl"] for x in items}),
                                        series=Counter(x[2]["series"] for x in items))
    (out/"summary.json").write_text(json.dumps(summary, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("models", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--threshold", type=float, default=0.70)
    args = parser.parse_args()
    if ROOT in args.out.resolve().parents or args.out.exists():
        parser.error("Choose a new private directory outside the public repository")
    counts = Counter()
    pool = []
    rows = list(records(args.corpus, counts, pool))
    scores = similarities(pool, args.models)
    export(select(rows, scores, counts, args.threshold), args.out, counts, args.threshold)


if __name__ == "__main__":
    main()
