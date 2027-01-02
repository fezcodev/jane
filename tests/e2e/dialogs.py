"""The windows over the screen, by keys and by mouse, in large and in very small windows."""
import re, time
from bed import Failed, same

DOWN, UP, LEFT, RIGHT, ENTER, ESC = "\x1b[B", "\x1b[A", "\x1b[D", "\x1b[C", "\r", "\x1b"
# Width and height, down to where only a line has room.
SIZES = ((120, 34), (64, 20), (40, 10), (20, 6), (8, 4), (3, 2), (1, 1))


def esc(t):
    """Escape, and the time after which it is a key of its own."""
    t.send(ESC)
    t.wait(0.06)


def move(t, x, y):
    t.app.mouse(35, x, y)


def wheel(t, x, y, up=False):
    t.app.mouse(64 if up else 65, x, y)


def right(t, x, y):
    t.click(x, y, 2)


def press(t, label):
    """Clicks on what reads like this, once it is there."""
    t.see(label)
    x, y = t.find(label)
    t.click(x + 1, y)


def test_help_filters_and_scrolls(t):
    t.ready(cols=100, rows=20)
    t.act("?")
    t.see("keybinds")
    t.see("twice, it goes to the program")
    t.send("jjj")
    t.gone("twice, it goes to the program")
    t.send("kkk")
    t.see("twice, it goes to the program")
    t.send("\x1b[F")
    t.see("menu of a workspace")
    t.send("/")
    t.see("esc back")
    t.send("Settin")
    t.gone("focus the pane")
    t.see(r"s +settings")
    t.send("zzz")
    t.see("no matching keybinds")
    t.send("\x15\x1b[200~split\x1b[201~")
    t.see("split to the right")
    esc(t)
    t.see("esc close")
    t.see("twice, it goes to the program")
    esc(t)
    t.gone("keybinds")


def test_help_by_mouse(t):
    t.ready(cols=100, rows=20)
    t.act("?")
    t.see("twice, it goes to the program")
    for _ in range(3):
        wheel(t, 40, 10)
    t.gone("twice, it goes to the program")
    press(t, "press / to filter")
    t.see("esc back")
    t.send("zoom")
    t.see(r"z +zoom")
    press(t, " esc back")
    t.gone("esc back")
    press(t, " esc close")
    t.gone("keybinds")
    t.act("?")
    t.see("twice, it goes to the program")
    # The thumb of the scrollbar goes along with the mouse.
    x, y = t.find("▐")
    t.drag(x, y, x, 18)
    t.see("menu of a workspace")
    t.click(0, 0)
    t.gone("keybinds")


def test_goto_by_keys(t):
    t.ready()
    t.send("echo FI''RST\r")
    t.see("FIRST")
    t.act("N")
    t.gone("FIRST")
    t.wait(0.5)
    t.act("W")
    t.see("rename workspace")
    t.send("\x15other\r")
    t.see(r"^ . other")
    t.act("g")
    t.see(r"Go to")
    t.see("2 terminals")
    # Typed letters only search after the slash.
    t.send("/")
    t.send("other")
    t.see("1 terminal\\b")
    esc(t)
    t.see("/ other")
    t.send("\x7f")
    t.send("b")
    t.see("/ blocked")
    t.see("No matching")
    t.send("a")
    t.see("search agents")
    t.send(ENTER)
    t.see("FIRST")
    t.gone("Go to")
    t.act("g")
    t.see("Go to")
    # From one workspace to the next.
    t.send(RIGHT + ENTER)
    t.gone("FIRST")
    t.act("g")
    t.see("Go to")
    t.send("kk" + ENTER)
    t.see("FIRST")
    t.act("g")
    t.see("Go to")
    t.send("q")
    t.gone("Go to")


def test_goto_by_mouse(t):
    t.ready()
    t.send("echo FI''RST\r")
    t.act("c")
    t.gone("FIRST")
    t.act("g")
    t.see("Go to")
    t.click(0, 33)
    t.gone("Go to")
    t.act("g")
    t.see("Go to")
    x, y = t.find("├─")
    move(t, x + 5, y)
    t.see(r"~ / 1 / t1")
    t.click(x + 5, y)
    t.see("FIRST")
    t.gone("Go to")


def test_rename_edits_like_herdr(t):
    t.ready()
    t.act("T")
    t.see("rename tab")
    # The name is there and can be edited: ctrl+w takes a word, ctrl+y brings it back.
    t.send("\x15one two three\x17\x17\x19")
    t.see("│ one two ")
    t.send("\x01ab\x1b[200~c\nd\x1b[201~")
    t.see("│ abc done two ")
    t.send(ENTER)
    t.see(r"^.{26} +abc done two ")
    t.act("T")
    t.see("rename tab")
    press(t, r"\^c clear")
    t.gone("│ abc done two")
    press(t, "↵ save")
    t.gone("rename tab")
    t.see(r"^.{27,30} 1 ")
    t.act("P")
    t.see("rename pane")
    t.send("logs\r")
    t.gone("rename pane")
    t.act("v")
    t.see(r"┌ logs ")
    t.act("T")
    t.see("rename tab")
    press(t, "esc cancel")
    t.gone("rename tab")


