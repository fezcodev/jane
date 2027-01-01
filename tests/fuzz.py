"""Random keys, clicks, pastes and window sizes on a core of its own: `fuzz.py SECONDS [SEED]`. It fails when jane ends with an error."""
import random, subprocess, sys, time
from bed import PREFIX, Bed

KEYS = [PREFIX + k for k in "?bagcvtzro[smRGehHjJkKlLnNpP123xXwWDT-	" + PREFIX]
KEYS += ["\x1b[A", "\x1b[B", "\x1b[C", "\x1b[D", "\x1b[5~", "\x1b[6~", "\x1b", "\r", *"qvyjkhlGg0$w", "é", "漢", "\x03", "\x1b[24~"]
KEYS += ["seq 1 300\r", "ls --color /usr\r", "\x1b[200~pasted\ntext\x1b[201~", "clear\r", "exit\r", "less /etc/services\r"]
KEYS += ["printf '\\033]7501;state=blocked:app=pi\\033\\\\'\r", "printf '\\033]7501;state=working:app=pi\\033\\\\'\r", "printf '\\033[3J'\r"]
KEYS += ["printf '\\a\\033]9;%3000s\\a\\033]777;notify;x\\a\\033]52;c;eA==\\a\\033]99;i=1:d=0;x\\a'\r", "sleep 2; printf '\\033]9;later\\a'\r"]
SIZES = [(1, 1), (2, 2), (10, 3), (27, 20), (30, 8), (65, 5), (80, 24), (100, 30), (200, 60)]
AROUND = ['tab_bar_position = "bottom"', 'tab_bar_right = [{ type = "zoom" }, { type = "command", command = "date", interval_seconds = 1 }]', "pane_gaps = false", "pane_outer_borders = false",
          "hide_tab_bar_when_single_tab = true", 'sidebar_collapsed_mode = "hidden"', "sidebar_width = 36", 'agent_panel_sort = "priority"', 'status_indicators = "symbols"']


def main():
    seconds, seed = float(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else random.randrange(1 << 30)
    print("seed", seed, flush=True)
    rng, log, starts, t = random.Random(seed), [], 1, Bed()
    around = [x for x in AROUND if rng.random() < .3] + [f'pane_borders = "{rng.choice(["auto", "always", "off"])}"']
    t.config("[ui]\n" + "\n".join(around) + '\n[ui.toast]\ndelivery = "%s"\ndelay_seconds = 0\n' % rng.choice(["herdr", "terminal", "system"]))
    try:
        app = t.start(100, 30)
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            r = rng.random()
            if r < .6:
                what = rng.choice(KEYS)
                app.send(what)
            elif r < .95:
                what = (rng.choice([0, 0, 0, 1, 2, 32, 32, 35, 64, 65]), rng.randrange(app.cols + 5), rng.randrange(app.rows + 3), rng.random() < .4)
                app.mouse(*what)
            else:
                what = rng.choice(SIZES)
                app.resize(*what)
            log.append(what)
            app.pump(rng.choice([0, .01, .03, .1]))
            if app.ended:
                # Some keys leave jane, which is no error.
                code = app.close()
                if code != 0:
                    print(f"jane ended with {code} after {len(log)} actions, the last of them {log[-12:]}")
                    print(app.raw[-3000:].decode(errors="replace"))
                    return 1
                app, starts = t.start(app.cols, app.rows), starts + 1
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
