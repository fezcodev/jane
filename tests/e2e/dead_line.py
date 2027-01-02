"""`jane --remote` over a stand-in for ssh that is stopped and continued, as a line that dies, or stalls and comes back."""
import os, signal, subprocess, sys, time
from bed import HERE, Failed, same

UNSURE = "what you typed last may not have arrived"
OFF = "keys are off"


def start(t, before=""):
    t.remote(before)
    t.see(r"[$#%]$", 15)
    t.send("PS1='ready> '; clear; echo sum-$((40+2))\r")
    t.see(r"^.{26}sum-42")
    t.wait(0.5)
    return t.dials()[0]


def watched(t):
    """Nothing but the shell on the screen: no splash, no blank or faded pane."""
    text = t.app.text()
    if "sum-42" not in text or OFF in text or t.app.ended:
        raise Failed("the screen went away:\n" + text)


def stop(pid):
    """Stops the line. A thread of it may run on for a moment after the signal, and would still pass on a key."""
    os.kill(pid, signal.SIGSTOP)
    end = time.monotonic() + 2
    while time.monotonic() < end:
        # On macOS this is one state for the whole program, which counts all of its threads.
        threads = ["-L"] if sys.platform == "linux" else []
        states = subprocess.run(["ps", *threads, "-o", "state=", "-p", str(pid)], capture_output=True, text=True).stdout.split()
        if states and all(s[0] == "T" for s in states):
            return
        time.sleep(0.005)
    raise Failed("the line does not stop")


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


def until_switched(t, seconds=9, dials=2):
    """Waits for keys to work on a new line. Returns how long that took."""
    began = time.monotonic()
    t.until("a second dial", lambda: watched(t) or len(t.dials()) >= dials, seconds)
    t.until("the message", lambda: watched(t) or UNSURE in t.app.text(), seconds)
    took = time.monotonic() - began
    t.send("echo back-$((40+3))\r")
    t.see("back-43")
    return took


def test_a_dead_line_is_replaced_soon_after_a_key(t):
    first = start(t)
    stop(first)
    t.send("gone")
    took = until_switched(t)
    if not 2.2 < took < 3.2:
        raise Failed(f"it took {took:.2f} s")
    if "gone" in t.app.text():
        raise Failed("keys were sent again:\n" + t.app.text())
    t.see("reconnected to box")
    same(len(t.dials()), 2)
    t.until("the old one ended", lambda: not alive(first))


def test_a_machine_that_woke_leaves_a_dead_line_at_once(t):
    first = start(t)
    stop(first)
    jane = t.app.pid
    os.kill(jane, signal.SIGSTOP)
    time.sleep(3.4)
    os.kill(jane, signal.SIGCONT)
    began = time.monotonic()
    t.until("a new line", lambda: watched(t) or len(t.dials()) == 2 and not alive(first), 2)
    if time.monotonic() - began > 1.2:
        raise Failed("too slow")
    t.wait(1)
    # Nothing was typed, so nothing is said.
    if UNSURE in t.app.text():
        raise Failed("it says that keys are lost")
    t.send("echo back-$((40+3))\r")
    t.see("back-43")


def test_a_program_that_prints_nothing_costs_no_second_line(t):
    start(t)
    t.send("stty -echo; cat > typed\r")
    t.wait(0.5)
    for _ in range(14):
        t.send("k")
        t.wait(0.25)
    same(len(t.dials()), 1)


def test_a_stalled_line_stays_when_it_answers_before_the_second_one(t):
    first = start(t, "[ $n = 1 ] || sleep 1.6")
    stop(first)
    t.send("late")
    t.until("a second dial", lambda: watched(t) or len(t.dials()) == 2, 3)
    # It takes over 1 s more than usual, as in a break of the whole line, so the first has longer.
    t.wait(2.2)
    watched(t)
    same(t.dials()[1:], [p for p in t.dials()[1:] if alive(p)])
    os.kill(first, signal.SIGCONT)
    t.see("late")
    t.until("the second one ended", lambda: watched(t) or not alive(t.dials()[1]))
    same(alive(first), True)
    t.wait(0.5)
    if UNSURE in t.app.text():
        raise Failed("it says that keys are lost")


def stalls(t, before, dials):
    first = start(t, before)
    stop(first)
    t.send("late")
    t.until("the last dial", lambda: watched(t) or len(t.dials()) == dials, 5)
    t.wait(0.3)
    os.kill(first, signal.SIGCONT)
    t.see("late")
    t.until("the others ended", lambda: watched(t) or not any(alive(p) for p in t.dials()[1:]))
    same(alive(first), True)
    if UNSURE in t.app.text():
        raise Failed("it says that keys are lost")


def test_a_short_break_that_ends_after_the_second_login(t):
    stalls(t, "", 2)


def test_a_short_break_that_ends_after_a_dial_that_failed(t):
    stalls(t, "[ $n != 2 ] || exit 255", 3)


def test_a_refused_second_login_is_not_repeated(t):
    first = start(t, "[ $n = 1 ] || { echo 'box: Permission denied (publickey).' >&2; exit 255; }")
    stop(first)
    for _ in range(40):
        t.send("x")
        t.wait(0.1)
        watched(t)
    same(len(t.dials()), 2)
    os.kill(first, signal.SIGCONT)
    t.see("xxxxxxxxxx")


def test_a_second_dial_that_fails_is_tried_again(t):
    first = start(t, "[ $n != 2 ] || { echo 'connect: Network is unreachable' >&2; exit 255; }")
    stop(first)
    t.send("x")
    took = until_switched(t, dials=3)
    if not 4.5 < took < 6:
        raise Failed(f"it took {took:.2f} s")


def test_a_large_paste_on_its_way_keeps_the_line(t):
    first = start(t)
    t.send("stty -echo; head -n 4000 | wc -c; stty echo\r")
    t.wait(0.5)
    stop(first)
    t.send("\x1b[200~" + ("p" * 99 + "\n") * 4000 + "\x1b[201~")
    t.send("k")
    t.wait(4.5)
    watched(t)
    same(len(t.dials()), 1)
    os.kill(first, signal.SIGCONT)
    t.see("400000", 15)
    same(len(t.dials()), 1)


def test_a_pane_closed_on_a_dead_line_ends_its_program(t):
    first = start(t)
    t.act("c")
    t.see(r"^.{27,40} 2 ")
    t.until("two terminals", lambda: sum(x["state"] == "live" for x in t.terminals()) == 2)
    t.see(r"^.{26}.*[$#%]$")
    stop(first)
    t.act("x")
    t.see("sum-42")
    t.send("gone")
    t.until("a second dial", lambda: len(t.dials()) == 2, 5)
    t.until("one terminal", lambda: sum(x["state"] == "live" for x in t.terminals()) == 1, 8)
    same(len(t.doc()[0]["spaces"][0]["tabs"]), 1)


def test_a_long_paste_that_a_lost_line_cuts_off_is_told(t):
    t.remote(f'exec "{sys.executable}" "{HERE}/tests/slow.py" 400000 0.02 "$3"')
    t.see(r"[$#%]$", 20)
    t.send("stty -echo; cat > pasted\r")
    t.wait(0.5)
    t.send("\x1b[200~" + ("p" * 99 + "\n") * 12000 + "\x1b[201~")
    t.wait(1.2)
    os.kill(t.dials()[0], signal.SIGKILL)
    t.see(UNSURE)
