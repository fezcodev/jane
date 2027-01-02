"""What happens inside one pane: typing, full-screen programs, the scrollback, copying, pasting."""
import shutil, time
from bed import Failed, same


def test_first_start_makes_a_workspace_with_a_shell(t):
    t.ready()
    t.send("echo one two three\r")
    t.see(r"^.{26}one two three")
    same(len(t.terminals()), 1)


def test_drag_copies_and_marks(t):
    t.ready()
    t.send("echo one two three\r")
    t.see(r"^.{26}one two three")
    x, y = t.find(r"(?<=^.{26})one two three")
    t.drag(x + 4, y, x + 12, y)
    same(t.copied(), "two three")


def test_double_click_copies_a_word(t):
    t.ready()
    t.send("echo alpha beta-gamma delta\r")
    t.see(r"^.{26}alpha")
    x, y = t.find(r"(?<=^.{26}alpha )beta")
    t.click(x + 2, y)
    t.click(x + 2, y)
    same(t.copied(), "beta-gamma")


def test_scrollback(t):
    t.ready()
    t.send("seq 1 500\r")
    t.see(r"^.{26}500")
    for _ in range(5):
        t.app.mouse(64, 60, 10)
    t.see(r"^.{26}460")
    t.send("x")
    t.see(r"ready> x")


def test_less_scrolls_with_the_wheel_and_gives_the_screen_back(t):
    t.ready()
    t.send("seq 1 100 | less\r")
    t.see(r"^.{26}1 *$")
    t.app.mouse(65, 60, 10)
    t.gone(r"^.{26}1 *$")
    t.see(r"^.{26}4 *$")
    t.send("q")
    t.see(r"ready> *[▐▕]?$")


def test_vim(t):
    if not shutil.which("vim"):
        return
    t.ready()
    t.send("vim -u NONE -c 'set mouse=a nu' +'normal iabc'\r")
    t.see(r"1 abc")
    t.send("\x1b")
    t.wait(0.3)
    t.send(":q!\r")
    t.see(r"ready>$")


def test_paste_stays_one_piece(t):
    t.ready()
    t.send("cat\r")
    t.wait(0.3)
    t.send("\x1b[200~first\nsecond\x1b[201~")
    t.see(r"^.{26}second")


def test_wide_characters_and_clusters(t):
    t.ready()
    t.send("printf '漢字|\\n'; printf 'a\\xcc\\x81|\\n'\r")
    t.see("^.{26}漢 ?字 ?\\|")
    t.see("^.{26}a\u0301\\|")


def test_a_flood_ends_with_the_right_screen(t):
    t.ready()
    t.send("seq -f %.0f 1 3000000; echo DO''NE\r")
    t.see(r"^.{26}3000000 *[▐▕]?\n.{26}DONE", 60)


def test_search_in_copy_mode(t):
    t.ready()
    t.send("echo nee''dle one; seq 500; echo NEE''DLE two\r")
    t.see(r"^.{26}NEEDLE two")
    t.act("[")
    t.see(r" COPY ")
    t.send("/needlex\x7f\r")
    t.see(r"n/N repeat 1/2 ")
    t.see(r"^.{26}needle one")
    t.send("n")
    t.see(r"^.{26}NEEDLE two")
    t.see(r" repeat 2/2 ")
    t.send("?seq")
    t.see(r" COPY  \?seq +enter search  esc cancel")
    t.send("\x1b")
    t.see(r" repeat 2/2 ")
    t.send("v$y")
    same(t.copied(), "NEEDLE two")
    t.gone(r" COPY ")


def colored(t, text, line=-1):
    """The backgrounds under the last place, or the one of that number, where this text stands."""
    found = []
    for row in t.app.cells():
        words = "".join(c[0] or " " for c in row)
        at = words.find(text, 26)
        if at >= 0:
            found.append([c[2] for c in row[at:at + len(text)]])
    return found[line]


