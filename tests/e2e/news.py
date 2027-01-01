"""Who is told that an agent needs somebody or is done: once, and only when nobody looks."""
import json, os, re, socket, threading, time
from bed import Failed, same

# The sidebar says the state of an agent in a word.
WORDS = '\n[ui.sidebar.agents]\nrows = [["state_icon", "workspace", "state_text"], ["agent"]]\n'
QUICK = '[ui.toast]\ndelivery = "%s"\ndelay_seconds = 0\n'


class Agent:
    """A program that reports the states it is told to, in a tab of its own."""

    def __init__(self, t, name="a", app="claude-code", tab=None):
        self.pipe = f"{t.root}/{name}.pipe"
        os.mkfifo(self.pipe)
        self.fd = os.open(self.pipe, os.O_RDWR)
        space = t.call("doc.get", name="herdr-app")["value"]["spaces"][0]["id"]
        line = f"exec 3<>{self.pipe}; while read -r s <&3; do printf \"$s\"; done"
        self.address = json.loads(t.hc("run", "--bg", "--label", f"herdr.space={space}", "--label", f"herdr.tab={tab or 'tb' + name}", "--label", "herdr.seen=0", "--", "sh", "-c", line))["address"]
        self.app = app

    def prints(self, text):
        os.write(self.fd, text.encode() + b"\n")

    def is_(self, state):
        self.prints(rf"\033]7501;state={state}:app={self.app}\033\\")


def tabs(t):
    return t.call("doc.get", name="herdr-app")["value"]["spaces"][0]["tabs"]


def with_agents(t, config, *names):
    t.config(config + WORDS)
    t.ready()
    agents = [Agent(t, n) for n in names]
    t.until("a tab for each agent", lambda: len(tabs(t)) == len(names) + 1)
    for a in agents:
        a.is_("working")
    t.until("they work", lambda: sum((x.get("status") or {}).get("state") == "working" for x in t.call("terminal.list")["terminals"]) == len(names))
    t.until("jane shows it", lambda: t.app.text().count("· working") >= min(len(names), 5))
    t.wait(0.3)
    return agents


def sounds(t):
    return [x for x in t.told() if x.split("|")[0] in ("afplay", "paplay")]


def shown(t):
    return [x for x in t.told() if x.startswith("terminal-notifier")]


def test_a_card_says_that_an_agent_waits_and_opens_its_pane(t):
    a, b = with_agents(t, '[ui]\nwindow_title = "tab {tab}"\n' + QUICK % "herdr", "a", "b")
    at = [str(1 + next(i for i, x in enumerate(tabs(t)) if a.address in json.dumps(x))), str(1 + next(i for i, x in enumerate(tabs(t)) if b.address in json.dumps(x)))]
    a.is_("blocked")
    t.see(r"● claude needs attention")
    t.see(rf"~ · 1 · {at[0]}")
    b.is_("idle")
    t.wait(0.5)
    t.act("o")
    t.see(r"● claude finished")
    t.see(rf"~ · 1 · {at[1]}")
    t.until("the tab of the first", lambda: f"\x1b]0;tab {at[0]}\x07".encode() in t.app.raw)
    t.click(*t.find(r"claude finished"))
    t.gone(r"claude finished", 2)
    t.until("the tab of the second", lambda: f"\x1b]0;tab {at[1]}\x07".encode() in t.app.raw)
    same(len(sounds(t)), 2)


def test_a_card_that_waited_is_dropped_once_somebody_looked(t):
    a, b, c = with_agents(t, QUICK % "herdr", "a", "b", "c")
    a.is_("blocked")
    t.see(r"claude needs attention")
    b.is_("idle")
    c.is_("blocked")
    t.wait(0.5)
    c.is_("working")
    t.act(str(1 + next(i for i, x in enumerate(tabs(t)) if b.address in json.dumps(x))))
    t.gone(r"claude needs attention", 10)
    t.wait(0.5)
    if re.search("claude (finished|needs)", t.app.text()):
        raise Failed("a card for what somebody saw, or for an agent that works again")


def test_an_agent_behind_a_zoomed_pane_is_told(t):
    (a,) = with_agents(t, QUICK % "system", "a")
    t.act("2")
    t.act("v")
    t.wait(0.5)
    t.act("z")
    t.wait(0.5)
    a.is_("idle")
    t.until("the notification", lambda: shown(t) and sounds(t))


def test_an_agent_that_waits_before_it_has_a_pane_is_told(t):
    t.config('[ui.toast]\ndelivery = "system"\n')
    t.ready()
    Agent(t, "a").is_("blocked")
    t.until("the notification", lambda: shown(t))
    t.wait(1)
    same((len(shown(t)), len(sounds(t))), (1, 1))


