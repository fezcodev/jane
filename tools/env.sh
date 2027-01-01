# Source this: where the pinned tools are. Nothing here touches another Blood or hc on this machine.
jane_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export JANE_TOOLS="${JANE_TOOLS:-${XDG_CACHE_HOME:-$HOME/.cache}/jane-tools}"
. "$jane_dir/tools/pins.sh"
export BLOOD_HOME="$JANE_TOOLS/blood-home" BLOOD_CACHE_DIR="$JANE_TOOLS/blood-cache-$BLOOD_VERSION"
export BLOOD_TOOLCHAIN=local BLOOD_TOOLCHAIN_AUTO=0
if [ -z "${BLOOD_CC:-}" ]; then
  if [ "$(uname -s)" = Linux ]; then BLOOD_CC="$JANE_TOOLS/clang-$LLVM_VERSION/bin/clang"; else BLOOD_CC="$(command -v clang)"; fi
  export BLOOD_CC
fi
export HC_BIN="${HC_BIN:-$JANE_TOOLS/hc-$HC_VERSION/herdr-core}"
export PATH="$JANE_TOOLS/blood-$BLOOD_VERSION:$PATH"
