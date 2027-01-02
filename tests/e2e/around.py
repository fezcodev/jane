"""What is around the panes: the sidebar, the tab bar, the borders and the narrow layout."""
import os, re
from bed import same


def says(state, app="pi", title=""):
    """A program that tells its state, as agents do."""
    head = f"printf '\\033]0;{title}\\007'; " if title else ""
    return f"{head}printf '\\033]7501;state={state}:app={app}\\033\\\\'; clear; echo {app} is here; exec cat"


def fill(t, spaces, kids=()):
    """Gives the core a layout: names of workspaces, each with its tabs, each a name and the lines of its panes."""
    c, doc, n = t.client(), [], 0
    for i, (name, tabs) in enumerate(spaces):
        folder = f"{t.root}/{name.replace(' ', '-')}"
        os.makedirs(folder, exist_ok=True)
        out = []
        for j, (label, panes) in enumerate(tabs):
            blocks = []
            for line in panes:
                n += 1
                more = {"labels": line[1]} if isinstance(line, tuple) else {}
                a = c.call("terminal.run", line=line[0] if more else line, cwd=folder, keep=True, size={"cols": 80, "rows": 24}, **more)["address"]
                blocks.append({"id": f"p{n}", "type": "block", "content": {"terminal": a}})
                for parent, name_of, program in kids:
                    if parent == n:
                        c.call("terminal.run", line=program, cwd=folder, keep=True, parent=a, outlive_parent=True, name=name_of, size={"cols": 80, "rows": 24})
            out.append({"id": f"t{i}-{j}", "name": label, "root": {"id": f"r{i}-{j}", "type": "row", "children": blocks}})
        doc.append({"id": f"s{i}", "name": name, "folder": folder, "tabs": out})
    c.change(lambda d: d.update({"spaces": doc}))
    return c


def side(t, width=25):
    """The rows of the sidebar without the spaces at their ends."""
    return [line[:width].rstrip() for line in t.app.lines()]


def order(t, names):
    """The names as the sidebar lists its workspaces."""
    above = side(t)[:next(i for i, line in enumerate(side(t)) if line.startswith("──"))]
    return [n for line in above for n in names if line.endswith(n)]


PLAIN = "echo plain; exec cat"
THREE = [("one", [("", [PLAIN])]), ("two", [("", [PLAIN])]), ("three", [("", [PLAIN])])]


def test_agents_show_with_what_they_started(t):
    fill(t, [("shop", [("", [says("working"), says("blocked", "claude-code")]), ("tests", [PLAIN])]), ("blog", [("", [says("idle", "codex")])])],
         [(1, "scout", says("working")), (1, "painter", says("blocked"))])
    t.start()
    t.see("─ ● painter")
    same(b"ERROR" in t.app.raw, False)
    at = t.find("agents")[1]
    same([x.strip() for x in side(t)[at + 2:at + 10]], ["● shop · 1", "pi", "├─ ● scout", "└─ ● painter", "● shop · 1", "claude", "○ blog", "codex"])
    # A click goes there, and the heading sorts by what is most urgent.
    t.click(5, at + 9)
    t.see("│codex is here")
    t.click(*t.find("grouped"))
    t.see("priority")
    same([x.strip() for x in side(t)[at + 2:at + 4]], ["● shop · 1", "claude"])


def test_own_rows_and_rules_of_the_sidebar(t):
    t.config("""
[ui]
status_indicators = "symbols"
[ui.sidebar.spaces]
row_gap = 1
rows = [["workspace", "state_text"]]
[ui.sidebar.agents]
rows = [["state_icon", { token = "state_text", rules = [{ equals = "idle", hide = true }] }, "$ticket"], ["terminal_title_stripped"]]
[ui.sidebar.agents.rows_by_agent]
codex = [["agent", "workspace"]]
""")
    fill(t, [("shop", [("", [(says("blocked", title="⠋ Reading"), {"ticket": "T-17"}), (says("idle"), {"ticket": "T-18"})])]), ("blog", [("", [says("idle", "codex")])])])
    t.start()
    t.see("T-18")
    top = t.find("shop")[1]
    same([re.sub(" +", " ", x.strip()) for x in side(t)[top:top + 3]], ["shop · blocked", "", "blog · idle"])
    at = t.find("agents")[1]
    same([re.sub(" +", " ", x.strip()) for x in side(t)[at + 2:at + 6]], ["× blocked · T-17", "Reading", "○ T-18", "codex · blog"])


def test_the_sidebar_folds_to_a_rail_and_back(t):
    fill(t, [("shop", [("", [says("blocked")])]), ("blog", [("", [PLAIN])])])
    t.start()
    t.see("shop")
    t.act("b")
    t.see(r"^1 ● ?│")
    t.see(r"^2 · ?│")
    t.click(1, t.find("^2 ")[1])
    t.see("│plain")
    t.click(*t.find("»"))
    t.see("shop")


