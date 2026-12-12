import json
import sys
import xml.etree.ElementTree as ET

from common import ROOT, sha256

MAX_BYTES = 64 * 1024


def iter_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def main():
    attribution = (ROOT / "ATTRIBUTION.md")
    attribution_text = attribution.read_text(encoding="utf-8") if attribution.exists() else ""
    problems = []
    checked = 0

    for record in iter_jsonl(ROOT / "index" / "icons.jsonl"):
        checked += 1
        path = ROOT / record["file"]
        if not path.exists():
            problems.append("%s: missing file" % record["id"])
            continue
        raw = path.read_bytes()
        if len(raw) > MAX_BYTES:
            problems.append("%s: file too large (%d bytes)" % (record["id"], len(raw)))
        if sha256(raw) != record.get("sha256"):
            problems.append("%s: sha256 mismatch" % record["id"])
        try:
            ET.fromstring(raw.decode("utf-8"))
        except Exception as exc:
            problems.append("%s: invalid SVG (%s)" % (record["id"], type(exc).__name__))
        if not record.get("license"):
            problems.append("%s: missing license" % record["id"])
        if record.get("attribution") and record.get("source_url") not in attribution_text:
            problems.append("%s: CC-BY attribution missing" % record["id"])

    print("checked %d icons, %d problems" % (checked, len(problems)))
    for problem in problems[:20]:
        print("  - " + problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
