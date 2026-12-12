import json
import sys

from common import ROOT


def main():
    keep = set()
    with (ROOT / "index" / "icons.jsonl").open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                keep.add(json.loads(line)["file"])

    removed = 0
    for path in (ROOT / "icons").rglob("*.svg"):
        if path.relative_to(ROOT).as_posix() not in keep:
            path.unlink()
            removed += 1
    print("removed %d unreferenced SVGs, kept %d" % (removed, len(keep)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