def test_a_collapsed_sidebar_can_be_gone(t):
    t.config('[ui]\nsidebar_start_collapsed = true\nsidebar_collapsed_mode = "hidden"\n')
    fill(t, THREE)
    t.start()
    t.see("plain")
    same(t.app.lines()[1][:5], "plain")
    t.act("b")
    t.see("three")


def test_the_edges_of_the_sidebar_follow_the_mouse(t):
    fill(t, [(f"space {i}", [("", [says("idle")])]) for i in range(12)])
    t.start()
    t.see("space 3")
    t.drag(25, 10, 31, 10)
    t.see(r"^.{31}│")
    t.drag(31, 10, 60, 10)
    t.see(r"^.{35}│")
    t.wait(0.5)
    t.click(35, 10)
    t.click(35, 10)
    t.see(r"^.{25}│")
    line = t.find("^──")[1]
    t.drag(5, line, 5, line - 6)
    t.until("the line between the lists moved", lambda: t.find("^──")[1] == line - 6)
    # The wheel scrolls the list that it is over.
    at = t.find("agents")[1]
    first = side(t)[at + 2]
    t.app.mouse(65, 5, at + 5)
    t.until("the agents scrolled", lambda: side(t)[at + 2] != first)
    t.see("^ . space 0")


def test_workspaces_and_tabs_move_by_the_mouse(t):
    c = fill(t, [*THREE[:2], ("three", [("red", [PLAIN]), ("green", [PLAIN]), ("blue", [PLAIN])])])
    t.start()
    t.see("three")
    names = ["one", "two", "three"]
    same(order(t, names), names)
    t.drag(4, t.find("three")[1], 4, t.find("one")[1] - 1)
    t.until("three is first", lambda: order(t, names) == ["three", "one", "two"])
    t.click(4, t.find("three")[1])
    t.see("red .*green .*blue")
    (x, y), (to, _) = t.find("red"), t.find("blue")
    t.drag(x, y, to, y)
    t.see("green .*blue .*red")
    t.until("hc has it too", lambda: [tab["name"] for tab in c.layout()[0]["spaces"][0]["tabs"]] == ["green", "blue", "red"])


def test_more_tabs_than_fit(t):
    fill(t, [("many", [(f"tab number {i}", [f"echo this is {i}; exec cat"]) for i in range(1, 13)])])
    t.start()
    t.see(r"<   tab number 1 .*>  \+")
    t.gone("tab number 12")
    x, y = t.find(r">  \+")
    for _ in range(12):
        t.click(x, y)
    t.see("tab number 12 ")
    t.gone("tab number 1 ")
    # Going to one brings it into view.
    t.act("1")
    t.see("tab number 1 ")
    t.app.mouse(65, 60, 0)
    t.see("this is 2")


def test_entries_at_the_end_of_the_tab_bar(t):
    t.config('[ui]\ntab_bar_position = "bottom"\ntab_bar_right_separator = " | "\ntab_bar_right = [{ type = "zoom" }, { type = "text", text = "hello" }, { type = "datetime", format = "year %Y" }, { type = "command", command = "echo one; echo from a program" }]\n')
    fill(t, [("one", [("", [PLAIN, PLAIN])])])
    t.start()
    t.see(r"hello \| year 2\d{3} \| from a program$")
    same(t.find("hello")[1], t.app.rows - 1)
    t.act("z")
    t.see(r"ZOOM.* \| hello")
    # The wall takes the place of the panes and of the bar.
    t.act("a")
    t.see(r"^.{26} 2 terminals")
    t.see(r"^.{26}┌ . one")


def test_borders(t):
    fill(t, [("one", [("", [PLAIN, PLAIN])])])
    for settings, want in (("", r"^.{26}┌─+┐┌─+┐$"), ("pane_gaps = false", r"^.{26}┌─+┬─+┐$"), ("pane_gaps = false\npane_outer_borders = false", r"^.{26}plain +│plain"), ('pane_borders = "off"', r"^.{26}plain {20,}plain")):
        t.config(f"[ui]\n{settings}\n")
        t.start()
        t.see(want)


def test_a_narrow_window_has_a_header_and_a_list(t):
    fill(t, [("shop", [("", [says("blocked")]), ("tests", [PLAIN])]), ("blog", [("", [says("idle", "codex")])])], [(1, "scout", says("working"))])
    t.start(cols=48, rows=30)
    t.see("switch")
    t.see("pi is here")
    t.click(*t.find("switch"))
    for want in ("close", "scout", r"\+ new workspace", "blog", "detach"):
        t.see(want)
    t.click(*t.find("idle · codex"))
    t.see("codex is here")
    t.gone("close")
    # The same list by keys.
    t.act("w")
    t.see("close")
    t.send("\x1b[A\r")
    t.see("pi is here")
    # What a program prints behind the list is there when it closes.
    t.act("w")
    t.see("close")
    agent = next(x["address"] for x in t.terminals() if "pi is here" in t.hc("read", x["address"]))
    t.call("terminal.keys", terminal=agent, keys=[*"behind", "enter"])
    t.wait(0.5)
    t.send("\x1b")
    t.see("behind")


