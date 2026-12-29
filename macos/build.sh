#!/bin/bash
# Build inside a new directory. Neither source data nor an existing app is modified.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ "$(uname -m)" == arm64 && "$(uname -s)" == Darwin ]] || { echo "Apple Silicon erforderlich"; exit 1; }
[[ -f frontend/dist/index.html ]] || { echo "Zuerst im Frontend npm ci und npm run build ausführen"; exit 1; }
mkdir -p dist
dest=$(mktemp -d "$PWD/dist/macos.XXXXXX")
echo "Ausgabe $dest"
exec > "$dest/Build.log" 2>&1
export MACOSX_DEPLOYMENT_TARGET=13.0
export PYINSTALLER_CONFIG_DIR="$dest/.cache"
export CLANG_MODULE_CACHE_PATH="$dest/.modules"
version=$(python -c 'from backend.main import app; print(app.version)')
echo "StageWatch $version / $(sw_vers -productVersion) arm64 / $(python -V)"
identity=${STAGEWATCH_SIGN_IDENTITY:--}
sign=(--force --sign "$identity")
if [[ "$identity" != - ]]; then
  sign+=(--options runtime --timestamp)
fi
mkdir "$dest/StageWatch.iconset"
swiftc -target arm64-apple-macos13.0 macos/Icon.swift -o "$dest/icon"
"$dest/icon" "$dest/StageWatch.iconset"
iconutil -c icns "$dest/StageWatch.iconset"
python -m PyInstaller --icon "$dest/StageWatch.icns" --clean --windowed --onedir --name StageWatch --target-arch arm64 \
  --osx-bundle-identifier de.wiwaltill.StageWatch --codesign-identity "${STAGEWATCH_SIGN_IDENTITY:-}" \
  --distpath "$dest" --specpath "$dest" --workpath "$dest/work" --paths "$PWD" \
  --add-data "$PWD/frontend/dist:frontend/dist" --collect-submodules backend \
  --collect-all pysnmp --collect-submodules uvicorn macos/server.py
app="$dest/StageWatch.app"
bin="$app/Contents/MacOS"
mv "$bin/StageWatch" "$bin/StageWatchServer"
swiftc -O -target arm64-apple-macos13.0 macos/{ShowWake,Launcher,DesktopWindows,Status,Menu,Alarm,Preferences}.swift -o "$bin/StageWatch"
swiftc -O -target arm64-apple-macos13.0 backend/StageWatchMTC.swift -o "$bin/StageWatchMTC"
swiftc -enable-bare-slash-regex -O -target arm64-apple-macos13.0 macos/agent/{SystemMonitor,Bridge}.swift -o "$bin/StageWatchSysmon"
python - "$app/Contents/Info.plist" "$version" <<'PY'
import os, plistlib, re, sys
from pathlib import Path
path, version = Path(sys.argv[1]), sys.argv[2]
info = plistlib.loads(path.read_bytes())
info.update(LSUIElement=False, NSPrincipalClass="NSApplication", NSRequiresAquaSystemAppearance=False, NSAppTransportSecurity={"NSAllowsLocalNetworking":True}, LSMinimumSystemVersion="13.0", NSHighResolutionCapable=True,
            CFBundleShortVersionString=re.match(r"\d+\.\d+\.\d+", version)[0],
            CFBundleVersion=os.getenv("GITHUB_RUN_NUMBER", "1"), StageWatchVersion=version,
            NSBonjourServices=["_http._tcp", "_https._tcp", "_blackmagic._tcp", "_shure._tcp"],
            NSLocalNetworkUsageDescription="StageWatch benötigt Zugriff auf das lokale Techniknetz für die konfigurierten Leseprüfungen und das Dashboard auf dem iPad.")