def test_a_new_tab_asks_for_its_name(t):
    t.ready()
    t.app.send("\x02c")
    t.see("new tab")
    # What is typed takes the place of the suggestion.
    t.send("logs\r")
    t.see(r"^.{26}.* logs ")
    t.app.send("\x02c")
    t.see("new tab")
    esc(t)
    t.gone("new tab")
    same(len(t.terminals()), 2)


def test_the_last_pane_of_a_workspace_asks_before_it_goes(t):
    t.ready()
    t.act("x")
    t.see(r"Close workspace\?")
    t.see("~ — 1 pane")
    t.send("x")
    t.see(r"Close workspace\?")
    press(t, "esc cancel")
    t.gone(r"Close workspace\?")
    t.see("ready>")
    t.act("x")
    t.see(r"Close workspace\?")
    # A no by key leads to the workspaces, to choose another one.
    t.send("\x1b")
    t.see("NAVIGATE")
    t.send("\x1b")
    t.gone("NAVIGATE")
    t.act("X")
    t.see(r"Close workspace\?")
    press(t, "↵ confirm")
    t.gone("ready>")
    t.leave()
    t.config("[ui]\nconfirm_close = false\n")
    t.ready()
    t.act("D")
    t.gone("ready>")


def test_settings(t):
    t.config('[theme]\nname = "terminal"\n')
    t.ready()
    t.act("s")
    t.see("settings")
    t.see(r"▸ terminal ✓")

    def title():
        x, y = t.find("settings")
        fg = t.app.cells()[y][x][1].fg
        return fg.r, fg.g, fg.b

    def word(text):
        x, y = t.find(text)
        fg = t.app.cells()[y][x][1].fg
        return fg.r, fg.g, fg.b

    # A theme shows while it is chosen, and goes again with the section.
    before = title()
    # Until nothing else has the sidebar drawn again.
    t.wait(1.5)
    t.send("jjjj")
    t.see(r"▸ nord")
    t.until("the colors of the theme", lambda: title() == (0xEC, 0xEF, 0xF4))
    t.until("also around the panes", lambda: word("agents") == (0x4C, 0x56, 0x6A), 0.5)
    t.send(RIGHT)
    t.see("color dots")
    t.until("the colors from before", lambda: title() == before)
    t.send("j" + ENTER)
    t.see(r"distinct symbols.* ✓")
    press(t, " toasts ")
    press(t, "in jane")
    t.see("in jane ✓")
    press(t, " sound ")
    t.see(r"▸ on ✓")
    t.send(LEFT + LEFT)
    t.see(r"▸ terminal ✓")
    # The theme is the last that one picks.
    press(t, "▸ terminal")
    t.send("jjjj" + ENTER)
    t.gone("settings")
    with open(t.root + "/config/jane/config.toml") as f:
        text = f.read()
    same([x in text for x in ('name = "nord"', 'status_indicators = "symbols"', 'delivery = "herdr"')], [True] * 3)
    t.act("s")
    t.see(r"▸ nord ✓")
    press(t, "esc close")
    t.gone("settings")


def test_windows_work_by_mouse_in_a_small_window(t):
    t.ready(cols=40, rows=12)
    t.act("T")
    t.see("rename tab")
    t.send("\x15small")
    press(t, "save|rename$|↵")
    t.gone("rename tab")
    t.act("c")
    t.wait(0.5)
    t.act("s")
    press(t, "indicators")
    press(t, "distinct")
    t.see("distinct.*✓")
    press(t, "esc close")
    t.act("g")
    t.see("small")
    press(t, "small")
    t.gone("Go to")
    t.see("ready>")
    t.act("?")
    x, y = 20, 6
    before = t.app.text()
    wheel(t, x, y)
    t.until("the keys scroll", lambda: t.app.text() != before)
    press(t, "esc close")
    t.act("a")
    t.wait(0.3)
    t.click(5, 5)
    t.see("ready>")
    right(t, 20, 6)
    press(t, "Split right|Split vertically|Split")
    t.see(r"[$#%] *│?$")
    t.wait(0.5)
    t.act("D")
    t.see(r"Close workspace\?")
    press(t, "esc cancel")
    t.gone(r"Close workspace\?")
    same(len([x for x in t.terminals() if x["state"] == "live"]), 3)


