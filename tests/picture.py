"""Draws the pictures of the readme, from a made-up session on a core of its own: `picture.py [OUT_DIR]`."""
import html, os, sys
from bed import HERE, Bed

W, H, SIZE = 8.4, 18, 14
COLORS = ["#1d2021", "#cc6666", "#8fb573", "#d8a657", "#7aa2c9", "#b48ead", "#7fb5b0", "#a8a8a8",
          "#3a3f45", "#e06c75", "#a5c78b", "#e5c07b", "#8fb8de", "#c9a5d0", "#96cdc7", "#e6e6e6"]
BACK, TEXT = "#15181b", "#d0d0d0"
LINES = {"─": "lr", "│": "ud", "┌": "rd", "┐": "ld", "└": "ru", "┘": "lu"}


def color(c, other):
    if c.tag == 1:
        if c.r < 16:
            return COLORS[c.r]
        if c.r >= 232:
            return "#" + f"{8 + 10 * (c.r - 232):02x}" * 3
        n = c.r - 16
        return "#" + "".join(f"{0 if v == 0 else 55 + 40 * v:02x}" for v in (n // 36, n // 6 % 6, n % 6))
    return f"#{c.r:02x}{c.g:02x}{c.b:02x}" if c.tag == 2 else other


def filled(ground):
    """An erased cell keeps its color outside its style, so this is what Ghostty made of both."""
    return BACK if ground is None else "#%02x%02x%02x" % ground


def draw(screen, title):
    """The screen as SVG."""
    rows = screen.cells()
    w, h = screen.cols * W, screen.rows * H
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w + 24:.0f} {h + 24}" font-family="ui-monospace,Menlo,Consolas,\'DejaVu Sans Mono\',monospace" font-size="{SIZE}">',
           f"<title>{html.escape(title)}</title>", f'<rect width="100%" height="100%" rx="8" fill="{BACK}"/>', '<g transform="translate(12 12)">']
    for y, row in enumerate(rows):
        x = 0
        while x < len(row):
            text, s, ground = row[x]
            fg, bg = color(s.fg, TEXT), filled(ground)
            if s.has(s.INVERSE):
                fg, bg = bg, fg
            look = (fg, bg, s.flags)
            end, run = x, ""
            while end < len(row):
                t, n, ground = row[end]
                nfg, nbg = color(n.fg, TEXT), filled(ground)
                if n.has(n.INVERSE):
                    nfg, nbg = nbg, nfg
                if (nfg, nbg, n.flags) != look or (t in LINES) != (text in LINES):
                    break
                run += t or " "
                end += 1
            left, top, wide = x * W, y * H, (end - x) * W
            if bg != BACK:
                out.append(f'<rect x="{left:.1f}" y="{top}" width="{wide:.1f}" height="{H}" fill="{bg}"/>')
            if text in LINES:
                path = ""
                for i, c in enumerate(run):
                    cx, cy = left + i * W + W / 2, top + H / 2
                    for to in LINES[c]:
                        path += f"M{cx:.1f} {cy}" + {"l": f"h{-W / 2}", "r": f"h{W / 2}", "u": f"v{-H / 2}", "d": f"v{H / 2}"}[to]
                out.append(f'<path d="{path}" stroke="{fg}" stroke-width="1.3" fill="none"/>')
            elif run.strip():
                lead = len(run) - len(run.lstrip())
                body = run.strip()
                more = (' font-weight="bold"' if s.has(s.BOLD) else "") + (' opacity="0.6"' if s.has(s.FAINT) else "")
                out.append(f'<text x="{left + lead * W:.1f}" y="{top + 13.5}" textLength="{len(body) * W:.1f}" fill="{fg}"{more} xml:space="preserve">{html.escape(body)}</text>')
            x = end
    at = screen.cursor()
    if at:
        out.append(f'<rect x="{at[0] * W:.1f}" y="{at[1] * H}" width="{W}" height="{H}" fill="{TEXT}" opacity="0.7"/>')
    return "\n".join(out + ["</g></svg>", ""])


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else HERE + "/docs"
    t = Bed()
    try:
        home = t.root
        for d in ("shop", "shop/src", "shop/tests", "blog"):
            os.makedirs(f"{home}/{d}", exist_ok=True)
        with open(f"{home}/.bashrc", "w") as f:
            f.write("PS1='\\[\\e[34m\\]\\W \\[\\e[32m\\]$ \\[\\e[0m\\]'\n"
                    "say() { printf '\\e]7501;state=%s:app=%s\\e\\\\' \"$1\" \"$2\"; }\n")
        with open(f"{home}/shop/agent.sh", "w") as f:
            f.write("""clear; say working pi
printf '\\e[1m> \\e[0mThe cart loses items after a reload. Find out why.\\n\\n'
printf '\\e[32m●\\e[0m Read \\e[1msrc/cart.js\\e[0m, \\e[1msrc/store.js\\e[0m\\n'
printf '  The cart is saved before the last item is in it.\\n\\n'
printf '\\e[32m●\\e[0m Edit \\e[1msrc/cart.js\\e[0m\\n'
printf '  \\e[31m- save(cart); cart.push(item)\\e[0m\\n  \\e[32m+ cart.push(item); save(cart)\\e[0m\\n\\n'
printf '\\e[33m◐\\e[0m Running the tests...\\n'
sleep 1000
""")
        with open(f"{home}/blog/agent.sh", "w") as f:
            f.write("""clear; say blocked claude-code
printf '\\e[1m> \\e[0mWrite a post about the release.\\n\\nMay I publish it?\\n\\n\\e[36m  1. Yes\\n\\e[0m  2. No\\n'
sleep 1000
""")
        with open(f"{home}/shop/test.sh", "w") as f:
            f.write("""clear; for i in 'adds an item' 'removes an item' 'keeps items after a reload' 'empties the cart' 'counts the total'; do printf ' \\e[32m✓\\e[0m %s\\n' "$i"; done
printf '\\n\\e[1m 5 passed\\e[0m in 0.8 s\\n\\n'
""")
        os.system(f"git init -q -b fix-cart {home}/shop && git init -q -b main {home}/blog")
        t.config('[theme]\nname = "terminal"\n[ui]\nlogo_motion = false\ntab_bar_right = [{ type = "zoom" }, { type = "command", command = "echo release on Friday" }]\n[ui.toast]\ndelivery = "off"\n[ui.sound]\nenabled = false\n')
        colors = "".join(f"\x1b]4;{i};{c}\x1b\\" for i, c in enumerate(COLORS)).encode()
        t.start(cols=118, rows=32)
        t.app.feed(colors)
        t.see(r"\$$", 15)
        t.send("cd shop && clear\r")
        t.see(r"shop \$$")
        t.act("W")
        t.send("shop\r")
        t.act("v")
        t.see("┐┌")
        t.wait(0.5)
        t.act("-")
        t.wait(0.7)
        t.send("cd ~/shop; . ./test.sh\r")
        t.see("5 passed")
        t.act("k")
        t.wait(0.5)
        t.send("cd ~/shop; clear; i=200; while :; do echo \"GET /items/$i 200 $((i % 7 + 2)) ms\"; i=$((i+1)); sleep .3; done\r")
        t.act("h")
        t.wait(0.5)
        t.send(". ./agent.sh\r")
        t.act("T")
        t.send("fix\r")
        t.act("N")
        t.wait(1)
        t.send("cd ~/blog && clear\r")
        t.wait(0.5)
        t.act("W")
        t.send("blog\r")
        t.send(". ./agent.sh\r")
        t.see("May I publish")
        t.wait(1)
        t.act("w")
        t.send("\x1b[A\r")
        t.see("GET /items")
        t.see("fix-cart", 15)
        t.see(r"^   main", 25)
        c = t.client()
        pi = next(x["address"] for x in c.call("terminal.list")["terminals"] if (x.get("status") or {}).get("app") == "pi")
        for name, state, app in (("reviewer", "working", "claude-code"), ("test-runner", "idle", "pi")):
            c.call("terminal.run", line=f"printf '\\033]7501;state={state}:app={app}\\033\\\\'; exec cat", cwd=home, parent=pi, outlive_parent=True, name=name, keep=True, size={"cols": 80, "rows": 24})
        t.see("test-runner")
        t.wait(2)
        for name, title in (("panes", "Three panes, two workspaces and two agents"), ("wall", "All terminals at once, live")):
            with open(f"{out}/{name}.svg", "w") as f:
                f.write(draw(t.app, title))
            t.act("a")
            t.wait(1)
        t.start(cols=44, rows=32)
        t.app.feed(colors)
        t.see("switch")
        t.click(*t.find("switch"))
        t.see("new workspace")
        t.wait(1)
        with open(f"{out}/narrow.svg", "w") as f:
            f.write(draw(t.app, "The list of agents and workspaces in a narrow window"))
    finally:
        t.stop()


main()
