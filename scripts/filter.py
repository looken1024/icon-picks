import sys

from common import load_yaml

SPDX_ORDER = (
    ("CC0-1.0", ("CC0-1.0", "CC0")),
    ("Apache-2.0", ("APACHE-2.0", "APACHE 2.0")),
    ("CC-BY-4.0", ("CC BY 4.0", "CC-BY-4.0", "CC BY")),
    ("ISC", ("ISC",)),
    ("MIT", ("MIT",)),
)


def license_info(text):
    upper = str(text or "").upper()
    for spdx, markers in SPDX_ORDER:
        if any(marker in upper for marker in markers):
            return spdx
    return ""


def license_status(info, defaults):
    if not info:
        return "reject"
    if info in (defaults.get("license_allow") or []):
        return "allow"
    if info in (defaults.get("license_attribution") or []):
        return "attribution"
    return "reject"


def select_iconary(items, curated, defaults):
    conf = curated.get("iconary") or {}
    cats = set(conf.get("categories") or [])
    wanted = set(conf.get("ids") or [])
    limit = int(conf.get("limit") or defaults.get("max_per_source", 200))
    by_id = {str(item.get("id") or ""): item for item in items}
    ordered = []
    for ident in conf.get("ids") or []:
        if ident in by_id:
            ordered.append(by_id[ident])
    for item in items:
        ident = str(item.get("id") or "")
        if ident in wanted:
            continue
        if cats and str(item.get("scene") or "") not in cats:
            continue
        ordered.append(item)
    picked = []
    for item in ordered:
        info = license_info(item.get("license"))
        if license_status(info, defaults) == "reject":
            continue
        picked.append({
            "id": str(item.get("id") or ""),
            "name": str(item.get("name") or ""),
            "aliases": str(item.get("alias") or ""),
            "category": str(item.get("scene") or ""),
            "license": info,
            "source": "iconary",
        })
        if len(picked) >= limit:
            break
    return picked


def select_motucloud_sets(sets, curated, defaults):
    conf = curated.get("motucloud") or {}
    wanted = set(conf.get("sets") or [])
    set_limit = int(conf.get("set_limit") or 50)
    matched = [s for s in sets if not wanted or str(s.get("id") or "") in wanted]
    if wanted and not matched:
        print("warning: curated sets not found, falling back to available sets", file=sys.stderr)
        matched = sets
    picked = []
    for entry in matched:
        info = license_info((entry.get("license") or {}).get("spdx"))
        if license_status(info, defaults) == "reject":
            continue
        picked.append({
            "set": str(entry.get("id") or ""),
            "name": str(entry.get("name") or ""),
            "license": info,
            "category": str(entry.get("category") or ""),
        })
        if len(picked) >= set_limit:
            break
    return picked


def select_iconstash(libraries, curated, defaults):
    conf = curated.get("iconstash") or {}
    wanted = set(conf.get("libraries") or [])
    limit = int(conf.get("limit") or defaults.get("max_per_source", 200))
    picked = []
    for lib in libraries:
        key = str(lib.get("slug") or "")
        if wanted and key not in wanted:
            continue
        info = license_info(lib.get("license"))
        if license_status(info, defaults) == "reject":
            continue
        picked.append({
            "id": key,
            "name": str(lib.get("name") or key),
            "license": info,
            "data_url": str(lib.get("dataUrl") or ""),
            "category": str(lib.get("style") or ""),
        })
        if len(picked) >= limit:
            break
    return picked


def main():
    defaults = load_yaml("sources.yaml").get("defaults") or {}
    curated = load_yaml("curated.yaml")
    print("license allow:", ", ".join(defaults.get("license_allow") or []))
    print("license attribution:", ", ".join(defaults.get("license_attribution") or []))
    for source, conf in curated.items():
        print("%s: %s" % (source, conf))


if __name__ == "__main__":
    sys.exit(main())