def test_menus_by_keys_and_mouse(t):
    t.ready()
    right(t, 60, 10)
    t.see("Rename pane")
    t.see("Close pane")
    t.send(DOWN + ENTER)
    t.see("┐┌")
    t.wait(0.5)
    # On another pane than the focused one there is something to swap with.
    right(t, 40, 10)
    t.see("Swap with focused pane")
    press(t, "Copy terminal ID")
    t.gone("Rename pane")
    t.see("copied to clipboard")
    right(t, 40, 10)
    press(t, "Swap with focused pane")
    t.see(r"││(?!ready>)[^│ ][^│]*││ready>")
    right(t, 100, 10)
    press(t, "Close pane")
    t.gone("┐┌")
    t.see("new")
    # The tab and the workspace.
    right(t, 29, 0)
    t.see("New tab")
    t.send(DOWN + ENTER)
    t.see("rename tab")
    t.send("\x15work\r")
    t.see(r"^.{26} +work ")
    x, y = t.find("· ~")
    right(t, x, y)
    press(t, "Rename")
    t.see("rename workspace")
    t.send("\x15home\r")
    t.see("· home")
    right(t, x, y)
    press(t, "Close")
    t.see("home — 1 pane")
    esc(t)
    t.gone("home — 1 pane")


def test_a_menu_keeps_to_the_window(t):
    t.ready()
    right(t, 119, 33)
    t.see("Close pane")
    for cols, rows in SIZES[1:]:
        t.app.resize(cols, rows)
        t.wait(0.2)
    t.app.resize(120, 34)
    t.see("Close pane")
    esc(t)
    t.gone("Close pane")


def test_right_clicks_for_the_program(t):
    t.ready()
    right(t, 60, 10)
    press(t, "Send right-clicks")
    t.until("the label", lambda: t.call("terminal.list")["terminals"][0]["labels"].get("herdr.right-click") == "program")
    # Without a program that wants the mouse there is still the menu.
    right(t, 60, 10)
    t.see("Use jane's right-click menu")
    esc(t)
    t.send("printf '\\033[?1000h\\033[?1006h'; cat -v\r")
    t.wait(0.5)
    right(t, 60, 10)
    t.see(r"\^\[\[<2;35;\d+M")


