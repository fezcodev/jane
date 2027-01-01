"""What reaches the host terminal, and what happens when it is slow."""
import os, subprocess, time
from bed import Failed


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
    end = time.monotonic() + 5
    while subprocess.run(["ps", "-o", "stat=", "-p", str(t.app.pid)], capture_output=True, text=True).stdout.strip()[:1] not in ("", "Z"):
        if time.monotonic() > end:
            raise Failed("jane did not leave")
        time.sleep(0.05)
