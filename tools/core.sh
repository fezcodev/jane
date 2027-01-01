#!/usr/bin/env bash
# A throwaway hc core with a folder of its own in /tmp. It never sees your real session.
#   tools/core.sh start                  starts one and prints its folder
#   tools/core.sh hc DIR ...             runs hc against it
#   tools/core.sh run DIR PROGRAM ...    runs any program with its environment
#   tools/core.sh stop DIR               ends it with all its programs and removes the folder
set -euo pipefail
. "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"

lang=C.UTF-8
[ "$(uname -s)" = Linux ] || lang=en_US.UTF-8

enter() {
  cd "$1"
  shift
  exec env -i HOME="$root" PATH="$root/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin" SHELL="${TEST_SHELL:-/bin/bash}" \
    TERM="${TEST_TERM:-xterm-256color}" COLORTERM="${COLORTERM:-}" LANG="${TEST_LANG:-$lang}" BASH_SILENCE_DEPRECATION_WARNING=1 \
    JANE_RELEASES_URL=file:///nowhere HERDR_RELEASES_URL=file:///nowhere \
    HC_SESSION=t HC_SETTLE_MS=0 XDG_RUNTIME_DIR="$root/run" XDG_STATE_HOME="$root/state" XDG_CONFIG_HOME="$root/config" "$@"
}

inside() { (enter "$@"); }

check() {
  case "$1" in
    /tmp/jane-test-*) [ -f "$1/.jane-test-core" ] && return ;;
  esac
  echo "$1 is no test core" >&2
  exit 1
}

# The processes that belong to this core: itself, its holders, and on Linux whatever they started.
left() {
  if [ -d /proc/self ]; then
    local p
    for p in /proc/[0-9]*; do
      if tr '\0' '\n' 2>/dev/null <"$p/environ" | grep -qx "XDG_STATE_HOME=$1/state"; then echo "${p#/proc/}"; fi
    done
  else
    pgrep -f "herdr-core hold --socket .*$1/" || true
  fi
}

case "${1:-}" in
  start)
    root="${2:-$(mktemp -d /tmp/jane-test-XXXXXX)}"
    case "$root" in /tmp/jane-test-*) ;; *) echo "a test core lives in /tmp/jane-test-..." >&2; exit 1 ;; esac
    mkdir -p "$root/run" "$root/state" "$root/config"
    chmod 700 "$root" "$root/run" "$root/state"
    touch "$root/.jane-test-core"
    inside "$root" "$HC_BIN" server start >"$root/start.log" 2>&1 </dev/null || { cat "$root/start.log" >&2; exit 1; }
    echo "$root"
    ;;
  hc)
    root="$2"; check "$root"; shift 2
    inside "$root" "$HC_BIN" "$@"
    ;;
  run)
    root="$2"; check "$root"; shift 2
    TEST_TERM="${TERM:-xterm-256color}" enter "$root" "$@"
    ;;
  stop)
    root="$2"; check "$root"
    for t in $(inside "$root" "$HC_BIN" ls 2>/dev/null </dev/null | grep -o '"address":"t[0-9]*"' | cut -d'"' -f4); do
      inside "$root" "$HC_BIN" kill "$t" >/dev/null 2>&1 </dev/null || true
    done
    inside "$root" "$HC_BIN" server stop >/dev/null 2>&1 </dev/null || true
    for _ in 1 2 3 4 5 6 7 8 9 10; do
      pids="$(left "$root")"
      [ -z "$pids" ] && break
      sleep 0.2
    done
    # shellcheck disable=SC2086 # one word for each process
    [ -z "$pids" ] || kill -9 $pids 2>/dev/null || true
    rm -rf -- "$root"
    ;;
  *) sed -n '2,6p' "${BASH_SOURCE[0]}" | cut -c3- ;;
esac
