"""How fast is it? `bench.py [--only CASE,..] [--runs N] [--json FILE] [PROGRAM..]`, by default ./jane.

A program is a path, which gets `--socket PATH`, or a whole command in quotes, in which {socket} becomes that path.
It can be any client of hc that shares the layout and these keys: prefix+n for the next tab, prefix+[ for copy mode,
prefix+b for the sidebar. Several programs take turns on the same core, so they compare fairly. Each start gets an
empty state folder. Keep the machine quiet meanwhile. A case that a program cannot do shows as "-".
"""
import argparse, hashlib, json, os, random, select, shlex, shutil, signal, socket, statistics, sys, time
import actor, meter
from bed import HERE, PREFIX, Bed
from screen import Screen

SIZE = (160, 45)
ACTOR = HERE + "/tests/actor.py"
SIDEBAR_EDGE = 25
CASES = {}


def case(f):
    CASES[f.__name__] = f
    return f


class Rpc:
    """Requests to the core, each as a line of JSON."""

    def __init__(self, path):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.connect(path)
        self.lines = self.sock.makefile("rb")
        self.count = 0
        self.call("hello", generation=1)

    def call(self, method, **params):
        self.count += 1
        self.sock.sendall(json.dumps({"jsonrpc": "2.0", "id": self.count, "method": method, "params": params}).encode() + b"\n")
        while True:
            answer = json.loads(self.lines.readline())
            if answer.get("id") == self.count:
                if "error" in answer:
                    raise SystemExit(f"{method}: {answer['error']}")
                return answer["result"]


class Run:
    """One program in a terminal. What it costs is counted from `zero` on."""

    def __init__(self, bench, bed, program):
        self.bench, self.program = bench, program
        bench.count += 1
        own = f"{bed.root}/own-{bench.count}"
        os.makedirs(own)
        env = {**dict(x.split("=", 1) for x in bed.core("run", bed.root, "env").splitlines()), "TERM": "xterm-256color", "XDG_STATE_HOME": own}
        argv = [x.replace("{socket}", bed.socket) for x in shlex.split(program)]
        if len(argv) == 1:
            argv += ["--socket", bed.socket]
        self.screen = Screen(argv, *SIZE, env=env)
        self.pid = self.screen.pid
        self.zero()

    def note(self, name, value):
        self.bench.found.setdefault(name, {}).setdefault(self.program, []).append(value)

    def zero(self):
        self.at, self.cpu, self.kids, self.woken, self.sent = time.perf_counter(), meter.cpu(self.pid), meter.children(self.pid), meter.wakeups(self.pid), self.screen.bytes

    def cost(self):
        """CPU in ms since `zero`."""
        return (meter.cpu(self.pid) - self.cpu) * 1000

    def read(self, until):
        """Takes one piece of output. Returns when it came, or None when nothing did until then."""
        left = until - time.perf_counter()
        if left <= 0 or not select.select([self.screen.fd], [], [], left)[0]:
            return None
        try:
            data = os.read(self.screen.fd, 1 << 16)
        except OSError:
            raise SystemExit(f"{self.program} ended:\n{self.screen.text()}")
        at = time.perf_counter()
        self.screen.feed(data)
        self.last = data
        return at

    def rest(self, seconds):
        end = time.perf_counter() + seconds
        while self.read(end):
            pass

    def quiet(self, gap, most=20):
        """Waits until nothing came for `gap` seconds. Returns when the last output came."""
        at, end = time.perf_counter(), time.perf_counter() + most
        while time.perf_counter() < end and (got := self.read(time.perf_counter() + gap)):
            at = got
        return at

    def until(self, text, seconds, since=None):
        """Waits until the program writes `text`. Returns the milliseconds since `since`, or None."""
        text, seen = text.encode(), b""
        since = since or time.perf_counter()
        end = time.perf_counter() + seconds
        while at := self.read(end):
            seen = seen[-64:] + self.last
            if text in seen:
                return (at - since) * 1000
        return None

    def must(self, text, seconds):
        ms = self.until(text, seconds, self.screen.started)
        if ms is None:
            raise SystemExit(f"{self.program} never showed what it should:\n{self.screen.text()}")
        return ms

    def send(self, data):
        self.screen.send(data)

    def close(self):
        self.screen.close()


