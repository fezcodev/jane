# How jane works

jane is one program with one thread that matters. It talks to `hc` over a socket, keeps a terminal emulator for each pane, and draws a grid of cells.

```
host terminal  <-- frames --  loop  <-- frames of bytes -->  hc
      --- keys, mouse, pastes -->  |
                                   +-- jobs: two threads that run other programs
```

## The main loop

`loop.blood` waits for four things at once: the host terminal, the connection, the next timer, and a finished job. Each turn handles what is there, and draws when something changed (`App.dirty`), at most once in 8 ms. When nothing happens, it sleeps; a quarter-second tick does the few things that must be looked at regularly.

What keeps it fast, and should stay that way:

- **Drawing never asks and never waits.** All that a frame needs is already in `App`.
- **Nothing slow in the loop.** Programs run through `jobs.blood`. Writing to `hc` never blocks: what does not fit waits in `App.out`.
- **A flood is paid for once per frame.** `hc` sends only as much as jane has paid for (`App.pay`). Paying after a frame instead of after each piece lets `hc` skip what would have scrolled past unseen.
- **Hidden panes cost little.** A pane that is not shown attaches without its history, keeps its size, and loads the history when it is first shown.
- **Programs that change much at once are not shown halfway** (synchronized updates), for at most one second.
- Scrollback that nobody looks at is packed a little at a time, on the tick.

`./dev bench` measures this.

## State

`App` (`app.blood`) holds everything; the comments in it name the file each part belongs to. Two flags say what is due: `dirty` for a new frame, `stale` for working out again where everything goes (`App.relayout`).

## The talk with hc

- `wire.blood`: the connection itself. How it is made is a `Target`. When it breaks, a timer makes a new one.
- `talk.blood`: frames with a channel, a kind and a length. Requests are JSON-RPC on channel 0; `Ask` remembers what each was for. Each attached terminal and the events have a channel of their own.
- `events.blood`: terminals that come, go, or change their state or title.
- `panes.blood`: a pane's stream goes into its terminal emulator. What the emulator answers by itself goes back as automatic input, so that `hc` does not take it for typing.

## The layout

The layout is one JSON document in `hc` that all clients share (`doc.blood`). A change is an `Edit`: applied here at once, queued, and sent with the version that it builds on. When somebody else was faster, jane reads the new version and applies its queue again. So an edit names things by id and does nothing when they are gone.

Doing an edit twice must be the same as doing it once, because the answer to a write can get lost: then jane reads the layout, makes its edits again, and writes only if that still changes something. A layout that it cannot read it never writes. Closing ends programs, so `Doc.keeps` refuses it for an id that the layout has twice.

A new pane is there before its terminal: the edit has a name in place of the address, and waits in the queue until `hc` has started it (`App.launch`, `App.settle`). What is typed meanwhile goes to the new terminal.

`machines.blood` does this for each machine that `hc` links to, one request at a time for each, so that a machine that hangs holds up nothing else. `App.doc` puts the layouts of all shown machines together. In it the ids of a linked machine have its name in front, `box/p1`, as `hc` has it for terminals; `Doc.read` and `Doc.write` add and remove that.

`layout.blood` turns the tree of a tab into rectangles. `view.blood` knows which workspace, tab and pane are shown, which is private to this client.

`git.blood` asks git on each machine with one command for all folders there, through `hc`.

## Around the panes

- `model.blood` works out the rows of the sidebar, the agents with their children, and the tabs, once after something changed (`App.rows_old`). Drawing and keys only read them, so they cost the same with four agents and with a hundred.
- `picture.blood`: everything around the panes is a list of texts with their places. `App.freshen` works it out again before a frame when something in it may have changed, and asks for a frame only when it looks different. Whatever changes what is drawn there, but not the rows, calls `App.pictures_old`.
- `sidebar.blood`, `tabs.blood`, `borders.blood` and `narrow.blood` paint these pictures, with what a click on each place does. `pieces.blood` has the rows that the config describes, `side.blood` what the user changes by mouse, `clicks.blood` the mouse, `nav.blood` the keys of navigate mode.
- `chrome.blood` reads the settings for all of this.

## Ghostty

`ghostty.blood` declares the C functions of `libghostty-vt`. `vt.blood` wraps a terminal, `keys.blood` the encoders for keys and the mouse. Nothing else calls C.

- A `Vt` can be moved but not copied, so each has one owner, and `free` empties it. An empty one does nothing.
- C calls back into jane for answers and for the bell (`jane_on_reply`, `jane_on_bell`). They only store; the loop picks it up.
- `vt_tests.blood` and `keys_tests.blood` use every call, because neither Blood nor C checks that a declaration fits the library.
- A row that Ghostty does not mark as changed stays old on the screen. Erasing the scrollback does that, so `Vt.feed` then starts with a fresh view.

## Telling the user

- `messages.blood`: short messages on the screen. Everything that wants to say something uses it: `App.note`, `App.fail_with`, `App.busy`, `App.card`, `App.banner`.
- `news.blood`: decides who is told about an agent, and how. A change of state waits for `ui.toast.delay_seconds` and must still hold then. A finished agent is news only while nobody has seen its last turn, and that mark (`herdr.seen`) is shared by all clients. After a break, jane compares what it knew with what `hc` says.
- `said.blood`: finds the clipboard and notifications in the output of programs. While a pane loads its history, two streams carry the same output; `Twice` pairs them, so that everything counts once.
- `sounds.blood`: computes the sounds. A shell plays them, and shows notifications, in the background, so that not even the job threads wait.
- Of several janes on one machine and core only the one with a lock plays sounds and asks the system (`Wire.speaks`). It lets go when its connection breaks or it ends.

## Windows over the screen

`overlays.blood` keeps a stack. The top one gets all keys and clicks, and escape takes it away.

## Tests

- **Unit** (`./dev unit`): beside the code, in `*_tests.blood`.
- **End to end** (`./dev e2e`): `tests/screen.py` is a terminal around the real program, `tests/bed.py` adds an `hc` core that belongs to the test alone. Each file in `tests/e2e/` is found by itself.
- **Several programs at once** (`./dev twins`): two janes and another client change one layout at random, and must agree in the end.
- **Random actions** (`./dev fuzz`): keys, clicks, pastes and sizes down to one cell. It prints its seed.
- **Freed memory** (`./dev asan`): the unit tests and the random actions with Clang's address sanitizer, which also watches the calls to C.

## Moving to a newer Blood

Blood changes often. A new version ships `UPGRADE.md` and a list of changed functions. Change the version and the checksums in `tools/pins.sh` and the `toolchain` in `package.blood`, run `./dev blood pkg update`, then `./dev all` and `./dev bench` against the old build. On Linux the Clang version matters too: 23.1.0 to 23.1.6 compile some loops wrongly.
