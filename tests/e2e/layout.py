"""Panes, tabs and workspaces."""
import os
from bed import Failed, same


def test_split_resize_and_focus(t):
    t.ready()
    t.act("v")
    t.see("┐┌")
    t.wait(0.5)
    t.send("PS1='right> '; clear\r")
    t.see(r"right>")
    before, _ = t.find("┐┌")
    t.drag(before, 10, before - 20, 10)
    t.until("the border moved by 20", lambda: abs(before - 20 - t.find("┐┌")[0]) <= 1)
    t.act("h")
    t.wait(0.3)
    t.send("echo LE''FT\r")
    t.see(r"│LEFT")


def test_programs_follow_the_size_of_the_window(t):
    t.ready()
    t.act("-")
    t.see(r"┘\n.{26}┌")
    t.app.resize(90, 24)
    t.see(r"^.{26}└─{62}┘$")
    t.act("k")
    t.wait(0.5)
    t.send("stty size\r")
    t.see(r"│\d+ 61 ")


def test_zoom(t):
    t.ready()
    t.act("v")
    t.see("┐┌")
    t.act("z")
    t.gone("┐┌")
    t.see(r"1 Z")
    # The tab stays zoomed for whichever pane has the focus.
    t.send("PS1='right> '; clear\r")
    t.see(r"│right>")
    t.act("\t")
    t.see(r"│ready>")
    t.act("z")
    t.see("┐┌")


def test_resize_by_keys(t):
    t.ready()
    t.act("v")
    t.see("┐┌")
    before, _ = t.find("┐┌")
    t.act("r")
    t.see(" RESIZE ")
    t.send("hh")
    t.until("the border went left", lambda: 8 <= before - t.find("┐┌")[0] <= 11)
    t.send("l")
    t.until("and back a step", lambda: 3 <= before - t.find("┐┌")[0] <= 6)
    t.send("\x1b")
    t.gone(" RESIZE ")
    weights = lambda: [k.get("size") for k in t.call("doc.get", name="herdr-app")["value"]["spaces"][0]["tabs"][0]["root"]["children"]]
    x, _ = t.find("┐┌")
    # The screen is ahead of the layout in hc, which gets a split only once its terminal is there.
    t.until("the layout has all of it", lambda: len(weights()) == 2 and weights()[0] and abs(weights()[0]["weight"] - (x - 26) / 94) < 0.03)
    was = weights()
    t.app.mouse(0, x, 10)
    t.app.mouse(32, x + 10, 10)
    t.until("the border follows the mouse", lambda: t.find("┐┌")[0] == x + 10)
    t.wait(.3)
    same(weights(), was)
    t.app.mouse(0, x + 10, 10, True)
    t.until("the layout has it", lambda: weights() != was)


def test_tabs(t):
    t.ready()
    t.send("echo FI''RST\r")
    t.see("FIRST")
    t.act("c")
    t.see(r"^.{27,40} 2 ")
    t.gone("FIRST")
    t.see(r"^.{26}.*[$#%]$")
    t.click(30, 0)
    t.see("FIRST")
    # A new one goes to the end, where its suggested number says that it is.
    t.act("c")
    t.gone("FIRST")
    t.act("T")
    t.send("last\r")
    t.see(r"^.{27,40} 2 +last ")
    t.act("X")
    t.gone(" last ")
    t.act("1")
    t.see("FIRST")
    t.act("2")
    t.gone("FIRST")
    t.wait(0.5)
    t.send("exit\r")
    t.see("FIRST")
    same(len(t.terminals()), 1)


def test_closing_a_pane_ends_its_terminal(t):
    t.ready()
    t.act("v")
    t.see("┐┌")
    t.wait(0.5)
    t.act("x")
    t.gone("┐┌")
    t.see(r"ready>$")
    t.until("one terminal is left", lambda: len([x for x in t.terminals() if x["state"] == "live"]) == 1)


def test_rename_a_tab(t):
    t.ready()
    t.act("T")
    t.see("rename tab")
    t.send("logs\r")
    t.see(r"^.{26} +logs ")


def test_workspaces(t):
    t.ready()
    t.send("echo FI''RST\r")
    t.see("FIRST")
    t.act("N")
    t.gone("FIRST")
    t.act("W")
    t.see("rename workspace")
    t.send("second\r")
    t.see(r"^ . second")
    t.act("w")
    t.see("NAVIGATE")
    t.send("\x1b[A")
    t.send("\r")
    t.see("FIRST")
    t.act("w")
    t.send("\x1b[B\r")
    t.gone("FIRST")
    t.act("D")
    t.see(r"Close workspace\?")
    t.see("second — 1 pane")
    t.send("\r")
    t.see("FIRST")
    t.gone("second")


def test_goto_finds_a_pane_by_its_title(t):
    t.ready()
    t.send("printf '\\033]0;my title\\007'; sleep 30\r")
    t.act("c")
    t.see(r"^.{27,40} 2 ")
    t.act("g")
    t.see("my title")
    t.send("/title\r")
    t.see("sleep 30")
    if "Go to" in t.app.text():
        raise Failed("the window stays")


def test_a_window_too_small_for_its_panes(t):
    """Dragging, scrolling and every action where panes, borders and tabs have no room."""
    t.ready()
    for key in "v-v-v-":
        t.act(key)
        t.wait(0.3)
    t.until("seven terminals", lambda: len(t.terminals()) == 7)
    t.act("c")
    t.act("p")
    for cols, rows in ((30, 9), (12, 4), (5, 3), (2, 2), (1, 1)):
        t.app.resize(cols, rows)
        t.wait(0.1)
        for x in range(0, cols, max(1, cols // 6)):
            for y in range(0, rows, max(1, rows // 4)):
                t.app.mouse(0, x, y)
                t.app.mouse(32, x + 3, y + 2)
                t.app.mouse(64, x, y)
                t.app.mouse(0, x + 3, y + 2, True)
        for key in "hjklHJKLzz\t[":
            t.app.send("\x02" + key)
        t.app.send("q\x02rhjkl\x1b")
        t.wait(0.1)
        # Once more, and the window grows with the button down.
        t.app.mouse(0, cols // 2, rows // 2)
        t.app.resize(40, 12)
        t.app.mouse(32, 2, 2)
        t.app.mouse(0, 2, 2, True)
    t.app.resize(120, 34)
    t.wait(0.3)
    # A click on `+` or `new` may have made more.
    if len([x for x in t.terminals() if x["state"] == "live"]) < 8:
        raise Failed("a terminal is gone")
    t.send("\x1b")
    t.wait(0.1)
    t.click(5, 2)
    t.act("1")
    t.see("┐┌")


def test_a_shell_that_cannot_start_leaves_the_keys_where_they_were(t):
    t.ready()
    os.makedirs(t.root + "/gone")
    for name in ("two", "three"):
        t.act("c")
        t.until("a tab more", lambda: len(t.doc()[0]["spaces"][0]["tabs"]) == {"two": 2, "three": 3}[name])
        t.see(r"[$#%>] *$")
        t.send(f"echo I am {name}\r")
        t.see(f"^.*I am {name}$")
    t.act("1")
    t.gone("I am three")
    t.send("echo I am one; cd gone; rmdir ../gone\r")
    t.see("I am one")
    t.wait(1)
    t.act("c")
    t.see("cannot start a shell")
    t.see("I am one")