class Bench:
    def __init__(self, programs, runs):
        self.programs, self.runs = programs, runs
        self.found, self.count, self.typed = {}, 0, 0

    def rounds(self, bed, shown, work, runs=None):
        """Runs the programs in turns. `shown` is the mark of the tab that they open with."""
        self.typed = 0
        for i in range(runs or self.runs):
            for p in self.programs if i % 2 == 0 else self.programs[::-1]:
                run = Run(self, bed, p)
                run.first = run.must(actor.mark(shown), 60)
                work(run, i)
                run.close()

    def type(self, run, count, rng, name):
        """Types keys at uneven gaps and times each, until its glyph is on the screen."""
        for _ in range(count):
            run.rest(rng.uniform(0.008, 0.15))
            at = time.perf_counter()
            os.write(run.screen.fd, b"x")
            ms = run.until(actor.glyph(self.typed), 3, at)
            self.typed += 1
            run.note(name, 3000.0 if ms is None else ms)


class Tabs:
    """A core with a layout: each tab is a list of actors side by side."""

    def __init__(self, tabs, per_space=4):
        self.bed = Bed()
        self.terminals = []
        self.rpc = Rpc(self.bed.socket)
        try:
            spaces = []
            for i, panes in enumerate(tabs):
                if i % per_space == 0:
                    spaces.append({"id": f"s{i // per_space}", "name": f"project {i // per_space}", "folder": self.bed.root, "tabs": []})
                kids = [{"id": f"p{i}-{k}", "type": "block", "content": {"terminal": self.run(argv)}} for k, argv in enumerate(panes)]
                spaces[-1]["tabs"].append({"id": f"tb{i}", "name": "", "root": {"id": f"n{i}", "type": "row", "children": kids}})
            version = self.rpc.call("doc.get", name="herdr-app")["version"]
            self.rpc.call("doc.set", name="herdr-app", value={"spaces": spaces}, version=version)
        except BaseException:
            self.bed.stop()
            raise

    def run(self, argv):
        argv = [sys.executable, ACTOR, *map(str, argv)] if argv[0] in ("echo", "full", "agent", "eat", "stream") else argv
        got = self.rpc.call("terminal.run", argv=argv, size={"cols": 134, "rows": 44}, cwd=self.bed.root, keep=True)
        self.terminals.append(got["address"])
        return got["address"]

    def settle(self, seconds=90):
        """Waits until the programs in the terminals use no CPU any more."""
        pids = [t["pid"] for t in (self.rpc.call("terminal.get", terminal=x) for x in self.terminals)]
        before, end = None, time.monotonic() + seconds
        while time.monotonic() < end:
            time.sleep(1)
            now = sum(meter.cpu(p) for p in pids)
            if before is not None and now - before < 0.005:
                return
            before = now

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.bed.stop()


def full(count, lines=3000):
    return [[["full", lines, i]] for i in range(count)]


@case
def keys(b):
    """A key to its answer on the screen, at uneven gaps."""
    with Tabs([[["echo", 0]]]) as t:
        def work(run, i):
            run.rest(1)
            run.zero()
            b.type(run, 150, random.Random(i), "key to screen, ms")
            run.note("the same, CPU for each key, ms", run.cost() / 150)
        b.rounds(t.bed, 0, work)


@case
def agents(b):
    """The same while 40 agents print in hidden tabs, and what those cost."""
    with Tabs([[["echo", 0]]] + [[["agent", i]] for i in range(1, 41)]) as t:
        def work(run, i):
            run.rest(3)
            run.zero()
            run.rest(10)
            run.note("40 hidden agents print, CPU, ms a second", run.cost() / 10)
            run.note("40 hidden agents print, kB a second to the terminal", (run.screen.bytes - run.sent) / 10000)
            b.type(run, 80, random.Random(i), "key to screen while 40 hidden agents print, ms")
        b.rounds(t.bed, 0, work)


@case
def beside(b):
    """A key while an agent draws in the pane beside it, and while a program there prints without pause."""
    with Tabs([[["echo", 0], ["agent", 1]]]) as t:
        def work(run, i):
            run.rest(1)
            run.zero()
            run.rest(10)
            run.note("an agent draws, CPU, ms a second", run.cost() / 10)
            b.type(run, 80, random.Random(i), "key to screen beside an agent that draws, ms")
        b.rounds(t.bed, 0, work)
    with Tabs([[["echo", 0], ["sh", "-c", "while :; do seq 1 100000; done"]]]) as t:
        def work(run, i):
            run.rest(1)
            b.type(run, 40, random.Random(i), "key to screen beside a flood, ms")
        b.rounds(t.bed, 0, work)


@case
def idle(b):
    """40 quiet tabs for half a minute."""
    with Tabs([[["echo", 0]]] + full(40, 100)[1:]) as t:
        t.settle()
        def work(run, _i):
            run.rest(6)
            run.zero()
            run.rest(30)
            run.note("idle with 40 tabs, wakeups a minute", (meter.wakeups(run.pid) - run.woken) * 2)
            run.note("idle with 40 tabs, CPU, ms a minute", run.cost() * 2)
            run.note("idle with 40 tabs, CPU of its helpers, ms a minute", (meter.children(run.pid) - run.kids) * 2000)
            run.note("idle with 40 tabs, bytes a minute to the terminal", (run.screen.bytes - run.sent) * 2)
        b.rounds(t.bed, 0, work, 2)


