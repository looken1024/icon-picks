import hashlib
import json
import re
import time
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def load_yaml(name):
    with (ROOT / name).open(encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def load_json(path):
    with Path(path).open(encoding="utf-8") as fh:
        return json.load(fh)


def write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def sha256(data):
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def http_get(url, cfg=None, retry=None, timeout=None):
    cfg = cfg or {}
    headers = {"User-Agent": cfg.get("user_agent", "icon-picks-sync/1.0")}
    retry = cfg.get("retry", 2) if retry is None else retry
    timeout = cfg.get("timeout", 25) if timeout is None else timeout
    last = None
    for attempt in range(int(retry) + 1):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as exc:
            last = exc
            if attempt < int(retry):
                time.sleep(1 + attempt)
    raise last


def slug(value):
    value = re.sub(r"[^a-z0-9]+", "-", str(value or "").strip().lower())
    return value.strip("-") or "icon"
