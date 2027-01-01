"""Panes, tabs and workspaces."""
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
