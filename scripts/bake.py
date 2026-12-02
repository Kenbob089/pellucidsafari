#!/usr/bin/env python3
"""Bake the Pellucid theme and name into an extracted LibreWolf folder (used by CI).

    python scripts/bake.py --root <extracted LibreWolf> --name Pellucid

After this runs, no per-profile files are needed: the theme lives inside the app.
"""
import argparse
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import install  # noqa: E402  (reuses the tested omni.ja rewrite + brand patch code)

CHROME_FILES = ["tokens.css", "layout.css", "controls.css", "glass.css", "popups.css"]
BROWSER_CSS = re.compile(r"(^|/)skin/classic/browser/browser\.css$")
NEWTAB_CSS = re.compile(r"(^|/)activity-stream[^/]*\.css$")
CFG_BEGIN, CFG_END = "// >>> pellucid", "// <<< pellucid"
CFG_BLOCK = """\
defaultPref("browser.tabs.drawInTitlebar", true);
defaultPref("browser.uidensity", 0);
defaultPref("svg.context-properties.content.enabled", true);
defaultPref("widget.windows.mica", true);
"""


def read_chrome_css():
    d = ROOT / "chrome" / "pellucid"
    return "\n".join((d / f).read_text(encoding="utf-8") for f in CHROME_FILES)


def read_newtab_css():
    """Unwrap the @-moz-document block in userContent.css so it can live in the page's own stylesheet."""
    text = (ROOT / "chrome" / "userContent.css").read_text(encoding="utf-8")
    m = re.search(r"@-moz-document[^{]*\{", text)
    if not m:
        return ""
    depth, i = 1, m.end()
    while i < len(text) and depth:
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        i += 1
    return text[m.end(): i - 1]


def bake_omni(omni, name, chrome_css, newtab_css):
    bak = omni.with_name(omni.name + install.BAK_SUFFIX)
    changed, report = {}, []
    with zipfile.ZipFile(omni) as z:
        for zi in z.infolist():
            fn = zi.filename
            data = None
            if install.BRAND_FILE.search(fn):
                data = install.patch_brand(fn, z.read(fn), name)
                kind = "brand"
            elif BROWSER_CSS.search(fn):
                data = z.read(fn) + ("\n/* Pellucid */\n" + chrome_css).encode("utf-8")
                kind = "browser.css"
            elif NEWTAB_CSS.search(fn) and newtab_css:
                data = z.read(fn) + ("\n/* Pellucid */\n" + newtab_css).encode("utf-8")
                kind = "newtab css"
            if data is not None and data != z.read(fn):
                changed[fn] = data
                report.append((kind, fn))
    if changed:
        install.apply_changes(omni, changed, dry=False, backup=False)
    if bak.exists():
        bak.unlink()
    return report


def bake_cfg(root):
    cfgs = sorted(root.rglob("librewolf.cfg"))
    if not cfgs:
        print("WARN: librewolf.cfg not found; skipping default prefs (theme still applies).")
        return
    cfg = cfgs[0]
    text = cfg.read_text(encoding="utf-8")
    text = re.sub(re.escape(CFG_BEGIN) + r".*?" + re.escape(CFG_END) + r"\n?", "", text, flags=re.S)
    cfg.write_text(text.rstrip("\n") + "\n\n" + CFG_BEGIN + "\n" + CFG_BLOCK + CFG_END + "\n", encoding="utf-8")
    print(f"prefs: appended to {cfg}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, help="folder where LibreWolf was extracted")
    ap.add_argument("--name", default="Pellucid")
    a = ap.parse_args()
    root = Path(a.root)
    omnis = sorted(root.rglob("omni.ja"))
    if not omnis:
        sys.exit(f"No omni.ja found under {root}")
    chrome_css, newtab_css = read_chrome_css(), read_newtab_css()
    kinds = set()
    for omni in omnis:
        rep = bake_omni(omni, a.name, chrome_css, newtab_css)
        print(f"{omni.relative_to(root)}: {len(rep)} entries patched")
        for kind, fn in rep:
            print(f"   [{kind}] {fn}")
            kinds.add(kind)
    bake_cfg(root)
    if "browser.css" not in kinds:
        sys.exit("ERROR: browser.css not found in any omni.ja; the theme was NOT applied. "
                 "This LibreWolf version may use a different layout.")
    if "brand" not in kinds:
        print("WARN: no brand files changed; the name was NOT changed.")
    if "newtab css" not in kinds:
        print("WARN: New Tab stylesheet not found; glass New Tab skipped.")


if __name__ == "__main__":
    main()
