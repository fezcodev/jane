#!/usr/bin/env bash
# Moves jane to another Blood and proves that nothing broke. docs/moving-blood.md says what to look at.
#   tools/move-blood.sh [VERSION]    the newest release, or that one
# It changes tools/pins.sh, package.blood, package.lock and what Blood's own rewrites change. It commits nothing.
# The results of every step go to out/move-blood/.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
. tools/env.sh
export JANE_TOOLS GHOSTTY_VT_VERSION PYTHONDONTWRITEBYTECODE=1
releases=https://github.com/anomalyco/blood/releases
old=$BLOOD_VERSION
new="${1:-}"
new="${new#v}"
[ -n "$new" ] || new="$(curl -fsSLI -o /dev/null -w '%{url_effective}' "$releases/latest" | sed 's/.*\/v//')"
[ "$new" != "$old" ] || { echo "jane is on Blood $old already"; exit 0; }
[ -z "$(git status --porcelain)" ] || { echo "commit your changes first, so that the move can be told from them" >&2; exit 1; }

out="$PWD/out/move-blood"
rm -rf "$out"
mkdir -p "$out"
failed=()
# step NAME COMMAND...: runs it with its output in a file, and goes on when it fails.
step() {
  local name="$1"
  shift
  printf '%-28s' "$name"
  if "$@" >"$out/$name.txt" 2>&1; then echo ok; else echo "FAILED, see out/move-blood/$name.txt"; failed+=("$name"); fi
}

echo "From Blood $old to $new"
./dev build >"$out/before.txt" 2>&1 || { cat "$out/before.txt" >&2; echo "jane does not build before the move" >&2; exit 1; }
cp jane "$out/jane-before"

# The checksums that Blood publishes for this release.
curl -fsSL -o "$out/sums" "$releases/download/v$new/SHA256SUMS.txt"
sed -i.old "s/^BLOOD_VERSION=.*/BLOOD_VERSION=$new/" tools/pins.sh
for host in linux-x86_64 linux-arm64 macos-arm64; do
  sum="$(awk -v f="blood-$new-$host.tar.gz" '{ sub(/^\*/, "", $2) } $2 == f { print $1 }' "$out/sums")"
  [ ${#sum} = 64 ] || { echo "Blood $new has no checksum for $host" >&2; mv tools/pins.sh.old tools/pins.sh; exit 1; }
  sed -i.old "s/blood_host=$host blood_sha=[0-9a-f]*/blood_host=$host blood_sha=$sum/" tools/pins.sh
done
rm tools/pins.sh.old

# What the makers say about every release on the way.
step notes sh -c "for v in \$(git ls-remote --tags https://github.com/anomalyco/blood | sed -n 's|.*refs/tags/v\([0-9.]*\)\$|\1|p' | sort -V | awk -v a=$old -v b=$new '\$0 == a { on = 1; next } on; \$0 == b { exit }'); do echo \"# \$v\"; curl -fsSL $releases/download/v\$v/UPGRADE.md; done"

# A new shell environment, now with the new version.
tools/setup.sh
unset BLOOD_CC
. tools/env.sh
step packages blood pkg update
step rewrite blood rewrite --to "$new" --from "$old" --apply --allow-dirty
sed -i.old "s/^    toolchain: .*/    toolchain: \"$new\"/" package.blood
rm package.blood.old

step check ./dev check
step unit ./dev unit
step build ./dev build
step e2e ./dev e2e
step fuzz ./dev fuzz 120
[ "$(uname -s)" != Linux ] || step asan ./dev asan 60
step release ./dev release "$out/release"
[ "$(uname -s)" != Linux ] || step bench ./dev bench "$out/jane-before" ./jane

echo
ls -l "$out/jane-before" jane | awk '{ print $5, $NF }'
[ ! -f "$out/bench.txt" ] || cat "$out/bench.txt"
git --no-pager diff --stat
if [ ${#failed[@]} -gt 0 ]; then echo "Not done: ${failed[*]}"; exit 1; fi
echo "All green here. Read out/move-blood/notes.txt, then let the checks on GitHub try the other systems."
