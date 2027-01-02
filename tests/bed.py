"""A test bed: an hc core of its own, and jane on it in a terminal of its own."""
import base64, json, os, re, socket, struct, subprocess, sys
from hc import Client
from screen import Screen

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORE = HERE + "/tools/core.sh"
PREFIX = "\x02"
# What the emulated terminal can do, whatever terminal or runner the tests themselves run in.
TERMINAL = ("TERM=xterm-256color", "COLORTERM=truecolor")
SSH = """#!/bin/sh
echo $$ >> "$HOME/dials"
PATH=${PATH#*/near:}
n=$(wc -l < "$HOME/dials" | tr -d " ")
asks=0
while [ "$1" != -- ]; do [ "$1" != BatchMode=no ] || asks=1; shift; done
BEFORE
eval "exec $3"
"""
# Stands in for what reads the clipboard: `types` is what is there, and each read gives the next of `image-1`, `image-2`...
CLIPBOARD = """#!/bin/sh
cd "$HOME"
case "$*" in
  *list-types* | *availableType*) sleep "$(cat look-takes)"; cat types ;;
  *) echo >> reads; n=$(wc -l < reads | tr -d " "); sleep "$(cat read-takes)"; cat "image-$n" ;;
esac
"""
# The environment in which jane looks for a clipboard, also on Linux.
COPIED = ("WAYLAND_DISPLAY=none",)


class Failed(Exception):
    pass


