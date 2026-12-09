#!/bin/bash
# Builds the cross-distro Linux AppImage of the Xenoblade Chronicles 3 (Switch 2 Edition) installer & launcher.
# It carries NO game files: the user supplies their own dump (.nup or extracted folder) and the installer
# extracts, lifts, compiles and configures the port on their machine. It does carry the port's own
# pre-validated SPIR-V shader cache, so the game does not have to translate shaders on first play.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
APPTOOL="$SCRIPT_DIR/build-tools/appimagetool-x86_64.AppImage"
RUNTIME="$SCRIPT_DIR/build-tools/runtime-x86_64"
APPDIR="$ROOT/build/AppDir"
OUT_DIR="${OUT_DIR:-$(cd "$ROOT/.." && pwd)/appimage}"
OUT_IMG="$OUT_DIR/Xenoblade3-Switch2-Port-x86_64.AppImage"
COMP="${COMP:-zstd}"

[ -x "$SCRIPT_DIR/xc3-installer" ] || {
  echo "== Building the GTK3 + WebKit2GTK-4.1 wrapper"
  g++ -std=c++17 -O2 "$SCRIPT_DIR/src/main.cpp" -o "$SCRIPT_DIR/xc3-installer" $(pkg-config --cflags --libs gtk+-3.0 webkit2gtk-4.1)
}

rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/bin" "$APPDIR/usr/share/xc3-port" "$OUT_DIR"

# 1. Native GTK3 + WebKit2GTK-4.1 wrapper binary
install -m 755 "$SCRIPT_DIR/xc3-installer" "$APPDIR/usr/bin/xc3-installer"

# 2. Installer UI, backend, managers and the Switch 2 .nup extractor
SHARE="$APPDIR/usr/share/xc3-port"
mkdir -p "$SHARE/installer"
cp "$SCRIPT_DIR/backend.py" "$SCRIPT_DIR/managers.py" "$SHARE/installer/"
cp -a "$SCRIPT_DIR/ui" "$SCRIPT_DIR/tools" "$SHARE/installer/"
find "$SHARE/installer" -name "__pycache__" -prune -exec rm -rf {} +

# 3. Port build scaffolding (source & toolchain only: no dump/, no saves, no game binaries)
cp -a "$ROOT/recomp" "$ROOT/scripts" "$ROOT/sites" "$ROOT/src" "$SHARE/"
find "$SHARE/recomp" "$SHARE/scripts" "$SHARE/src" -name "__pycache__" -prune -exec rm -rf {} +
# the lifter only needs these (unicorn & co. are for the developer's test oracles)
grep -E '^(capstone|lz4|pyelftools|zbic|zstandard)\b' "$ROOT/recomp/requirements.txt" > "$SHARE/recomp/requirements.txt"
mkdir -p "$SHARE/runtime-src"
cp -a "$ROOT/runtime-src/include" "$SHARE/runtime-src/"

# 4. Prebuilt static runtime libraries + the headers link.sh needs (no .o intermediates)
G="$ROOT/build/runtime-ngx"; GD="$SHARE/build/runtime-ngx"
mkdir -p "$GD/_deps/sdl3-build" "$GD/_deps/vulkan_headers-src" "$GD/_deps/vma-src"
cp "$G"/libnxrt*.a "$GD/"
cp "$G/_deps/sdl3-build/libSDL3.a" "$GD/_deps/sdl3-build/"
cp -a "$G/_deps/volk-src" "$GD/_deps/"
cp -a "$G/_deps/vulkan_headers-src/include" "$GD/_deps/vulkan_headers-src/"
cp -a "$G/_deps/vma-src/include" "$GD/_deps/vma-src/"

# 5. NVIDIA NGX DLSS 4 (static loader, headers and the DLSS 310 runtime the port is tuned for)
mkdir -p "$SHARE/third_party/ngx-sdk"
cp -a "$ROOT/third_party/ngx-sdk/lib" "$ROOT/third_party/ngx-sdk/include" "$ROOT/third_party/ngx-sdk/runtime" "$SHARE/third_party/ngx-sdk/"