def test_nobody_is_told_about_the_tab_in_view(t):
    (a,) = with_agents(t, QUICK % "system", "a")
    t.act("2")
    t.wait(0.5)
    a.is_("idle")
    t.wait(1.5)
    same(t.told(), [])
    # Nobody sees it once the window is not in front.
    t.send("\x1b[O")
    a.is_("working")
    t.wait(0.3)
    a.is_("idle")
    t.until("the notification", lambda: shown(t))
    same(shown(t)[0].split("|")[1:5], ["-title", "claude finished", "-message", shown(t)[0].split("|")[4]])
    t.wait(1)
    same((len(shown(t)), len(sounds(t))), (1, 1))


def test_a_state_has_to_last(t):
    (a,) = with_agents(t, '[ui.toast]\ndelivery = "system"\n[ui.sound.agents]\nclaude = "off"\n', "a")
    a.is_("blocked")
    t.wait(0.3)
    a.is_("working")
    t.wait(1.5)
    same(t.told(), [])
    a.is_("blocked")
    t.until("the notification", lambda: shown(t))
    t.wait(1)
    same(len(t.told()), 1)


def test_forty_agents_at_once(t):
    agents = with_agents(t, QUICK % "system", *[f"a{i}" for i in range(40)])
    for a in agents:
        a.is_("idle")
    # A key does not wait for any of it.
    t.send("echo ty''ped\r")
    began = time.monotonic()
    t.see(r"typed")
    if time.monotonic() - began > 1:
        raise Failed("a key waited")
    try:
        t.until("a notification for each", lambda: len(shown(t)) >= 40, 15)
    except Failed:
        raise Failed(f"told {sorted(x.split('|')[-1] for x in t.told())} of {sorted(a.address for a in agents)}")
    t.wait(1.5)
    same((len(shown(t)), len({x.split("|")[-1] for x in shown(t)}), len(sounds(t))), (40, 40, 1))


def test_two_janes_on_one_core_tell_once(t):
    (a, b) = with_agents(t, QUICK % "system", "a", "b")
    other = t.another()
    try:
        other.pump(5, lambda: "working" in other.text())
        a.is_("blocked")
        t.until("the notification", lambda: shown(t))
        other.pump(1)
        t.wait(0.5)
        same((len(shown(t)), len(sounds(t))), (1, 1))
        # The one that is left takes over.
        t.leave()
        t.app = other
        t.wait(0.5)
        b.is_("blocked")
        t.until("the notification of the other", lambda: len(shown(t)) == 2)
        t.wait(0.5)
        same(len(shown(t)), 2)
    finally:
        other.close()


def test_what_one_jane_shows_is_seen_for_the_other(t):
    (a,) = with_agents(t, '[ui.toast]\ndelivery = "herdr"\n', "a")
    other = t.another()
    try:
        other.pump(5, lambda: "working" in other.text())
        other.send("\x02" + "2")
        other.pump(1)
        a.is_("idle")
        for _ in range(5):
            other.pump(0.2)
            t.wait(0.2)
        t.see(r"· idle")
        if re.search("claude finished", t.app.text()):
            raise Failed("told, although the other one shows it")
        same(t.call("terminal.get", terminal=a.address)["labels"]["herdr.seen"], "1")
    finally:
        other.close()


class Line:
    """A socket in front of the core's own, which can be cut."""

    def __init__(self, path, core):
        self.path, self.core, self.ends = path, core, []
        self.mend()

    def mend(self):
        self.door = socket.socket(socket.AF_UNIX)
        self.door.bind(self.path)
        self.door.listen()
        threading.Thread(target=self.serve, args=(self.door,), daemon=True).start()

    def serve(self, door):
        while True:
            try:
                near = door.accept()[0]
            except OSError:
                return
            far = socket.socket(socket.AF_UNIX)
            far.connect(self.core)
            self.ends += [near, far]
            for one, two in ((near, far), (far, near)):
                threading.Thread(target=self.carry, args=(one, two), daemon=True).start()

    def carry(self, one, two):
        try:
            while data := one.recv(65536):
                two.sendall(data)
        except OSError:
            pass

    def cut(self):
        os.unlink(self.path)
        for s in [self.door, *self.ends]:
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            s.close()
        self.ends = []


