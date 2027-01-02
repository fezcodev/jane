"""Settings for new terminals, and for the cursor."""
import os, re
from bed import CORE, HERE, TERMINAL, same
from screen import Screen

FOLDER = '[ui]\nprompt_new_tab_name = false\n[terminal]\nnew_cwd = "{}"\n'


def each(t, field):
    """This of each terminal, the oldest first."""
    return [x.get(field) for x in sorted(t.call("terminal.list")["terminals"], key=lambda x: x["created_ms"])]


def test_new_terminals_take_the_shell_of_the_config(t):
    t.config('[ui]\nprompt_new_tab_name = false\n[terminal]\ndefault_shell = "/bin/sh"\nshell_mode = "login"\n')
    t.start()
    t.until("a shell", lambda: len(t.terminals()) == 1)
    t.act("v")
    t.until("another", lambda: len(t.terminals()) == 2)
    same(each(t, "argv"), [["/bin/sh", "-l"]] * 2)
    t.config('[terminal]\ndefault_shell = "/bin/sh"\nshell_mode = "non_login"\n')
    t.act("R")
    t.see("reloaded config")
    t.act("-")
    t.until("a third", lambda: len(t.terminals()) == 3)
    same(each(t, "argv")[2], ["/bin/sh"])


def test_new_terminals_start_in_the_folder_of_the_config(t):
    for name in ("here", "there", "work"):
        os.mkdir(f"{t.root}/{name}")
    t.config(FOLDER.format("~/work"))
    jane = os.environ.get("JANE", HERE + "/jane")
    # A first workspace is for the folder where jane was started.
    line = f'cd "{t.root}/here" && exec "{jane}" --socket "{t.socket}"'
    t.app = Screen([CORE, "run", t.root, "env", *TERMINAL, f"HOME={t.root}", "sh", "-c", line], 120, 34)
    t.see(r"[$#%]$", 15)
    places = ["here"]

    def check():
        t.until("the folder of the new terminal", lambda: len(t.terminals()) == len(places))
        same([os.path.basename(x) for x in each(t, "cwd")], places)

    check()
    for value, want in (("~/work", "work"), ("current", "here"), ("home", os.path.basename(t.root)), (t.root + "/there", "there"), ("follow", "there")):
        t.config(FOLDER.format(value))
        t.act("R")
        t.see("reloaded config")
        t.send("\x02c")
        places.append(want)
        check()
        t.see(r"[$#%]$")
        # What follows a terminal needs its folder, which hc tells a moment later.
        t.until("its folder", lambda: all(x and x.get("cwd") for x in each(t, "foreground")))
        t.wait(0.3)


def test_the_scrollback_keeps_what_the_config_says(t):
    t.config("[advanced]\nscrollback_limit_bytes = 0\n")
    t.ready()
    t.send("seq 1 5000\r")
    t.see(r"^.{26}5000")
    for _ in range(5):
        t.app.mouse(64, 60, 10)
    t.wait(0.5)
    t.see(r"^.{26}5000")


HIDE = "printf '\\033[?25l'; echo hidden-now\r"
IME = "[experimental]\nreveal_hidden_cursor_for_cjk_ime = {}\ncjk_ime_cursor_shape = \"steady_bar\"\n"


def test_a_hidden_cursor_shows_for_an_input_method(t):
    t.config(IME.format("false"))
    t.ready()
    t.send(HIDE)
    t.see("^.{26}hidden-now")
    t.until("no cursor", lambda: t.app.cursor() is None)
    t.config(IME.format("true"))
    t.act("R")
    t.see("reloaded config")
    x, y = t.find("ready> *$")
    t.until("the cursor behind the prompt", lambda: t.app.cursor() == (x + 7, y))
    assert b"\x1b[6 q" in t.app.raw
    # A shell is none of the agents that it is for.
    t.config(IME.format("true") + 'cjk_ime_agents = ["claude"]\n')
    t.act("R")
    t.until("no cursor again", lambda: t.app.cursor() is None)
    t.send("printf '\\033]7501;state=idle:app=claude-code\\033\\\\'\r")
    t.until("the cursor of an agent", lambda: t.app.cursor() is not None)


def test_jane_can_draw_the_cursor_itself(t):
    t.config('[ui]\nhost_cursor = "drawn"\n')
    t.ready()

    def marked():
        return [(x, y) for y, row in enumerate(t.app.cells()) for x, c in enumerate(row) if c[1].has(c[1].INVERSE)]

    x, y = t.find("ready>$")
    t.until("a cell in place of the cursor", lambda: marked() == [(x + 7, y)])
    same(t.app.cursor(), None)
    t.send("ab")
    t.until("it went on with the text", lambda: marked() == [(x + 9, y)])
    t.send("\x1b[D")
    t.until("it is on a letter", lambda: marked() == [(x + 8, y)])
    t.see("ready> ab$")
    # On text that is swapped already, it is the one cell that is not. Another pane that prints changes nothing of it.
    t.act("v")
    t.see(r"[$#%] +│$")
    t.send("i=0; while sleep .1; do i=$((i+1)); echo tick $i; done\r")
    t.see("tick 2")
    t.act("h")
    t.send("\x05\x15clear; printf '\\033[7mabcdef\\033[0m\\033[3D'; cat\r")
    t.see("│abcdef")
    x, y = t.find("(?<=│)abcdef")
    for _ in range(6):
        t.until("a gap in the swapped text", lambda: marked() == [(x + n, y) for n in (0, 1, 2, 4, 5)])
        t.wait(0.13)


def test_the_screen_is_sent_again_when_the_window_gets_the_focus(t):
    t.ready()
    t.send("echo one two three\r")
    t.see("^.{26}one two three")

    def back(want):
        t.wait(0.5)
        t.send("\x1b[O")
        t.wait(0.5)
        # Somebody else has written over it.
        t.app.feed(b"\x1b[H\x1b[2J")
        t.send("\x1b[I")
        t.wait(0.7)
        same(bool(re.search("^.{26}one two three", t.app.text(), re.M)), want)

    back(True)
    t.config("[ui]\nredraw_on_focus_gained = false\n")
    t.act("R")
    t.see("reloaded config")
    t.gone("reloaded config", 15)
    back(False)