# 6. Menu art, 4K 60 fps configs, launcher and the validated SPIR-V shader cache
mkdir -p "$SHARE/run/shader_cache"
cp -a "$ROOT/run/assets" "$SHARE/run/"
cp "$ROOT/run/nxrt.ini" "$ROOT/run/controls.ini" "$ROOT/run/jugar.sh" "$SHARE/run/"
chmod 755 "$SHARE/run/jugar.sh"
cp -a "$ROOT/run/shader_cache/spirv" "$SHARE/run/shader_cache/"
echo "shaders: $(find "$SHARE/run/shader_cache/spirv" -name '*.spv' | wc -l)"
if [ -d "$ROOT/run/bundled_mods" ]; then
  cp -a "$ROOT/run/bundled_mods" "$SHARE/run/"
  echo "bundled_mods: $(find "$SHARE/run/bundled_mods" -maxdepth 1 -mindepth 1 -type d | wc -l)"
fi

# 7. Icon & .desktop metadata
cp "$SCRIPT_DIR/ui/assets/icon_256.png" "$APPDIR/xc3-switch2-port.png"
ln -sf "xc3-switch2-port.png" "$APPDIR/.DirIcon"
cat > "$APPDIR/xc3-switch2-port.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Xenoblade Chronicles 3 (Switch 2 Port)
Comment=Native Linux Port Installer & Launcher (4K 60 FPS · DLSS 4)
Exec=AppRun
Icon=xc3-switch2-port
Categories=Game;
Terminal=false
EOF

# 8. AppRun: native GTK3+WebKit2GTK-4.1 window, or a chromeless browser window on distros without webkit2gtk-4.1
cat > "$APPDIR/AppRun" <<'EOF'
#!/bin/bash
set -euo pipefail
export APPDIR="$(cd "$(dirname "$0")" && pwd)"
export XC3_INSTALL_DIR="${XC3_INSTALL_DIR:-$HOME/Games/Xenoblade3-Switch2-Port}"

if [ -x "$APPDIR/usr/bin/xc3-installer" ] && ! ldd "$APPDIR/usr/bin/xc3-installer" 2>&1 | grep -qE "not found|version .* not found"; then
  exec "$APPDIR/usr/bin/xc3-installer" "$@"
fi

PIPE="$(mktemp -u /tmp/xc3_inst_XXXXXX)"
mkfifo "$PIPE"
trap 'rm -f "$PIPE"; [ -n "${BPID:-}" ] && kill "$BPID" 2>/dev/null || true' EXIT

python3 "$APPDIR/usr/share/xc3-port/installer/backend.py" --port 0 > "$PIPE" &
BPID=$!
read -r LINE < "$PIPE"
URL="${LINE#XC3_INSTALLER_READY }"

if command -v chromium >/dev/null 2>&1; then
  chromium --app="$URL" --window-size=1240,760
elif command -v google-chrome >/dev/null 2>&1; then
  google-chrome --app="$URL" --window-size=1240,760
elif command -v brave >/dev/null 2>&1; then
  brave --app="$URL" --window-size=1240,760
elif command -v microsoft-edge >/dev/null 2>&1; then
  microsoft-edge --app="$URL" --window-size=1240,760
else
  xdg-open "$URL" >/dev/null 2>&1 &
  wait "$BPID"
fi
EOF
chmod 755 "$APPDIR/AppRun"

# 9. Pack
echo "== Packing $(du -sh "$APPDIR" | cut -f1) into $OUT_IMG"
if [ -x "$APPTOOL" ]; then
  ARCH=x86_64 APPIMAGE_EXTRACT_AND_RUN=1 "$APPTOOL" --no-appstream --runtime-file "$RUNTIME" "$APPDIR" "$OUT_IMG"
else
  [ -f "$RUNTIME" ] || { echo "ERROR: no appimagetool and no AppImage runtime at $RUNTIME" >&2; exit 1; }
  SQ="$ROOT/build/xc3.squashfs"; rm -f "$SQ"
  if [ "$COMP" = zstd ]; then CARGS=(-comp zstd -Xcompression-level 19); else CARGS=(-comp gzip); fi
  mksquashfs "$APPDIR" "$SQ" "${CARGS[@]}" -b 1M -all-root -noappend -no-progress -quiet
  cat "$RUNTIME" "$SQ" > "$OUT_IMG.tmp"
  rm -f "$SQ"
  mv "$OUT_IMG.tmp" "$OUT_IMG"
fi
chmod +x "$OUT_IMG"
rm -rf "$APPDIR"
ls -lh "$OUT_IMG"
echo "APPIMAGE_OK: $OUT_IMG"
