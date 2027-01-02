"""The window for the machines that hc links to."""
import os, signal
from bed import PREFIX, Failed, far_space, same


def names(t):
    return [m["name"] for m in t.client().call("machine.list")["machines"]]


def test_add_rename_and_remove_a_machine(t):
    t.ssh_to("crate")
    t.ready()
    t.send(PREFIX)
    t.see("PREFIX .* m machines")
    t.send("m")
    t.see("^.* machines")
    t.see(r"Local +hc [\d.]+ +● online")
    t.send("a")
    t.see("ssh target")
    t.send("\r")
    t.see("an ssh target is required")
    # One that is not there: hc says why, and the window comes back with the error.
    t.send("nowhere\r")
    t.see("Press enter to close", 20)
    t.send("\r")
    t.see("hc machine add nowhere ended with code")
    t.send("a")
    t.see("ssh target")
    t.send("crate\tfirst\r")
    t.see(r"first +crate +hc [\d.]+ +●", 20)
    same(names(t), ["first"])
    # It is chosen now. Its menu has everything that can be done.
    t.send("\r")
    t.see("log in again +l")
    t.send("r")
    t.see("rename machine")
    t.send("\x15second\r")
    t.see("first is second now")
    same(names(t), ["second"])
    t.see(r"second +crate")
    t.send("c")
    t.see("second: connected")
    t.send("x")
    t.see("its terminals keep running there")
    t.send("n")
    t.gone("Remove machine")
    t.send("x\r")
    t.see("removed second")
    same(names(t), [])
    t.send("\x1b")
    t.gone("^.* machines")


def test_a_renamed_machine_stays_on_the_screen(t):
    t.link("box")
    far_space(t)
    t.ready()
    t.click(*t.find("far-work"))
    t.see("I am box in /usr")
    t.hc("machine", "rename", "box", "crate")
    t.see("▾ crate", 5)
    t.gone("▾ box")
    t.see("I am box in /usr")
    t.send("typed there\r")
    t.see("typed there\n.*typed there")


def test_hidden_machines(t):
    t.link("box")
    c, term = far_space(t)
    t.ready()
    t.see("far-work")
    t.act("m")
    t.see(r"box +via")
    t.send("\x1b[Fh")
    t.see("hid box")
    t.see(r"box  hidden")
    t.send("\x1b")
    t.gone("^.* machines  ")
    t.gone("far-work")
    # The last one that is shown stays.
    t.act("m")
    t.send("\x1b[Hh")
    t.see("cannot hide Local: no other connected machine is shown")
    t.send("\x1b")
    t.gone("^.* machines  ")
    # It is silent, and stays away over a restart.
    c.call("terminal.label", terminal=term, labels={"x": "y"})
    t.start()
    t.see("ready>", 15)
    t.wait(3)
    if "far-work" in t.app.text():
        raise Failed("it is there again:\n" + t.app.text())
    t.act("m")
    t.send("\x1b[Fh")
    t.see("showing box")
    t.send("\x1b")
    t.gone("^.* machines  ")
    t.see("far-work")
    # This machine can be hidden too. New work goes to the other one.
    t.act("m")
    t.send("\x1b[Hh")
    t.see("hid Local")
    t.send("\x1b")
    t.gone("^.* machines  ")
    t.see("I am box in /usr")
    t.gone("▾ Local")
    t.act("c")
    t.until("a tab there", lambda: len(c.layout()[0]["spaces"][0]["tabs"]) == 2)
    # After a restart too.
    t.start()
    t.see("far-work", 15)
    t.wait(1)
    t.act("c")
    t.until("one more tab there", lambda: len(c.layout()[0]["spaces"][0]["tabs"]) == 3)
    t.gone("▾ Local")
    same(len(t.client().layout()[0]["spaces"]), 1)


def test_an_agent_on_a_hidden_machine_is_silent(t):
    t.config('[ui.toast]\ndelivery = "herdr"\ndelay_seconds = 0\n')
    t.link("box")
    c, _ = far_space(t)
    line = "read x; printf '\\033]7501;state=blocked:app=pi\\033\\\\'; read x; printf '\\033]7501;state=working:app=pi\\033\\\\'; read x; printf '\\033]7501;state=blocked:app=pi\\033\\\\'; cat"
    term = c.call("terminal.run", argv=["/bin/sh", "-c", line], keep=True, labels={"herdr.space": "sp1"}, size={"cols": 80, "rows": 24})["address"]

    def put(d):
        d["spaces"][0]["tabs"].append({"id": "tb2", "name": "", "root": {"id": "tb2", "type": "row", "children": [{"id": "p2", "type": "block", "content": {"terminal": term}}]}})

    c.change(put)
    t.ready()
    t.see("far-work")
    t.act("m")
    t.send("\x1b[Fh")
    t.see("hid box")
    t.send("\x1b")
    t.gone("^.* machines  ")
    t.gone("far-work")
    c.call("terminal.keys", terminal=term, keys=["enter"])
    t.wait(3)
    if "needs attention" in t.app.text():
        raise Failed("news of a hidden machine:\n" + t.app.text())
    t.act("m")
    t.send("\x1b[Fh\x1b")
    t.see("far-work")
    for _ in range(2):
        c.call("terminal.keys", terminal=term, keys=["enter"])
        t.wait(0.5)
    t.see("needs attention")


def test_an_update_that_waits(t):
    """A machine with an older hc than here, as the list says it."""
    t.ssh_to("crate")
    t.hc("machine", "add", "crate")
    t.ready()
    t.act("m")
    t.see(r"crate +hc [\d.]+ +●")
    t.send("\x1b[Fu")
    t.see("update crate")
    t.see("crate +hc", 20)


def test_the_window_while_a_machine_hangs(t):
    t.link("box")
    c, _ = far_space(t)
    t.ready()
    t.see("far-work")
    pid = c.call("server.status")["pid"]
    os.kill(pid, signal.SIGSTOP)
    try:
        t.act("m")
        t.send("\x1b[Fc")
        t.see("reconnecting box|box: ")
        t.send("\x1b")
        t.gone("^.* machines")
        t.send("echo st''ill\r")
        t.see("still", 1)
    finally:
        os.kill(pid, signal.SIGCONT)


def test_a_lost_line_comes_back_while_this_machine_is_hidden(t):
    t.link("box")
    far_space(t)
    t.ready()
    t.see("far-work")
    t.act("m")
    t.send("\x1b[Hh")
    t.see("hid Local")
    t.send("\x1b")
    t.gone("^.* machines  ")
    t.see("I am box")
    t.hc("server", "stop")
    t.see("reconnecting")
    t.core("start", t.root)
    t.gone("keys are off", 30)
    # The line to the other machine can take longer, and until then jane says that keys do not reach it.
    t.see("box ●", 20)
    t.wait(0.5)
    # The program over there is cat.
    t.send("arrived\r")
    t.see("arrived")


def test_the_window_opened_without_a_line_learns_of_machines_later(t):
    t.ready()
    t.hc("server", "stop")
    t.see("reconnecting")
    t.act("m")
    t.see("^.* machines")
    t.wait(1)
    t.core("start", t.root)
    t.gone("keys are off", 15)
    t.link("late")
    t.see("late +via", 15)
