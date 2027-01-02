# How a release is made

A release is a tag `v1.2.3` with one archive for each system, `install.sh`, `latest.json` and `SHA256SUMS`. People install it with `install.sh`, and every jane that is open finds it within half an hour, through `latest.json`.

## Steps

1. Set the version in `src/version.blood` and `package.blood`.
2. Write a section for it in `changes.md`, in plain words for the people who use jane. The window with updates shows exactly this text.
3. Open a pull request. Because it changes these files, the workflow `release` builds and tries everything and publishes nothing. Its artifact `release` holds the files as people would get them.
4. Merge it, then publish from main: `gh workflow run release.yml --ref main -f publish=true`. A pushed tag `v1.2.3` does the same.

A version with a dash, such as `0.2.0-rc.1`, becomes a prerelease. Nobody is told about it, but `jane update 0.2.0-rc.1` installs it.

Without `-f publish=true`, `gh workflow run release.yml` is a dry run.

## When a release is bad

Nothing that is published changes: fix it and make the next release. People go back with `jane update 1.2.2`. So that nobody else gets the bad one, mark the one before as the latest: `gh release edit v1.2.2 --latest`. `jane update` then installs that one, and new checks offer nothing newer.

## What is in it

- **Linux:** one static program for each of x86_64 and arm64, with musl as its C library. It runs on every distribution, with an old glibc or with none; the workflow tries it on CentOS 7 and Alpine. It uses no instructions that only newer processors have. The C library is not free: musl gets every piece of memory over 128 kB from the system and gives it back at once. So nothing that is drawn often may allocate that much, and a bench has to run with this program, not with that of `./dev build`.
- **macOS:** one program for Apple Silicon, for macOS 15 and later. It is not notarized, because that needs a paid developer account. Its signature, which the linker makes, names nobody. macOS stops such a program only when a browser downloaded it, and `curl` is no browser, so `install.sh` and `jane update` work without a question. Who downloads the archive with a browser has to run `xattr -d com.apple.quarantine jane` once, or allow it in the system settings under Privacy & Security.
- **The notices** of everything inside are in each archive.

`gh attestation verify jane-linux-x86_64.tar.gz -R fezcodev/jane` proves which run of the workflow built a file, and from which commit. Only a real release gets this proof, because it goes into a public log.

## Try it on your machine

```sh
tools/release.sh build one                 # this version
tools/release.sh build two 99.0.0          # the same code under another number
tools/release.sh finish one
tools/release.sh finish two 99.0.0
tools/release.sh shelve one shelf
tools/release.sh shelve two shelf
tests/install.sh shelf "$(tools/release.sh version)" 99.0.0
```

The first build on Linux takes some minutes more, for musl and Ghostty's library. `JANE_RELEASES_URL=file://$PWD/shelf` points `install.sh`, `jane update` and the check inside jane at that folder, also in a build of your own, which otherwise never looks for updates.
