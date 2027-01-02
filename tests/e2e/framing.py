"""Nothing that is pasted, or typed for one program, may run in another: a shell would do what it says."""
import os, signal, subprocess, sys
from bed import HERE, Failed

START, END = "\x1b[200~", "\x1b[201~"


class Catch:
    """A program that wants its pastes framed, and writes down each byte that it gets."""
    def __init__(self, t):
        self.t, self.path, self.read = t, t.root + "/got", 0
        t.see(r"[$#%]$", 20)
        t.send(f"stty raw -echo; printf '\\033[?2004h'; echo takes-$((40+2)); cat > {self.path}\r")
        t.see("takes-42")
        t.wait(0.3)

    def got(self):
        with open(self.path, "rb") as f:
            return f.read()[self.read:].decode()

    def gets(self, want, seconds=8):
        """It gets this next, and nothing else."""
        self.t.app.pump(seconds, lambda: len(self.got()) >= len(want))
        self.t.wait(0.2)
        got = self.got()
        if got != want:
            raise Failed(f"got {len(got)} bytes, want {len(want)}: {got[:200]!r}\n{self.t.app.text()}")
        self.read += len(want)


def kill_shells(root):
    """Ends the shells of a core as a machine does that has no memory left. hc starts new ones in their place."""
    rows = [line.split(None, 2) for line in subprocess.run(["ps", "-eo", "pid=,ppid=,command="], capture_output=True, text=True).stdout.splitlines()]
    holders = {pid for pid, _, command in rows if "herdr-core hold" in command and f"{root}/" in command}
    shells = [int(pid) for pid, parent, _ in rows if parent in holders]
    if not shells:
        raise Failed("found no shell to kill")
    for pid in shells:
        os.kill(pid, signal.SIGKILL)


def test_a_paste_that_pauses_stays_one(t):
    t.start()
    c = Catch(t)
    t.send(START + "one\n")
    t.wait(5.6)
    t.see("the rest of a paste is still to come")
    # As little as a key is.
    t.send("x\n")
    t.wait(0.3)
    c.gets("", 0)
    t.send("two\n\x1b[20")
    t.wait(0.4)
    t.send("1~")
    c.gets(f"{START}one\nx\ntwo\n{END}")
    t.gone("the rest of a paste")


def test_escape_drops_a_paste_whose_end_was_lost(t):
    t.start()
    c = Catch(t)
    for escape in ("\x1b", "\x1b[27u"):
        t.send(START + "gone\n")
        t.see("esc drops it")
        t.send("\r")
        t.wait(2.1)
        t.send(escape)
        t.gone("esc drops it")
        t.see("the paste was dropped")
        t.send("k")
        c.gets("k")


def test_a_paste_whose_beginning_comes_in_two_parts_is_one(t):
    t.start()
    c = Catch(t)
    # The escape is a key by the time that the rest is there.
    for cut, pause, before in ((1, 0.1, "\x1b"), (4, 0.5, ""), (5, 0.5, "")):
        t.send(START[:cut])
        t.wait(pause)
        t.send(START[cut:] + "one\ntwo\n" + END)
        c.gets(f"{before}{START}one\ntwo\n{END}")
    t.send("\x1b")
    t.wait(0.1)
    t.send("[2")
    c.gets("\x1b[2")


def test_a_large_paste_arrives_whole_and_one_that_is_too_large_says_so(t):
    t.start()
    c = Catch(t)
    text = "0123456789abcde\n" * 330_000
    t.send(START + text + END)
    c.gets(START + text + END, 20)
    t.send(START + text * 4 + END)
    t.see("cannot paste 21 MB: 16 MB is the most", 20)
    t.send("k")
    c.gets("k")


def test_a_paste_for_a_popup_that_closed_goes_nowhere_else(t):
    t.config('[[keys.command]]\nkey = "prefix+y"\ntype = "popup"\ncommand = "echo popup-here; sleep 2"\n')
    t.start()
    c = Catch(t)
    t.act("y")
    t.see("popup-here")
    t.send(START + "for the popup\n")
    t.gone("popup-here")
    t.send("more\n" + END)
    t.see("nothing was pasted")
    c.gets("", 0)
    t.send("k")
    c.gets("k")


def test_a_paste_does_not_reach_the_shell_that_replaces_a_killed_program(t):
    t.start()
    Catch(t)
    t.send(START + "echo ra''n\n")
    kill_shells(t.root)
    t.gone("takes-42", 15)
    t.see(r"^.{26}[^│]*[$#%]$")
    t.send("echo ra''n\n" + END)
    t.see("nothing was pasted")
    t.gone("ra''n")
    t.gone("ran")


def test_keys_do_not_reach_the_shell_that_replaces_a_killed_program(t):
    t.ready()
    t.send("echo LA''ST\r")
    t.see("LAST")
    t.act("[")
    t.see(" COPY ")
    kill_shells(t.root)
    t.wait(3)
    for _ in range(15):
        t.send("kj")
        t.wait(0.1)
    t.see(" COPY ")
    t.see("LAST")
    # Then the new shell shows, and has got none of these keys.
    t.send("q")
    t.gone("LAST")
    t.see(r"^.{26}[^│]*[$#%]$")
    t.send("echo sum-$((40+2))\r")
    t.see(r"^.{26}sum-42")
    t.gone("kj")


def test_the_rest_of_a_long_paste_does_not_reach_the_next_program(t):
    t.remote(f'exec "{sys.executable}" "{HERE}/tests/slow.py" 100000 0.02 "$3"')
    Catch(t)
    t.send(START + "a line that is pasted\n" * 30_000 + END)
    t.wait(1)
    kill_shells(t.root)
    t.see("the rest of the text was not pasted", 15)


def test_a_paste_waits_until_it_is_known_how_the_program_wants_it(t):
    """The history comes first, and over a slow line that takes a while."""
    c, got = t.client(), t.root + "/got"
    line = f"seq -f '%0100g' 3000; stty raw -echo; printf '\\033[?2004h'; cat > {got}"
    term = c.call("terminal.run", argv=["/bin/bash", "-c", line], cwd="/usr", keep=True, size={"cols": 90, "rows": 30})["address"]
    c.change(lambda d: d["spaces"].append({"id": "sp1", "name": "work", "folder": "/usr", "tabs": [{"id": "tb1", "name": "", "root": {"id": "tb1", "type": "row", "children": [
        {"id": "p1", "type": "block", "content": {"terminal": term}}]}}]}))
    t.remote(f'exec "{sys.executable}" "{HERE}/tests/slow.py" 100000 0.02 "$3"', env=("JANE_REMOTE_COMPRESS=0",))
    for _ in range(100):
        t.send(START + "one\ntwo" + END)
        t.wait(0.05)
    t.until("a paste", lambda: os.path.getsize(got) > 0)
    with open(got) as f:
        text = f.read()
    if text.replace(START + "one\ntwo" + END, ""):
        raise Failed(f"some came without a frame: {text[:200]!r}")
