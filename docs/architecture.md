# How jane works

jane is one program with one thread that matters. It talks to `hc` over a socket, keeps a terminal emulator for each pane, and draws a grid of cells.

```
host terminal  <-- frames --  loop  <-- frames of bytes -->  hc
      --- keys, mouse, pastes -->  |
                                   +-- jobs: two threads that run other programs
```

## The main loop

`loop.blood` waits for four things at once: the host terminal, the connection, the next timer, and a finished job. Each turn handles what is there, and draws when something on the screen changed, at most once in 8 ms. The answer to a key does not wait for those 8 ms. When nothing happens, jane sleeps; a tick every 2.5 seconds does the few things that must be looked at regularly.

What keeps it fast, and should stay that way:

- **Drawing never asks and never waits.** All that a frame needs is already in `App`.
- **Nothing slow in the loop.** Programs run through `jobs.blood`. Writing to `hc` never blocks: what does not fit waits in `App.out`.
- **A flood is paid for once per frame.** `hc` sends only as much as jane has paid for (`App.pay`). Paying after a frame instead of after each piece lets `hc` skip what would have scrolled past unseen.
- **Hidden panes cost little.** A pane that is not shown attaches without its history, keeps its size, and loads the history when it is first shown.
- **Programs that change much at once are not shown halfway** (synchronized updates), for at most one second.
- **A key, the wheel or a drag that only goes to a program draws nothing.** Neither does an event that says the same again, or a title that turns in a hidden tab.
- Scrollback is packed for 2 ms at a time (`App.pack`), and only after new output. The pane in copy mode is left out, because a search reads all of its text.

## Drawing

`App.to_draw` decides what the next frame needs:

- `Draw.Text`: only panes have new text (`Pane.wet`), so only those are drawn over the last frame. This is nearly every frame.
- `Draw.Whole`: something else changed (`App.dirty`).

**Whatever lies over the panes needs a condition in `App.only_text`** (`surface.blood`), such as a mode bar, a window or a message. Otherwise new text in a pane is drawn over it.

`cells.blood` reads the rows of a pane from Ghostty, a whole row with each call, into the grid of the terminal package. That package finds the cells that differ from the last frame and writes only those. Before that, `moves.blood` looks for text that moved up or down in a pane. If the host has left and right margins, it scrolls that part, which takes a few bytes instead of a screen full of text.

`sink.blood` is the only way to the host terminal. It writes what the terminal takes and never waits for it. While something is left, no new frame is made, so a slow terminal gets fewer frames, not late ones. What has to reach the host together with a frame, in the same synchronized update, goes into `App.frame_out`.

## Search

`search.blood` finds text in the whole scrollback. Ghostty gives the text of all rows in one call. Single cells are read only where that text does not tell which cell a character is in. The matches are kept until the terminal prints something.

`./dev bench` measures this, for jane alone or in turns with other programs on the same core. `tests/actor.py` holds the programs that run in the panes meanwhile, `tests/meter.py` reads CPU, wakeups and memory on Linux and macOS.

## State

`App` (`app.blood`) holds everything; the comments in it name the file each part belongs to. Three flags say what is due: `wet` for new text in a pane, `dirty` for a whole new frame, `stale` for working out again where everything goes (`App.relayout`).

## The talk with hc

- `wire.blood`: the connection itself. How it is made is a `Target`. When it breaks, a timer makes a new one.
- `talk.blood`: frames with a channel, a kind and a length. Requests are JSON-RPC on channel 0; `Ask` remembers what each was for. Each attached terminal and the events have a channel of their own.
- `events.blood`: terminals that come, go, or change their state or title.
- `panes.blood`: a pane's stream goes into its terminal emulator. What the emulator answers by itself goes back as automatic input, so that `hc` does not take it for typing.

## The layout

The layout is one JSON document in `hc` that all clients share (`doc.blood`). A change is an `Edit`: applied here at once, queued, and sent with the version that it builds on. When somebody else was faster, jane reads the new version and applies its queue again. So an edit names things by id and does nothing when they are gone.

`layout.blood` turns the tree of a tab into rectangles. `view.blood` knows which workspace, tab and pane are shown, which is private to this client.

## Ghostty

`ghostty.blood` declares the C functions of `libghostty-vt`. `vt.blood` wraps a terminal, `keys.blood` the encoders for keys and the mouse. Nothing else calls C.

- A `Vt` can be moved but not copied, so each has one owner, and `free` empties it. An empty one does nothing.
- C calls back into jane for answers and for the bell (`jane_on_reply`, `jane_on_bell`). They only store; the loop picks it up.
- `vt_tests.blood` and `keys_tests.blood` use every call, because neither Blood nor C checks that a declaration fits the library.
- Ghostty does not always mark a changed row, for one after the scrollback was erased. So each drawing of a pane starts with a fresh render state, which costs about a microsecond, and never asks which rows changed.
- The cells of a row come in Ghostty's own layout of bits (`cells.blood`), which a new version may change. `cells_tests.blood` compares every cell with what the slow calls say.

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
- **The kept screen** (`frames_tests.blood`): after random output, keys, mouse and events, the screen must be what a new one would be, and a terminal that got all the bytes for the host must show the same. `blood test --release -k "kept screen" --seeds 0:3000` runs more of it.
- **The real program** (`tests/e2e/drawing.py`): random output, and then every cell against a jane that has just started and the text against what `hc` has. `SEED` and `ROUNDS` set how much.
- **Random actions** (`./dev fuzz`): keys, clicks, pastes and sizes down to one cell. It prints its seed.
- **Freed memory** (`./dev asan`): the unit tests and the random actions with Clang's address sanitizer, which also watches the calls to C.

## Moving to a newer Blood

Blood changes often. A new version ships `UPGRADE.md` and a list of changed functions. Change the version and the checksums in `tools/pins.sh` and the `toolchain` in `package.blood`, run `./dev blood pkg update`, then `./dev all` and `./dev bench` against the old build. On Linux the Clang version matters too: 23.1.0 to 23.1.6 compile some loops wrongly.
