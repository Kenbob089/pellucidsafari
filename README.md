# Pellucid for LibreWolf

A Safari-style, liquid-glass skin and rename for **LibreWolf** (the open-source, privacy-hardened Firefox fork),
with the window controls (close / minimise / maximise) on the **left**.

> **Uncompiled and untested in a live browser.** There is no source to compile here: this is a theme layer on top of an
> unmodified LibreWolf. The installer and build scripts are tested against synthetic LibreWolf folders; the GitHub workflow
> has not run yet, and the CSS was parse-checked but has not been seen in a running LibreWolf. Expect tweaks on first run.

## Easiest: let GitHub build it (no Python, no command prompt, Windows)
1. Create a free GitHub account and a **new repository** (private is fine).
2. Unzip this kit on your PC. In the repository click **Add file → Upload files** and drag in *everything inside the
   unzipped folder*, including the hidden `.github` folder. (If your browser will not take `.github`, use
   **Add file → Create new file**, type `.github/workflows/build-windows.yml` as the name, and paste that file's text.)
3. Open the **Actions** tab, choose **Build Pellucid (LibreWolf, Windows)**, press **Run workflow**.
4. After a few minutes open the finished run and download **Pellucid-windows** under *Artifacts*. Inside is
   `Pellucid-Setup.exe` (double-click to install, no admin needed) and a portable zip.

The workflow downloads LibreWolf, builds the theme and the new name into the app itself, and packages the installer.
To pin a LibreWolf version, paste the zip's direct link into the **source_url** box when you run it. If a run fails,
open the failed step: it prints exactly what it found, and sending me that text is enough to fix it.
Builds are unsigned, so Windows SmartScreen will warn on first launch (More info → Run anyway).

The sections below describe the manual Python route, which is optional.

## Privacy
This kit does **not** change any privacy setting. LibreWolf's hardened defaults stay as they are. It only adds UI
preferences (stylesheets on, title bar drawing, Windows 11 Mica) and makes no network connections.

## Install
1. Install LibreWolf and start it once, then **quit it completely**.
2. `python3 install.py`  (Windows: `py install.py`)
   - add `--name Pellucid` to rename the app (needs write access to the install folder; use admin/sudo if it says so)
   - add `--dry-run` first if you want to see exactly what will change
3. Start LibreWolf once with `-purgecaches` (e.g. `librewolf -purgecaches`).

Backups: an existing `chrome` folder is moved to `chrome.backup-<time>`; `user.js` and the overrides file get a
`.pellucid.bak` copy; `omni.ja` gets `omni.ja.pellucid.bak`. `python3 install.py --uninstall` reverses everything.

## What you get
- Navigation row on top, tabs beneath, centred address pill, pill-shaped tabs, rounded floating page area.
- Liquid-glass look: translucent tint, top sheen, bright rim, glass menus/panels/address dropdown, glass New Tab page.
  Glass strength: `--pw-level` in `chrome/pellucid/tokens.css`. Real see-through needs OS support (Windows 11 Mica,
  macOS vibrancy, compositing Linux desktop); otherwise you get the tinted, layered version.
- Window controls on the left as red / yellow / green buttons with the × − □ icons always visible (Windows and
  Linux; macOS already has them on the left).
- `--name` rename: patches the app name inside LibreWolf's packed UI (menus, window title, About).

## Limits
- LibreWolf updates replace the install folder, so re-run `install.py --name ...` after each update.
- The executable name and desktop icon are not changed (that would need a rebuild).
- Firefox changes its interface often; selectors may need adjusting for new versions. Send me
  `omni.ja` (inside the LibreWolf install folder) and I can check every selector against your exact version.
- Moving the controls to the left on Windows relies on CSS only; if snap-layout hover on the green button stops
  working, that is why.
- LibreWolf's fingerprint protection can force a light page theme and letterbox pages; that is by design.

Theme design is original; Safari Golden Gate (MIT) was used only as a visual reference.
