"""Terminals over the panes: commands of the config, the scrollback in an editor, and looking into child agents."""
import os, re
from bed import Failed, same

CONFIG = r'''
[[keys.command]]
key = "prefix+y"
type = "popup"
command = "echo POPUP $HERDR_ACTIVE_PANE_ID; cat; exit 3"
description = "my popup"
width = "80%"
height = 12

[[keys.command]]
key = "prefix+e"
type = "pane"
command = "echo IN-A-PANE; read x"

[[keys.command]]
key = "prefix+u"
type = "shell"
command = "echo \"$HERDR_ACTIVE_PANE_CWD\" > \"$HOME/ran\""

[[keys.command]]
key = "prefix+i"
command = "exit 7"
'''


def esc(t):
    t.send("\x1b")
    t.wait(0.15)


def test_a_popup_takes_every_key(t):
    t.config(CONFIG)
    t.ready()
    t.act("?")
    t.send("/my pop")
    t.see(r"y +my popup")
    esc(t)
    esc(t)
    t.act("y")
    t.see("┌ my popup ")
    t.see(r"POPUP \w+")
    t.wait(0.3)
    # Keys, the prefix, and pastes are all for the program in it.
    t.send("typed\x02c\r")
    t.see(r"\^Bc")
    t.send("\x1b[200~pasted\x1b[201~\r")
    t.see("pasted")
    t.see(r"^.{26}ready>", 1)
    if len(re.findall("typed|pasted", t.app.text().split("┌ my popup")[0])):
        raise Failed("keys went to the pane behind")
    same(len([x for x in t.terminals() if x["state"] == "live"]), 2)
    # Text in it can be selected.
    x, y = t.find("POPUP")
    t.app.raw = b""
    t.drag(x, y, x + 4, y)
    t.until("a copy", lambda: b"]52;c;UE9QVVA=" in t.app.raw)
    # A click beside it does nothing.
    t.click(5, 2)
    t.see("my popup")
    t.send("\x04")
    t.gone("my popup")
    t.send("echo ba''ck\r")
    t.see("back")
    t.until("the popup's terminal is gone", lambda: len(t.terminals()) == 1)


def test_a_popup_in_small_windows(t):
    t.config(CONFIG)
    t.ready()
    t.act("y")
    t.see("POPUP")
    for cols, rows in ((64, 20), (30, 8), (8, 5), (3, 2), (1, 1)):
        t.app.resize(cols, rows)
        t.wait(0.1)
        t.send("x")
        t.click(cols // 2, rows // 2)
    t.app.resize(120, 34)
    t.see("my popup")
    t.send("\r\x04")
    t.gone("my popup")
    t.app.resize(8, 3)
    t.act("y")
    t.wait(0.3)
    t.app.resize(120, 34)
    t.see("ready>")
    t.gone("my popup")


def test_a_popup_survives_a_lost_connection(t):
    t.config(CONFIG)
    t.ready()
    t.act("y")
    t.see("POPUP")
    t.hc("server", "restart")
    t.wait(1)
    t.send("still\r")
    t.see("still", 15)


def test_a_command_in_a_pane(t):
    t.config(CONFIG)
    t.ready()
    t.act("e")
    t.see("IN-A-PANE")
    t.see(" Z ")
    t.gone("ready>")
    t.send("\r")
    t.see("ready>")
    t.gone(" Z ")


def test_a_command_in_the_background(t):
    t.config(CONFIG)
    t.ready()
    t.act("u")
    t.until("it ran, and knows the folder", lambda: os.path.exists(t.root + "/ran") and open(t.root + "/ran").read().startswith("/"))
    t.act("i")
    t.see("Command failed")
    t.see("exit 7: exit 7")


def test_the_scrollback_in_an_editor(t):
    with open(t.root + "/bin/ed-it", "w") as f:
        f.write('#!/bin/sh\necho "FILE $1"; grep -c line- "$1"; read x\n')
    os.chmod(t.root + "/bin/ed-it", 0o755)
    t.ready(env=[f"EDITOR={t.root}/bin/ed-it"])
    t.send("clear; for i in $(seq 100); do echo line-$i; done\r")
    t.see("line-100")
    t.act("e")
    t.see(r"FILE .*jane-scrollback\.")
    t.see(r"│1\d\d")
    path = re.search(r"FILE (\S+)", t.app.text())[1]
    t.send("\r")
    t.gone("FILE")
    t.until("the file is gone", lambda: not os.path.exists(path))


def test_looking_into_a_child_agent(t):
    t.ready()
    parent = t.terminals()[0]["address"]
    # Only a pane with an agent in it has a list of children.
    t.send("printf '\\033]7501;state=working\\007'; sleep 600\r")
    t.call("terminal.run", argv=["sh", "-c", "printf '\\033]7501;state=working\\007'; echo I-AM-THE-CHILD; cat"], name="helper", parent=parent)
    t.wait(1)
    t.act("g")
    t.see("◐ helper")
    x, y = t.find("◐ helper")
    t.click(x, y)
    t.see("┌ helper · ctrl\\+b q close")
    t.see("I-AM-THE-CHILD")
    t.send("hello\r")
    t.see(r"hello")
    t.act("q")
    t.gone("I-AM-THE-CHILD")
    # It runs on, and a click beside the popup leaves it as well.
    same(len([x for x in t.terminals() if x["state"] == "live"]), 2)
    t.act("g")
    t.see("◐ helper")
    x, y = t.find("◐ helper")
    t.click(x, y)
    t.see("I-AM-THE-CHILD")
    t.click(2, 30)
    t.gone("I-AM-THE-CHILD")
    same(len([x for x in t.terminals() if x["state"] == "live"]), 2)
