#!/usr/bin/env bash
#
# URLGrab Linux build script
# Usage:  bash build-linux.sh
#
# Produces a self-contained build in dist/URLGrab/ plus an optional
# .desktop launcher file.  Works on Debian/Ubuntu, Fedora, Arch, openSUSE.
#
set -euo pipefail

cd "$(dirname "$0")"

echo ""
echo "🐧 URLGrab — Linux build"
echo "========================"
echo ""

PYTHON=${PYTHON:-python3}

# --- 0. Sanity checks ----------------------------------------------------------
if ! command -v "$PYTHON" >/dev/null 2>&1; then
    echo "❌ python3 not found. Install it with your package manager:"
    echo "   Debian/Ubuntu: sudo apt install python3 python3-venv python3-tk"
    echo "   Fedora:        sudo dnf install python3 python3-tkinter"
    echo "   Arch:          sudo pacman -S python tk"
    exit 1
fi

echo "→ Checking tkinter…"
if ! "$PYTHON" -c "import tkinter" 2>/dev/null; then
    echo "❌ tkinter is missing (required for the UI). Install it with:"
    echo "   Debian/Ubuntu: sudo apt install python3-tk"
    echo "   Fedora:        sudo dnf install python3-tkinter"
    echo "   Arch:          sudo pacman -S tk"
    exit 1
fi

# --- 1. Virtual environment + Python dependencies -------------------------------
echo "→ Creating virtualenv (.venv)…"
[ -d .venv ] || "$PYTHON" -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate

echo "→ Installing Python dependencies…"
python -m pip install --quiet --upgrade pip
python -m pip install --quiet -r requirements.txt
python -m pip install --quiet pyinstaller

# --- 2. FFmpeg + FFprobe ---------------------------------------------------------
# System ffmpeg is used automatically if present (URLGrab searches PATH as a
# fallback).  Otherwise download static builds so the bundle is self-contained.
FFMPEG_BIN=""
FFPROBE_BIN=""
if command -v ffmpeg >/dev/null 2>&1 && command -v ffprobe >/dev/null 2>&1; then
    echo "→ Using system FFmpeg ($(ffmpeg -version 2>/dev/null | head -1 | cut -d' ' -f3))"
    FFMPEG_BIN="$(command -v ffmpeg)"
    FFPROBE_BIN="$(command -v ffprobe)"
else
    echo "→ System FFmpeg not found — downloading static builds…"
    ARCH=$(uname -m)
    case "$ARCH" in
        x86_64)  FFARCH="amd64" ;;
        aarch64|arm64) FFARCH="arm64" ;;
        *)
            echo "⚠ Unsupported arch '$ARCH' — install ffmpeg manually and re-run."
            echo "  (e.g. sudo apt install ffmpeg)"
            exit 1
            ;;
    esac
    FFMPEG_TARBALL="ffmpeg-release-${FFARCH}-static.tar.xz"
    curl -sL -o "$FFMPEG_TARBALL" \
        "https://johnvansickle.com/ffmpeg/releases/${FFARCH}/${FFMPEG_TARBALL}" \
        || curl -sL -o "$FFMPEG_TARBALL" \
        "https://github.com/eugeneware/ffmpeg-static/releases/latest/download/ffmpeg-linux-${ARCH}"
    tar -xf "$FFMPEG_TARBALL"
    FFMPEG_DIR=$(find . -maxdepth 2 -type d -name "ffmpeg-*-static" | head -1)
    cp "${FFMPEG_DIR}/ffmpeg"  ./ffmpeg
    cp "${FFMPEG_DIR}/ffprobe" ./ffprobe
    rm -rf "$FFMPEG_TARBALL" "${FFMPEG_DIR}"
    FFMPEG_BIN="./ffmpeg"
    FFPROBE_BIN="./ffprobe"
fi
chmod +x ffmpeg ffprobe 2>/dev/null || true

# --- 3. aria2c (optional, for faster downloads) ----------------------------------
ARIA2C_BIN=""
if command -v aria2c >/dev/null 2>&1; then
    echo "→ Bundling aria2c: $(command -v aria2c)"
    cp "$(command -v aria2c)" ./aria2c
    ARIA2C_BIN="./aria2c"
else
    echo "→ aria2c not found — skipping (downloads still work, just slower)."
    echo "  Optional: sudo apt install aria2   /   sudo dnf install aria2"
fi

# --- 4. Icon ----------------------------------------------------------------------
# PyInstaller on Linux wants a PNG icon.
if [ ! -f icon.png ]; then
    echo "→ Converting icon.ico → icon.png…"
    python - <<'PYEOF'
from PIL import Image
img = Image.open("icon.ico")
# pick the largest frame available in the .ico
try:
    img.size = (256, 256)
except Exception:
    pass
img.save("icon.png")
PYEOF
fi

# --- 5. Build ---------------------------------------------------------------------
echo "→ Building (one-directory mode)…"
BIN_FLAGS=""
[ -f ffmpeg ]  && BIN_FLAGS="$BIN_FLAGS --add-binary ffmpeg:."
[ -f ffprobe ] && BIN_FLAGS="$BIN_FLAGS --add-binary ffprobe:."
[ -f aria2c ]  && BIN_FLAGS="$BIN_FLAGS --add-binary aria2c:."

ICON_FLAG=""
[ -f icon.png ] && ICON_FLAG="--icon icon.png"

pyinstaller \
    --noconfirm --windowed --clean \
    --name "URLGrab" \
    $ICON_FLAG \
    $BIN_FLAGS \
    --add-data "profiles.json:." \
    --collect-all yt_dlp \
    --collect-all ttkbootstrap \
    --collect-all tkinterdnd2 \
    --collect-all pystray \
    --collect-all PIL \
    URLGrab.py

# --- 6. Desktop launcher -----------------------------------------------------------
if [ -d dist/URLGrab ]; then
    cat > dist/URLGrab.desktop <<DESKTOP
[Desktop Entry]
Type=Application
Name=URLGrab
Comment=Paste a link. Pick a quality. Done.
Exec=$(cd dist/URLGrab && pwd)/URLGrab
Icon=$(cd dist/URLGrab && pwd)/_internal/icon.png
Terminal=false
Categories=Network;AudioVideo;
DESKTOP
    chmod +x dist/URLGrab/URLGrab 2>/dev/null || true
fi

echo ""
echo "✅ Done!"
echo ""
echo "Your app is at:   dist/URLGrab/URLGrab"
echo "Desktop launcher: dist/URLGrab.desktop  (copy to ~/.local/share/applications/)"
echo ""
echo "Run it now:       ./dist/URLGrab/URLGrab"
echo ""
