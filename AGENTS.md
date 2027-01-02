# Working on jane

For people and for coding agents. `docs/architecture.md` says how it works, `docs/parity.md` what is missing.

## This repository is public

Nothing private goes into a commit, a commit message, a branch name, a pull request or a picture: no names of real machines or people, no home folders, no addresses, no tokens, no contents of real terminals. Write "a remote server". Pictures come from made-up sessions. What is public once cannot be taken back.

## Checks run on GitHub's own runners only

Anybody can open a pull request here, and its code runs in the checks. So a workflow never uses a self-hosted runner. One that a pull request from a fork can start never gets a secret and has read access only. Actions are pinned by commit. Every download in `tools/pins.sh` has its SHA-256.

Every pull request from a branch of this repository gets an automatic review by two models (`.github/workflows/pi-review.yml`); what blocks stands in `.github/pi/review.md`, which is read from the base branch.

## Never touch a real hc

Tests start an hc core of their own with `tools/core.sh`, in `/tmp/jane-test-...`, and end it with all its programs. Never run jane, a test or an experiment against the core that somebody works in. Jane changes the layout that all clients of a core share, and closing a pane ends its program.

## Commands

`./dev` lists them. `docs/releasing.md` and `docs/moving-blood.md` are for those two jobs; nobody publishes a release without the owner's word. Before a pull request: `./dev all`. After a change to how it draws, or to what happens with a key: `./dev bench`, in turns with a build of main (`./dev bench OLD_JANE ./jane`).

- `blood check` takes a tenth of a second, and its messages mostly name the fix. Run it after every edit.
- Blood has no formatter yet. Keep to the style around your change: four spaces, short names, one line where it stays readable.
- `./dev blood guide` is the language's documentation. `./dev blood show NAME --sig` prints a signature, also of packages.

## Where things go

One file for each part, all in the namespace `jane`. Put something new into a file of its own, and add only a line to the shared ones:

| New | File of its own, plus |
| --- | --- |
| action | a line in `all_known` (`bindings.blood`), a variant in `Act` and a line in `App.run` (`actions.blood`). All of Herdr's have a name and a key already |
| window | `..._key` and `draw_...`, a variant and two lines in `overlays.blood` |
| setting | a field of its section and its reading (`settings.blood`); the path is the same as in the file, and its text in `default_config.blood` |
| setting that jane changes itself | `App.save_setting` (`writing.blood`) for the config, or a field in `Prefs` (`prefs.blood`) for what it only remembers |
| message to the user | a call from `messages.blood`; something that lasts is a variant of `Banner` there |
| something that is due later | a variant and a line in `timers.blood` |
| program to run | a variant and a line in `jobs.blood`; never run one in the main loop. `App.start_there` runs it on the machine where hc is |
| argument | a variant or field and a line in `USAGE` (`cli.blood`), and a line in `start` (`main.blood`) |
| way to reach an hc | a `Target` in `wire.blood` |
| request to hc | `App.ask`, and a variant in `Ask` if the answer matters (`talk.blood`) |
| state | a struct in your file and one line in `App` (`app.blood`) |

## Rules that hold everywhere

- All calls to C are in `ghostty.blood` and the files that wrap it: `vt.blood`, `vt_images.blood`, `png.blood` and `keys.blood`. Each handle has one owner. Say in a comment when C keeps a pointer after the call. Blood cannot check what C does, so each new call needs a test there, and `./dev asan 30` finds memory that is used after it was freed.
- Drawing (`draw.blood` and every `draw_...`) asks hc for nothing and waits for nothing.
- Nothing that can take long happens in the main loop: no program, no file of unknown size, no network.
- What is drawn over a pane says so with `App.cover`, or images show through it.
- Set `dirty` only when the screen changes, and `stale` only when the layout does.
- A feature comes with a test in `tests/e2e/` (a file of its own) or a unit test beside it, and its keys go into `tests/fuzz.py`.
