#!/bin/sh
# Curfew v2 app bundle packaging (C8, M5b2a).
#
#   scripts/package-app.sh [--out DIR] [--install] [--force] [--no-build]
#
# 1. builds the app entry `curfew.app.main` with Blood into build/curfew-ui
# 2. assembles <out>/Curfew.app:
#      Contents/MacOS/Curfew            (the built binary)
#      Contents/Resources/Curfew.icns   (scripts/Curfew.icns)
#      Contents/Info.plist              (scripts/Info.plist: dev.curfew.app, 2.0.0, 14.0)
# 3. ad-hoc codesign (`codesign --force --deep --sign -`) and strict verify
# 4. `--install` copies the bundle to ~/Applications/Curfew.app. It refuses to
#    replace a bundle whose CFBundleIdentifier is not `dev.curfew.app`: the v1
#    menubar app (`dev.curfew.menubar`) was backed up to
#    ~/Applications/Curfew-legacy-0.2.1.app and must never be overwritten (KI-1).
#    An existing v2 bundle is moved aside to <out>/Curfew-prev.app instead of
#    being deleted.
#
# No root, no network, no notarization. Prints the binary and icon sha256.
set -eu

REPO=$(cd "$(dirname "$0")/.." && pwd)
cd "$REPO"

BUNDLE_ID="dev.curfew.app"
LEGACY_ID="dev.curfew.menubar"
VERSION="2.0.0"
OUT="$REPO/build"
DO_BUILD=1
DO_INSTALL=0
FORCE=0

while [ $# -gt 0 ]; do
	case "$1" in
		--out) OUT="${2:?--out needs a directory}"; shift 2 ;;
		--install) DO_INSTALL=1; shift ;;
		--force) FORCE=1; shift ;;
		--no-build) DO_BUILD=0; shift ;;
		*) echo "usage: $0 [--out DIR] [--install] [--force] [--no-build]" >&2; exit 64 ;;
	esac
done

BLOOD="$HOME/.blood/bin/blood"
if [ ! -x "$BLOOD" ]; then
	BLOOD=$(command -v blood || true)
fi
if [ -z "$BLOOD" ] || [ ! -x "$BLOOD" ]; then
	echo "package-app: blood not found (looked in ~/.blood/bin and PATH)" >&2
	exit 69
fi

mkdir -p "$OUT"
BIN="$OUT/curfew-ui"
if [ "$DO_BUILD" = "1" ]; then
	"$BLOOD" build curfew.app.main -o "$BIN"
fi
if [ ! -x "$BIN" ]; then
	echo "package-app: app binary missing at $BIN (run without --no-build)" >&2
	exit 66
fi

BUILD_NUM=$(git -C "$REPO" rev-parse --short HEAD 2>/dev/null || echo "$VERSION")
APP="$OUT/Curfew.app"
if [ -d "$APP" ]; then
	# only ever replace a bundle this script made: dev.curfew.app
	OLD_ID=$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$APP/Contents/Info.plist" 2>/dev/null || echo "")
	if [ "$OLD_ID" != "$BUNDLE_ID" ]; then
		echo "package-app: $APP has bundle id '$OLD_ID' (not $BUNDLE_ID) — refusing to replace it" >&2
		exit 73
	fi
	PREV="$OUT/Curfew-prev.app"
	if [ -d "$PREV" ]; then
		/bin/rm -rf "$PREV"
	fi
	/bin/mv "$APP" "$PREV"
	echo "package-app: previous bundle moved to $PREV"
fi

mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
/bin/cp "$BIN" "$APP/Contents/MacOS/Curfew"
/bin/chmod 755 "$APP/Contents/MacOS/Curfew"
/bin/cp "$REPO/scripts/Curfew.icns" "$APP/Contents/Resources/Curfew.icns"
/usr/bin/sed -e "s/@VERSION@/$VERSION/" -e "s/@BUILD@/$BUILD_NUM/" \
	"$REPO/scripts/Info.plist" > "$APP/Contents/Info.plist"
/usr/bin/plutil -lint "$APP/Contents/Info.plist"

/usr/bin/codesign --force --deep --sign - "$APP"
/usr/bin/codesign --verify --deep --strict --verbose=2 "$APP"

ID=$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$APP/Contents/Info.plist")
if [ "$ID" != "$BUNDLE_ID" ]; then
	echo "package-app: bundle id is '$ID', expected $BUNDLE_ID" >&2
	exit 70
fi

echo "package-app: built $APP"
echo "  bundle id  $ID"
echo "  version    $VERSION ($BUILD_NUM)"
echo "  binary     $APP/Contents/MacOS/Curfew"
/usr/bin/shasum -a 256 "$APP/Contents/MacOS/Curfew"
/usr/bin/shasum -a 256 "$APP/Contents/Resources/Curfew.icns"

if [ "$DO_INSTALL" = "1" ]; then
	DEST="$HOME/Applications/Curfew.app"
	if [ -e "$DEST" ]; then
		DEST_ID=$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$DEST/Contents/Info.plist" 2>/dev/null || echo "")
		if [ "$DEST_ID" = "$LEGACY_ID" ]; then
			echo "package-app: $DEST is the legacy v1 menubar app ($LEGACY_ID); it was backed up to ~/Applications/Curfew-legacy-0.2.1.app and is never replaced (KI-1)" >&2
			exit 73
		fi
		if [ "$DEST_ID" != "$BUNDLE_ID" ] && [ "$FORCE" != "1" ]; then
			echo "package-app: $DEST holds another app ('$DEST_ID'); pass --force to replace it" >&2
			exit 73
		fi
		/bin/rm -rf "$DEST"
	fi
	/bin/cp -R "$APP" "$DEST"
	/usr/bin/codesign --verify --deep --strict "$DEST"
	/usr/bin/shasum -a 256 "$DEST/Contents/MacOS/Curfew"
	echo "package-app: installed $DEST"
fi
