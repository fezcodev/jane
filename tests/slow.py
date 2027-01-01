"""A slow line: `slow.py RATE DELAY COMMAND` runs the command, and passes RATE bytes a second each way, DELAY seconds late."""
import os, select, subprocess, sys, time

rate, delay = float(sys.argv[1]), float(sys.argv[2])
child = subprocess.Popen(["/bin/sh", "-c", sys.argv[3]], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
ways = {0: child.stdin.fileno(), child.stdout.fileno(): 1}
held = {fd: [] for fd in ways}
free = {fd: 0.0 for fd in ways}
open_ = set(ways)
while open_ or any(held.values()):
    at = time.monotonic()
    for fd, to in ways.items():
        while held[fd] and held[fd][0][0] <= at:
            data = held[fd].pop(0)[1]
            try:
                while data:
                    data = data[os.write(to, data):]
            except BrokenPipeError:
                sys.exit(1)
        if fd == 0 and fd not in open_ and not held[fd] and not child.stdin.closed:
            child.stdin.close()
    # No more than a moment ahead, so that the queue is on the other side, as with a real line.
    ready = [fd for fd in open_ if free[fd] < at + 0.02]
    due = [q[0][0] for q in held.values() if q] + [free[fd] - 0.02 for fd in open_ if fd not in ready]
    wait = max(0, min(due) - at) if due else None
    for fd in select.select(ready, [], [], wait)[0]:
        data = os.read(fd, 4096)
        if not data:
            open_.discard(fd)
            if fd:
                open_.discard(0)
            continue
        at = time.monotonic()
        free[fd] = max(free[fd], at) + len(data) / rate
        held[fd].append((free[fd] + delay, data))
sys.exit(child.wait())
