<div align="center">

# URLGrab

**Paste. Pick. Download.**

A sleek, modern desktop video downloader built with Python.

![Python](https://img.shields.io/badge/Python-3.10%2B-7c5cff?style=flat-square&logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-10b981?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-7c5cff?style=flat-square)
![Powered by yt-dlp](https://img.shields.io/badge/Powered%20by-yt--dlp-10b981?style=flat-square)

</div>

---

## ✨ What is URLGrab?

URLGrab is a lightweight desktop app that downloads videos from **1800+ websites** in any resolution they offer — from 4K down to SD. Paste a link, pick your quality, hit download. No ads, no bloat, no browser extension.

## 🚀 Features

- 🎬 **Multi-resolution** — 4K, 2K, FHD, HD, SD, and more
- 📦 **MP4 & MKV** — pick your container
- 🎵 **Audio extraction** — MP3 / M4A / Opus / FLAC / WAV at 128–320 kbps
- 🚀 **Batch queue** — playlists, multi-URL batches, priorities, pause/resume/cancel, auto-retry, import/export
- 🤖 **Smart Pick** — profile-based format scoring (codec, HDR, FPS, container)
- 🚦 **Bandwidth manager** — speed limits, Wi-Fi-only mode, night mode, pause-on-failure
- 🍪 **Cookie support** — download from Instagram, Facebook, and other sites that need login
- 🎨 **Themes** — Dark, Light, Cyberpunk, Solarized
- 🖥️ **System tray** — keeps running in the tray, notifications on completion
- ⚡ **Fast** — parallel fragment downloads + optional aria2c acceleration

## 🌐 Supported Sites

URLGrab is powered by [yt-dlp](https://github.com/yt-dlp/yt-dlp), which supports **1800+ sites** out of the box, including:

| Site          | Support                   |
| ------------- | ------------------------- |
| YouTube       | ✅                        |
| TikTok        | ✅                        |
| Twitter / X   | ✅                        |
| Reddit        | ✅                        |
| Vimeo         | ✅                        |
| Twitch (VODs) | ✅                        |
| Dailymotion   | ✅                        |
| Instagram     | ⚠️ requires `cookies.txt` |
| Facebook      | ⚠️ requires `cookies.txt` |

## 📥 Installation

### Option 1 — Download a prebuilt release

Grab the latest build for your platform from the [Releases](../../releases) page.
Windows ships as a prebuilt exe; on macOS and Linux you can build it yourself
with one command (below).

### Option 2 — Run from source

```bash
git clone https://github.com/ohiocteator22/Lifeless-URLGrabber.git
cd Lifeless-URLGrabber

# Install Python dependencies
pip install -r requirements.txt

# Get FFmpeg (required for merging HD video + audio)
# - Windows: https://github.com/yt-dlp/FFmpeg-Builds/wiki/Latest
#   → place ffmpeg.exe + ffprobe.exe next to URLGrab.py
# - macOS:   brew install ffmpeg
# - Linux:   sudo apt install ffmpeg   (or your distro's equivalent)

# Optional: aria2c for max speed (https://github.com/aria2/aria2/releases)

# Run it
python URLGrab.py
```

URLGrab finds FFmpeg automatically — next to the app, or anywhere on your `PATH`.

## 🛠️ Building the app yourself

All three platforms have a one-command build script in the repo root:

| Platform     | Command                | Result                     |
| ------------ | ---------------------- | -------------------------- |
| 🪟 Windows   | `build-windows.bat`    | `dist\URLGrab\URLGrab.exe` |
| 🍎 macOS     | `bash build-macos.sh`  | `dist/URLGrab.app`         |
| 🐧 Linux     | `bash build-linux.sh`  | `dist/URLGrab/` + `.desktop` |

Each script handles the Python dependencies, downloads FFmpeg/FFprobe, optionally
bundles aria2c, converts the icon, and runs PyInstaller — no manual steps.

### 🍎 macOS notes

1. Download or clone the repository, open **Terminal** inside it.
2. Run `bash build-macos.sh` (first run takes 2–5 minutes).

Prerequisites: Python 3.10+ · Homebrew *(optional, for native Apple-Silicon
FFmpeg and aria2c)* · Xcode CLT (`xcode-select --install`) if `iconutil` is missing.

**First launch warning:** macOS will warn that URLGrab is from an "unidentified
developer." This is normal — the app isn't code-signed. To open it anyway:
right-click the app → Open → Open, or run `xattr -cr dist/URLGrab.app`.

⚠️ **Known limitation:** Apple charges $99/year for code signing certificates,
and shipping an unsigned binary in a GitHub release is a support nightmare
because every user hits the Gatekeeper warning. Building locally sidesteps
the whole problem.

Why is this happening? Steve Jobs.

### 🐧 Linux notes

`build-linux.sh` auto-detects your package manager's FFmpeg, downloads static
builds if none is installed, and generates a `URLGrab.desktop` launcher you can
drop into `~/.local/share/applications/`. You need `python3-tk` (Debian/Ubuntu),
`python3-tkinter` (Fedora) or `tk` (Arch) for the UI.

---

## 🧪 Development

```bash
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest tests/
```

The test suite covers URL/bandwidth parsing, format scoring and picking,
queue lifecycle (pause/cancel/retry/import/export), and the updater's
version comparison — no network required.
