"""What stays on the screen while `jane --remote` has no line, and how the fresh screen takes its place."""
import os, re, signal, subprocess, time
from bed import CORE, Failed, PREFIX, same
from screen import Style

OFF = "keys are off"
DOWN = '[ ! -e "$HOME/down" ] || { cat "$HOME/down" >&2; exit 255; }\n'


def start(t, **size):
    t.remote(DOWN, **size)
    t.see(r"[$#%]$", 15)
    t.send("PS1='ready> '; clear\r")
    t.see(r"^.{26}ready>")


def cut(t, why="connect: Network is unreachable"):
    with open(t.root + "/down", "w") as f:
        f.write(why)
    for pid in t.dials():
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def up(t):
    os.remove(t.root + "/down")


def content(t):
    """The pane without the first row, where the banner is, and the scrollbar. And whether it is faded: all or nothing."""
    app, text, dim, whole = t.app, [], 0, 0
    rows = app.cells()
    for y in range(2, app.rows - 1):
        row = rows[y][26 : app.cols - 1]
        text.append("".join(c[0] or " " for c in row).rstrip())
        seen = [c for c in row if c[0].strip()]
        whole += len(seen)
        dim += sum(c[1].has(Style.FAINT) for c in seen)
    if dim not in (0, whole):
        raise Failed(f"{dim} of {whole} cells are faded:\n{app.text()}")
    return text, dim > 0


def lines(t, n, name="line"):
    t.send(f"clear; seq -f {name}-%g {n}\r")
    t.see(rf"{name}-{n}\b")
    t.wait(0.4)


def test_the_last_screen_stays_until_the_fresh_one_is_whole(t):
    start(t)
    lines(t, 3000)
    before, faded = content(t)
    same(faded, False)
    cut(t)
    t.see("◐ box · reconnecting · keys are off")
    same(content(t), (before, True))
    same(t.app.cursor(), None)
    t.see("box · reconnecting · 2s · keys are off")
    up(t)
    # Every frame shows the same text, and it stops fading once.
    end, faded = time.monotonic() + 8, True
    while faded:
        if time.monotonic() > end:
            raise Failed("it stays faded:\n" + t.app.text())
        t.app.step()
        now, faded = content(t)
        same(now, before)
        if faded != (OFF in t.app.text()):
            raise Failed("the line and the pane say different things:\n" + t.app.text())
    for _ in range(30):
        t.app.step(0.05)
        same(content(t), (before, False))
    if t.app.cursor() is None:
        raise Failed("no cursor")
    if "may not have arrived" in t.app.text():
        raise Failed("nothing was typed")


def test_keys_typed_without_a_line_are_dropped_and_said_to_be(t):
    start(t)
    cut(t)
    t.see(OFF)
    t.send("echo late")
    t.send("\x1b[200~pasted\x1b[201~")
    t.wait(0.3)
    up(t)
    t.see("what you typed last may not have arrived")
    t.see("reconnected to box")
    t.send("echo back-$((40+2))\r")
    t.see("back-42")
    if re.search("late|pasted", t.app.text()):
        raise Failed(t.app.text())


def test_keys_typed_until_the_fresh_screen_shows_are_dropped(t):
    start(t)
    cut(t)
    t.see(OFF)
    up(t)
    typed = 0
    while OFF in t.app.text():
        t.send("z")
        typed += 1
        t.app.step(0.002)
    t.send(" \x01echo back-$((40+2)) #\r")
    t.see("back-42")
    # The last ones crossed with the frame that shows the fresh screen.
    came = re.search("#(z*)", t.app.text())[1]
    if len(came) > 5 or len(came) >= typed:
        raise Failed(f"{len(came)} of {typed} arrived:\n{t.app.text()}")


def test_the_old_screen_scrolls_and_copies_even_when_the_program_has_the_mouse(t):
    start(t)
    lines(t, 200)
    t.send("printf '\\033[?1000h\\033[?1006h'\r")
    t.wait(0.5)
    cut(t)
    t.see(OFF)
    before = content(t)[0]
    t.app.mouse(64, 40, 10)
    t.until("three lines up", lambda: content(t)[0][3:] == before[:-3])
    t.send("x")
    t.wait(0.3)
    same(content(t)[0][3:], before[:-3])
    row = 12
    word = content(t)[0][row - 2]
    t.app.mouse(0, 26, row)
    t.app.mouse(32, 26 + 7, row)
    t.wait(0.3)
    cells = t.app.cells()[row]
    same((cells[26][1].has(Style.FAINT), cells[26 + 12][1].has(Style.FAINT)), (False, True))
    t.app.mouse(0, 26 + 7, row, up=True)
    if word not in t.copied():
        raise Failed("not copied")


