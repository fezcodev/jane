#!/usr/bin/env bash
# The files of a release. docs/releasing.md says how a release is made.
#   tools/release.sh build DIR [VERSION]    jane-SYSTEM.tar.gz for this machine; another version only for tests
#   tools/release.sh prepare                only gets what the build needs
#   tools/release.sh finish DIR [VERSION]   what goes beside the builds: checksums, latest.json, install.sh
#   tools/release.sh shelve DIR SHELF       puts a finished DIR into a folder that install.sh and jane can use
#                                           as JANE_RELEASES_URL=file://SHELF
#   tools/release.sh version                the version in the code
#   tools/release.sh notes                  its notes, from changes.md
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

die() { echo "$*" >&2; exit 1; }

version() {
  local code package
  code="$(sed -n 's/^const VERSION: str = "\(.*\)"$/\1/p' "$here/src/version.blood")"
  package="$(sed -n 's/^    version: "\(.*\)"$/\1/p' "$here/package.blood")"
  [ -n "$code" ] && [ "$code" = "$package" ] || die "src/version.blood says version '$code', package.blood says '$package'"
  echo "$code"
}

notes() {
  local text
  text="$(awk -v v="## $(version)" '$0 == v { on = 1; next } /^## / { on = 0 } on' "$here/changes.md" | sed '/./,$!d')"
  [ -n "$text" ] || die "changes.md says nothing about $(version)"
  echo "$text"
}

# A static C library and Ghostty's library for it. The ones of this machine would need its version of glibc.
release_tools() {
  [ "$(uname -s)" = Linux ] || return 0
  local arch musl
  arch="$(uname -m)"
  if [ ! -d "$static" ]; then
    tmp="$(mktemp -d "$JANE_TOOLS/.new.XXXXXX")"
    trap 'chmod -R u+w "$tmp"; rm -rf "$tmp"' EXIT
    . "$here/tools/get.sh"
    musl="$(get "$musl_url/musl-$MUSL_VERSION.tar.gz" $musl_sha)"
    tar -xzf "$musl" -C "$tmp"
    echo "building musl" >&2
    (cd "$tmp/musl-$MUSL_VERSION" &&
      CC="$BLOOD_CC" AR=ar RANLIB=ranlib ./configure --disable-shared --prefix="$tmp/static/usr" \
        --libdir="$tmp/static/usr/lib/$arch-linux-musl" --includedir="$tmp/static/usr/include/$arch-linux-musl" &&
      make -j"$(nproc)" install) >"$tmp/musl.log" 2>&1 || { tail -30 "$tmp/musl.log" >&2; die "musl did not build"; }
    # Clang does not look into the folder of GCC on Ubuntu for arm64 when it links with musl.
    for file in crtbeginT.o crtend.o libgcc.a libgcc_eh.a; do
      cp "$(gcc -print-file-name=$file)" "$tmp/static/usr/lib/$arch-linux-musl/"
    done
    build_vt "$arch-linux-musl" "$tmp/vt"
    cp "$tmp/vt/lib/libghostty-vt.a" "$tmp/static/"
    mv "$tmp/static" "$static"
    chmod -R u+w "$tmp"
    rm -rf "$tmp"
    trap - EXIT
  fi
  export BLOOD_MUSL_SYSROOT="$static"
}

prepare() {
  "$here/tools/setup.sh"
  . "$here/tools/env.sh"
  static="$JANE_TOOLS/static-musl-$MUSL_VERSION-vt-$GHOSTTY_VT_VERSION"
  release_tools
}

build() {
  local out="$1" version="${2:-$(version)}" system work
  mkdir -p "$out"
  out="$(cd "$out" && pwd)"
  prepare
  # A copy, so that neither the version nor the other library gets into the checkout.
  work="$(mktemp -d)"
  cp -R "$here/src" "$here/package.blood" "$here/package.lock" "$work/"
  mkdir -p "$work/vendor/lib" "$work/out"
  sed -i.old -e "s/^const VERSION: str = .*/const VERSION: str = \"$version\"/" -e 's/^const RELEASED: bool = .*/const RELEASED: bool = true/' "$work/src/version.blood"
  rm "$work/src/version.blood.old"
  case "$(uname -sm)" in
    "Darwin arm64")
      system=macos-arm64
      cp "$here/vendor/lib/libghostty-vt.a" "$work/vendor/lib/"
      (cd "$work" && blood build jane.main -o out/jane)
      # macOS starts no program on Apple Silicon without a signature. The linker makes one that names nobody.
      codesign --verify --strict "$work/out/jane"
      ;;
    Linux*)
      system="linux-$(uname -m | sed s/aarch64/arm64/)"
      cp "$static/libghostty-vt.a" "$work/vendor/lib/"
      # Without BLOOD_CPU, the program would need a processor from about 2013 or later.
      (cd "$work" && BLOOD_CPU=generic blood build jane.main --target "$(uname -m)-unknown-linux-musl" -o out/jane)
      ! readelf -d "$work/out/jane" | grep -q NEEDED || die "the program is not static"
      ;;
  esac
  [ "$("$work/out/jane" --version)" = "jane $version" ] || die "the program does not say jane $version"
  cp "$here/LICENSE" "$here/THIRD-PARTY-NOTICES.md" "$work/out/"
  tar -czf "$out/jane-$system.tar.gz" -C "$work/out" jane LICENSE THIRD-PARTY-NOTICES.md
  rm -rf "$work"
  ls -l "$out/jane-$system.tar.gz"
}

finish() {
  local out="$1" version="${2:-$(version)}"
  cp "$here/install.sh" "$out/"
  notes | python3 -c 'import json, sys; print(json.dumps({"version": sys.argv[1], "notes": sys.stdin.read().strip()}, indent=2, ensure_ascii=False))' "$version" >"$out/latest.json"
  (cd "$out" && { sha256sum install.sh latest.json jane-*.tar.gz 2>/dev/null || shasum -a 256 install.sh latest.json jane-*.tar.gz; } >SHA256SUMS && cat SHA256SUMS)
}

shelve() {
  local version
  version="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["version"])' "$1/latest.json")"
  mkdir -p "$2/download/v$version" "$2/latest/download"
  cp "$1"/* "$2/download/v$version/"
  cp "$1"/* "$2/latest/download/"
}

what="${1:-}"
[ $# -eq 0 ] || shift
case "$what" in
  prepare | build | finish | shelve | version | notes) "$what" "$@" ;;
  *) sed -n '2,10p' "${BASH_SOURCE[0]}" | cut -c3- ;;
esac
