"""Runs a program behind a slow line: `slow.py MILLISECONDS PROGRAM ...` holds back what goes in and what comes out."""
import os, subprocess, sys, threading, time


def carry(source, target, delay):
    queue, more, over = [], threading.Condition(), []

    def write():
        while True:
            with more:
                more.wait_for(lambda: queue or over)
                if not queue:
                    break
                at, data = queue.pop(0)
            time.sleep(max(0, at - time.monotonic()))
            try:
                while data:
                    data = data[os.write(target, data):]
            except OSError:
                break
        try:
            os.close(target)
        except OSError:
            pass

    writer = threading.Thread(target=write, daemon=True)
    writer.start()
    while data := os.read(source, 65536):
        with more:
            queue.append((time.monotonic() + delay, data))
            more.notify()
    with more:
        over.append(1)
        more.notify()
    writer.join()


delay = int(sys.argv[1]) / 1000
child = subprocess.Popen(sys.argv[2:], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
threading.Thread(target=carry, args=(0, os.dup(child.stdin.fileno()), delay), daemon=True).start()
child.stdin.close()
carry(child.stdout.fileno(), 1, delay)
sys.exit(child.wait())