class Bed:
    def __init__(self):
        self.root = self.core("start")
        self.socket = self.root + "/run/herdr-core/t.sock"
        self.app = None
        # Nothing in a test plays a sound, shows a notification or opens a browser on the machine. These only write down their arguments.
        os.mkdir(self.root + "/bin")
        for name in ("afplay", "paplay", "terminal-notifier", "osascript", "notify-send", "gdbus", "open", "xdg-open"):
            with open(f"{self.root}/bin/{name}", "w") as f:
                f.write(f'#!/bin/sh\nline=$(printf "|%s" "$@")\necho "{name}$line" >>"{self.root}/told"\nfor f; do :; done\n[ ! -f "$f" ] || cp "$f" "{self.root}/played"\n[ ! -e "{self.root}/no-{name}" ]\n')
                os.fchmod(f.fileno(), 0o755)
        # And nothing dials a real machine.
        with open(self.root + "/bin/ssh", "w") as f:
            f.write('#!/bin/sh\necho "no network in a test" >&2\nexit 255\n')
            os.fchmod(f.fileno(), 0o755)
        self.far = {}

    def link(self, name, slow=0):
        """Starts a second core and links the first to it, as another machine. Returns its folder.

        With `slow`, everything on the line takes so many milliseconds each way."""
        far, where = self.other(name)
        via = f"env -i {where} sh -c"
        if slow:
            via = f"env -i {where} {sys.executable} {HERE}/tests/slow.py 1e9 {slow / 1000}"
        self.hc("machine", "add", "--via", via, "--session", "t", "--name", name)
        return far

    def other(self, name):
        """Another core that stands for another machine, and is not linked. Returns its folder and its environment."""
        far = self.core("start")
        self.far[name] = far
        os.mkdir(far + "/bin")
        for program in ("hc", "herdr-core"):
            os.symlink(os.environ["HC_BIN"], f"{far}/bin/{program}")
        where = [f"HOME={far}", f"PATH={far}/bin:/usr/local/bin:/usr/bin:/bin", "SHELL=/bin/bash", "HC_SETTLE_MS=0", "LANG=C.UTF-8", "BASH_SILENCE_DEPRECATION_WARNING=1"]
        return far, " ".join(where + [f"XDG_{x}={far}/{y}" for x, y in (("RUNTIME_DIR", "run"), ("STATE_HOME", "state"), ("CONFIG_HOME", "config"))])

    def ssh_to(self, name):
        """A core that hc here reaches as `ssh name`, by a stand-in for ssh. Nobody has added it yet."""
        far, where = self.other(name)
        os.symlink(os.environ["HC_BIN"], self.root + "/bin/herdr-core")
        with open(self.root + "/bin/ssh", "w") as f:
            f.write(f'#!/bin/sh\nwhile [ $# -gt 2 ]; do shift; done\n[ "$1" = {name} ] || {{ echo "no host $1" >&2; exit 255; }}\nexec env -i {where} sh -c "$2"\n')
            os.fchmod(f.fileno(), 0o755)
        return far

    def kill_line(self, far):
        """Ends the line to a linked machine, as a network that fails does."""
        for line in subprocess.run(["ps", "-eo", "pid=,command="], capture_output=True, text=True).stdout.splitlines():
            pid, command = line.split(None, 1)
            if command.startswith(far + "/bin/") and " connect" in command:
                os.kill(int(pid), 9)

    def client(self, name=None):
        """Another program on the same core, or on that of a linked machine."""
        return Client((self.far[name] if name else self.root) + "/run/herdr-core/t.sock")

    def core(self, *args):
        done = subprocess.run([CORE, *args], capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
        if done.returncode:
            raise Failed(f"core.sh {args}: {done.stderr}")
        return done.stdout.strip()

    def hc(self, *args):
        """Runs hc against the test core and returns what it prints."""
        return self.core("hc", self.root, *args)

    def told(self):
        """What jane had the system play and show, as `program|argument|...`."""
        if not os.path.exists(self.root + "/told"):
            return []
        with open(self.root + "/told") as f:
            return f.read().splitlines()

    def config(self, text):
        os.makedirs(self.root + "/config/jane", exist_ok=True)
        with open(self.root + "/config/jane/config.toml", "w") as f:
            f.write(text)

    def call(self, method, **params):
        """Asks the test core something as another program would."""
        with socket.socket(socket.AF_UNIX) as s:
            s.settimeout(10)
            s.connect(self.socket)
            hello = {"jsonrpc": "2.0", "id": 0, "method": "hello", "params": {"generation": 1, "framed": True}}
            s.sendall(json.dumps(hello).encode() + b"\n")
            f = s.makefile("rb")
            f.readline()
            body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
            s.sendall(struct.pack("<IBI", 0, 0, len(body)) + body)
            head = f.read(9)
            answer = json.loads(f.read(struct.unpack("<IBI", head)[2]))
        if "error" in answer:
            raise Failed(f"{method}: {answer['error']}")
        return answer["result"]

    def clipboard(self, *images, types="text/html\nimage/png\n", look=0, read=0):
        """What is on the clipboard for a jane that starts with `COPIED`. `look` and `read` are how many seconds it takes."""
        for name in ("wl-paste", "osascript"):
            with open(f"{self.root}/bin/{name}", "w") as f:
                f.write(CLIPBOARD)
                os.fchmod(f.fileno(), 0o755)
        for name, text in (("types", types if images else ""), ("look-takes", str(look)), ("read-takes", str(read)), ("reads", "")):
            with open(f"{self.root}/{name}", "w") as f:
                f.write(text)
        for i, data in enumerate(images):
            with open(f"{self.root}/image-{i + 1}", "wb") as f:
                f.write(data)

    def doc(self):
        """The layout as it is stored, and its version."""
        got = self.call("doc.get", name="herdr-app")
        return got["value"], got["version"]

    def terminals(self):
        return json.loads(self.hc("ls"))["terminals"]

    def start(self, cols=120, rows=34, args=(), home=None, name=None, env=(), images=True):
        """Starts jane, with `env` as `NAME=value`. The one before, if any, is closed."""
        self.leave()
        jane = os.environ.get("JANE", HERE + "/jane")
        self.command = [CORE, "run", self.root, "env", *TERMINAL, f"HOME={home or self.root}", *env, jane, "--socket", self.socket, *args]
        self.app = Screen(self.command, cols, rows, name=name, images=images)
        return self.app

    def another(self, cols=120, rows=34):
        """One more jane on the same core, beside `app`. The caller closes it."""
        jane = os.environ.get("JANE", HERE + "/jane")
        return Screen([CORE, "run", self.root, "env", *TERMINAL, jane, "--socket", self.socket], cols, rows)

    def remote(self, before="", session="", args=(), env=(), **size):
        """Starts jane with `--remote box`, and a stand-in for ssh that runs the command here. It notes the process id
        of each dial in `dials` and then runs `before`, a piece of shell. There `$n` is 1 for the first dial, and
        `$asks` is 1 when ssh may ask in the terminal. Programs in `near` are found only on this side."""
        self.leave()
        os.makedirs(self.root + "/bin", exist_ok=True)
        if not os.path.exists(self.root + "/bin/herdr-core"):
            os.symlink(os.environ["HC_BIN"], self.root + "/bin/herdr-core")
        with open(self.root + "/bin/ssh", "w") as f:
            f.write(SSH.replace("BEFORE", before))
        os.chmod(self.root + "/bin/ssh", 0o755)
        jane = os.environ.get("JANE", HERE + "/jane")
        where = ["--remote", "box", *(["--session", session] if session else [])]
        path = f"PATH={self.root}/near:{self.root}/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
        self.app = Screen([CORE, "run", self.root, "env", *TERMINAL, path, *env, jane, *where, *args], **{"cols": 120, "rows": 34, **size})
        return self.app

    def dials(self):
        """The process ids of the dials so far."""
        try:
            with open(self.root + "/dials") as f:
                return [int(x) for x in f.read().split()]
        except FileNotFoundError:
            return []

    def ready(self, **size):
        """Starts jane and waits for a shell with the prompt `ready> `."""
        self.start(**size)
        self.see(r"[$#%]$", 15)
        self.send("PS1='ready> '; clear\r")
        self.see(r"ready>$")

    def newer(self, hc, line, jane=None):
        """Makes releases for jane to find, and a stand-in for hc that does `line` when it is to update. Returns the
        environment for both. The stand-in is first in PATH, so that no real hc of this machine is ever asked to update."""
        notes = "**Faster.** All of it.\n\n- one thing that is long enough to need a second line in a window of this width, so that it breaks\n- another thing"
        for path, version in (("latest/download", jane), ("core", hc)):
            os.makedirs(f"{self.root}/releases/{path}", exist_ok=True)
            with open(f"{self.root}/releases/{path}/latest.json", "w") as f:
                f.write(json.dumps({"version": version, "generation": 1, "notes": notes}) if version else "not found")
        os.makedirs(self.root + "/stand-in", exist_ok=True)
        with open(self.root + "/stand-in/herdr-core", "w") as f:
            f.write(f'#!/bin/sh\n[ "$1" != --version ] || {{ echo hc 0.1.0; exit; }}\necho "$* $HC_SOCKET" >>"{self.root}/asked"\n{line}\n')
            os.fchmod(f.fileno(), 0o755)
        url = f"file://{self.root}/releases"
        return f"JANE_RELEASES_URL={url}", f"HERDR_RELEASES_URL={url}", f"PATH={self.root}/stand-in:{self.root}/bin:/usr/local/bin:/usr/bin:/bin"

    def leave(self):
        if self.app:
            self.app.close()
            self.app = None

    def stop(self):
        self.leave()
        for root in [self.root, *self.far.values()]:
            self.core("stop", root)

    def send(self, data):
        self.app.send(data)

    def act(self, key):
        """The prefix, then a key. A new tab gets the name that jane suggests."""
        self.app.send(PREFIX + key)
        if key == "c":
            self.see("new tab")
            self.send("\r")
            self.gone("new tab")

    def wait(self, seconds):
        self.app.pump(seconds)

    def see(self, want, seconds=8):
        """Waits until the screen matches the pattern."""
        if not self.app.pump(seconds, lambda: re.search(want, self.app.text(), re.M)):
            raise Failed(f"never saw {want!r}:\n{self.app.text()}")

    def gone(self, want, seconds=8):
        """Waits until the screen does not match the pattern any more."""
        if not self.app.pump(seconds, lambda: not re.search(want, self.app.text(), re.M)):
            raise Failed(f"still there, {want!r}:\n{self.app.text()}")

    def until(self, what, test, seconds=8):
        if not self.app.pump(seconds, test):
            raise Failed(f"never: {what}\n{self.app.text()}")

    def find(self, pattern):
        """Where the first match of the pattern is, as (column, row). All text before it must be one cell wide."""
        for y, line in enumerate(self.app.lines()):
            if m := re.search(pattern, line):
                return m.start(), y
        raise Failed(f"no {pattern!r} on the screen:\n{self.app.text()}")

    def click(self, x, y, button=0):
        self.app.mouse(button, x, y)
        self.app.mouse(button, x, y, True)

    def drag(self, x, y, to_x, to_y):
        self.app.mouse(0, x, y)
        self.app.mouse(32, (x + to_x) // 2, (y + to_y) // 2)
        self.app.mouse(32, to_x, to_y)
        self.wait(0.2)
        self.app.mouse(0, to_x, to_y, True)

    def copied(self, seconds=4):
        """What jane puts on the clipboard of the host terminal from here on."""
        self.app.raw = b""
        pattern = rb"\x1b\]52;c?;([A-Za-z0-9+/=]+)"
        self.until("a clipboard write", lambda: re.search(pattern, self.app.raw), seconds)
        return base64.b64decode(re.search(pattern, self.app.raw)[1]).decode()


def same(got, want):
    if got != want:
        raise Failed(f"got {got!r}, want {want!r}")


def far_space(t, name="box", folder="/usr"):
    """A workspace on the linked machine, made by another program there."""
    c = t.client(name)
    term = c.call("terminal.run", argv=["/bin/sh", "-c", "echo I am $0 in $PWD; exec cat", name], cwd=folder, keep=True, size={"cols": 80, "rows": 24})["address"]
    c.change(lambda d: d["spaces"].append({"id": "sp1", "name": "far-work", "folder": folder, "tabs": [{"id": "tb1", "name": "", "root": {"id": "tb1", "type": "row", "children": [
        {"id": "p1", "type": "block", "content": {"terminal": term}}]}}]}))
    return c, term
