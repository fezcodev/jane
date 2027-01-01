#!/usr/bin/env bash
# Downloads the pinned tools into $JANE_TOOLS and checks each against its SHA-256. Installs nothing else.
# What is there already is kept, so this costs nothing the second time.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
. "$here/tools/env.sh"

mkdir -p "$JANE_TOOLS"
tmp="$(mktemp -d "$JANE_TOOLS/.new.XXXXXX")"
trap 'chmod -R u+w "$tmp"; rm -rf "$tmp"' EXIT

sha() { if command -v sha256sum >/dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d' ' -f1; }

# get URL SHA: downloads into $tmp and prints the path. Ends the script when the checksum is another one.
get() {
  local file="$tmp/${1##*/}"
  echo "fetching ${1##*/}" >&2
  curl -fsSL --retry 5 --retry-all-errors --connect-timeout 20 -o "$file" "$1"
  [ "$(sha "$file")" = "$2" ] || { echo "wrong checksum: $1" >&2; exit 1; }
  echo "$file"
}

# A tool appears under its final name only when it is complete.
if [ ! -d "$JANE_TOOLS/blood-$BLOOD_VERSION" ]; then
  file="$(get "$blood_url/blood-$BLOOD_VERSION-$blood_host.tar.gz" $blood_sha)"
  mkdir "$tmp/blood"
  tar -xzf "$file" -C "$tmp/blood"
  mv "$tmp/blood" "$JANE_TOOLS/blood-$BLOOD_VERSION"
fi

if [ ! -d "$JANE_TOOLS/hc-$HC_VERSION" ]; then
  file="$(get "$hc_url/herdr-core-$hc_host.tar.gz" $hc_sha)"
  mkdir "$tmp/hc"
  tar -xzf "$file" -C "$tmp/hc"
  mv "$tmp/hc" "$JANE_TOOLS/hc-$HC_VERSION"
fi

# On a Mac, Apple's own Clang does the job: LLVM publishes no build of this version for it.
if [ "$(uname -s)" = Linux ] && [ ! -d "$JANE_TOOLS/clang-$LLVM_VERSION" ]; then
  file="$(get "$llvm_url/LLVM-$LLVM_VERSION-$llvm_host.tar.zst" $llvm_sha)"
  mkdir "$tmp/clang"
  # The whole of LLVM takes 10 GB; Blood needs the compiler, the linker and the profile tool.
  zstd -dc --long=30 "$file" | tar -xf - -C "$tmp/clang" --strip-components=1 --wildcards \
    '*/bin/clang' '*/bin/clang-[0-9]*' '*/bin/lld' '*/bin/ld.lld' '*/bin/llvm-profdata' '*/lib/clang/*'
  rm "$file"
  mv "$tmp/clang" "$JANE_TOOLS/clang-$LLVM_VERSION"
fi

# Ghostty's terminal library: one static library for jane, and a shared one for the tests.
if [ ! -d "$JANE_TOOLS/ghostty-vt-$GHOSTTY_VT_VERSION" ]; then
  mkdir -p "$tmp/vt/lib"
  if [ "$(uname -s)" = Darwin ]; then
    file="$(get "$vt_url/ghostty-vt-$GHOSTTY_VT_VERSION.xcframework.zip" $vt_apple_sha)"
    unzip -q "$file" -d "$tmp"
    cp "$tmp"/ghostty-vt.xcframework/macos-*/libghostty-vt.a "$tmp/vt/lib/"
    clang -arch arm64 -dynamiclib -Wl,-all_load "$tmp/vt/lib/libghostty-vt.a" -o "$tmp/vt/lib/libghostty-vt.dylib"
  else
    zig="$(get "$zig_url/zig-$zig_host-$ZIG_VERSION.tar.xz" $zig_sha)"
    source="$(get "$vt_url/libghostty-vt-$GHOSTTY_VT_VERSION.tar.gz" $vt_source_sha)"
    deps="$(get "$vt_url/libghostty-vt-$GHOSTTY_VT_VERSION-deps.tar.gz" $vt_deps_sha)"
    tar -xJf "$zig" -C "$tmp"
    tar -xzf "$source" -C "$tmp"
    tar -xzf "$deps" -C "$tmp"
    echo "building libghostty-vt" >&2
    (cd "$tmp/libghostty-vt-$GHOSTTY_VT_VERSION" &&
      ZIG_GLOBAL_CACHE_DIR="$tmp/zig-cache" "$tmp/zig-$zig_host-$ZIG_VERSION/zig" build \
        --prefix "$tmp/vt" --system "$tmp/libghostty-vt-$GHOSTTY_VT_VERSION-deps" -Doptimize=ReleaseFast -Dcpu=baseline)
  fi
  mv "$tmp/vt" "$JANE_TOOLS/ghostty-vt-$GHOSTTY_VT_VERSION"
fi

# Blood links only libraries inside the package.
mkdir -p "$here/vendor/lib"
cmp -s "$JANE_TOOLS/ghostty-vt-$GHOSTTY_VT_VERSION/lib/libghostty-vt.a" "$here/vendor/lib/libghostty-vt.a" ||
  cp "$JANE_TOOLS/ghostty-vt-$GHOSTTY_VT_VERSION/lib/libghostty-vt.a" "$here/vendor/lib/libghostty-vt.a"
