"""Random keys, clicks, pastes, images and window sizes on a core of its own: `fuzz.py SECONDS [SEED]`. It fails when jane ends with an error.

Every other start is over a stand-in for ssh, whose lines stall, go on and break at random."""
import base64, os, random, signal, subprocess, sys, time, zlib
from bed import COPIED, PREFIX, Bed

KEYS = [PREFIX + k for k in "?bagcvtzro[smRGehHjJkKlLnNpP123xXwWDTyui-\t" + PREFIX]
KEYS += ["\x1b[A", "\x1b[B", "\x1b[C", "\x1b[D", "\x1b[5~", "\x1b[6~", "\x1b", "\r", *"qvyjkhlGgu0$w", "é", "漢", "\x03", "\x1b[24~", "\x16", "\x1b[200~\x1b[201~"]
KEYS += ["seq 1 300\r", "ls --color /usr\r", "\x1b[200~pasted\ntext\x1b[201~", "clear\r", "exit\r", "less /etc/services\r"]
KEYS += ["printf '\\033]7501;state=blocked:app=pi\\033\\\\'\r", "printf '\\033]7501;state=working:app=pi\\033\\\\'\r", "printf '\\033[3J'\r"]
KEYS += ["printf '\\a\\033]9;%3000s\\a\\033]777;notify;x\\a\\033]52;c;eA==\\a\\033]99;i=1:d=0;x\\a'\r", "sleep 2; printf '\\033]9;later\\a'\r"]
KEYS += ["\x1b[I", "\x1b[O", "printf '\\033[?25l'\r"]
KEYS += ["/a\r", "?漢\x7f1\r", "n", "N", "/", "/a", "\t", "\x04", "\x04", "sbid"]
KEYS += [PREFIX + "m", PREFIX + "m", PREFIX + "mh", PREFIX + "G\r", PREFIX + "ma", "/", "h", "u", "c", "box\r"]
KEYS += [PREFIX + "[", PREFIX + "[?e\r", "V", "W", "B", "{", "}", "^", "printf '\\033]8;;https://a.dev/\\007%2000s\\033]8;;\\007'\r"]
COMMANDS = "".join(f'[[keys.command]]\nkey = "prefix+{k}"\ntype = "{kind}"\ncommand = "{line}"\n' for k, kind, line in (("y", "popup", "ls; cat"), ("u", "pane", "read x"), ("i", "shell", "exit 3")))
EDITOR = ["EDITOR=head -3"]
CONFIGS = ['[theme]\nname = "nord"\n', '[theme]\nname = "terminal"\nauto_switch = true\n', '[keys]\nprefix = 1\n[ui]\nsidebar_width = 40\n', "[keys", "", '[terminal]\ndefault_shell = "/bin/sh"\nnew_cwd = "current"\n[advanced]\nscrollback_limit_bytes = 0\n[experimental]\nreveal_hidden_cursor_for_cjk_ime = true\n']
SIZES = [(1, 1), (2, 2), (10, 3), (27, 20), (30, 8), (65, 5), (80, 24), (100, 30), (200, 60)]
AROUND = ['tab_bar_position = "bottom"', 'tab_bar_right = [{ type = "zoom" }, { type = "command", command = "date", interval_seconds = 1 }]', "pane_gaps = false", "pane_outer_borders = false",
          "hide_tab_bar_when_single_tab = true", 'sidebar_collapsed_mode = "hidden"', "sidebar_width = 36", 'agent_panel_sort = "priority"', 'status_indicators = "symbols"', 'host_cursor = "drawn"']


def hurt(t, rng):
    """Stops, continues or ends one of the last lines. Returns what it did."""
    pids = [p for p in t.dials()[-3:] if p not in t.ended]
    if not pids:
        return None
    pid, how = rng.choice(pids), rng.choice([signal.SIGSTOP, signal.SIGCONT, signal.SIGCONT, signal.SIGKILL])
    try:
        os.kill(pid, how)
    except ProcessLookupError:
        pass
    if how == signal.SIGKILL:
        t.ended.add(pid)
    return pid, how.name


def begin(t, starts, cols, rows):
    # There is always something new, so that a click finds the window for it. Over ssh it is only jane, as no stand-in
    # for hc is there to be updated.
    env = [*EDITOR, *COPIED, *t.newer("99.0.0", "sleep 1; exit 1", "99.0.0")]
    app = t.remote(cols=cols, rows=rows, env=env[:len(EDITOR) + len(COPIED) + 1]) if starts % 2 == 0 else t.start(cols, rows, env=env)
    # Before jane has the terminal, ctrl+c ends it as it ends any program.
    app.pump(5, lambda: app.bytes > 0)
    return app