def test_a_search_marks_every_match_in_view(t):
    t.ready()
    t.send("clear; echo fi''sh one; echo two fi''sh\r")
    t.see(r"^.{26}two fish")
    same(set(colored(t, "fish")), {None})
    t.act("[")
    t.send("?fish\r")
    t.see(r" repeat 2/2 ")
    here, other = colored(t, "fish"), colored(t, "fish", 0)
    same((len(set(here)), len(set(other))), (1, 1))
    if here[0] == other[0] or None in (here[0], other[0]):
        raise Failed(f"the match {here} looks like the others {other}")
    t.send("\x1b")
    t.until("no marks", lambda: set(colored(t, "fish", 0)) == {None})


def test_copy_mode_by_words_and_lines_comes_back_after_the_prefix(t):
    t.ready()
    t.send("clear; echo alpha beta.gamma delta\r")
    t.see(r"^.{26}alpha beta")
    t.act("[")
    t.send("k0wvEy")
    same(t.copied(), "beta.gamma")
    t.act("[")
    t.send("kw")
    t.act("?")
    t.see("keybinds")
    t.send("\x1b")
    t.see(r" COPY ")
    t.wait(.1)
    # The prefix twice goes to the program, and copy mode stays.
    t.act("\x02")
    t.wait(.3)
    t.see(r" COPY ")
    t.send("Vy")
    same(t.copied(), "alpha beta.gamma delta")


def test_double_click_and_what_stays_marked(t):
    t.ready()
    t.send("clear; echo 'open \"a dir/file x\" now'\r")
    t.see(r"^.{26}open ")
    x, y = t.find(r"(?<=^.{26}open .)a dir")
    t.click(x + 8, y)
    t.click(x + 8, y)
    same(t.copied(), "a dir/file x")
    t.until("the mark goes", lambda: set(colored(t, "a dir/file x")) == {None}, 2)


def test_a_selection_waits_for_ctrl_c(t):
    t.config("[ui]\ncopy_on_select = false\n")
    t.ready()
    t.send("clear; echo one two three\r")
    t.see(r"^.{26}one two")
    x, y = t.find(r"(?<=^.{26}one )two")
    t.drag(x, y, x + 2, y)
    t.until("the mark stays", lambda: None not in colored(t, "two"))
    t.send("\x03")
    same(t.copied(), "two")
    t.until("the mark goes", lambda: set(colored(t, "two")) == {None})
    prompts = lambda: t.app.text().count("ready>")
    same(prompts(), 1)
    t.send("\x03")
    t.until("a new prompt", lambda: prompts() == 2)


def test_shift_selects_where_the_program_has_the_mouse(t):
    t.ready()
    t.send("clear; echo one two; printf '\\033[?1000h\\033[?1006h'; cat -v\r")
    t.see(r"^.{26}one two")
    t.wait(.3)
    x, y = t.find(r"(?<=^.{26}one )two")
    t.click(x, y)
    t.see(r"\^\[\[<0;5;1M")
    t.app.mouse(4, x, y)
    t.app.mouse(36, x + 2, y)
    t.app.mouse(4, x + 2, y, True)
    same(t.copied(), "two")


def test_the_scrollbar_goes_where_the_mouse_is(t):
    t.ready()
    t.send("seq 1 500\r")
    t.see(r"^.{26}500")
    x = max(len(line) for line in t.app.lines()) - 1
    t.app.mouse(0, x, 1)
    t.see(r"^.{26}1 *[▐▕]$")
    t.app.mouse(32, x, 17)
    t.see(r"^.{26}2[45]\d *[▐▕]$")
    t.app.mouse(32, x - 9, 33)
    t.see(r"^.{26}500 *[▐▕]$")
    t.app.mouse(0, x - 9, 33, True)
    t.send("echo still here\r")
    t.see(r"^.{26}still here")