def test_every_window_opens_in_a_window_of_any_size(t):
    t.ready()
    t.act("v")
    t.see("┐┌")
    t.app.send("\x02c")
    t.see("new tab")
    t.send(ENTER)
    t.wait(0.5)
    for cols, rows in SIZES:
        t.app.resize(cols, rows)
        for key in "?gsaTWPDXc":
            t.app.send("\x02" + key)
            t.wait(0.08)
            for x, y in ((cols // 2, rows // 2), (cols - 1, rows - 1)):
                move(t, x, y)
                wheel(t, x, y)
            t.send(DOWN + UP + RIGHT + LEFT)
            esc(t)
            esc(t)
        right(t, cols // 2, rows // 2)
        t.wait(0.05)
        t.send(DOWN)
        esc(t)
    t.app.resize(120, 34)
    t.see("ready>")
    if re.search("esc close|Go to|esc cancel", t.app.text()):
        raise Failed("a window stays")


def test_windows_open_in_one_size_and_shrink(t):
    t.ready()
    for key in "?gsaTD":
        t.act(key)
        t.wait(0.1)
        for cols, rows in SIZES[1:]:
            t.app.resize(cols, rows)
            t.wait(0.05)
        t.app.resize(120, 34)
        t.wait(0.1)
        esc(t)
    t.see("ready>")


def test_the_wall(t):
    t.ready()
    t.send("echo FI''RST\r")
    t.act("c")
    t.wait(0.5)
    t.send("echo SEC''OND\r")
    t.see("SECOND")
    t.act("a")
    t.see("FIRST")
    t.see("SECOND")
    t.see("2 terminals")
    t.send("h" + ENTER)
    t.gone("SECOND")
    t.see("FIRST")
    # Anywhere on a terminal opens it.
    t.act("a")
    t.see("SECOND")
    x, y = t.find("SECOND")
    move(t, x + 3, y + 4)
    t.click(x + 3, y + 4)
    t.gone("FIRST")
    t.see("SECOND")
    t.act("a")
    t.see("FIRST")
    t.send("?")
    t.see("keybinds")
    esc(t)
    t.gone("keybinds")
    t.see("FIRST")
    press(t, "esc close")
    t.gone("FIRST")


def test_the_wall_filters_and_scrolls(t):
    t.ready(cols=100, rows=24)
    for n in range(14):
        t.call("terminal.run", argv=["sh", "-c", f"echo this-is-{n}; exec sleep 600"], labels={"herdr.space": "sp-wall", "herdr.tab": f"tb-{n}"}, keep=True)
    t.until("all have a pane", lambda: re.search(r"15 terminals", t.app.text()) or t.act("a") or t.wait(0.3) or "15 terminals" in t.app.text() or esc(t), 15)
    t.see("▐")
    t.send("G")
    t.see("this-is-13")
    t.send("\x1b[H")
    t.see("ready>")
    # The live view goes on while it is open.
    for _ in range(6):
        wheel(t, 50, 10)
    t.see("this-is-13")
    t.send("/t7")
    t.see("1 of 15")
    esc(t)
    t.send("\x7f")
    t.see("15 terminals")
    esc(t)
    t.gone("15 terminals")


def test_the_wall_counts_states(t):
    t.ready()
    t.send("sleep 1; printf '\\033]9;x\\007'\r")
    t.call("terminal.run", argv=["sh", "-c", "printf '\\033]7501;state=blocked\\007'; exec sleep 600"], labels={"herdr.space": "sp-wall", "herdr.tab": "tb-1"}, keep=True)
    t.wait(3)
    t.act("a")
    t.see("2 terminals")
    t.see("blocked")
    press(t, "1 blocked")
    t.see("1 of 2")
    press(t, "1 blocked")
    t.see("2 terminals")


def test_goto_stays_fast_with_200_tabs(t):
    t.ready()
    me = t.terminals()[0]["address"]
    spaces = [{"id": f"s{i}", "name": f"space {i}", "folder": "/", "tabs": [{"id": f"s{i}t{j}", "name": f"tab {i}-{j}", "root": {"id": f"r{i}-{j}", "type": "row", "children": [{"id": f"p{i}-{j}", "type": "block", "content": {}}]}} for j in range(10)]} for i in range(20)]
    doc = t.call("doc.get", name="herdr-app")
    t.call("doc.set", name="herdr-app", version=doc["version"], value={"spaces": doc["value"]["spaces"] + spaces})
    t.see("space 1")
    t.act("g")
    t.see("201 terminals")
    t.send("/")
    start = time.time()
    for letter in "tab 17-3":
        t.send(letter)
        t.app.pump(0.02)
    t.see("1 terminal\\b")
    took = time.time() - start
    if took > 2:
        raise Failed(f"eight letters took {took:.2f} s")
    t.send(ENTER)
    t.see("layout block")
    same(me, t.terminals()[0]["address"])


def test_the_wall_has_its_room_with_the_tabs_at_the_bottom(t):
    t.config('[ui]\ntab_bar_position = "bottom"\n')
    t.ready()
    t.act("a")
    t.see("1 terminals|1 terminal")
    t.see(r"┌ . ~.*┐")
    t.see("ready>")


def test_closing_a_tab_that_moved_meanwhile_asks_again_when_it_has_more(t):
    t.ready()
    t.act("X")
    t.see("Close workspace\\?")
    t.see("— 1 pane")
    term = t.call("terminal.run", argv=["cat"], keep=True, size={"cols": 80, "rows": 24})["address"]
    other = t.call("terminal.run", argv=["cat"], keep=True, size={"cols": 80, "rows": 24})["address"]
    block = lambda name, address: {"id": name, "type": "block", "content": {"terminal": address}}

    def move(d):
        tab = d["spaces"][0]["tabs"].pop()
        tab["root"]["children"].append(block("px", term))
        d["spaces"].pop(0)
        d["spaces"].append({"id": "spx", "name": "elsewhere", "folder": "/", "tabs": [{"id": "tby", "name": "", "root": {"id": "tby", "type": "row", "children": [block("py", other)]}}, tab]})
    t.client().change(move)
    t.wait(0.5)
    t.send("\r")
    t.see("Close tab\\?")
    t.see("elsewhere — 2 panes")
    same(len([x for x in t.terminals() if x["state"] == "live"]), 3)
    t.send("\r")
    t.gone("Close tab")
    t.until("only that tab ends", lambda: [x["address"] for x in t.terminals() if x["state"] == "live"] == [other])


def test_closing_asks_again_when_there_is_more_to_close(t):
    t.ready()
    t.act("D")
    t.see("Close workspace\\?")
    t.see("— 1 pane")
    term = t.call("terminal.run", argv=["cat"], keep=True, size={"cols": 80, "rows": 24})["address"]
    t.client().change(lambda d: d["spaces"][0]["tabs"].append({"id": "tbx", "name": "", "root": {"id": "tbx", "type": "row", "children": [{"id": "px", "type": "block", "content": {"terminal": term}}]}}))
    t.wait(0.5)
    t.send("\r")
    t.see("— 2 panes")
    same(len([x for x in t.terminals() if x["state"] == "live"]), 2)
    t.send("\x1b")
    t.gone("Close workspace")
