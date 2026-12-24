#!/bin/sh
# Curfew v2 DMG packaging.
#
#   scripts/make-dmg.sh [--out DIR] [--no-build]
#
# 1. runs scripts/package-app.sh to build/ad-hoc-sign build/Curfew.app
# 2. stages Curfew.app + an /Applications symlink
# 3. writes build/Curfew-<version>.dmg (UDZO) and build/Curfew-<version>.dmg.sha256
# 4. mounts it read-only and verifies the app bundle + signature inside
#
# The app is ad-hoc signed and NOT notarized: on another Mac the first launch
# needs right-click -> Open (or System Settings -> Privacy & Security -> Open Anyway).
set -eu

REPO=$(cd "$(dirname "$0")/.." && pwd)
cd "$REPO"

VERSION="2.0.1"
OUT="$REPO/build"
DO_BUILD=1

while [ $# -gt 0 ]; do
	case "$1" in
		--out) OUT="${2:?--out needs a directory}"; shift 2 ;;
		--no-build) DO_BUILD=0; shift ;;
		*) echo "usage: $0 [--out DIR] [--no-build]" >&2; exit 64 ;;
	esac
done

APP="$OUT/Curfew.app"
if [ "$DO_BUILD" = "1" ]; then
	sh "$REPO/scripts/package-app.sh" --out "$OUT"
fi
if [ ! -d "$APP" ]; then
	echo "make-dmg: app bundle missing at $APP" >&2
	exit 66
fi

BUILD_NUM=$(/usr/libexec/PlistBuddy -c 'Print :CFBundleVersion' "$APP/Contents/Info.plist")
APP_VER=$(/usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' "$APP/Contents/Info.plist")
if [ "$APP_VER" != "$VERSION" ]; then
	echo "make-dmg: app version $APP_VER != expected $VERSION" >&2
	exit 70
fi

STAGE="$OUT/dmg-stage"
rm -rf "$STAGE"
mkdir -p "$STAGE"
/usr/bin/ditto "$APP" "$STAGE/Curfew.app"
ln -s /Applications "$STAGE/Applications"

DMG="$OUT/Curfew-${VERSION}.dmg"
SHA="$DMG.sha256"
rm -f "$DMG" "$SHA"
/usr/bin/hdiutil create -quiet -ov -volname "Curfew ${VERSION}" -fs HFS+ \
	-srcfolder "$STAGE" -format UDZO "$DMG"
rm -rf "$STAGE"

MP=$(mktemp -d "$OUT/dmg-verify.XXXXXX")
cleanup() {
	/usr/bin/hdiutil detach "$MP" -quiet 2>/dev/null || true
	rmdir "$MP" 2>/dev/null || true
}
trap cleanup EXIT INT TERM
/usr/bin/hdiutil attach -quiet -nobrowse -readonly -mountpoint "$MP" "$DMG"
test -d "$MP/Curfew.app"
test -L "$MP/Applications"
test "$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$MP/Curfew.app/Contents/Info.plist")" = "dev.curfew.app"
test "$(/usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' "$MP/Curfew.app/Contents/Info.plist")" = "$VERSION"
/usr/bin/codesign --verify --deep --strict "$MP/Curfew.app"
/usr/bin/hdiutil detach "$MP" -quiet
rmdir "$MP"
trap - EXIT INT TERM

# Checksum asset: basename form (`<sha256>  Curfew-<version>.dmg`) so
# `shasum -a 256 -c Curfew-<version>.dmg.sha256` works beside the DMG. Both the
# DMG and the `.sha256` asset are published (see scripts/publish-release.sh).
( cd "$OUT" && /usr/bin/shasum -a 256 "Curfew-${VERSION}.dmg" > "Curfew-${VERSION}.dmg.sha256" )
( cd "$OUT" && /usr/bin/shasum -a 256 -c "Curfew-${VERSION}.dmg.sha256" >/dev/null ) || {
	echo "make-dmg: checksum self-check failed for $SHA" >&2
	exit 71
}
echo "make-dmg: built $DMG"
echo "  volume     Curfew ${VERSION}"
echo "  app        dev.curfew.app ${APP_VER} (${BUILD_NUM})"
echo "  size       $(/usr/bin/stat -f '%z' "$DMG") bytes"
/bin/cat "$SHA"
