# Every download that builds or tests jane, with its SHA-256. Change a version here and nowhere else.
BLOOD_VERSION=0.0.30
LLVM_VERSION=23.1.8
ZIG_VERSION=0.17.0
GHOSTTY_VT_VERSION=1.1.0
HC_VERSION=0.1.23
# The C library inside a release for Linux, so that it runs on every distribution.
MUSL_VERSION=1.2.6

blood_url=https://github.com/anomalyco/blood/releases/download/v$BLOOD_VERSION
llvm_url=https://github.com/llvm/llvm-project/releases/download/llvmorg-$LLVM_VERSION
zig_url=https://ziglang.org/download/$ZIG_VERSION
vt_url=https://release.files.ghostty.org/libghostty-vt/$GHOSTTY_VT_VERSION
musl_url=https://musl.libc.org/releases
hc_url=https://releases.herdr.dev/core/$HC_VERSION

musl_sha=d585fd3b613c66151fc3249e8ed44f77020cb5e6c1e635a616d3f9f82460512a
vt_source_sha=e6bc7f1299b57c74c61fbf8d8a05cc102974d0a848731dae568bb7a362eee570
vt_deps_sha=a4165a3ad16193a0740eb77d1b1379d43cfd90f42d42a89bf74ce21794eb5ac8
vt_apple_sha=b5f38b438b152a9814ecb17b97b8303e61a56533613034f4486af4395def236a

case "$(uname -sm)" in
  "Linux x86_64")
    blood_host=linux-x86_64 blood_sha=634709a5df3dcea0b6922ad6d48c426cfe92987f1457c4a13e678ab4915cf1ab
    llvm_host=Linux-X64 llvm_sha=d14d3b1a4aa77813d489e79ea27c9dd8f9d560f6be416ece307dffaf8e3a4c0b
    zig_host=x86_64-linux zig_sha=1cbe9df9f27e6b78d14ccbca43b6703a404ef79ef1c463de901d7f088d4e2026
    hc_host=linux-x86_64 hc_sha=c2779a183d8dae5183e08a3492b7fcb24e95d5da26386428365a884a9c02066d
    ;;
  "Linux aarch64")
    blood_host=linux-arm64 blood_sha=db755c912a1de54152ba1cb7bebcc0cf7266356416df4f29e650df3bae96a387
    llvm_host=Linux-ARM64 llvm_sha=788ba56506544d98bb5a29e59ac1c80055d879faeb5b1c6c74c199a39ad68f38
    zig_host=aarch64-linux zig_sha=9e8d11661d4ae3bd57702a3832781e23ad151dde5798e16a5ccd503f65234ff8
    hc_host=linux-aarch64 hc_sha=7ea2d4a3ed1d5b8b93331f72666aabf6e219dc73c1791a84ab4ff4a6ef93483d
    ;;
  "Darwin arm64")
    blood_host=macos-arm64 blood_sha=302e8fa1c7cdf15822870f8c4577eb7fd1f4796f06beedba6f545f2ac55007ed
    hc_host=macos-aarch64 hc_sha=42627cb9328d181b80aaa82f64e4f404fd7df12f9f8c723269d7208d5ea76d09
    ;;
  *)
    echo "jane builds on Linux (x86_64, arm64) and on macOS with Apple Silicon, not on $(uname -sm)" >&2
    exit 1
    ;;
esac
