# Moving to a newer Blood

Blood has a new release nearly every day. Move when a release fixes something that hurts jane, or about once a month, and not in the same pull request as other work.

```sh
tools/move-blood.sh            # the newest, or: tools/move-blood.sh 0.0.31
```

The script pins the new version with the checksums that Blood publishes, updates `package.lock`, runs Blood's own rewrites, and then proves the result: types and lint, unit tests, a build, the tests in a terminal, two minutes of random keys, the address sanitizer, a release build, and the speed against the build from before. It commits nothing. Everything lands in `out/move-blood/`.

## What a person still does

1. **Read `out/move-blood/notes.txt`**, above all for a higher minimum version of Clang or macOS, and for changes to `terminal`, `std.tasks`, `std.sys` and `std.os`. A new minimum belongs into `tools/pins.sh`, the readme and `docs/releasing.md`.
2. **Fix what `check` refuses.** Its messages mostly name the fix. Then run the script's steps again by hand: `./dev all`, `./dev asan 60`, `./dev bench out/move-blood/jane-before ./jane`.
3. **Compare the speed** on a quiet machine, on Linux also of two programs from `tools/release.sh build`. Slower by more than 5% in the median of a key, in idle CPU or in memory needs a reason, or the move waits.
4. **Look at `git diff`.** Rewrites touch many files.
5. **Look for new packages** in `blood pkg search`: something of ours may be obsolete.
6. Open the pull request. The checks try Linux arm64 and macOS, which the script cannot, and the release workflow runs too, because `tools/` changed.

## The other pins

- **Clang** only on Linux. 23.1.0 to 23.1.6 compile some loops wrongly, and Blood warns about them.
- **Ghostty's library:** the numbers of its C functions and options may change. `vt_tests.blood` and `keys_tests.blood` use every one of them, and `./dev asan 60` finds wrong sizes.
- **musl** is only in releases. Read its security notices: jane uses none of its network functions, and no locale or pattern functions.

## Going back

The pin is one commit. Revert it: nothing of Blood is installed outside `$JANE_TOOLS`, and old versions stay there beside the new one.
