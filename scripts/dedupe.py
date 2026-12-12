import re

from common import sha256


def geom_key(svg_text):
    paths = re.findall(r"\bd\s*=\s*[\"']([^\"']+)[\"']", svg_text)
    circles = re.findall(r"<circle\b[^>]*>", svg_text)
    rects = re.findall(r"<rect\b[^>]*>", svg_text)
    payload = "|".join(paths) + "|" + "|".join(sorted(circles + rects))
    return sha256(payload)


def dedupe(records, source_priority):
    seen = {}
    for record in sorted(records, key=lambda r: source_priority.get(r["source"], 99)):
        key = record.get("geom_key") or ""
        if key and key in seen:
            record["duplicate_of"] = seen[key]
            continue
        if key:
            seen[key] = record["id"]
    return [r for r in records if not r.get("duplicate_of")]
