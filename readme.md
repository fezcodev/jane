# jane

The missing TUI for [herdr-core](https://herdr.dev) (`hc`): all your terminals and coding agents in one window of text, with workspaces, tabs, splits, the mouse, and every terminal at once in a live view.

> [!WARNING]
> This is early. jane is written in [Blood](https://github.com/anomalyco/blood), a pre-alpha language, and many things are still missing. There are no releases yet, so for now you build it yourself. Do not trust it with work that you cannot lose.

jane is unofficial and not affiliated with Herdr.

![Three panes, two workspaces and two agents](docs/panes.svg)

`ctrl+b a` shows every terminal at once, live. The red one waits for an answer:

![All terminals at once](docs/wall.svg)

## What works

- Terminals in workspaces, tabs and split panes, drawn with Ghostty's terminal library
- The mouse: select and copy, scroll back, move borders, click tabs and agents
- Copy mode, a finder for panes, and a list of agents with what each is doing
- `ctrl+b a`: all terminals at once, live, with those that wait for you marked
- Tells you when an agent waits for you or is done, with a sound, and as a notification if you turn that on
- `jane --remote HOST`: the terminals on another machine, over ssh. A dead line is left after about 2.5 seconds, and the last screen stays until the new one is there

**Not yet:** a settings window, images, worktrees. [docs/parity.md](docs/parity.md) has the whole list.

## Install

**Not available yet:** this works from the first release on. Until then, see [Build and try it](#build-and-try-it).

```sh
curl -fsSL https://github.com/fezcodev/jane/releases/latest/download/install.sh | sh
```

This downloads the program for your system, checks its SHA-256, and puts one file, `jane`, into `~/.local/bin`. It runs on any Linux with an x86_64 or arm64 processor, and on macOS 15 or later with Apple Silicon. You also need [`hc`](https://herdr.dev); `jane` starts it when it does not run.

```sh
jane                  # your terminals
jane --session work   # another session of hc
jane --remote HOST    # the terminals on another machine
jane update           # the latest release
jane update 0.1.0     # or a certain one, which is also the way back
```

To remove it, delete `~/.local/bin/jane` and `~/.config/jane`.

**Updates.** At the start and every 30 minutes, jane looks for a newer release of itself and of `hc`, and shows `● update` at the top of the sidebar. A click says what is new. For that it reads one small public file from GitHub and one from herdr.dev. It sends nothing about you or your terminals; the two servers see your address, as with every download. To turn it off:

```toml
[update]
version_check = false
```

On a Mac, use the line above and not a browser: macOS refuses programs from a browser whose maker has not paid Apple. `gh attestation verify` proves that a file was built here, from the code that you see ([docs/releasing.md](docs/releasing.md)).

## Build and try it

You need Linux (x86_64 or arm64) or a Mac with Apple Silicon and Apple's command line tools. You also need `bash`, `curl`, `tar` and Python 3, and on Linux `zstd` and `xz`.

```sh
git clone https://github.com/fezcodev/jane
cd jane
./dev try
```

This downloads the pinned compiler, libraries and `hc` into `~/.cache/jane-tools` and checks each download. That happens once: 1.4 GB on Linux, of which 1 GB stays, and 150 MB on a Mac. Then it opens jane on a throwaway `hc` of its own. Your real terminals are not involved, and everything ends when you leave with `ctrl+b q`. `ctrl+b ?` shows the keys.

For your real session, build with `./dev build` and run `./jane`. `./jane --session NAME` opens another session, and `./jane --socket PATH` the `hc` with that socket.

For an `hc` on another machine, name the host as you would for ssh, and a session if it is not the default one:

```sh
./jane --remote HOST
./jane --remote HOST --session NAME
```

ssh asks for a password in the terminal when it needs one. Nothing is installed over there; `hc` has to be.

The layout is shared with every other program on that `hc`. Closing a pane ends the program in it.

`./dev` lists everything else: tests, the random-action test, the speed test. [docs/architecture.md](docs/architecture.md) says how jane works, [AGENTS.md](AGENTS.md) how to work on it.

## Settings

`~/.config/jane/config.toml`, with the names that Herdr uses. `jane --default-config` prints every setting, and [docs/config.md](docs/config.md) is the guide. All of it is optional:

```toml
[keys]
prefix = "backtick"                       # instead of ctrl+b
new_tab = ["prefix+c", "ctrl+alt+t"]      # the names are in src/bindings.blood
zoom = ""                                 # no key

[theme]
name = "tokyo-night"                      # catppuccin by default; the names are in src/themes.blood

[theme.custom]                            # single colors on top; the names are in src/theme.blood
accent = "#ff8000"

[ui]
sidebar_width = 30
window_title = "{hostname}: {workspace}"  # also {tab}, {pane}, {terminal_title}; "" leaves the title alone

[ui.toast]
delivery = "system"                       # when an agent waits or is done: off, herdr (a card in jane), terminal, system
delay_seconds = 1                         # it has to last this long

[ui.sound]
enabled = true
request_path = "waits.mp3"                # your own sounds, beside this file

[ui.sound.agents]
codex = "off"
```

`name = "terminal"` takes the 16 colors of your terminal. A value of the wrong kind, such as a text where a number belongs, makes jane use its defaults for everything, and it says so.

`ctrl+b o` opens the pane that the card on the screen is about.

## Credits

- [Herdr](https://herdr.dev) made herdr-core, and jane follows the keys and the ways of its own interface.
- jane descends from [rodeo](https://github.com/lukeed/rodeo) by Luke Edwards.
- [Ghostty](https://ghostty.org)'s `libghostty-vt` emulates the terminals.
- [Blood](https://github.com/anomalyco/blood) is the language, and brings the library that draws on your terminal.

MIT, see [LICENSE](LICENSE). The notices of everything inside a build are in [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
