#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p dist
out=$(mktemp -d "$PWD/dist/agent.XXXXXX")
echo "$out"
export CLANG_MODULE_CACHE_PATH="$out/cache"
app="$out/image/StageWatch Agent.app"
bin="$app/Contents/MacOS"
mkdir -p "$bin" "$app/Contents/Resources" "$out/Agent.iconset"
swiftc -enable-bare-slash-regex -D AGENT_TEST macos/ShowWake.swift macos/agent/{SystemMonitor,Monitor,Pairing,Enrollment,Test}.swift -o "$out/check"
"$out/check" --loopback
swiftc -enable-bare-slash-regex -D AGENT_TEST macos/ShowWake.swift macos/agent/{SystemMonitor,Monitor,Pairing,Enrollment,Loopback}.swift -o "$out/loopback"
python -m bench.agent "$out/loopback"
swiftc macos/Icon.swift -o "$out/icon"
"$out/icon" "$out/Agent.iconset"
iconutil -c icns "$out/Agent.iconset" -o "$app/Contents/Resources/Agent.icns"
for arch in arm64 x86_64; do
  swiftc -enable-bare-slash-regex -O -target "$arch-apple-macos13.0" macos/ShowWake.swift macos/agent/{SystemMonitor,Monitor,Pairing,Enrollment,Agent}.swift -o "$out/$arch"
done
lipo -create "$out/arm64" "$out/x86_64" -output "$bin/StageWatchAgent"
cat > "$app/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict>
<key>CFBundleName</key><string>StageWatch Agent</string>
<key>CFBundleIdentifier</key><string>de.stagewatch.lightagent</string>
<key>CFBundleExecutable</key><string>StageWatchAgent</string>
<key>CFBundleIconFile</key><string>Agent</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>0.7.0</string>
<key>CFBundleVersion</key><string>7</string>
<key>LSMinimumSystemVersion</key><string>13.0</string>
<key>NSLocalNetworkUsageDescription</key><string>Sendet Mac-Auslastung, App-, USB- und MA-Diagnosedaten an den angegebenen StageWatch-Mac.</string>
</dict></plist>
PLIST
plutil -lint "$app/Contents/Info.plist"
codesign --force --sign - "$app"
codesign --verify --strict --deep "$app"
ln -s /Applications "$out/image/Applications"
hdiutil create -quiet -volname 'StageWatch Agent' -srcfolder "$out/image" -format UDZO "$out/StageWatch-Agent.dmg"
hdiutil verify "$out/StageWatch-Agent.dmg"
