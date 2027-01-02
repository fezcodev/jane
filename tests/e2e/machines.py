"""Workspaces on machines that hc links to, each a second core on this host."""
import os, signal, time
from bed import Failed, same


def shells(t, name):
    return [x for x in t.client(name).call("terminal.list")["terminals"] if x["state"] == "live"]


def far_space(t, name="box", folder="/usr"):
    """A workspace on the linked machine, made by another program there."""
    c = t.client(name)
    term = c.call("terminal.run", argv=["/bin/sh", "-c", "echo I am $0 in $PWD; exec cat", name], cwd=folder, keep=True, size={"cols": 80, "rows": 24})["address"]
    c.change(lambda d: d["spaces"].append({"id": "sp1", "name": "far-work", "folder": folder, "tabs": [{"id": "tb1", "name": "", "root": {"id": "tb1", "type": "row", "children": [
        {"id": "p1", "type": "block", "content": {"terminal": term}}]}}]}))
    return c, term


def test_workspaces_of_a_linked_machine_show_and_work(t):
    t.link("box")
    c, term = far_space(t)
    t.ready()
    t.see("far-work")
    t.click(*t.find("far-work"))
    t.see("I am box in /usr")
    t.send("typed there\r")
    t.see("typed there\n.*typed there")
    # A new tab and a split belong to the machine of the workspace.
    t.act("v")
    t.until("a second terminal there", lambda: len(shells(t, "box")) == 2)
    t.act("c")
    t.until("a third terminal there", lambda: len(shells(t, "box")) == 3)
    same(len(t.terminals()), 4)
    t.until("the layout there", lambda: len(c.layout()[0]["spaces"][0]["tabs"]) == 2)
    layout, _ = c.layout()
    if "box/" in str(layout):
        raise Exception(f"ids with the name of the machine in the layout: {layout}")
    here, _ = t.client().layout()
    same(len(here["spaces"]), 1)
    # A new workspace too. Closing ends the terminals there.
    t.act("N")
    t.until("a second workspace there", lambda: len(c.layout()[0]["spaces"]) == 2)
    t.act("D")
    t.send("\r")
    t.until("one workspace there", lambda: len(c.layout()[0]["spaces"]) == 1)
    t.act("X")
    t.until("one tab there", lambda: len(c.layout()[0]["spaces"][0]["tabs"]) == 1)
    t.until("two terminals there", lambda: len(shells(t, "box")) == 2)


def test_passing_a_machine_with_the_keys_chooses_nothing(t):
    t.link("box")
    c, _ = far_space(t)
    t.ready()
    t.see("far-work")
    # Over the heading of the machine to its workspace, and away.
    t.act("w")
    t.send("\x1b[B")
    t.see("new · box")
    t.send("\x1b[B")
    t.gone("new · box")
    t.send("\x1b")
    t.act("c")
    t.until("a tab here", lambda: len(t.client().layout()[0]["spaces"][0]["tabs"]) == 2)
    same(len(c.layout()[0]["spaces"][0]["tabs"]), 1)


def test_a_command_in_the_tab_bar_runs_on_the_machine_that_shows(t):
    t.config('[ui]\ntab_bar_right = [{ type = "command", command = "cat $HOME/name", interval_seconds = 3600 }]\n')
    far = t.link("box")
    for root, name in ((t.root, "this-one"), (far, "the-far-one")):
        with open(root + "/name", "w") as f:
            f.write(name)
    far_space(t)
    t.ready()
    t.see("this-one$")
    t.click(*t.find("far-work"))
    t.see("the-far-one$")
    t.act("w")
    t.send("\x1b[A\x1b[A\r")
    t.see("this-one$")


def test_a_layout_with_an_id_twice_ends_nothing(t):
    t.ready()
    c = t.client()
    other = c.call("terminal.run", argv=["sleep", "300"], keep=True)["address"]

    def twin(d):
        pane = d["spaces"][0]["tabs"][0]["root"]["children"][0]
        d["spaces"].append({"id": "sp9", "name": "twin", "folder": "/", "tabs": [{"id": "tb9", "name": "", "root": {"id": "tb9", "type": "row", "children": [
            {"id": pane["id"], "type": "block", "content": {"terminal": other}}]}}]})

    c.change(twin)
    t.see("twin")
    t.act("x")
    t.see("same id")
    t.wait(0.5)
    same(len([x for x in t.terminals() if x["state"] == "live"]), 2)
    same(len(c.layout()[0]["spaces"]), 2)


def test_a_layout_that_cannot_be_read_is_left_alone(t):
    c = t.client()
    strange = {"spaces": [{"id": "sp", "name": "", "folder": "/", "tabs": [{"id": "tb", "name": "", "root": {"id": "r", "type": "spiral", "children": []}}]}]}
    c.call("doc.set", name="herdr-app", value=strange, version=0)
    t.start()
    t.see("spiral")
    t.act("N")
    t.wait(1)
    same(c.layout(), (strange, 1))
    same(t.terminals(), [])