def test_news_from_while_the_connection_was_gone(t):
    core = t.socket
    line = Line(t.root + "/line.sock", core)
    t.socket = line.path
    (a, b, c) = with_agents(t, QUICK % "system", "a", "b", "c")
    t.socket = core
    a.is_("blocked")
    b.is_("idle")
    t.until("both notifications", lambda: len(shown(t)) == 2)
    a.prints(r"\033]52;c;b25jZQ==\007")
    t.until("the clipboard", lambda: b"b25jZQ==" in t.app.raw)
    line.cut()
    t.see("connection to hc is gone", 10)
    c.is_("blocked")
    # It was done before and nobody looked, and now it does one more turn.
    b.is_("working")
    t.wait(0.3)
    b.is_("idle")
    t.wait(0.5)
    same(len(shown(t)), 2)
    line.mend()
    t.gone("connection to hc is gone", 15)
    t.until("two more", lambda: len(shown(t)) == 4)
    t.wait(1.5)
    # Two that come together are shown in any order.
    told = [x.split("|")[-1] for x in shown(t)]
    same((sorted(told[:2]), sorted(told[2:])), ([f"jane-{a.address}", f"jane-{b.address}"], [f"jane-{b.address}", f"jane-{c.address}"]))
    same(t.app.raw.count(b"b25jZQ=="), 1)


def test_the_host_terminal_shows_it(t):
    (a,) = with_agents(t, QUICK % "terminal", "a")
    t.app.raw = b""
    a.is_("blocked")
    t.until("a notification for the host", lambda: b"\x1b]777;notify;claude needs attention;" in t.app.raw)
    same(shown(t), [])


def test_programs_notify_ring_and_copy(t):
    t.config(QUICK % "system")
    t.ready()
    Agent(t, "a").prints("ready")
    t.until("its tab", lambda: len(tabs(t)) == 2)
    p = Agent(t, "b")
    t.until("its tab", lambda: len(tabs(t)) == 3)
    t.app.raw = b""
    p.prints(r"\007\033]52;c;aGVsbG8=\007")
    t.until("the clipboard", lambda: b"\x1b]52;c;aGVsbG8=\x07" in t.app.raw)
    t.until("the bell", lambda: t.app.raw.endswith(b"\x07"))
    p.prints(r"\033]9;%s\007" % ("long " * 700))
    t.until("a long one", lambda: len(shown(t)) == 1)
    p.prints(r"\033]777;notify;no text\007")
    t.until("one without a text", lambda: len(shown(t)) == 2)
    p.prints(r"\033]99;i=1:d=0;Kitty\033\\\033]99;i=1:p=body;says hi\033\\")
    t.until("one in parts", lambda: len(shown(t)) == 3)
    p.prints(r"\033]9;\007\033]777;notify;;\007\033]9;4;1;50\007")
    t.wait(0.7)
    same([x.split("|")[2] for x in shown(t)][1:], ["no text", "Kitty"])
    same(shown(t)[2].split("|")[4], "says hi")
    # Its history loads now, with a second stream. What it says meanwhile counts once.
    t.app.raw = b""
    for i in range(8):
        p.prints(r"\033]52;c;%s\007" % f"bnVt{i:04}")
        if i == 3:
            t.act("3")
        t.wait(0.05)
    t.wait(1)
    same(re.findall(rb"\x1b\]52;c;bnVt(\d+)", t.app.raw), [b"%04d" % i for i in range(8)])


def test_without_a_notifier_the_next_program_is_tried(t):
    for name in ("terminal-notifier", "osascript", "notify-send"):
        open(f"{t.root}/no-{name}", "w").close()
    (a,) = with_agents(t, QUICK % "system" + '[ui.sound]\nrequest_path = "own.mp3"\n', "a")
    a.is_("blocked")
    t.until("all of them", lambda: any(x.startswith("gdbus") for x in t.told()))
    t.until("the file", lambda: sounds(t))
    same([x.split("|")[0] for x in t.told() if x not in sounds(t)], ["terminal-notifier", "osascript", "notify-send", "gdbus"])
    same(sounds(t)[0].split("|")[1].endswith("/config/jane/own.mp3"), True)


def test_the_sound_arrives_whole_and_leaves_no_file(t):
    (a,) = with_agents(t, "", "a")
    a.is_("blocked")
    t.until("the sound", lambda: sounds(t) and os.path.exists(t.root + "/played"))
    with open(t.root + "/played", "rb") as f:
        sound = f.read()
    same((sound[:4], sound[8:12], len(sound)), (b"RIFF", b"WAVE", 28844))
    file = sounds(t)[0].split("|")[1]
    t.until("the file goes", lambda: not os.path.exists(os.path.dirname(file)))
    a.is_("working")
    a.is_("idle")
    t.until("the other sound", lambda: len(sounds(t)) == 2)
    same(shown(t), [])


def test_a_turning_spinner_draws_nothing(t):
    (a,) = with_agents(t, "", "a")
    a.prints(r"\033]0;⠋ busy\007")
    t.wait(1)
    before = t.app.bytes
    for i in range(30):
        a.prints(rf"\033]0;{'⠋⠙⠹⠸'[i % 4]} busy\007")
        t.wait(0.05)
    same(t.app.bytes - before, 0)
