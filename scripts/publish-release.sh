#!/bin/sh
# Curfew release publisher: DMG + `.sha256` asset on BOTH remotes.
#
#   scripts/publish-release.sh <version> [--tag v<version>] [--notes-file FILE]
#                              [--skip-gitea] [--skip-github] [--clobber-assets]
#
# Uploads build/Curfew-<version>.dmg and build/Curfew-<version>.dmg.sha256 to:
#   - GitHub (`adelvillar1/curfew`, public) via `gh release` — the only source
#     the app's in-app updater reads;
#   - Gitea (`synapticmomentum/curfew`, private) via its REST API using the
#     git-credential helper (for manual users; the app never queries Gitea).
# Verifies each remote by downloading both assets and comparing SHA-256.
# No token is printed; the Gitea auth header is written to a 0600 temp file and
# passed with `curl -H @file`.
set -eu

REPO=$(cd "$(dirname "$0")/.." && pwd)
cd "$REPO"

VERSION=""
TAG=""
NOTES=""
DO_GH=1
DO_GITEA=1

while [ $# -gt 0 ]; do
	case "$1" in
		--tag) TAG="${2:?--tag needs a value}"; shift 2 ;;
		--notes-file) NOTES="${2:?--notes-file needs a file}"; shift 2 ;;
		--skip-gitea) DO_GITEA=0; shift ;;
		--skip-github) DO_GH=0; shift ;;
		--clobber-assets) shift ;;
		*) if [ -z "$VERSION" ]; then VERSION="$1"; shift; else echo "usage: $0 <version> [--tag TAG] [--notes-file FILE] [--skip-gitea] [--skip-github]" >&2; exit 64; fi ;;
	esac
done
if [ -z "$VERSION" ]; then
	echo "usage: $0 <version> [--tag TAG] [--notes-file FILE] [--skip-gitea] [--skip-github]" >&2
	exit 64
fi
if [ -z "$TAG" ]; then TAG="v$VERSION"; fi

DMG="$REPO/build/Curfew-${VERSION}.dmg"
SHA="$REPO/build/Curfew-${VERSION}.dmg.sha256"
if [ ! -f "$DMG" ] || [ ! -f "$SHA" ]; then
	echo "publish-release: missing $DMG or $SHA (run scripts/make-dmg.sh first)" >&2
	exit 66
fi
EXPECT=$(/usr/bin/shasum -a 256 "$DMG" | /usr/bin/awk '{print $1}')
ASSET_SHA=$(/usr/bin/awk '{print $1}' "$SHA")
if [ "$EXPECT" != "$ASSET_SHA" ]; then
	echo "publish-release: $SHA does not match the DMG hash" >&2
	exit 70
fi
echo "publish-release: $TAG · Curfew-${VERSION}.dmg sha256 $EXPECT"

GH_REPO="adelvillar1/curfew"
GITEA_HOST="gitea-gitea.opsh.io"
GITEA_REPO="synapticmomentum/curfew"

if [ "$DO_GH" = "1" ]; then
	if gh release view "$TAG" --repo "$GH_REPO" >/dev/null 2>&1; then
		gh release upload "$TAG" "$DMG" "$SHA" --repo "$GH_REPO" --clobber
	else
		if [ -n "$NOTES" ]; then
			gh release create "$TAG" "$DMG" "$SHA" --repo "$GH_REPO" --verify-tag --title "Curfew ${VERSION}" --notes-file "$NOTES"
		else
			gh release create "$TAG" "$DMG" "$SHA" --repo "$GH_REPO" --verify-tag --title "Curfew ${VERSION}" --notes "Curfew ${VERSION}"
		fi
	fi
	echo "publish-release: GitHub $TAG uploaded (DMG + .sha256)"
fi

gitea_curl() {
	# $1 = method, $2 = path, rest = extra curl args; auth header via stdin
	printf 'protocol=https\nhost=%s\n\n' "$GITEA_HOST" | git credential fill > "$TMPDIR_GC"
	python3 - "$TMPDIR_GC" <<'PY' > "$TMPDIR_AUTH"
import base64, sys
lines = dict(l.split("=", 1) for l in open(sys.argv[1]).read().splitlines() if "=" in l)
u, p = lines.get("username", ""), lines.get("password", "")
sys.stdout.write("Authorization: Basic " + base64.b64encode((u + ":" + p).encode()).decode() + "\n")
PY
	METHOD="$1"; APATH="$2"; shift 2
	curl -sS -X "$METHOD" -H @"$TMPDIR_AUTH" -H "User-Agent: curfew-release-script/1.0" -H "Accept: application/json" "$@" "https://${GITEA_HOST}${APATH}"
}