path.write_bytes(plistlib.dumps(info))
PY
cp docs/BENUTZERANLEITUNG.md "$app/Contents/Resources/Benutzerhandbuch.txt"
test -s "$app/Contents/Resources/frontend/dist/index.html"
test -s "$app/Contents/Resources/StageWatch.icns"
lipo "$bin/StageWatch" -verify_arch arm64
swiftc -target arm64-apple-macos13.0 macos/ShowWake.swift macos/Status.swift macos/Alarm.swift bench/StatusTest.swift -o "$dest/StatusTest"
mkdir -p "$dest/native"
"$dest/StatusTest" "$dest/native/AppKit-Menueleiste.png"
codesign "${sign[@]}" "$bin/StageWatchServer"
codesign "${sign[@]}" "$bin/StageWatchMTC"
codesign "${sign[@]}" "$bin/StageWatchSysmon"
codesign "${sign[@]}" "$app"
codesign --verify --deep --strict --verbose=2 "$app"
"$bin/StageWatchMTC" --selftest
"$bin/StageWatchServer" --snmp-selftest
python macos/smoke.py "$bin/StageWatchServer"
python -m bench.upgrade "$bin/StageWatchServer"
python -m bench.native "$bin/StageWatchServer" --out "$dest/native"
notes="$dest/Release-Notes.md"
echo "# StageWatch $version für Apple Silicon ab macOS 13" > "$notes"
if [[ "$identity" == - ]]; then
  echo "Lokaler Testbuild, ad hoc signiert. Keine Apple-Notarisierung." >> "$notes"
elif [[ -z "${STAGEWATCH_NOTARY_PROFILE:-}" ]]; then
  echo "Signiert, keine Apple-Notarisierung." >> "$notes"
else
  ditto -c -k --keepParent "$app" "$dest/notary.zip"
  xcrun notarytool submit "$dest/notary.zip" --keychain-profile "$STAGEWATCH_NOTARY_PROFILE" --wait
  xcrun stapler staple "$app"
  echo "Signiert und durch Apple notarisiert." >> "$notes"
fi
echo >> "$notes"
cat docs/INSTALLATION_MACOS.md CHANGELOG.md >> "$notes"
ditto -c -k --keepParent "$app" "$dest/StageWatch-macOS-arm64.zip"
mkdir "$dest/image"
ditto "$app" "$dest/image/StageWatch.app"
ln -s /Applications "$dest/image/Programme"
cp "$dest/StageWatch.icns" "$dest/image/.VolumeIcon.icns"
cd "$dest"
image=StageWatch-macOS-arm64.dmg
# Setting the folder flag before hdiutil create loses it on the new root.
hdiutil create -quiet -volname StageWatch -srcfolder image -format UDRW -fs HFS+ writable.dmg
mount="$PWD/stagewatch-volume"
mkdir "$mount"
hdiutil attach -quiet -nobrowse -mountpoint "$mount" writable.dmg
trap 'hdiutil detach -quiet "$mount"' EXIT
xcrun SetFile -a C "$mount"
hdiutil detach -quiet "$mount"
trap - EXIT
hdiutil convert -quiet writable.dmg -format UDZO -o "$image"
if [[ "$identity" != - ]]; then
  codesign --force --timestamp --sign "$identity" "$image"
  if [[ -n "${STAGEWATCH_NOTARY_PROFILE:-}" ]]; then
    xcrun notarytool submit "$image" --keychain-profile "$STAGEWATCH_NOTARY_PROFILE" --wait
    xcrun stapler staple "$image"
  fi
fi
hdiutil verify "$image"
hdiutil attach -quiet -readonly -nobrowse -mountpoint "$mount" "$image"
trap 'hdiutil detach -quiet "$mount"' EXIT
test -s "$mount/.VolumeIcon.icns"
test -L "$mount/Programme"
xcrun GetFileInfo -a "$mount" | grep -q C
codesign --verify --deep --strict "$mount/StageWatch.app"
hdiutil detach -quiet "$mount"
trap - EXIT
shasum -a 256 "$image" StageWatch-macOS-arm64.zip > SHA256SUMS
shasum -a 256 -c SHA256SUMS
echo "Build geprüft in $dest"
