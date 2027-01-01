"""What jane tells its user: messages, notifications, sounds, titles."""
import os, re
from bed import same


def config(t, text):
    os.makedirs(t.root + "/config/jane", exist_ok=True)
    with open(t.root + "/config/jane/config.toml", "w") as f:
        f.write(text)


def test_a_problem_in_the_config_stays_in_view(t):
    config(t, '[ui]\nwindow_title = "{nope}"\n[ui.toast]\ndelivery = "loud"\n')
    t.ready()
    t.see(r"ui.toast.delivery must be off, herdr, terminal or system \(and 1 more\)")
    t.send("echo one two\r")
    t.see(r"^.{26}one two")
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
    config(t, '[ui]\nwindow_title = "{tab}|{pane}|{terminal_title}"\n')
    t.ready()
    t.app.raw = b""
    t.send("printf '\\033]0;⠋ first\\007'; sleep 1; printf '\\033]0;⠙ first\\007'; sleep 1; printf '\\033]0;⠹ second\\007'; sleep 30\r")
    t.until("the second title", lambda: b"|second\x07" in t.app.raw)
    titles = re.findall(rb"\x1b\]0;([^\x07]*)\x07", t.app.raw)
    same([x for x in titles if b"first" in x or b"second" in x], [b"1||first", b"1||second"])