def test_ctrl_shows_a_link_and_opens_it(t):
    t.ready()
    t.send("clear; echo 'see https://a.dev/x?y=1. now'; printf '\\033]8;;https://b.dev/z\\007there\\033]8;;\\007\\n'\r")
    t.see(r"^.{26}there")
    x, y = t.find(r"(?<=^.{26}see )https")
    under = lambda: "".join(c[0] for row in t.app.cells() for c in row[26:] if c[1].flags & 0x700)
    t.app.mouse(35, x + 3, y)
    t.wait(.2)
    same(under(), "")
    t.app.mouse(51, x + 3, y)
    t.until("the line under it", lambda: under() == "https://a.dev/x?y=1")
    t.app.mouse(51, x, y + 1)
    t.until("the line under the other", lambda: under() == "there")
    t.app.mouse(35, x, y + 1)
    t.until("no line", lambda: under() == "")
    opened = lambda: [line.split("|", 1)[1] for line in t.told() if line.split("|")[0] in ("open", "xdg-open")]
    for at, url in ((y, "https://a.dev/x?y=1"), (y + 1, "https://b.dev/z")):
        t.app.mouse(16, x, at)
        t.app.mouse(16, x, at, True)
        t.until(url, lambda: url in opened())
    same(len(opened()), 2)


def test_without_mouse_capture_the_mouse_is_the_terminals(t):
    t.config("[ui]\nmouse_capture = false\n")
    t.start()
    t.see(r"[$#%]$", 15)
    for mode in (1000, 1002, 1003, 1006):
        same(f"\x1b[?{mode}h".encode() in t.app.raw, False)


def test_copy_mode_in_very_small_windows(t):
    t.ready()
    t.send("seq 1 50\r")
    t.see(r"^.{26}50")
    for size in ((1, 1), (3, 2), (12, 3), (30, 8)):
        t.app.resize(*size)
        t.act("[")
        t.send("gwbe$^V}{Gkkhjl\x15\x04/5\rnN?\ry")
        t.app.mouse(0, 0, 0)
        t.app.mouse(32, size[0] - 1, size[1] - 1)
        t.app.mouse(0, size[0] - 1, size[1] - 1, True)
        t.wait(.1)
    t.app.resize(120, 34)
    t.send("echo fine\r")
    t.see(r"^.{26}fine")


def test_a_match_in_the_last_row_shows(t):
    t.ready()
    t.send("seq 100\r")
    t.see(r"^.{26}100")
    t.send("lastword")
    t.see(r"^.{26}ready> lastword")
    t.act("[")
    t.send("/lastword\r")
    t.see(r" repeat 1/\d ")
    t.see(r"^.{26}ready> lastword")


def test_a_terminal_that_stands_still_while_the_cursor_changes(t):
    t.ready()
    t.send("sleep 2; printf '\\033[6 q'\r")
    t.wait(1.8)
    t.app.fill()
    time.sleep(1)
    t.send("echo sum-$((40+2))\r")
    t.see("sum-42")


def test_copy_mode(t):
    t.ready()
    t.send("echo copy this\r")
    t.see(r"^.{26}copy this")
    t.act("[")
    t.see(r" COPY ")
    t.send("k0v$")
    t.wait(0.3)
    t.send("y")
    same(t.copied(), "copy this")
    t.gone(r" COPY ")


def test_a_pointer_that_moves_leaves_the_scrollback_where_it_is(t):
    t.ready()
    t.send("seq 300; printf '\\033[?1003h\\033[?1006h'; cat >/dev/null\r")
    t.see(r"^.{26}300")
    t.wait(.3)
    x = max(len(line) for line in t.app.lines()) - 1
    t.app.mouse(0, x, 1)
    t.app.mouse(0, x, 1, True)
    t.see(r"^.{26}1 *[▐▕]$")
    for n in range(5):
        t.app.mouse(35, 40 + n, 10)
    t.wait(.3)
    t.see(r"^.{26}1 *[▐▕]$")