def test_what_is_copied_holds_the_old_screen_and_keeps_pastes_away(t):
    start(t)
    lines(t, 200)
    t.act("c")
    t.see(r"^.{27,40} 2 ")
    t.see(r"^.{26}.*[$#%]$")
    t.act("1")
    t.see("line-200")
    row = 12
    t.app.mouse(0, 26, row)
    t.app.mouse(32, 26 + 7, row)
    t.app.mouse(0, 26 + 7, row, up=True)
    t.wait(0.3)
    cut(t)
    t.see(OFF)
    up(t)
    t.see("● box · connected · finish copying to go on")
    # Also after another tab was in view.
    t.act("2")
    t.gone("finish copying")
    t.act("1")
    t.see("finish copying to go on")
    t.send("\x1b[200~pasted\x1b[201~")
    t.wait(0.3)
    t.see("finish copying to go on")
    t.send("x")
    t.gone("finish copying")
    t.send("echo back-$((40+2))\r")
    t.see("back-42")
    if "pasted" in t.app.text():
        raise Failed(t.app.text())


def test_a_scrolled_pane_stays_at_its_lines_when_more_came_meanwhile(t):
    start(t)
    lines(t, 200)
    t.send("sleep 2; seq -f more-%g 50\r")
    t.wait(0.4)
    cut(t)
    t.see(OFF)
    for _ in range(9):
        t.app.mouse(64, 40, 10)
    t.wait(0.3)
    before = content(t)[0]
    t.wait(2.2)
    up(t)
    while OFF in t.app.text():
        t.app.step()
        same(content(t)[0], before)
    t.wait(0.5)
    same(content(t), (before, False))
    t.send("\r")
    t.see("more-50")


def test_copy_mode_holds_the_old_screen_until_it_ends(t):
    start(t)
    lines(t, 200)
    cut(t)
    t.see(OFF)
    t.act("[")
    up(t)
    t.see("● box · connected · finish copying to go on")
    t.wait(0.5)
    same(content(t)[1], True)
    t.send("q")
    t.until("a fresh screen", lambda: not content(t)[1], 1)
    t.gone("finish copying")


def test_a_layout_that_changed_meanwhile_is_read_and_not_overwritten(t):
    start(t)
    t.act("c")
    t.see(r"[$#%]$")
    t.until("two terminals", lambda: len(t.terminals()) == 2)
    cut(t)
    t.see(OFF)
    t.act("x")
    t.see("box is not connected")
    doc, version = t.doc()
    doc["spaces"][0]["name"] = "theirs"
    version = t.call("doc.set", name="herdr-app", value=doc, version=version)["version"]
    up(t)
    t.see("theirs")
    t.gone(OFF)
    t.wait(0.5)
    same(t.doc(), (doc, version))


def test_a_terminal_that_ended_meanwhile_loses_its_pane(t):
    start(t)
    first = [x["address"] for x in t.terminals()]
    t.act("c")
    t.until("two terminals", lambda: len(t.terminals()) == 2)
    t.wait(0.5)
    second = [x["address"] for x in t.terminals() if x["address"] not in first][0]
    cut(t)
    t.see(OFF)
    t.hc("kill", second)
    up(t)
    t.see(r"^.{26}ready>")
    t.gone(OFF)
    same(content(t)[1], False)


def test_a_window_resized_without_a_line_gets_a_screen_of_its_new_size(t):
    start(t)
    lines(t, 200)
    cut(t)
    t.see(OFF)
    t.app.resize(90, 25)
    t.wait(0.4)
    t.see("line-200")
    same(content(t)[1], True)
    up(t)
    t.gone(OFF)
    t.see("line-200")
    t.send("clear; stty size\r")
    t.see(r"^.{26}24 6[34]$")


def test_a_login_that_needs_the_user_takes_the_screen_away_until_a_key(t):
    start(t)
    lines(t, 200)
    cut(t, "box: Permission denied (publickey).")
    t.see("press r to try again")
    if "line-200" in t.app.text() or OFF in t.app.text():
        raise Failed(t.app.text())
    up(t)
    t.send("r")
    t.see("line-200")
    t.gone(OFF)


def test_quitting_without_a_line_works(t):
    start(t)
    cut(t)
    t.see(OFF)
    t.act("q")
    t.until("jane ends", lambda: t.app.ended, 2)


def test_a_core_on_this_machine_that_ends_and_comes_back(t):
    """The same path without ssh. hc's terminals end with their core, so new ones take their place."""
    t.ready()
    lines(t, 200)
    t.hc("server", "stop")
    t.see("hc · reconnecting")
    t.see("line-199")
    same(content(t)[1], True)
    t.core("start", t.root)
    t.gone(OFF, 15)
