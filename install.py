#!/usr/bin/env python3
"""Pellucid for LibreWolf: installer (Python 3.8+, standard library only).

    python3 install.py                       # theme + prefs into your default profile
    python3 install.py --name Pellucid       # also rename the app (needs write access to the install folder)
    python3 install.py --dry-run             # show what would happen
    python3 install.py --uninstall           # remove everything this script added

Close LibreWolf completely before running. Nothing is deleted without a backup.
"""
import argparse
import configparser
import os
import platform
import re
import shutil
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC_CHROME = HERE / "chrome"
SYSTEM = platform.system()
MARK_BEGIN = "// >>> pellucid (managed block, do not edit)"
MARK_END = "// <<< pellucid"
CHROME_MARKER = ".pellucid"
BAK_SUFFIX = ".pellucid.bak"

USER_JS = """\
user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);
user_pref("browser.tabs.drawInTitlebar", true);
user_pref("browser.uidensity", 0);
user_pref("svg.context-properties.content.enabled", true);
user_pref("widget.windows.mica", true);
"""

OVERRIDES = """\
pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);
defaultPref("browser.tabs.drawInTitlebar", true);
defaultPref("browser.uidensity", 0);
defaultPref("svg.context-properties.content.enabled", true);
defaultPref("widget.windows.mica", true);
"""


def say(msg):
    print(msg)


# ---------------------------------------------------------------- profiles
def profile_roots():
    h = Path.home()
    if SYSTEM == "Windows":
        roots = [Path(os.environ.get("APPDATA", h / "AppData" / "Roaming")) / "LibreWolf"]
    elif SYSTEM == "Darwin":
        roots = [h / "Library" / "Application Support" / "LibreWolf", h / ".librewolf"]
    else:
        roots = [h / ".librewolf", h / ".var" / "app" / "io.gitlab.librewolf-community" / ".librewolf"]
    return [r for r in roots if (r / "profiles.ini").exists()]


def find_profiles():
    found = []
    for root in profile_roots():
        cp = configparser.RawConfigParser()
        cp.optionxform = str
        cp.read(root / "profiles.ini", encoding="utf-8")
        install_defaults = {cp.get(s, "Default") for s in cp.sections()
                            if s.startswith("Install") and cp.has_option(s, "Default")}
        for sec in cp.sections():
            if not (sec.startswith("Profile") and cp.has_option(sec, "Path")):
                continue
            p = cp.get(sec, "Path")
            rel = cp.get(sec, "IsRelative", fallback="1") == "1"
            path = (root / p) if rel else Path(p)
            is_default = cp.get(sec, "Default", fallback="0") == "1" or p in install_defaults
            found.append({"name": cp.get(sec, "Name", fallback=p), "path": path, "default": is_default})
    return [f for f in found if f["path"].is_dir()]


def pick_profile(arg):
    if arg:
        p = Path(arg).expanduser()
        if not p.is_dir():
            sys.exit(f"Profile folder not found: {p}")
        return p
    profs = find_profiles()
    if not profs:
        sys.exit("No LibreWolf profile found. Start LibreWolf once, close it, then retry, or pass --profile PATH "
                 "(open about:support and use the Profile Folder path).")
    defaults = [p for p in profs if p["default"]]
    chosen = defaults[0] if defaults else profs[0]
    if len(profs) > 1:
        say("Profiles found:")
        for p in profs:
            say(f"  {'*' if p is chosen else ' '} {p['name']}: {p['path']}")
        say("Using the one marked *. Use --profile PATH to choose another.")
    return chosen["path"]


# ---------------------------------------------------------------- managed text blocks
def strip_block(text):
    return re.sub(re.escape(MARK_BEGIN) + r".*?" + re.escape(MARK_END) + r"\n?", "", text, flags=re.S)


def write_block(path, body, dry):
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    base = strip_block(old).rstrip("\n")
    new = (base + "\n\n" if base.strip() else "") + MARK_BEGIN + "\n" + body.rstrip("\n") + "\n" + MARK_END + "\n"
    say(f"  write {path}")
    if dry:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not (path.parent / (path.name + BAK_SUFFIX)).exists():
        shutil.copy2(path, path.parent / (path.name + BAK_SUFFIX))
    path.write_text(new, encoding="utf-8")


def remove_block(path, dry):
    if not path.exists():
        return
    old = path.read_text(encoding="utf-8")
    new = strip_block(old)
    if new != old:
        say(f"  clean {path}")
        if not dry:
            if new.strip():
                path.write_text(new.rstrip("\n") + "\n", encoding="utf-8")
            else:
                path.unlink()


# ---------------------------------------------------------------- theme files
def install_chrome(profile, dry):
    dest = profile / "chrome"
    if dest.exists():
        if (dest / CHROME_MARKER).exists():
            say(f"  replace previous Pellucid theme in {dest}")
            if not dry:
                shutil.rmtree(dest)
        else:
            bak = profile / f"chrome.backup-{int(time.time())}"
            say(f"  back up existing {dest} -> {bak.name}")
            if not dry:
                shutil.move(str(dest), str(bak))
    say(f"  copy theme -> {dest}")
    if not dry:
        shutil.copytree(SRC_CHROME, dest)
        (dest / CHROME_MARKER).write_text("installed by Pellucid for LibreWolf\n", encoding="utf-8")


def remove_chrome(profile, dry):
    dest = profile / "chrome"
    if dest.exists() and (dest / CHROME_MARKER).exists():
        say(f"  remove {dest}")
        if not dry:
            shutil.rmtree(dest)
        backups = sorted(profile.glob("chrome.backup-*"))
        if backups:
            say(f"  restore {backups[-1].name} -> chrome")
            if not dry:
                shutil.move(str(backups[-1]), str(dest))


