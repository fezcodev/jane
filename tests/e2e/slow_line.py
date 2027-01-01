"""`jane --remote` over a line that carries little: nothing large may hold up a key."""
import hashlib, os, sys, time
from bed import HERE, Failed, same

RATE, DELAY = 400_000, 0.02


def start(t):
    t.remote(f'exec "{sys.executable}" "{HERE}/tests/slow.py" {RATE} {DELAY} "$3"')
    t.see(r"[$#%]$", 20)
    t.send("PS1='ready> '; clear\r")
    t.see(r"^.{26}ready>")


def test_keys_for_another_terminal_pass_a_long_paste(t):
    start(t)
    body = "".join(f"{i:06d} a line that is pasted\n" for i in range(25_000))
    t.send("stty -echo; head -n 25000 > pasted; stty echo; echo all-$((40+2))\r")
    t.wait(0.5)
    t.act("c")
    t.until("two terminals", lambda: len(t.terminals()) == 2)
    t.send("PS1='other> '; clear\r")
    t.see(r"^.{26}other>")
    t.act("1")
    t.wait(0.5)
    t.send("\x1b[200~" + body + "\x1b[201~")
    t.act("2")
    t.see(r"^.{26}other>")
    worst = 0
    for i in range(6):
        began = time.monotonic()
        t.send(f"echo is-$(({i}+70))\r")
        t.see(f"is-{i + 70}")
        worst = max(worst, time.monotonic() - began)
        t.wait(0.1)
    # At once, all of it would take over 1.7 s.
    if worst > 0.9:
        raise Failed(f"a key took {worst:.2f} s")
    t.act("1")
    pasted = t.root + "/pasted"
    if not t.app.pump(20, lambda: "all-42" in t.app.text()):
        raise Failed(f"{os.path.getsize(pasted)} of {len(body)} bytes came, over {len(t.dials())} lines\n{t.app.text()}")
    with open(pasted) as f:
        same(hashlib.sha256(f.read().encode()).hexdigest(), hashlib.sha256(body.encode()).hexdigest())
    same(len(t.dials()), 1)


def test_a_line_that_is_busy_for_long_is_kept(t):
    """A program floods, and what the user types takes its turn."""
    start(t)
    t.send("head -c 3000000 /dev/urandom | base64; echo end-$((40+2))\r")
    t.wait(1)
    for _ in range(30):
        t.send("k")
        t.wait(0.1)
    t.see("end-42", 40)
    same(len(t.dials()), 1)
    if "may not have arrived" in t.app.text():
        raise Failed(t.app.text())