if [ "$DO_GITEA" = "1" ]; then
	TMPDIR_GC=$(mktemp)
	TMPDIR_AUTH=$(mktemp)
	trap 'rm -f "$TMPDIR_GC" "$TMPDIR_AUTH"' EXIT
	REL_JSON=$(gitea_curl GET "/api/v1/repos/${GITEA_REPO}/releases/tags/${TAG}")
	REL_ID=$(printf '%s' "$REL_JSON" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('id',''))")
	if [ -z "$REL_ID" ]; then
		if [ -n "$NOTES" ]; then BODY=$(cat "$NOTES"); else BODY="Curfew ${VERSION}"; fi
		REL_JSON=$(python3 -c "import json,sys; print(json.dumps({'tag_name':sys.argv[1],'name':'Curfew '+sys.argv[2],'body':open(sys.argv[3]).read() if len(sys.argv)>3 and sys.argv[3] else sys.argv[4]}))" "$TAG" "$VERSION" "${NOTES:-}" "Curfew ${VERSION}" | gitea_curl POST "/api/v1/repos/${GITEA_REPO}/releases" -H "Content-Type: application/json" --data-binary @-)
		REL_ID=$(printf '%s' "$REL_JSON" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('id',''))")
	fi
	if [ -z "$REL_ID" ]; then echo "publish-release: could not create/find the Gitea release for $TAG" >&2; exit 70; fi
	# replace existing assets of the same name, then upload both
	for NAME in "Curfew-${VERSION}.dmg" "Curfew-${VERSION}.dmg.sha256"; do
		EXISTING_ID=$(printf '%s' "$REL_JSON" | python3 -c "import json,sys; d=json.load(sys.stdin); print(next((str(a['id']) for a in d.get('assets',[]) if a.get('name')==sys.argv[1]),''))" "$NAME")
		if [ -n "$EXISTING_ID" ]; then
			gitea_curl DELETE "/api/v1/repos/${GITEA_REPO}/releases/${REL_ID}/assets/${EXISTING_ID}" >/dev/null
		fi
		ASSET_FILE="$REPO/build/$NAME"
		gitea_curl POST "/api/v1/repos/${GITEA_REPO}/releases/${REL_ID}/assets?name=${NAME}" -F "attachment=@${ASSET_FILE}" >/dev/null
	done
	echo "publish-release: Gitea $TAG uploaded (release id ${REL_ID}, DMG + .sha256)"
fi

# ---- verify by downloading both assets from both remotes ----
VERIFY_DIR=$(mktemp -d)
cleanup_verify() { rm -rf "$VERIFY_DIR"; }
trap cleanup_verify EXIT INT TERM

if [ "$DO_GH" = "1" ]; then
	gh release download "$TAG" --repo "$GH_REPO" --pattern "Curfew-${VERSION}.dmg*" --dir "$VERIFY_DIR/gh" --clobber
	GOT=$(/usr/bin/shasum -a 256 "$VERIFY_DIR/gh/Curfew-${VERSION}.dmg" | /usr/bin/awk '{print $1}')
	test "$GOT" = "$EXPECT" || { echo "publish-release: GitHub asset sha mismatch ($GOT)" >&2; exit 71; }
	got_sha=$(/usr/bin/awk '{print $1}' "$VERIFY_DIR/gh/Curfew-${VERSION}.dmg.sha256")
	test "$got_sha" = "$EXPECT" || { echo "publish-release: GitHub .sha256 asset mismatch" >&2; exit 71; }
	echo "publish-release: GitHub verified (DMG sha256 + .sha256 asset match)"
fi

if [ "$DO_GITEA" = "1" ]; then
	TMPDIR_GC=$(mktemp)
	TMPDIR_AUTH=$(mktemp)
	printf 'protocol=https\nhost=%s\n\n' "$GITEA_HOST" | git credential fill > "$TMPDIR_GC"
	python3 - "$TMPDIR_GC" <<'PY' > "$TMPDIR_AUTH"
import base64, sys
lines = dict(l.split("=", 1) for l in open(sys.argv[1]).read().splitlines() if "=" in l)
u, p = lines.get("username", ""), lines.get("password", "")
sys.stdout.write("Authorization: Basic " + base64.b64encode((u + ":" + p).encode()).decode() + "\n")
PY
	mkdir -p "$VERIFY_DIR/gitea"
	for NAME in "Curfew-${VERSION}.dmg" "Curfew-${VERSION}.dmg.sha256"; do
		curl -sS -L -H @"$TMPDIR_AUTH" -H "User-Agent: curfew-release-script/1.0" \
			-o "$VERIFY_DIR/gitea/$NAME" \
			"https://${GITEA_HOST}/synapticmomentum/curfew/releases/download/${TAG}/${NAME}"
	done
	rm -f "$TMPDIR_GC" "$TMPDIR_AUTH"
	GOT=$(/usr/bin/shasum -a 256 "$VERIFY_DIR/gitea/Curfew-${VERSION}.dmg" | /usr/bin/awk '{print $1}')
	test "$GOT" = "$EXPECT" || { echo "publish-release: Gitea asset sha mismatch ($GOT)" >&2; exit 71; }
	got_sha=$(/usr/bin/awk '{print $1}' "$VERIFY_DIR/gitea/Curfew-${VERSION}.dmg.sha256")
	test "$got_sha" = "$EXPECT" || { echo "publish-release: Gitea .sha256 asset mismatch" >&2; exit 71; }
	echo "publish-release: Gitea verified (DMG sha256 + .sha256 asset match)"
fi