@case
def output(b):
    """Text that scrolls: 1,000 lines a second, and 60 MB at once."""
    say = "printf '" + "".join(f"\\{x:o}" for x in actor.mark(0).encode()) + "\\n'"
    with Tabs([[["sh", "-c", say + "; exec sh"]]]) as t:
        text = "".join(actor.lines(0, 20000)).replace("\r", "")
        with open(t.bed.root + "/big.txt", "w") as f:
            f.write(text * (60_000_000 // len(text)))
        def work(run, _i):
            run.rest(0.5)
            run.send("i=0; while :; do seq $i $((i+20)); i=$((i+20)); sleep .02; done\r")
            run.rest(1)
            run.zero()
            run.rest(8)
            run.note("1,000 lines a second, CPU, ms a second", run.cost() / 8)
            run.note("1,000 lines a second, kB a second to the terminal", (run.screen.bytes - run.sent) / 8000)
            run.send("\x03")
            run.rest(0.5)
            run.zero()
            run.send(f"clear; cat big.txt; {say}\r")
            ms = run.until(actor.mark(0), 120, run.at)
            if ms is None:
                raise SystemExit("60 MB never came through")
            run.note("60 MB of text, s", ms / 1000)
            run.note("60 MB of text, CPU, ms", run.cost())
            run.rest(0.3)
        b.rounds(t.bed, 0, work)


@case
def stream(b):
    """Colored text that an agent prints, 200 lines a second, over the whole width and in half of it."""
    for what, panes in ("one pane", 1), ("two panes", 2):
        with Tabs([[["stream", i] for i in range(panes)]]) as t:
            def work(run, _i):
                run.rest(2)
                run.zero()
                run.rest(8)
                run.note(f"{what} of streaming text, CPU, ms a second", run.cost() / 8)
                run.note(f"{what} of streaming text, kB a second to the terminal", (run.screen.bytes - run.sent) / 8000)
            b.rounds(t.bed, 0, work)


@case
def paste(b):
    """Pasted text, until the program has all of it, and a key to another program right after."""
    with Tabs([[["eat", 0]]]) as t:
        def work(run, _i):
            run.rest(1)
            for name, size in ("20 kB", 20_000), ("2 MB", 2_000_000):
                text = ("".join(f"line {n} of the text\n" for n in range(size // 20)))[:size].encode()
                run.zero()
                at = time.perf_counter()
                run.send(b"\x1b[200~" + text + b"\x1b[201~")
                run.note(f"{name} pasted, ms", run.until(actor.glyph(0), 30, at) or 30000.0)
                run.note(f"{name} pasted, CPU, ms", run.cost())
                run.rest(0.3)
        b.rounds(t.bed, 0, work, b.runs * 2)


@case
def start(b):
    """From the start of the program to the text of the shown terminal, and the CPU of its first 5 seconds."""
    for count in (1, 40, 200):
        with Tabs(full(count)) as t:
            t.settle()
            def work(run, _i):
                run.note(f"start with {count} tabs, ms", run.first)
                run.rest(5)
                run.note(f"start with {count} tabs, CPU, ms", (meter.cpu(run.pid)) * 1000)
                run.note(f"start with {count} tabs, memory, MB", meter.memory(run.pid))
            b.rounds(t.bed, 0, work, b.runs * 2)


@case
def tabs(b):
    """Going through 40 full tabs, then the size of the window and the sidebar with all of them loaded, and memory."""
    with Tabs(full(40), per_space=40) as t:
        t.settle()
        def work(run, _i):
            run.rest(5)
            run.note("memory fresh, 40 tabs, MB", meter.memory(run.pid))
            for name in ("first show of a tab, ms", "next show of a tab, ms"):
                for k in range(40):
                    run.rest(0.15)
                    at = time.perf_counter()
                    run.send(PREFIX + "n")
                    run.note(name, run.until(actor.mark((k + 1) % 40), 10, at) or 10000.0)
            run.rest(10)
            run.note("memory after showing every tab, MB", meter.memory(run.pid))
            shake(run, "the window", lambda k: run.screen.resize(SIZE[0] - 2 * (k % 15), SIZE[1]))
            run.screen.resize(*SIZE)
            run.quiet(0.5)
            run.screen.mouse(0, SIDEBAR_EDGE, 30)
            shake(run, "the sidebar", lambda k: run.screen.mouse(32, SIDEBAR_EDGE + k % 9 + 1, 30))
            run.screen.mouse(0, SIDEBAR_EDGE, 30, True)
        b.rounds(t.bed, 0, work)


def shake(run, what, step):
    """60 steps, 30 ms apart: how long the screen takes to follow each, and how long keys would wait."""
    run.quiet(0.3)
    run.zero()
    waits = []
    for k in range(60):
        at = time.perf_counter()
        step(k)
        if got := run.read(at + 2):
            waits.append((got - at) * 1000)
        elif k > 2:
            break
        run.rest(at + 0.03 - time.perf_counter())
    if len(waits) < 30:
        return
    run.quiet(0.3)
    for ms in waits:
        run.note(f"40 full tabs, a step of {what}, ms", ms)
    run.note(f"40 full tabs, a step of {what}, CPU, ms", run.cost() / 60)


@case
def history(b):
    """Scrolling back and searching in the 2,000 lines of history that a client loads."""
    with Tabs([[["full", 3000, 0]]]) as t:
        t.settle()
        def work(run, i):
            run.rest(2)
            rng = random.Random(i)
            for k in range(60):
                run.rest(rng.uniform(0.02, 0.06))
                at = time.perf_counter()
                run.screen.mouse(64, 80, 20)
                if got := run.read(at + 1):
                    run.note("a step of the wheel to screen, ms", (got - at) * 1000)
            run.quiet(0.2)
            run.send(PREFIX + "[G")
            run.quiet(0.2)
            run.zero()
            at = time.perf_counter()
            run.send("/landmark\r")
            if ms := run.until(actor.mark(actor.FOUND), 3, at):
                run.quiet(0.2)
                run.note("search in the scrollback, ms", ms)
                run.note("search in the scrollback, CPU, ms", run.cost())
        b.rounds(t.bed, 0, work)


@case
def hour(b):
    """Memory after an hour's worth of output: 20,000 more lines in each of 40 tabs."""
    with Tabs(full(40, 20000)) as t:
        t.settle()
        def work(run, _i):
            run.rest(2)
            run.zero()
            for x in t.terminals:
                t.rpc.call("terminal.keys", terminal=x, keys=["enter"])
                run.rest(0.05)
            run.rest(40)
            run.note("20,000 more lines in each of 40 tabs, CPU, ms", run.cost())
            run.note("memory after them, MB", meter.memory(run.pid))
        b.rounds(t.bed, 0, work, 2)


def table(b):
    names = [os.path.basename(shlex.split(p)[0]) for p in b.programs]
    rows = [["median / slowest 5% from"] + (names if len(set(names)) == len(names) else b.programs)]
    for name, found in b.found.items():
        row = [name]
        for p in b.programs:
            v = sorted(found.get(p, []))
            row.append("-" if not v else f"{statistics.median(v):.1f}" + (f" / {v[int(len(v) * .95)]:.1f}" if len(v) >= 20 else ""))
        rows.append(row)
    wide = [max(len(r[i]) for r in rows) for i in range(len(rows[0]))]
    rows.insert(1, ["-" * w for w in wide])
    return "\n".join("| " + " | ".join(x.ljust(w) for x, w in zip(r, wide)) + " |" for r in rows)


def builds(programs):
    """Says which files run, so that nobody compares a build with itself or with one of yesterday."""
    seen = {}
    for p in programs:
        path = shutil.which(shlex.split(p)[0])
        if not path:
            raise SystemExit(f"there is no program {p}")
        with open(path, "rb") as f:
            sha = hashlib.sha256(f.read()).hexdigest()[:12]
        made = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(os.path.getmtime(path)))
        print(f"{os.path.basename(path)}: {sha}, {os.path.getsize(path)} bytes, written {made}", file=sys.stderr, flush=True)
        if sha in seen:
            raise SystemExit(f"{p} and {seen[sha]} are the same build")
        seen[sha] = p


def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit("ended before it was done"))
    parse = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parse.add_argument("--only", default=",".join(CASES), help="some of: " + ", ".join(CASES))
    parse.add_argument("--runs", type=int, default=4, help="how often each program takes its turn")
    parse.add_argument("--json", help="writes every single number to this file")
    parse.add_argument("program", nargs="*")
    args = parse.parse_args()
    programs = [p if " " in p and not os.path.exists(p) else shlex.quote(os.path.abspath(p)) for p in args.program] or [shlex.quote(HERE + "/jane")]
    builds(programs)
    b = Bench(programs, args.runs)
    try:
        for name in args.only.split(","):
            print(f"{name}: {CASES[name].__doc__}", file=sys.stderr, flush=True)
            CASES[name](b)
    finally:
        print(table(b), flush=True)
        if args.json:
            with open(args.json, "w") as f:
                json.dump(b.found, f)


if __name__ == "__main__":
    main()