def test_what_no_row_shows_draws_nothing(t):
    c = fill(t, [(f"space {i}", [("", ["printf '\\033]7501;state=idle:app=pi\\033\\\\'; while read -r state; do printf '\\033]7501;state=%s:app=pi\\033\\\\' $state; done"])]) for i in range(30)])
    far = c.layout()[0]["spaces"][-1]["tabs"][0]["root"]["children"][0]["content"]["terminal"]
    near = c.layout()[0]["spaces"][1]["tabs"][0]["root"]["children"][0]["content"]["terminal"]
    t.start()
    t.see("○ space 1 ")
    t.wait(1.5)
    sent = t.app.bytes
    for state in ("working", "blocked", "idle"):
        c.call("terminal.keys", terminal=far, keys=[*state, "enter"])
        t.wait(0.3)
    drawn = t.app.raw[len(t.app.raw) - (t.app.bytes - sent):]
    c.call("terminal.keys", terminal=near, keys=[*"working", "enter"])
    t.see("● space 1 ")
    same(drawn, b"")


def test_without_the_mouse(t):
    t.config("[ui]\nmouse_capture = false\n")
    fill(t, THREE)
    t.start()
    t.see("three")
    same([x for x in (b"?1000h", b"?1002h", b"?1003h") if x in t.app.raw], [])
    t.gone(" menu")


def test_an_empty_layout_says_what_to_do(t):
    t.config("[ui]\nlogo_motion = false\n")
    c = fill(t, THREE)
    t.start()
    t.see("three")
    c.change(lambda d: d.update({"spaces": []}))
    t.see("new workspace")
    t.gone("three")


def test_the_list_opens_in_a_narrow_window_without_workspaces(t):
    t.config("[ui]\nlogo_motion = false\n")
    c = fill(t, THREE)
    t.start(cols=48, rows=30)
    t.see("plain")
    t.wait(1)
    c.change(lambda d: d.update({"spaces": []}))
    t.gone("plain")
    t.wait(0.5)
    t.click(*t.find("switch"))
    t.see("close")
    t.click(*t.find(r"\+ new workspace"))
    t.until("a workspace", lambda: len(c.layout()[0]["spaces"]) == 1)


def test_the_colors_around_the_panes_follow_the_terminal(t):
    t.config('[theme]\nname = "terminal"\nauto_switch = true\nlight_name = "nord"\n[theme.custom]\ngreen = "#010203"\n[theme.custom.light]\ngreen = "#040506"\n[ui]\nlogo_motion = false\n')
    fill(t, [("shop", [("", [says("idle")])])])
    t.start()
    t.see("○ shop")
    x, y = t.find("○ shop")

    def dot():
        fg = t.app.cells()[y][x][1].fg
        return fg.r, fg.g, fg.b

    t.until("the dark color", lambda: dot() == (1, 2, 3))
    t.wait(0.5)
    t.send("\x1b[?997;2n")
    t.until("the light color", lambda: dot() == (4, 5, 6))


def test_closing_an_agent_ends_its_helpers_but_not_the_jobs_of_a_shell(t):
    t.config("[ui]\nconfirm_close = false\n")
    fill(t, [("one", [("", [says("working")]), ("", [PLAIN]), ("", [PLAIN])])], [(1, "scout", says("working")), (2, "server", PLAIN)])
    t.start()
    t.see("pi is here")
    live = lambda: sorted(x.get("name") or "" for x in t.terminals() if x["state"] == "live")
    same(live(), ["", "", "", "scout", "server"])
    t.act("x")
    t.until("the agent and its helper ended", lambda: live() == ["", "", "server"])
    t.see("│plain")
    t.act("x")
    t.until("the shell ended", lambda: len(live()) == 2)
    t.wait(0.5)
    same(live(), ["", "server"])


def test_an_agent_that_finishes_behind_the_list_is_not_seen(t):
    line = "printf '\\033]7501;state=working:app=pi\\033\\\\'; echo ready; read x; printf '\\033]7501;state=idle:app=pi\\033\\\\'; exec cat"
    c = fill(t, [("one", [("", [line])])])
    agent = c.layout()[0]["spaces"][0]["tabs"][0]["root"]["children"][0]["content"]["terminal"]
    label = lambda: t.call("terminal.get", terminal=agent)["labels"].get("herdr.seen")
    t.start(cols=48, rows=30)
    t.see("ready")
    t.wait(0.6)
    before = label()
    t.act("w")
    t.see("close")
    c.call("terminal.keys", terminal=agent, keys=["enter"])
    t.see("done")
    t.wait(0.8)
    same(label(), before)
    t.send("\x1b")
    t.until("it counts as seen", lambda: label() != before)
