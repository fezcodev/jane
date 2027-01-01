"""What reaches the host terminal, and what happens when it is slow."""
import os, random, shlex, subprocess, sys, time
import actor
from bed import HERE, Failed
from screen import Screen


def test_a_host_that_takes_nothing_holds_up_no_key(t):
    t.ready()
    t.act("v")
    t.see("┐┌")
    t.wait(0.5)
    t.send("while :; do ls -lR /usr/share 2>&1 | head -3000; done\r")
    t.wait(1)
    t.act("h")
    t.wait(0.5)
    # From here on nobody reads what jane writes.
    time.sleep(1)
    for c in "touch ~/went\r":
        os.write(t.app.fd, c.encode())
        time.sleep(0.05)
    end = time.monotonic() + 5
    while not os.path.exists(t.root + "/went"):
        if time.monotonic() > end:
            raise Failed("the keys never reached the program")
        time.sleep(0.05)
    t.act("?")
    t.see("esc close")


def test_leaving_while_the_host_takes_nothing(t):
    t.ready()
    t.send("while :; do ls -lR /usr/share 2>&1 | head -3000; done\r")
    t.wait(1)
    time.sleep(1)
    os.write(t.app.fd, b"\x02q")
    if sys.platform == "darwin":
        # There a program that has ended stays until its terminal has taken the last bytes, which give the screen back.
        time.sleep(1)
        t.wait(1)
    end = time.monotonic() + 5
    while (state := subprocess.run(["ps", "-o", "stat=", "-p", str(t.app.pid)], capture_output=True, text=True).stdout.strip())[:1] not in ("", "Z"):
        if time.monotonic() > end:
            raise Failed(f"jane did not leave, its state is {state}")
        time.sleep(0.05)


def noise(t, own, seed):
    t.send("exec " + shlex.join([sys.executable, HERE + "/tests/actor.py", "noise", str(own), str(seed)]) + "\r")


def cell(text, style, bg):
    """What shows of a cell: a blank one has no text that its color and weight could change."""
    blank = not text.strip() and not style.has(style.INVERSE | style.UNDERLINE | style.STRIKE | style.OVERLINE)
    return (" ", bg) if blank else (text, bytes(style), bg)


def shown(app):
    """The rows of cells inside each border, without the scrollbar."""
    rows = [[cell(*c) for c in row] for row in app.cells()]
    tops = [x for x, c in enumerate(rows[1]) if c[0] in "┌┐"]
    bottom = max(y for y, row in enumerate(rows) if row[tops[0]][0] == "└")
    return [[[(" ", None) if c[0] in "▕▐" else c for c in row[a + 1:b]] for row in rows[2:bottom]] for a, b in zip(tops[::2], tops[1::2])]


def solid(text):
    return "".join(text.split())


def test_random_output_shows_what_hc_has(t):
    """Only the height changes, and only while the programs wait. hc does not say between which bytes a new size came, and
    its own copy of Ghostty wraps some lines again in another way than the library here."""
    seed = int(os.environ.get("SEED", random.randrange(1 << 30)))
    rng = random.Random(seed)
    t.ready()
    noise(t, 1, seed)
    t.act("v")
    t.see("┐┌")
    t.wait(0.5)
    noise(t, 2, seed + 1)
    t.act("c")
    t.gone("┐┌")
    t.act("1")
    for step in range(int(os.environ.get("ROUNDS", 6))):
        for _ in range(rng.randrange(8)):
            what = rng.choice(["h", "l", "1", "2", "wheel"])
            if what == "wheel":
                for _ in range(rng.randrange(1, 9)):
                    t.app.mouse(rng.choice([64, 64, 65]), rng.randrange(30, t.app.cols), 9)
            else:
                t.act(what)
            t.wait(rng.choice([0, 0.02, 0.1]))
        # From here on nothing makes jane draw all of the screen again, which would hide a mistake.
        t.act("1")
        for x in (30, 80):
            for _ in range(200):
                t.app.mouse(65, x, 9)
        done = lambda app: all(actor.mark(n + step % 20 * 10) in app.text() for n in (1, 2))
        t.until("both panes to be done", lambda: done(t.app), 20)
        t.wait(0.3)
        terms = sorted(t.terminals(), key=lambda x: int(x["address"][1:]))[:2]
        # A jane that has just started has all of its screen from hc.
        fresh = Screen(t.command, t.app.cols, t.app.rows)
        try:
            if not fresh.pump(10, lambda: done(fresh)):
                raise Failed(f"seed {seed}, round {step}, a new jane does not show both panes:\n{fresh.text()}")
            fresh.pump(0.3)
            new, new_text = shown(fresh), fresh.text()
        finally:
            fresh.close()
        for got, want, term in zip(shown(t.app), new, terms):
            where = f"seed {seed}, round {step}, {term['address']}"
            rows = [f"{y}: {''.join(c[0] for c in a)!r}, from hc {''.join(c[0] for c in b)!r}" for y, (a, b) in enumerate(zip(got, want)) if a != b]
            if rows:
                raise Failed("\n".join([where, *rows[:8], t.app.text(), new_text]))
            # hc also prints what stands above the screen of a line that begins there.
            text, has = solid("".join(c[0] for row in got for c in row)), solid(t.hc("read", term["address"]))
            if not has.endswith(text):
                raise Failed(f"{where}: shows\n{text}\nhc has\n{has}")
        for _ in range(rng.randrange(3)):
            t.app.resize(120, rng.randrange(12, 45))
            t.wait(rng.choice([0, 0.02, 0.1]))
        t.app.resize(120, 34)
        t.wait(0.3)
        for key in "hl":
            t.act(key)
            t.send("\r")
