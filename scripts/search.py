import argparse
import json
import sys

from common import ROOT, load_json


def iter_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("query", nargs="*")
    parser.add_argument("--source")
    parser.add_argument("--category")
    parser.add_argument("--license")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--limit", type=int, default=20)
    args = parser.parse_args()

    jsonl = ROOT / "index" / "icons.jsonl"
    records = iter_jsonl(jsonl) if jsonl.exists() else load_json(ROOT / "index" / "icons.json")
    queries = [q.lower() for q in args.query if q.strip()]
    hits = []
    for record in records:
        if args.source and str(record.get("source") or "").lower() != args.source.lower():
            continue
        if args.category and args.category.lower() not in str(record.get("category") or "").lower():
            continue
        if args.license and args.license.upper() != str(record.get("license") or "").upper():
            continue
        name = str(record.get("name") or "").lower()
        aliases = str(record.get("aliases") or "").lower()
        ident = str(record.get("id") or "").lower()
        category = str(record.get("category") or "").lower()
        haystack = " ".join((name, aliases, ident, category))
        if any(q not in haystack for q in queries):
            continue
        score = 0
        for query in queries:
            if query in name:
                score += 3
            if query in aliases:
                score += 2
            if query in ident:
                score += 1
            if query in category:
                score += 1
        hits.append((score, record))
    hits.sort(key=lambda item: (-item[0], item[1]["id"]))

    shown = hits[:args.limit] if args.limit > 0 else hits
    if args.json:
        print(json.dumps([h[1] for h in shown], ensure_ascii=False, indent=2))
        return 0
    print("total: %d, showing: %d" % (len(hits), len(shown)))
    if not shown:
        return 0
    print("%-36s %-20s %-14s %-10s %s" % ("ID", "NAME", "CATEGORY", "LICENSE", "FILE"))
    for _, record in shown:
        print("%-36s %-20s %-14s %-10s %s" % (
            record["id"],
            record.get("name") or "",
            record.get("category") or "",
            record.get("license") or "",
            record.get("file") or "",
        ))
    return 0


if __name__ == "__main__":
    sys.exit(main())
