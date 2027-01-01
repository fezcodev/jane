"""How fast is it? `bench.py [PROGRAM...]` (default ./jane). Several programs take turns on the same core, so they compare fairly.

It measures on Linux only, as it reads /proc. Keep the machine quiet meanwhile.
"""
import os, random, re, select, statistics, sys, time
from bed import CORE, HERE, PREFIX, Bed
from screen import Screen

KEYS = b"vwyzjkxgb"
SIZE = (160, 45)


def cpu(pid):
    return sum(int(open(f"/proc/{pid}/task/{t}/schedstat").read().split()[0]) for t in os.listdir(f"/proc/{pid}/task")) / 1e9


def memory(pid):
    return int(re.search(r"^Pss:\s+(\d+)", open(f"/proc/{pid}/smaps_rollup").read(), re.M)[1]) / 1024


def typing(a, count, rng):
    """Types keys at uneven gaps and times each, in ms, until the program writes that letter to the screen."""
    out = []
    for n in range(count):
        a.pump(rng.uniform(0.008, 0.15))
        key = KEYS[n % len(KEYS):][:1]
        t, seen, took = time.perf_counter(), b"", 2000.0
        os.write(a.fd, key)
        while time.perf_counter() - t < 2:
            if select.select([a.fd], [], [], 0.5)[0]:
                data = os.read(a.fd, 1 << 16)
                now = time.perf_counter()
                seen += data
                a.feed(data)
                if key in re.sub(rb"\x1b(\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(\x07|\x1b\\))", b"", seen):
                    took = (now - t) * 1000
                    break
        out.append(took)
        if n % 25 == 24:
            a.pump(0.05)
            a.send("\x15")
            a.pump(0.05)
    return out


def main():
    programs = [os.path.abspath(p) for p in sys.argv[1:]] or [HERE + "/jane"]
    bed = Bed()
    found = {p: {} for p in programs}

    def start(program):
        a = Screen([CORE, "run", bed.root, program, "--socket", bed.socket], *SIZE)
        a.pump(1.5)
        return a

    def note(program, name, value):
        found[program].setdefault(name, []).append(value)

    def rounds(times, work):
        for i in range(times):
            for p in programs if i % 2 == 0 else programs[::-1]:
                a = start(p)
                work(p, a, i)
                a.close()

    def keys(p, a, i):
        for ms in typing(a, 250, random.Random(i)):
            note(p, "key to screen, ms", ms)

    def beside_a_flood(p, a, i):
        a.send(PREFIX + "h")
        a.pump(1)
        for ms in typing(a, 50, random.Random(i)):
            note(p, "the same beside a flood, ms", ms)

    def idle(p, a, _i):
        a.pump(2)
        t, c = time.monotonic(), cpu(a.pid)
        a.pump(15)
        note(p, "CPU idle, %", 100 * (cpu(a.pid) - c) / (time.monotonic() - t))
        note(p, "memory, MB", memory(a.pid))

    def steady(p, a, _i):
        a.send("i=0; while :; do seq $i $((i+20)); i=$((i+20)); sleep .02; done\r")
        a.pump(1)
        t, c = time.monotonic(), cpu(a.pid)
        a.pump(10)
        note(p, "CPU at 1,000 lines a second, %", 100 * (cpu(a.pid) - c) / (time.monotonic() - t))
        a.send("\x03")
        a.pump(0.3)

    def big(p, a, _i):
        a.send("clear\r")
        a.pump(0.5)
        t, c = time.monotonic(), cpu(a.pid)
        a.send("cat big.txt; echo DO''NE\r")
        if not a.pump(60, lambda: "DONE" in a.text()):
            raise SystemExit("60 MB never came through:\n" + a.text())
        note(p, "60 MB of text, s", time.monotonic() - t)
        note(p, "60 MB of text, CPU s", cpu(a.pid) - c)
        a.send("clear\r")
        a.pump(0.3)

    try:
        line = "".join(f"\x1b[3{i % 8}m{i:08d} " for i in range(9)) + "\x1b[0m\n"
        with open(bed.root + "/big.txt", "w") as f:
            f.write(line * (60_000_000 // len(line)))
        bed.start(*SIZE)
        bed.wait(1.5)
        bed.leave()
        rounds(4, keys)
        rounds(2, idle)
        rounds(2, steady)
        rounds(4, big)
        bed.start(*SIZE)
        bed.wait(1)
        bed.send("clear; cat > /dev/null\r")
        bed.act("v")
        bed.wait(1.5)
        bed.send("while :; do cat big.txt; done\r")
        bed.wait(0.5)
        bed.leave()
        rounds(2, beside_a_flood)
    finally:
        bed.stop()
    for p in programs:
        print(p)
        for name, values in found[p].items():
            values.sort()
            print(f"  {name:32} median {statistics.median(values):8.3f}   slowest 5% from {values[int(len(values) * .95)]:8.3f}   ({len(values)})")


main()