def test_a_linked_machine_goes_away_and_comes_back(t):
    far = t.link("box")
    far_space(t)
    t.ready()
    t.click(*t.find("far-work"))
    t.see("I am box")
    # The line ends, and hc cannot start a new one.
    os.rename(far + "/bin", far + "/gone")
    t.kill_line(far)
    t.wait(4)
    t.see("far-work")
    t.see("I am box")
    if "line to box" in t.app.text():
        raise Failed("hc's note is in the last screen:\n" + t.app.text())
    t.send("lost")
    t.see("keys do not reach it")
    t.wait(1)
    t.send("\x02c")
    t.see("box is not connected")
    # Nothing else waits for it.
    t.act("w")
    t.send("\x1b[A\x1b[A\r")
    t.see(r"ready>$")
    t.send("echo ST''ILL\r")
    t.see("STILL")
    t.click(*t.find("far-work"))
    os.rename(far + "/gone", far + "/bin")
    t.wait(1)
    t.until("hc links again", lambda: t.client().call("machine.list")["machines"][0]["state"] == "connected", 40)
    t.wait(3)
    t.send("back\r")
    t.see("back\n.*back")


def test_the_finder_heads_workspaces_by_machine(t):
    t.link("box")
    far_space(t)
    t.ready()
    t.see("far-work")
    t.act("g")
    t.see(r"│ Local  ")
    t.see(r"│ box .*●")
    t.see(r"│   far-work")
    t.see("2 terminals")
    # The name of a machine finds what is on it.
    t.send("/box")
    t.see(r"1 terminal\b")
    t.gone(r"│ Local  ")
    t.send("\x1b[A\x1b[A\r")
    t.gone("Go to")
    t.see("I am box in /usr")
def test_nothing_waits_for_a_machine_that_hangs(t):
    t.link("box")
    c, _ = far_space(t)
    t.ready()
    t.click(*t.find("far-work"))
    t.see("I am box")
    pid = c.call("server.status")["pid"]
    os.kill(pid, signal.SIGSTOP)
    try:
        # A change there shows at once, and is written once the machine answers.
        t.act("T")
        t.send("\x15later\r")
        t.see("later", 1)
        t.act("c")
        t.act("p")
        t.act("w")
        t.send("\x1b[A\x1b[A\r")
        t.see(r"ready>$", 2)
        for n in range(10):
            began = time.monotonic()
            t.send(f"echo h''i{n}\r")
            t.see(f"^.*hi{n}", 1)
            if time.monotonic() - began > 0.5:
                raise Failed("typing waits")
        t.act("c")
        t.see(r"^.{27,40} 2 ", 3)
    finally:
        os.kill(pid, signal.SIGCONT)
    t.until("the name there", lambda: c.layout()[0]["spaces"][0]["tabs"][0]["name"] == "later", 20)
    t.until("the new tab there", lambda: len(c.layout()[0]["spaces"][0]["tabs"]) == 2, 20)


def test_a_slow_machine(t):
    t.link("box", slow=300)
    c, _ = far_space(t)
    t.ready()
    t.see("far-work", 20)
    t.click(*t.find("far-work"))
    t.see("I am box", 10)
    # What is typed for a new terminal goes to it, also before it is there.
    t.act("c")
    t.send("echo ty''ped\r")
    t.see(r"^.{26}.* 2 ", 1)
    t.see(r"^.{26}typed", 10)
    t.act("p")
    t.see("I am box")
    if "typed" in t.app.text():
        raise Failed("the old terminal got the keys:\n" + t.app.text())
    for key in "vcv":
        t.act(key)
    t.act("T")
    t.send("\x15named\r")
    t.until("three tabs there", lambda: len(c.layout()[0]["spaces"][0]["tabs"]) == 3, 20)
    t.until("five terminals there", lambda: len(shells(t, "box")) == 5, 20)
    t.wait(4)
    value, version = c.layout()
    panes = str(value).count("'block'")
    same((len(value["spaces"]), panes), (1, 5))
    t.wait(3)
    same(c.layout()[1], version)


def test_a_hidden_tab_first_shown_while_its_machine_is_away_loads_later(t):
    far = t.link("box")
    c, _ = far_space(t)
    term = c.call("terminal.run", argv=["/bin/sh", "-c", "seq -f 'line %g' 1 300; exec cat"], keep=True, size={"cols": 80, "rows": 24})["address"]

    def put(d):
        d["spaces"][0]["tabs"].append({"id": "tb2", "name": "", "root": {"id": "tb2", "type": "row", "children": [{"id": "p2", "type": "block", "content": {"terminal": term}}]}})

    c.change(put)
    t.ready()
    t.click(*t.find("far-work"))
    t.see("I am box")
    os.rename(far + "/bin", far + "/gone")
    t.kill_line(far)
    t.wait(4)
    t.act("n")
    t.see("line 300")
    os.rename(far + "/gone", far + "/bin")
    t.until("hc links again", lambda: t.client().call("machine.list")["machines"][0]["state"] == "connected", 40)
    t.wait(4)
    x, y = t.find("line 300")
    for _ in range(120):
        t.app.mouse(64, x, y - 2)
    t.see(r"line 1\b")


