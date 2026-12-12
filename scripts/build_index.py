import json
import re
import sys
from collections import defaultdict

from common import ROOT


def safe_name(value):
    name = re.sub(r'[\\/:*?"<>|]', "_", str(value or "unknown")).strip()
    return name or "unknown"


def iter_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def write_json_array(path, iterable):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("[\n")
        first = True
        for obj in iterable:
            if not first:
                fh.write(",\n")
            fh.write(json.dumps(obj, ensure_ascii=False))
            first = False
        fh.write("\n]\n")


def write_json(path, obj):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def main():
    staging = ROOT / "staging.jsonl"
    index = ROOT / "index"
    index.mkdir(parents=True, exist_ok=True)
    (index / "by-category").mkdir(parents=True, exist_ok=True)
    (index / "by-source").mkdir(parents=True, exist_ok=True)

    seen = {}
    total = 0
    duplicates = 0
    by_category = defaultdict(list)
    by_source = defaultdict(list)
    attributed = []

    def unique_records():
        nonlocal total, duplicates
        for record in iter_jsonl(staging):
            key = record.get("geom_key") or ""
            if key and key in seen:
                duplicates += 1
                continue
            if key:
                seen[key] = record["id"]
            total += 1
            by_category[record.get("category") or "未分类"].append(record["id"])
            by_source[record.get("source") or "unknown"].append(record["id"])
            if record.get("attribution"):
                attributed.append(record)
            yield record

    with open(index / "icons.json", "w", encoding="utf-8") as full, \
            open(index / "icons.min.json", "w", encoding="utf-8") as mini, \
            open(index / "icons.jsonl", "w", encoding="utf-8") as lines_fh:
        full.write("[\n")
        mini.write("[\n")
        first = True
        for record in unique_records():
            lines_fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            if not first:
                full.write(",\n")
                mini.write(",\n")
            full.write(json.dumps(record, ensure_ascii=False))
            mini.write(json.dumps(
                {k: record.get(k, "") for k in ("id", "name", "aliases", "category", "source", "license", "file")},
                ensure_ascii=False,
            ))
            first = False
        full.write("\n]\n")
        mini.write("\n]\n")

    for category, ids in by_category.items():
        write_json(index / "by-category" / (safe_name(category) + ".json"),
                   {"category": category, "count": len(ids), "ids": ids})
    for source, ids in by_source.items():
        write_json(index / "by-source" / (safe_name(source) + ".json"),
                   {"source": source, "count": len(ids), "ids": ids})

    write_json(index / "summary.json", {
        "total": total,
        "duplicates_removed": duplicates,
        "categories": len(by_category),
        "sources": len(by_source),
    })

    lines = ["# Attribution", "", "以下图标使用 CC BY 4.0 许可，使用时请保留署名。", ""]
    for record in attributed:
        lines.append("- %s (`%s`) — %s — 来源：%s" % (
            record.get("name") or "", record["id"], record.get("license") or "",
            record.get("source_url") or "",
        ))
    (ROOT / "ATTRIBUTION.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("indexed %d icons (%d duplicates removed)" % (total, duplicates))
    return 0


if __name__ == "__main__":
    sys.exit(main())
