import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from itertools import islice

from common import ROOT, http_get, load_yaml, sha256, slug
from filter import license_status, select_iconary, select_motucloud_sets, select_iconstash
from normalize import normalize
from dedupe import geom_key


class JsonlWriter:
    def __init__(self, path):
        self.path = ROOT / path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.fh = self.path.open("w", encoding="utf-8")

    def write(self, obj):
        self.fh.write(json.dumps(obj, ensure_ascii=False) + "\n")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.fh.close()


def batched(iterable, size):
    iterator = iter(iterable)
    while True:
        batch = list(islice(iterator, size))
        if not batch:
            return
        yield batch


def fetch_data(url, cache_glob, target, defaults, errors, label):
    try:
        data = http_get(url, defaults)
    except Exception as exc:
        cached = sorted(cache_glob, reverse=True)
        if not cached:
            raise
        errors.append("upstream failed, using cached %s (%s)" % (label, type(exc).__name__))
        data = cached[0].read_bytes()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return json.loads(data.decode("utf-8"))


def build_svg(viewbox, body):
    vb = str(viewbox or "0 0 24 24")
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="%s" fill="none" stroke="currentColor">%s</svg>\n' % (vb, body)


def make_record(name, job, svg_text, raw_hash):
    svg = normalize(svg_text)
    file_rel = "icons/%s/%s.svg" % (name, slug(job["id"]))
    path = ROOT / file_rel
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(svg, encoding="utf-8")
    else:
        svg = path.read_text(encoding="utf-8")
    record = {
        "id": job["id"],
        "name": job.get("name") or "",
        "aliases": job.get("aliases") or "",
        "category": job.get("category") or "",
        "license": job.get("license") or "",
        "source": name,
        "file": file_rel,
        "sha256": sha256(svg),
        "geom_key": geom_key(svg),
        "source_url": job.get("source_url") or "",
        "attribution": bool(job.get("attribution")),
    }
    return record, {"id": job["id"], "url": job.get("source_url") or "", "sha256": raw_hash}


def process_jobs(name, jobs, defaults, staging, manifest, errors):
    workers = max(1, int(defaults.get("workers") or 4))
    count = 0

    def work(job):
        if job.get("body") is not None:
            return job, build_svg(job.get("viewbox"), job["body"]), sha256(job["body"])
        raw = http_get(job["source_url"], defaults)
        return job, raw.decode("utf-8", "replace"), sha256(raw)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for batch in batched(jobs, workers * 4):
            futures = [pool.submit(work, job) for job in batch]
            for future in as_completed(futures):
                try:
                    job, svg_text, raw_hash = future.result()
                    record, entry = make_record(name, job, svg_text, raw_hash)
                    staging.write(record)
                    manifest.write(entry)
                    count += 1
                except Exception as exc:
                    errors.append("%s: %s" % (type(exc).__name__, str(exc)[:120]))
    return count


def iconary_jobs(base, cfg, defaults, curated, raw_dir, errors):
    payload = fetch_data(
        base + str(cfg.get("catalog") or ""),
        (ROOT / "raw" / "iconary").glob("*/catalog.json"),
        raw_dir / "catalog.json", defaults, errors, "catalog",
    )
    for item in select_iconary(payload.get("items") or [], curated, defaults):
        yield {
            "id": item["id"], "name": item["name"], "aliases": item["aliases"],
            "category": item["category"], "license": item["license"],
            "source_url": base + str(cfg.get("svg") or "").format(id=item["id"]),
            "attribution": license_status(item["license"], defaults) == "attribution",
        }


