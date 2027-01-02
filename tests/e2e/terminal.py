"""What happens inside one pane: typing, full-screen programs, the scrollback, copying, pasting."""
import shutil, time
from bed import same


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


def test_a_terminal_that_stands_still_while_the_cursor_changes(t):
    t.ready()
    t.send("sleep 0.5; printf '\\033[6 q'\r")
    t.wait(0.2)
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
