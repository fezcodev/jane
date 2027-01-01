#!/bin/sh
# Installs jane, or changes its version: one file in ~/.local/bin, checked against its SHA-256.
#
#   curl -fsSL https://github.com/fezcodev/jane/releases/latest/download/install.sh | sh
#
# JANE_VERSION=0.1.0    that version and not the latest; also the way back to an older one
# JANE_BIN=DIR          another folder
#
# `jane update [VERSION]` runs this same script. To remove jane, delete the file.
# The work is in functions, so that half a download does nothing.
set -eu

die() {
  printf 'jane install: %s\n' "$*" >&2
  exit 1
}

fetch() { curl -fsSL --retry 3 --connect-timeout 20 -A jane -o "$2" "$1"; }

sha256() { if command -v sha256sum >/dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d' ' -f1; }

# The name of the build for this machine.
build() {
  case "$(uname -s) $(uname -m)" in
    "Linux x86_64" | "Linux amd64") echo linux-x86_64 ;;
    "Linux aarch64" | "Linux arm64") echo linux-arm64 ;;
    "Darwin arm64") echo macos-arm64 ;;
    # A shell under Rosetta says x86_64 on Apple Silicon.
    "Darwin x86_64") [ "$(sysctl -n hw.optional.arm64 2>/dev/null)" = 1 ] && echo macos-arm64 ;;
  esac
}

main() {
  releases=${JANE_RELEASES_URL:-https://github.com/fezcodev/jane/releases}
  bin=${JANE_BIN:-$HOME/.local/bin}
  version=${JANE_VERSION:-}
  version=${version#v}
  command -v curl >/dev/null || die "curl is missing"
  build=$(build) || true
  [ -n "$build" ] || die "there is no build for $(uname -s) on $(uname -m); it runs on Linux (x86_64, arm64) and on Macs with Apple Silicon"

  tmp=$(mktemp -d)
  new=
  trap 'rm -rf "$tmp"; [ -z "$new" ] || rm -f "$new"' EXIT
  if [ -n "$version" ]; then
    from=$releases/download/v$version
  else
    fetch "$releases/latest/download/latest.json" "$tmp/latest.json" || die "cannot read the latest release from $releases"
    version=$(sed -n 's/.*"version": *"\([0-9A-Za-z.+-]*\)".*/\1/p' "$tmp/latest.json" | head -n 1)
    [ -n "$version" ] || die "the latest release does not say its version"
    from=$releases/download/v$version
  fi
  if [ -x "$bin/jane" ] && [ "$("$bin/jane" --version 2>/dev/null)" = "jane $version" ]; then
    printf 'jane install: jane %s is in %s already\n' "$version" "$bin"
    return
  fi

  file=jane-$build.tar.gz
  printf 'jane install: downloading jane %s for %s\n' "$version" "$build"
  fetch "$from/SHA256SUMS" "$tmp/SHA256SUMS" || die "there is no release $version at $releases"
  fetch "$from/$file" "$tmp/$file" || die "release $version has no $file"
  want=$(awk -v f="$file" '$2 == f { print $1 }' "$tmp/SHA256SUMS")
  [ -n "$want" ] && [ "$(sha256 "$tmp/$file")" = "$want" ] || die "$file is not the file that release $version names; nothing was changed"
  tar -xzf "$tmp/$file" -C "$tmp" jane

  # The new file takes the name of the old one at once, so a jane that runs keeps its own.
  mkdir -p "$bin"
  [ ! -d "$bin/jane" ] || die "$bin/jane is a folder; nothing was changed"
  new=$(mktemp "$bin/.jane.XXXXXX") || die "cannot write to $bin"
  cat "$tmp/jane" >"$new"
  chmod 755 "$new"
  said=$("$new" --version 2>&1) || die "jane $version does not run on this machine; nothing was changed: $said"
  [ "$said" = "jane $version" ] || die "the program says \"$said\" and not \"jane $version\"; nothing was changed"
  mv -f "$new" "$bin/jane"
  new=

  printf 'jane install: jane %s is in %s\n' "$version" "$bin"
  case ":$PATH:" in
    *":$bin:"*) ;;
    *) printf 'jane install: add %s to your PATH\n' "$bin" ;;
  esac
  printf 'jane install: a jane that is open stays the old one until you leave it and open it again\n'
}

main "$@"
