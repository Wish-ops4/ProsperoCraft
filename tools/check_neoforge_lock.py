#!/usr/bin/env python3
"""Offline consistency check for client/neoforge.lock.json.

Checks the recorded NeoForge pins without any network access: schema and
status, hash and size formats, Maven-only https URLs, and that each pinned
path matches its URL. It does not download or verify live installers, and
it does not show that anything installs or runs on a PS5.
"""
import json
import re
import sys
from pathlib import Path

LOCK = Path(__file__).resolve().parents[1] / "client" / "neoforge.lock.json"
MAVEN = "https://maven.neoforged.net/releases/"
HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def check_pin(where, pin, errors):
    if not isinstance(pin, dict):
        errors.append(f"{where}: pin is not an object")
        return
    url = pin.get("url", "")
    path = pin.get("path", "")
    if not url.startswith(MAVEN):
        errors.append(f"{where}: url is not a NeoForge Maven release URL: {url}")
    elif url[len(MAVEN):] != path:
        errors.append(f"{where}: path does not match url: {path}")
    if not HEX40.match(str(pin.get("sha1", ""))):
        errors.append(f"{where}: sha1 is not 40 hex characters")
    if not isinstance(pin.get("size"), int) or pin["size"] <= 0:
        errors.append(f"{where}: size is not a positive integer")


def main():
    data = json.loads(LOCK.read_text(encoding="utf-8"))
    errors = []
    if data.get("schema") != 1:
        errors.append("schema must be 1")
    if not str(data.get("status", "")).strip():
        errors.append("status is missing")
    for i, art in enumerate(data.get("inspected_upstream_artifacts", [])):
        where = f"inspected_upstream_artifacts[{i}] ({art.get('coordinate', '?')})"
        check_pin(where, art.get("pin"), errors)
        if not HEX64.match(str(art.get("sha256", ""))):
            errors.append(f"{where}: sha256 is not 64 hex characters")
        if "sources_url" in art:
            if not str(art["sources_url"]).startswith(MAVEN):
                errors.append(f"{where}: sources_url is not a Maven release URL")
            if not HEX40.match(str(art.get("sources_sha1", ""))):
                errors.append(f"{where}: sources_sha1 is not 40 hex characters")
            if not HEX64.match(str(art.get("sources_sha256", ""))):
                errors.append(f"{where}: sources_sha256 is not 64 hex characters")
    if errors:
        print("FAIL")
        for e in errors:
            print(" -", e)
        return 1
    count = len(data.get("inspected_upstream_artifacts", []))
    print(f"PASS: {count} inspected upstream artifacts are internally consistent (offline only)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