# ---------------------------------------------------------------- rebrand
BRAND_FILE = re.compile(r"(^|/)branding/brand\.(ftl|properties)$")


def default_install_dirs():
    if SYSTEM == "Windows":
        pf = [os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"),
              str(Path(os.environ.get("LOCALAPPDATA", "")) / "Programs")]
        return [Path(p) / "LibreWolf" for p in pf if p]
    if SYSTEM == "Darwin":
        return [Path("/Applications/LibreWolf.app/Contents/Resources"),
                Path.home() / "Applications/LibreWolf.app/Contents/Resources"]
    return [Path(p) for p in ("/usr/lib/librewolf", "/usr/lib64/librewolf", "/opt/librewolf", "/usr/share/librewolf")]


def find_omni(install_dir):
    dirs = [Path(install_dir)] if install_dir else default_install_dirs()
    out = []
    for d in dirs:
        for rel in ("omni.ja", "browser/omni.ja"):
            if (d / rel).is_file():
                out.append(d / rel)
    return out


def patch_brand(name, data, brand):
    text = data.decode("utf-8")
    is_ftl = name.endswith(".ftl")
    out = []
    for line in text.splitlines(keepends=True):
        key = line.lstrip()
        keyed = key.startswith(("-brand-", "-vendor-")) if is_ftl else key.startswith(("brand", "vendor"))
        out.append(re.sub(r"libre\s?wolf", brand, line, flags=re.I) if keyed else line)
    return "".join(out).encode("utf-8")


def apply_changes(omni, changed, dry, backup=True, source=None):
    """Rewrite omni.ja with {entry name: new bytes}; verified before swapping in."""
    bak = omni.with_name(omni.name + BAK_SUFFIX)
    source = source or omni
    if dry:
        return
    if backup and not bak.exists():
        shutil.copy2(omni, bak)
    tmp = omni.with_name(omni.name + ".tmp")
    with zipfile.ZipFile(source) as zin, zipfile.ZipFile(tmp, "w") as zout:
        for zi in zin.infolist():
            ni = zipfile.ZipInfo(zi.filename, zi.date_time)
            ni.compress_type = zi.compress_type
            ni.external_attr = zi.external_attr
            zout.writestr(ni, changed.get(zi.filename, zin.read(zi.filename)))
    with zipfile.ZipFile(tmp) as z:              # verify before swapping in
        if z.testzip() is not None:
            tmp.unlink()
            sys.exit("Rebuilt archive failed verification; original left untouched.")
    os.replace(tmp, omni)


def rebrand(omni, brand, dry):
    bak = omni.with_name(omni.name + BAK_SUFFIX)
    source = bak if bak.exists() else omni          # always patch from the pristine copy
    with zipfile.ZipFile(source) as z:
        changed = {zi.filename: patch_brand(zi.filename, z.read(zi.filename), brand)
                   for zi in z.infolist() if BRAND_FILE.search(zi.filename)}
        changed = {k: v for k, v in changed.items() if v != z.read(k)}
    if not changed:
        say(f"  {omni}: no brand strings to change (already renamed, or a different layout)")
        return False
    say(f"  {omni}: patch {len(changed)} brand file(s): " + ", ".join(sorted(changed)))
    apply_changes(omni, changed, dry, source=source)
    return True


def restore_omni(omni, dry):
    bak = omni.with_name(omni.name + BAK_SUFFIX)
    if bak.exists():
        say(f"  restore {omni}")
        if not dry:
            shutil.copy2(bak, omni)
            bak.unlink()


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="Pellucid for LibreWolf")
    ap.add_argument("--profile", help="profile folder (see about:support)")
    ap.add_argument("--name", help="rename the app, e.g. --name Pellucid (patches the install folder)")
    ap.add_argument("--install-dir", help="LibreWolf install folder (only used with --name / --uninstall)")
    ap.add_argument("--no-theme", action="store_true", help="skip theme + prefs (rename only)")
    ap.add_argument("--uninstall", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    dry = a.dry_run
    if dry:
        say("DRY RUN: nothing will be changed.\n")

    overrides = Path.home() / ".librewolf" / "librewolf.overrides.cfg"

    if a.uninstall:
        profile = pick_profile(a.profile)
        say(f"Profile: {profile}")
        remove_chrome(profile, dry)
        remove_block(profile / "user.js", dry)
        remove_block(overrides, dry)
        for omni in find_omni(a.install_dir):
            restore_omni(omni, dry)
        say("\nDone. Start LibreWolf once with -purgecaches.")
        return

    if not a.no_theme:
        profile = pick_profile(a.profile)
        say(f"Profile: {profile}")
        install_chrome(profile, dry)
        write_block(profile / "user.js", USER_JS, dry)
        write_block(overrides, OVERRIDES, dry)

    if a.name:
        if not re.fullmatch(r"[A-Za-z0-9 ._-]{1,32}", a.name):
            sys.exit("--name: use 1-32 letters, digits, spaces, dots, dashes or underscores.")
        omnis = find_omni(a.install_dir)
        if not omnis:
            say("\nCould not find LibreWolf's omni.ja. Pass --install-dir with the folder that contains librewolf(.exe).")
        for omni in omnis:
            try:
                rebrand(omni, a.name, dry)
            except PermissionError:
                say(f"  no permission to write {omni}. Re-run as administrator / with sudo.")

    say("\nDone. Fully quit LibreWolf, then start it once with the -purgecaches flag "
        "(e.g. `librewolf -purgecaches`) so the new styles and names load.")
    say("Note: LibreWolf updates replace the install folder; re-run with --name afterwards.")


if __name__ == "__main__":
    main()
