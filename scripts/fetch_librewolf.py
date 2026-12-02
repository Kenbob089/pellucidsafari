#!/usr/bin/env python3
"""Download LibreWolf's latest Windows portable zip (or a URL you give) and print its SHA-256."""
import argparse
import hashlib
import json
import re
import sys
import urllib.request

API = "https://gitlab.com/api/v4/projects/librewolf-community%2Fbrowser%2Fwindows/releases?per_page=5"
UA = {"User-Agent": "pellucid-build"}


def pick_asset(releases):
    """Return (name, url) of the newest x86_64 portable zip, or None."""
    for rel in releases:
        for link in rel.get("assets", {}).get("links", []):
            name = link.get("name", "")
            if re.search(r"portable.*\.zip$", name, re.I) and not re.search(r"arm|aarch", name, re.I):
                return name, link.get("direct_asset_url") or link["url"]
    return None


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    url = a.url.strip()
    if not url:
        try:
            with get(API) as r:
                releases = json.load(r)
        except Exception as e:  # noqa: BLE001
            sys.exit(f"Could not query LibreWolf releases ({e}). Re-run with the source_url input set.")
        found = pick_asset(releases)
        if not found:
            names = [l.get("name") for rel in releases for l in rel.get("assets", {}).get("links", [])]
            sys.exit("No portable zip among release assets: " + ", ".join(map(str, names)) +
                     "\nRe-run with the source_url input set to the zip you want.")
        name, url = found
        print("Using", name)
    print("Downloading", url)
    h = hashlib.sha256()
    with get(url) as r, open(a.out, "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
            h.update(chunk)
    print("sha256", h.hexdigest())


if __name__ == "__main__":
    main()
