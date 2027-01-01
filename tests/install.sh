#!/bin/sh
# Installs jane, updates it, and goes back, from a folder with releases: install.sh SHELF OLD NEW
# It needs only what a user has (sh, curl, tar), so it runs on any system. It changes nothing outside a folder of its own.
set -eu
shelf=$(cd "$1" && pwd) old=$2 new=$3
home=$(mktemp -d)
trap 'rm -rf "$home"' EXIT
export HOME="$home" JANE_RELEASES_URL="file://$shelf"
unset JANE_VERSION JANE_BIN
jane=$home/.local/bin/jane

fail() { printf 'FAIL: %s\n' "$*" >&2; exit 1; }
is() { [ "$("$jane" --version)" = "jane $1" ] || fail "$2: it is $("$jane" --version), not $1"; echo "ok: $2"; }
script() { curl -fsSL "$JANE_RELEASES_URL/latest/download/install.sh"; }

script | sh >"$home/out" || fail "the line of the readme"
is "$new" "the latest release, as in the readme"
grep -q "add $home/.local/bin to your PATH" "$home/out" || fail "nothing about the PATH"
script | sh | grep -q "already" || fail "it installed the same again"
script | JANE_VERSION=$old sh >/dev/null
is "$old" "an older release"
"$jane" update >/dev/null
is "$new" "jane update"
"$jane" update "$old" >/dev/null
is "$old" "jane update $old, the way back"
"$jane" --help | grep -q "jane update" || fail "no help"

! "$jane" update 77.7.7 2>"$home/err" || fail "a release that is not there"
grep -q "cannot download" "$home/err" || fail "it did not say why: $(cat "$home/err")"
is "$old" "a release that is not there changes nothing"

cp -R "$shelf" "$home/broken"
for f in "$home/broken/download/v$new"/jane-*.tar.gz; do echo x >>"$f"; done
! script | JANE_RELEASES_URL="file://$home/broken" sh 2>"$home/err" >/dev/null || fail "a broken download went in"
grep -q "nothing was changed" "$home/err" || fail "it did not say why: $(cat "$home/err")"
is "$old" "a broken download changes nothing"

[ "$(ls -A "$home/.local/bin")" = jane ] || fail "more than one file: $(ls -A "$home/.local/bin")"
mkdir -p "$home/else where" "$home/folder/jane"
! script | JANE_BIN="$home/folder" sh >/dev/null 2>"$home/err" || fail "it says that it installed over a folder"
[ -z "$(ls -A "$home/folder/jane")" ] || fail "it left something in that folder"
script | JANE_BIN="$home/else where" sh >/dev/null
[ "$("$home/else where/jane" --version)" = "jane $new" ] || fail "another folder"
echo "ok: one file, and another folder"