def test_the_last_workspace_here_makes_a_new_one_beside_a_linked_machine(t):
    t.link("box")
    far_space(t)
    t.ready()
    t.see("far-work")
    before = t.client().layout()[0]["spaces"][0]["id"]
    t.act("D")
    t.see(r"Close workspace\?")
    t.send("\r")
    t.until("another one", lambda: [s["id"] for s in t.client().layout()[0]["spaces"]] not in ([], [before]))
    t.until("its shell", lambda: len([x for x in t.terminals() if x["state"] == "live" and "/" not in x["address"]]) == 1)


def test_a_workspace_without_tabs_gets_one(t):
    t.link("box")
    c, _ = far_space(t)
    c.change(lambda d: d["spaces"].append({"id": "bare", "name": "bare-one", "folder": "", "tabs": []}))
    t.ready()
    t.click(*t.find("bare-one"))
    t.wait(1)
    t.see("far-work")
    t.config('[keys]\nmove_tab_next = "prefix+y"\n')
    t.act("R")
    t.see("reloaded config")
    for key in "yn\tpzlL":
        t.act(key)
    t.app.send("\x02rhjkl\x1b")
    t.wait(0.2)
    t.act("c")
    t.until("a tab in it", lambda: len([s for s in c.layout()[0]["spaces"] if s["id"] == "bare"][0]["tabs"]) == 1)


def test_jane_opens_on_the_linked_workspace_that_was_left(t):
    t.link("box")
    far_space(t)
    t.ready()
    t.click(*t.find("far-work"))
    t.see("I am box")
    t.act("v")
    t.see("┐┌")
    t.act("h")
    t.act("z")
    t.gone("┐┌")
    t.see("I am box")
    t.act("q")
    t.wait(1)
    t.start()
    t.see("I am box", 15)
    t.gone("┐┌")
    t.act("z")
    t.see("┐┌")


def test_a_popup_of_a_machine_that_went_away_can_be_left(t):
    t.config('[[keys.command]]\nkey = "prefix+y"\ntype = "popup"\ncommand = "echo POPUP; cat"\ndescription = "my popup"\n')
    far = t.link("box")
    far_space(t)
    t.ready()
    t.click(*t.find("far-work"))
    t.see("I am box")
    t.act("y")
    t.see("POPUP")
    os.rename(far + "/bin", far + "/gone")
    t.kill_line(far)
    t.wait(4)
    t.send("x")
    t.see(r"box is not connected\. ctrl\+b q closes the popup")
    t.act("q")
    t.gone("my popup")
    # jane itself is left as ever.
    t.click(*t.find("· ~"))
    t.see("ready>")
    os.rename(far + "/gone", far + "/bin")


def test_a_popup_that_a_hanging_machine_never_starts_can_be_left(t):
    t.config('[keys]\ndetach = "ctrl+alt+q"\n[[keys.command]]\nkey = "prefix+y"\ntype = "popup"\ncommand = "echo POPUP; cat"\ndescription = "my popup"\n')
    t.link("box")
    c, _ = far_space(t)
    t.ready()
    t.click(*t.find("far-work"))
    t.see("I am box")
    pid = c.call("server.status")["pid"]
    os.kill(pid, signal.SIGSTOP)
    try:
        t.act("y")
        t.see("my popup")
        t.wait(1.2)
        t.send("x")
        t.see(r"box does not answer\. ctrl\+b q closes the popup")
        t.act("q")
        t.gone("my popup")
        t.click(*t.find("· ~"))
        t.see("ready>")
    finally:
        os.kill(pid, signal.SIGCONT)


def test_a_popup_on_a_machine_that_hangs_can_be_left(t):
    t.config('[[keys.command]]\nkey = "prefix+y"\ntype = "popup"\ncommand = "echo over there; cat"\n')
    t.link("box")
    c, _ = far_space(t)
    t.ready()
    t.click(*t.find("far-work"))
    t.see("I am box")
    t.act("y")
    t.see("over there")
    t.send("typed\r")
    t.see("typed")
    pid = c.call("server.status")["pid"]
    os.kill(pid, signal.SIGSTOP)
    try:
        t.send("x")
        t.wait(1.3)
        t.send("x")
        t.see("box does not answer", 2)
        t.act("q")
        t.gone("over there", 2)
    finally:
        os.kill(pid, signal.SIGCONT)
