# Source this after env.sh, with a folder for downloads in $tmp.
sha() { if command -v sha256sum >/dev/null; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d' ' -f1; }

# get URL SHA: downloads into $tmp and prints the path. Ends the script when the checksum is another one.
get() {
  local file="$tmp/${1##*/}"
  echo "fetching ${1##*/}" >&2
  curl -fsSL --retry 5 --retry-all-errors --connect-timeout 20 -o "$file" "$1"
  [ "$(sha "$file")" = "$2" ] || { echo "wrong checksum: $1" >&2; exit 1; }
  echo "$file"
}

# build_vt TARGET DIR: builds Ghostty's terminal library for Linux with the pinned Zig. TARGET is one of Zig's.
build_vt() {
  local zig source deps
  zig="$(get "$zig_url/zig-$zig_host-$ZIG_VERSION.tar.xz" $zig_sha)"
  source="$(get "$vt_url/libghostty-vt-$GHOSTTY_VT_VERSION.tar.gz" $vt_source_sha)"
  deps="$(get "$vt_url/libghostty-vt-$GHOSTTY_VT_VERSION-deps.tar.gz" $vt_deps_sha)"
  tar -xJf "$zig" -C "$tmp"
  tar -xzf "$source" -C "$tmp"
  tar -xzf "$deps" -C "$tmp"
  echo "building libghostty-vt for $1" >&2
  (cd "$tmp/libghostty-vt-$GHOSTTY_VT_VERSION" &&
    ZIG_GLOBAL_CACHE_DIR="$tmp/zig-cache" "$tmp/zig-$zig_host-$ZIG_VERSION/zig" build \
      --prefix "$2" --system "$tmp/libghostty-vt-$GHOSTTY_VT_VERSION-deps" -Doptimize=ReleaseFast -Dcpu=baseline -Dtarget="$1")
}