NUMBERS = [0, 1, 2, 3, 7, 20, 90, 4096, 9_999_999, 2147483647, 4294967295, -1, -2147483648]


def image(rng):
    """A shell line that prints an image command: one that makes sense, or one that hardly does."""
    w, h = rng.choice([1, 2, 30, 200]), rng.choice([1, 3, 40, 300])
    keys = {"a": rng.choice("TTTTtpdfqac"), "i": rng.randrange(1, 6), "q": 2, "s": w, "v": h, "f": rng.choice([24, 32, 100])}
    for key in rng.sample("prczxywhXYCUdmPQHVOSn", rng.randrange(5)):
        keys[key] = rng.choice("aAiIpPcCzZrR") if key == "d" else rng.choice(NUMBERS[:6] if rng.random() < .7 else NUMBERS)
    data = bytes([rng.randrange(256)]) * (w * h * (4 if keys["f"] == 32 else 3))
    if rng.random() < .8:
        keys["o"], data = "z", zlib.compress(data)
    if rng.random() < .1:
        data = data[:rng.randrange(len(data))]
    if keys["a"] in "pd" or len(data) > 2000:
        data = b""
    return "printf '\\033_G%s;%s\\033\\\\'\r" % (",".join(f"{k}={v}" for k, v in keys.items()), base64.b64encode(data).decode())


def main():
    seconds, seed = float(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else random.randrange(1 << 30)
    print("seed", seed, flush=True)
    rng, log, starts, t = random.Random(seed), [], 1, Bed()
    around = [x for x in AROUND if rng.random() < .3] + [f'pane_borders = "{rng.choice(["auto", "always", "off"])}"']
    t.config("[ui]\n" + "\n".join(around) + '\n[ui.toast]\ndelivery = "%s"\ndelay_seconds = 0\n' % rng.choice(["herdr", "terminal", "system"]) + COMMANDS)
    t.link("box")
    subprocess.run("git init -q . && git commit -q --allow-empty -m one", shell=True, cwd=t.root, check=True, env={**os.environ, "HOME": t.root, **{f"GIT_{x}_{y}": "a@b.c" for x in ("AUTHOR", "COMMITTER") for y in ("NAME", "EMAIL")}})
    png = b"\x89PNG\r\n\x1a\n"
    t.clipboard(*[png + bytes(rng.choice([0, 9000, 200_000, 3_000_000])) if rng.random() < .8 else b"junk" for _ in range(20)], look=.02, read=.1)
    try:
        app, t.ended = begin(t, starts, 100, 30), set()
        over = 0
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            r = rng.random()
            if starts % 2 == 0 and r < .03:
                what = hurt(t, rng)
            elif r < .6:
                what = rng.choice(KEYS) if rng.random() < .85 else image(rng)
                app.send(what)
            elif r < .95:
                what = (rng.choice([0, 0, 0, 1, 2, 4, 32, 32, 35, 51, 64, 65, 66]), rng.randrange(app.cols + 5), rng.randrange(app.rows + 3), rng.random() < .4)
                app.mouse(*what)
            elif r < .96:
                # It counts from the next reload on, or the next start.
                what = rng.choice(CONFIGS)
                t.config(what and what + COMMANDS)
            else:
                what = rng.choice(SIZES)
                app.resize(*what)
            log.append(what)
            app.pump(rng.choice([0, .01, .03, .1]))
            over += 1
            # Another start now and then. Some keys leave jane, too, which is no error.
            if over > 400 or app.ended:
                told = not app.ended
                code = app.close()
                if code != 0 and not (told and code in (-signal.SIGTERM, 128 + signal.SIGTERM)):
                    print(f"jane ended with {code} after {len(log)} actions, the last of them {log[-12:]}")
                    print(app.raw[-3000:].decode(errors="replace"))
                    return 1
                over, starts = 0, starts + 1
                app = begin(t, starts, app.cols, app.rows)
        app.resize(100, 30)
        app.pump(1)
        if app.ended:
            print("jane ended at the last resize with", app.close())
            return 1
        memory = subprocess.run(["ps", "-o", "rss=", "-p", str(app.pid)], capture_output=True, text=True).stdout.strip()
        print(f"alive after {len(log)} actions and {starts} starts, with {memory} kB of memory")
        print(app.text())
        return 0
    finally:
        t.stop()


sys.exit(main())
