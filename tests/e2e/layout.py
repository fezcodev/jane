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
    t.act("z")
    t.see("┐┌")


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
    t.send("k\r")
    t.see("FIRST")
    t.act("w")
    t.send("j\r")
    t.gone("FIRST")
    t.act("D")
    t.see(r"close workspace second\?")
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
    t.send("title\r")
    t.see("sleep 30")
    if "go to" in t.app.text():
        raise Failed("the window stays")


def test_the_wall_shows_every_terminal(t):
    t.ready()
    t.send("echo FI''RST\r")
    t.act("c")
    t.see(r"^.{27,40} 2 ")
    t.wait(0.5)
    t.send("echo SEC''OND\r")
    t.see("SECOND")
    t.act("a")
    t.see("FIRST")
    t.see("SECOND")
    t.send("k\x1b[D\r")
    t.gone("SECOND")
    t.see("FIRST")


def test_help_opens_over_the_wall_and_gives_it_back(t):
    t.ready()
    t.act("a")
    t.see(r"^.{26}┌ . ~ / 1")
    t.send("?")
    t.see("keybinds")
    t.send("\x1b")
    t.gone("keybinds")
    t.see(r"^.{26}┌ . ~ / 1")
    t.send("\x1b")
    t.gone(r"^.{26}┌ . ~ / 1")


def test_a_click_beside_a_window_closes_it_and_one_on_a_row_goes_there(t):
    t.ready()
    t.send("echo FI''RST\r")
    t.act("c")
    t.gone("FIRST")
    t.act("g")
    t.see("go to")
    t.click(1, 30)
    t.gone("go to")
    t.act("g")
    t.see("go to")
    x, y = t.find("~ / 1")
    t.click(x, y)
    t.see("FIRST")
    t.gone("go to")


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
