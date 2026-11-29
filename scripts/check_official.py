#!/usr/bin/env python3
"""Read official LineageOS 24.0 release metadata for plato; no flashing."""
import json
import pathlib
import re
import urllib.request
from urllib.parse import urlparse

API = "https://download.lineageos.org/api/v1/plato/nightly/0?version=24.0"
STATE = pathlib.Path("state/official-builds.json")
NAME = re.compile(r"lineage-24\.0-\d{8}-nightly-plato-signed\.zip")
SHA = re.compile(r"[a-fA-F0-9]{64}")
HOSTS = {"download.lineageos.org", "mirrorbits.lineageos.org"}
request = urllib.request.Request(API, headers={"User-Agent": "Plato-Kernel-CI/1.0"})
with urllib.request.urlopen(request, timeout=60) as response:
    rows = json.load(response)["response"]
if not isinstance(rows, list):
    raise ValueError("Unexpected official API response")
old = json.loads(STATE.read_text()) if STATE.exists() else {}
new = dict(old)
for row in rows:
    if str(row.get("version")) != "24.0" or row.get("romtype") != "nightly":
        continue
    name = row.get("filename", "")
    digest = row.get("id", "")
    url = row.get("url", "")
    parsed = urlparse(url)
    if not NAME.fullmatch(name) or not SHA.fullmatch(digest):
        raise ValueError("Unexpected filename or SHA-256: " + name)
    if parsed.scheme != "https" or parsed.hostname not in HOSTS or not parsed.path.endswith("/" + name):
        raise ValueError("Unexpected download URL: " + url)
    if not isinstance(row.get("size"), int) or row["size"] <= 0:
        raise ValueError("Invalid archive size")
    if name in old:
        if old[name]["sha256"] != digest.lower():
            raise ValueError("Previously recorded release changed: " + name)
        continue
    new[name] = {"filename": name, "sha256": digest.lower(), "url": url,
                 "size": row["size"], "datetime": row["datetime"],
                 "status": "listed_by_official_api",
                 "kernel_status": "awaiting_exact_source_and_validated_build_recipe"}
    print("New official API listing:", name)
if new != old:
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(new, indent=2, sort_keys=True) + "\n")
else:
    print("No new official API listings.")
