"""What jane tells its user: messages, notifications, sounds, titles."""
import re
from bed import same


def test_a_problem_in_the_config_stays_in_view(t):
    t.config('[ui]\nconfirm_close = true\n[ui.toast]\ndelivery = "loud"\n')
    t.ready()
    t.see(r"ui.toast.delivery must be \"off\"")
    t.send("echo one two\r")
    t.see(r"^.{26}one two")
    t.see(r"ui.toast.delivery")
    # In a narrow window the header stays free, which has the way to everything else.
    t.app.resize(48, 20)
    t.see(r"^ · .* tab 1 │")
    t.see(r"^.{20,}switch")
    t.see(r"ui.toast.delivery")


def test_copying_says_so(t):
    t.ready()
    t.send("echo one two three\r")
    t.see(r"^.{26}one two three")
    x, y = t.find(r"(?<=^.{26})one two three")
    t.drag(x + 4, y, x + 12, y)
    t.see(r"│● copied to clipboard│")
    t.gone(r"copied to clipboard", 4)


def test_the_window_title_follows_the_focused_pane(t):
    t.config('[ui]\nwindow_title = "{tab}|{pane}|{terminal_title}"\n')
    t.ready()
    same(re.findall(rb"\x1b\]0;([^\x07]*)\x07", t.app.raw)[0][:2], b"1|")
    t.app.raw = b""
    t.send("printf '\\033]0;⠋ first\\007'; sleep 1; printf '\\033]0;⠙ first\\007'; sleep 1; printf '\\033]0;⠹ second\\007'; sleep 30\r")
    t.until("the second title", lambda: b"|second\x07" in t.app.raw)
    titles = re.findall(rb"\x1b\]0;([^\x07]*)\x07", t.app.raw)
    same([x for x in titles if b"first" in x or b"second" in x], [b"1||first", b"1||second"])