def motucloud_jobs(base, cfg, defaults, curated, raw_dir, errors):
    payload = fetch_data(
        base + str(cfg.get("sets") or ""),
        (ROOT / "raw" / "motucloud").glob("*/sets.json"),
        raw_dir / "sets.json", defaults, errors, "sets",
    )
    conf = curated.get("motucloud") or {}
    limit = int(conf.get("limit") or defaults.get("max_per_source") or 200000)
    emitted = 0
    for entry in select_motucloud_sets(payload.get("sets") or [], curated, defaults):
        set_id = entry["set"]
        url = base + str(cfg.get("set_json") or "").format(set=set_id)
        data = fetch_data(
            url, (ROOT / "raw" / "motucloud").glob("*/%s.json" % set_id),
            raw_dir / (set_id + ".json"), defaults, errors, set_id,
        )
        icons = data.get("icons") or {}
        viewbox = "0 0 %s %s" % (data.get("width") or 24, data.get("height") or 24)
        for icon_name, info in icons.items():
            if emitted >= limit:
                return
            emitted += 1
            yield {
                "id": "%s-%s" % (set_id, icon_name),
                "name": str(icon_name),
                "aliases": str(icon_name).replace("-", " "),
                "category": entry["category"],
                "license": entry["license"],
                "body": info.get("body") or "",
                "viewbox": viewbox,
                "source_url": url,
                "attribution": license_status(entry["license"], defaults) == "attribution",
            }


def iconstash_jobs(base, cfg, defaults, curated, raw_dir, errors):
    conf = curated.get("iconstash") or {}
    limit = int(conf.get("limit") or defaults.get("max_per_source") or 200000)
    payload = fetch_data(
        base + str(cfg.get("libraries") or ""),
        (ROOT / "raw" / "iconstash").glob("*/libraries.json"),
        raw_dir / "libraries.json", defaults, errors, "libraries",
    )
    emitted = 0
    for lib in select_iconstash(payload, curated, defaults):
        data = fetch_data(
            lib["data_url"], (ROOT / "raw" / "iconstash").glob("*/%s.json" % lib["id"]),
            raw_dir / (lib["id"] + ".json"), defaults, errors, lib["id"],
        )
        for item in data if isinstance(data, list) else []:
            if emitted >= limit:
                return
            emitted += 1
            tags = item.get("tags") or []
            yield {
                "id": "%s-%s" % (lib["id"], item.get("name") or ""),
                "name": str(item.get("name") or ""),
                "aliases": " ".join(str(t) for t in tags),
                "category": str(item.get("category") or lib["category"] or ""),
                "license": lib["license"],
                "body": item.get("svgPath") or "",
                "viewbox": item.get("viewBox") or "0 0 24 24",
                "source_url": item.get("docsUrl") or lib["data_url"],
                "attribution": license_status(lib["license"], defaults) == "attribution",
            }


JOB_FACTORIES = {
    "iconary": iconary_jobs,
    "motucloud": motucloud_jobs,
    "iconstash": iconstash_jobs,
}


def main():
    sources = load_yaml("sources.yaml")
    defaults = sources.get("defaults") or {}
    defaults["workers"] = min(int(defaults.get("workers") or 4), 4)
    curated = load_yaml("curated.yaml")
    date = datetime.now(timezone.utc).strftime("%Y%m%d")
    lines = ["# Sync report", "", "date: " + date, ""]

    with JsonlWriter("staging.jsonl") as staging, JsonlWriter("manifest.jsonl") as manifest:
        for name, cfg in (sources.get("sources") or {}).items():
            if not cfg.get("enabled"):
                continue
            print("syncing %s ..." % name, file=sys.stderr)
            raw_dir = ROOT / "raw" / name / date
            raw_dir.mkdir(parents=True, exist_ok=True)
            errors = []
            try:
                factory = JOB_FACTORIES[name]
                jobs = factory(str(cfg.get("base") or "").rstrip("/"),
                               cfg, defaults, curated, raw_dir, errors)
                count = process_jobs(name, jobs, defaults, staging, manifest, errors)
            except Exception as exc:
                count = 0
                errors.append("%s: %s" % (type(exc).__name__, str(exc)[:160]))
            lines.append("## " + name)
            lines.append("- icons: %d" % count)
            lines.append("- errors: %d" % len(errors))
            for err in errors[:10]:
                lines.append("  - " + err)
            lines.append("")
            print("  %s: %d icons, %d errors" % (name, count, len(errors)), file=sys.stderr)

    (ROOT / "sync-report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
