"""Keys that arrive together with the key that moves the focus: they belong to the pane that gets it."""
import os
from bed import same


def test_keys_right_after_a_tab_switch_reach_the_new_tab(t):
    t.ready()
    t.send("echo FI''RST\r")
    t.act("c")
    t.see(r"^.{27,40} 2 ")
    t.gone("FIRST")
    t.see(r"^.{26}.*[$#%]$")
    t.send("\x02necho on''ce\r")
    t.see("FIRST")
    t.see(r"^.{26}once")


def test_a_paste_right_after_a_tab_switch_reaches_the_new_tab(t):
    t.ready()
    t.send("echo FI''RST\r")
    t.act("c")
    t.see(r"^.{27,40} 2 ")
    t.gone("FIRST")
    t.see(r"^.{26}.*[$#%]$")
    t.send("\x02n\x1b[200~echo pas''ted\x1b[201~\r")
    t.see("FIRST")
    t.see(r"^.{26}pasted")


def test_lines_pasted_into_a_terminal_that_starts_do_not_run(t):
    t.ready()
    t.app.send("\x02v\x1b[200~touch $HOME/one\ntouch $HOME/two\n\x1b[201~")
    t.see("the terminal is still starting: paste again")
    t.wait(1)
    same([os.path.exists(f"{t.root}/{x}") for x in ("one", "two")], [False, False])
