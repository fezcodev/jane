"""Images in panes: the host terminal must show the pixels that the program's own terminal would."""
import os, random, re, sys
from bed import Failed, same
from pictures import Picture, alone, differs, host, noise, part

# The pane of a window of 120 by 34 cells: beside the sidebar, under the tabs, and left of the scrollbar.
PANE = (26, 1, 93, 33)
UPLOAD = rb"\x1b_Ga=t,"


def show(t, text, name="shown"):
    """Lets a program print `text` into the pane, which it clears first. It goes on until ctrl+c."""
    path = f"{t.root}/{name}"
    with open(path, "w") as f:
        f.write("\x1b[H\x1b[2J" + text)
    t.send(f"stty -echo; cat {path}; sleep 1000\r")


def settle(t, test, seconds):
    """Waits until `test()` holds. It looks only when nothing came since the last time, as reading all pixels is slow:
    on macOS a large image comes in thousands of reads."""
    heard = [-1]

    def quiet():
        before, heard[0] = heard[0], t.app.bytes
        return before == t.app.bytes and test()
    t.until("the pixels", quiet, seconds)


def check(t, text, covered=(), seconds=8, pane=PANE, start="\x1b[H", scaled=False):
    """Waits until the host shows in the pane what `text` shows in a terminal of its own."""
    want = alone(start + text, pane[2], pane[3])
    if not any(any(line) for line in want):
        raise Failed("the reference shows no image")
    why = [""]
    covered = [(x - pane[0], y - pane[1], w, h) for x, y, w, h in covered]

    def same_pixels():
        why[0] = differs(part(host(t.app), *pane), want, covered, scaled)
        return not why[0]
    try:
        settle(t, same_pixels, seconds)
    except Failed:
        raise Failed(f"{why[0]}\n{t.app.text()}") from None


def test_an_image_shows_its_own_pixels(t):
    t.ready()
    for how in ("png", "raw", "zlib"):
        text = "above\r\n  " + noise(205, 95).command(how=how) + "\r\nbelow"
        show(t, text)
        check(t, text)
        t.send("\x03")


def test_sizes_and_offsets_in_cells_and_pixels(t):
    t.ready()
    a, b = noise(100, 80), noise(60, 60, 5)
    for text in (
        a.command("a=T,c=20,r=8"),
        a.command("a=T,c=20"),
        a.command("a=T,r=6"),
        a.command("a=T,x=20,y=20,w=40,h=40"),
        a.command("a=T,X=3,Y=7"),
        b.command("a=T,i=1,p=1,z=-1,C=1") + "text over it" + "\x1b_Ga=p,i=1,p=2,z=3;\x1b\\",
    ):
        show(t, text)
        check(t, text)
        t.send("\x03")


def test_images_are_cut_at_the_edges_of_their_pane(t):
    t.ready()
    for text in (
        # Out at the right, then at the top and partly in the scrollback.
        "\x1b[3;80H" + noise(400, 120).command("a=T,C=1"),
        noise(300, 400).command("a=T,c=60,r=40"),
        "\x1b[10;1H" + noise(300, 400).command("a=T") + "\r\n" * 18,
    ):
        show(t, text)
        check(t, text)
        t.send("\x03")


def test_output_moves_images_and_the_wheel_brings_them_back(t):
    t.ready()
    text = noise(200, 200).command() + "\r\n" + "".join(f"line {i}\r\n" for i in range(60))
    show(t, text)
    t.see("line 59")
    same(any(any(line) for line in host(t.app)), False)
    back = ""
    for _ in range(12):
        t.app.mouse(64, 60, 10)
    t.see(r"line 1 *[▕▐]?$")
    t.until("the image in the scrollback", lambda: any(any(line) for line in host(t.app)))
    # Ends of lines below show which row the image has.
    y = next(i for i, line in enumerate(t.app.lines()) if re.search(r"line 0\b", line))
    top = y - 10
    want = alone("\x1b[H" + noise(200, 200).command("a=T,C=1"), 93, 33)
    rows = min(10, y - 1)
    why = differs(part(host(t.app), 26, max(top, 1), 93, rows), part(want, 0, 10 - rows, 93, rows))
    same(why, back)


def test_an_image_goes_to_the_host_once(t):
    t.ready()
    text = noise(200, 100).command("a=T,i=3") + "\r\n"
    show(t, text)
    check(t, text)
    t.app.raw = b""
    for i in range(30):
        t.send("x")
        t.wait(0.02)
    t.act("?")
    t.see("keybinds")
    t.send("\x1b")
    t.gone("keybinds")
    t.act("c")
    t.see(r"[$#%] *$")
    same(any(any(line) for line in host(t.app)), False)
    t.act("p")
    check(t, text)
    same(len(re.findall(UPLOAD, t.app.raw)), 0)


def box(t):
    """The cells of the box on the screen, once all of it is there."""
    t.see("┘")
    x, y = t.find("┌")
    lines = t.app.lines()
    return x, y, lines[y].index("┐") + 1 - x, next(i for i, l in enumerate(lines) if "└" in l) + 1 - y


def test_windows_bars_and_selections_cut_images(t):
    t.ready()
    text = "\x1b[6;1Hwords under the image\x1b[H" + noise(900, 640).command("a=T,C=1")
    show(t, text)
    check(t, text)
    t.act("")
    t.see("PREFIX")
    check(t, text, [(26, 33, 94, 1)])
    t.send("?")
    t.see("esc close")
    check(t, text, [box(t)])
    t.send("\x1b")
    check(t, text)
    t.app.mouse(0, 40, 5)
    t.app.mouse(32, 50, 7)
    marked = [(40, 5, 79, 1), (26, 6, 93, 1), (26, 7, 25, 1)]
    check(t, text, marked)
    t.app.mouse(0, 50, 7, True)
    t.see("copied")
    check(t, text, [box(t)], 1.5)
    t.gone("copied")
    check(t, text)
    # A menu, and then copy mode: the selection stays, and the cursor and the bar of the mode are over the image, too.
    t.click(40, 5, 2)
    t.see("Split right")
    check(t, text, [box(t)])
    t.send("\x1b")
    t.gone("Split right")
    t.act("[")
    t.see("COPY")
    t.send("Vj")
    check(t, text, [(26, 1, 93, 2), (26, 33, 93, 1)])


def test_a_popup_covers_images_and_has_its_own(t):
    text, inside = noise(900, 640).command("a=T,C=1"), "in the popup\r\n" + noise(200, 100, 3).command("a=T,C=1")
    with open(t.root + "/inside", "w") as f:
        f.write("\x1b[H\x1b[2J" + inside)
    t.config(f'[[keys.command]]\nkey = "prefix+y"\ntype = "popup"\ncommand = "stty -echo; read x; cat {t.root}/inside; read x"\nwidth = "50%"\nheight = 12\n')
    t.ready()
    show(t, text)
    check(t, text)
    t.act("y")
    t.wait(0.5)
    x, y, w, h = box(t)
    check(t, text, [(x, y, w, h)])
    t.send("\r")
    t.see("in the popup")
    check(t, inside, pane=(x + 1, y + 1, w - 3, h - 2))
    check(t, text, pane=(26, 1, 93, y - 1))
    t.send("\r")
    t.gone("in the popup")
    check(t, text)


def test_text_beside_an_image_leaves_it_where_it_is(t):
    """A frame that draws only the pane with new text, and scrolls it on the host."""
    t.ready()
    text = noise(300, 200).command("a=T,C=1")
    show(t, text)
    check(t, text)
    t.act("v")
    t.see(r"[┌╭].*[┌╭]")
    t.see(r"[$#%] *│$")
    x, y = t.find("[┌╭]")
    line = t.app.lines()[y]
    pane = (x + 1, y + 1, re.search("[┐╮]", line).end() - x - 2, 20)
    check(t, text, pane=pane)
    t.app.raw = b""
    t.send("for i in $(seq 200 299); do echo $i $((i * 7919 * 104729)); sleep .01; done\r")
    t.see("299 ")
    check(t, text, pane=pane)
    same(re.findall(rb"\x1b_Ga=[^;]*", t.app.raw), [])
    # It did scroll that pane, and never the one with the image.
    same({int(m) > pane[0] + pane[2] for m in re.findall(rb"\x1b\[(\d+);\d+s\x1b\[\d+[ST]", t.app.raw)}, {True})


def test_programs_replace_and_delete_images(t):
    t.ready()
    first, second = noise(100, 100).command("a=T,i=7,p=1"), noise(140, 60, 9).command("a=T,i=7,p=1")
    show(t, first)
    check(t, first)
    t.send("\x03")
    show(t, first + "\x1b[H" + second)
    check(t, second)
    t.send("\x03")
    show(t, second + "\x1b_Ga=d,d=I,i=7\x1b\\gone now")
    t.see("gone now")
    t.until("no image", lambda: not any(any(line) for line in host(t.app)))


def test_the_alternate_screen_has_images_of_its_own(t):
    t.ready()
    main, other = noise(100, 100).command("a=T,i=1"), noise(120, 90, 4).command("a=T,i=1")
    show(t, main + "\x1b[?1049h\x1b[H" + other)
    check(t, other)
    t.send("\x03")
    show(t, main + "\x1b[?1049h\x1b[H" + other + "\x1b[?1049l")
    check(t, main)


def test_images_follow_a_resize_and_a_split(t):
    t.ready()
    text = noise(300, 200).command("a=T,C=1")
    show(t, text)
    check(t, text)
    t.app.resize(90, 24)
    check(t, text, pane=(26, 1, 63, 23))
    t.app.resize(120, 34)
    check(t, text)
    t.act("v")
    t.see("│")
    # Inside the border of the left half.
    t.wait(0.5)
    x, y = t.find("[┌╭]")
    line = t.app.lines()[y]
    w = re.search("[┐╮]", line).end() - x - 2
    check(t, text, pane=(x + 1, y + 1, w, 20))


def test_images_keep_their_cells_when_only_the_size_of_a_cell_changes(t):
    """As on a move to a screen with twice as many pixels."""
    t.ready()
    text = noise(200, 200).command("a=T,C=1,c=30,r=10")
    show(t, text)
    check(t, text, scaled=True)
    for scale in (2, 1):
        t.app.raw = b""
        t.app.winsize(scale)
        t.until("a new placement", lambda: b"a=p," in t.app.raw)
        t.wait(0.3)
        for cells in re.findall(rb"a=p,[^;]*,c=(\d+),r=(\d+)", t.app.raw)[-1:] or [None]:
            same(cells, (b"30", b"10"))


def test_images_in_placeholder_cells(t):
    t.ready()
    marks = [0x305, 0x30D, 0x30E, 0x310]
    cells = "\r\n".join("\x1b[38;5;42m" + "".join("\U0010eeee" + chr(marks[y]) + chr(marks[x]) for x in range(4)) + "\x1b[39m" for y in range(3))
    text = noise(40, 60).command("a=T,U=1,i=42,c=4,r=3") + "\x1b[4;8H" + cells.replace("\r\n", "\r\n\x1b[7C")
    show(t, text)
    check(t, text)


def test_a_host_that_takes_them_gets_compressed_images(t):
    flat, grain = Picture(400, 300, lambda x, y: (x // 40, y // 30, 9, 255)), noise(1, 1)
    grain.w, grain.h, grain.data = 400, 300, b"".join(p + b"\xff" for p in (os.urandom(3) for _ in range(120000)))
    for name, image, packed in (("ghostty 1.4.0", flat, True), ("ghostty 1.3.1", flat, False), ("ghostty 1.4.0", grain, False)):
        t.start(name=name)
        t.see(r"[$#%>]$")
        text = image.command()
        show(t, text)
        check(t, text)
        same(b",o=z" in t.app.raw, packed)
        t.send("\x03")
        t.see("ready>|[$#%]$")


def test_jane_leaves_no_image_behind(t):
    t.ready()
    text = noise(100, 100).command()
    show(t, text)
    check(t, text)
    t.act("q")
    for _ in range(20):
        if t.app.ended:
            break
        t.wait(0.1)
    same(t.app.ended, True)
    same(any(any(line) for line in host(t.app)), False)
    uploads = re.findall(rb"a=t,[^;]*,i=(\d+)", t.app.raw)
    same(len(uploads), 1)
    same(b"\x1b_Ga=d,d=I,i=" + uploads[0] in t.app.raw, True)


def test_an_image_that_came_while_its_tab_was_hidden(t):
    t.ready()
    t.act("c")
    t.see(r"[$#%] *$")
    text = noise(200, 100).command("a=T,C=1")
    with open(t.root + "/shown", "w") as f:
        f.write("\x1b[H\x1b[2J" + text)
    t.send(f"sleep 2; cat {t.root}/shown; sleep 1000\r")
    t.wait(0.3)
    t.start()
    t.see("ready>")
    t.wait(2.5)
    t.act("n")
    check(t, text)
    t.act("p")
    t.see("ready>")
    t.act("n")
    check(t, text)


def test_images_can_be_turned_off(t):
    with open(t.root + "/config.toml", "w") as f:
        f.write("[terminal]\nkitty_graphics = false\n")
    t.start(args=("--config", t.root + "/config.toml"))
    t.see(r"[$#%]$")
    with open(t.root + "/ask", "w") as f:
        f.write(noise(50, 50).command("a=T").replace("q=2", "q=0"))
    t.send(f"cat {t.root}/ask; read -t 1 -n 9 x; echo \"<$x>\"\r")
    t.see("^.{26}<>")
    same(any(any(line) for line in host(t.app)), False)
    same(UPLOAD in t.app.raw, False)


def test_programs_hear_whether_the_host_shows_images(t):
    for images in (False, True):
        t.start(images=images)
        t.see(r"[$#%]$")
        t.wait(0.3)
        # A question about images, and one that every terminal answers.
        t.send("clear; stty -echo; printf '\\033_Gi=31,s=1,v=1,a=q,t=d,f=24;AAAA\\033\\\\\\033[c'; read -t 1 -d c x; printf %q \"<$x>\"; stty echo\r")
        t.see(r"\[\?62")
        same("i=31" in t.app.text(), images)


def test_a_slow_host_gets_all_images_of_a_large_output(t):
    """hc keeps 4 MiB for jane. When more waits there, it drops the images."""
    if sys.platform == "darwin":
        # hc hands over 8 kB at a time there. On GitHub's machines that is too slow for 6 MB at once, whatever jane does.
        return
    t.ready()
    picture = Picture(500, 400, lambda x, y: (0, 0, 0, 255))
    texts = []
    for i in range(6):
        picture.data = random.Random(i).randbytes(len(picture.data))
        texts.append(f"\x1b[{1 + i // 4 * 12};{1 + i % 4 * 22}H" + picture.command(f"a=T,C=1,i={i + 1},c=20,r=10", "raw"))
    t.app.slow, before = True, t.app.bytes
    show(t, "".join(texts))
    t.until("the pixels of 6 images", lambda: t.app.bytes - before > 6 * len(picture.data) * 4 / 3, 30)
    t.wait(0.5)
    image = part(host(t.app), *PANE)
    for i in range(6):
        x, y = i % 4 * 22 * 10 + 50, i // 4 * 12 * 20 + 50
        if image[y][x] is None:
            raise Failed(f"image {i + 1} is missing")


def test_what_pi_sends(t):
    """pi draws an image scaled to cells, and sends all it shows again when it draws its screen anew."""
    t.ready()
    pictures = [noise(600, 400), noise(300, 500, 2)]
    images = [p.command(f"a=T,C=1,c=60,r={r},i={833668346 + i}") for i, (p, r) in enumerate(zip(pictures, (20, 25)))]

    def frame(up):
        """All of a chat, scrolled up by so many lines."""
        out = "\x1b[?2026h\x1b_Ga=d,d=A,q=2\x1b\\\x1b[2J\x1b[H\x1b[3J"
        lines = ["spinner", "message 0", images[0], *[""] * 19, "message 1", images[1], *[""] * 24, *[f"more {i}" for i in range(up)]]
        return out + "\r\n".join("\x1b[2K" + line for line in lines) + "\x1b[?2026l"
    for up in (0, 1, 2, 7, 13, 20):
        text = frame(up)
        show(t, text)
        check(t, text, scaled=True)
        t.send("\x03")
        t.see("ready>")
    # Typing beside them sends no pixel again.
    show(t, frame(3))
    check(t, frame(3), scaled=True)
    t.app.raw = b""
    with open(f"{t.root}/again", "w") as f:
        f.write(frame(3))
    t.send("\x03")
    t.see("ready>")
    t.send(f"cat {t.root}/again; sleep 1000\r")
    t.wait(2)
    same(len(re.findall(UPLOAD, t.app.raw)), 0)


def test_random_commands_leave_the_same_pixels(t):
    """A pane, and a terminal without jane that gets the same bytes, show the same after each of them."""
    t.ready()
    rng = random.Random(7)
    path = t.root + "/steps"
    open(path, "w").close()
    t.send(f"stty -echo; clear; tail -f {path}\r")
    t.wait(0.5)
    text, z = "\x1b[H\x1b[2J", 0
    for step in range(60):
        z += 1
        what, i, p = rng.random(), rng.randrange(1, 5), rng.randrange(1, 4)
        spot = f"\x1b[{rng.randrange(1, 34)};{rng.randrange(1, 94)}H"
        if what < .35:
            w, h = rng.randrange(1, 30) * 10, rng.randrange(1, 15) * 20
            size = rng.choice(["", "", f",c={rng.randrange(1, 9) * 2},r={rng.randrange(1, 9)}"])
            if size:
                w, h = int(size.split(",")[1][2:]) * 5, int(size.split(",")[2][2:]) * 10
            more = spot + noise(w, h, step).command(f"a=T,i={i},p={p},z={z}{rng.choice(['', ',C=1'])}{size}", rng.choice(["png", "raw", "zlib"]))
        elif what < .5:
            more = spot + f"\x1b_Ga=p,i={i},p={p},z={-z},C=1,q=2\x1b\\"
        elif what < .65:
            more = rng.choice([f"\x1b_Ga=d,d=i,i={i},p={p}\x1b\\", f"\x1b_Ga=d,d=I,i={i}\x1b\\", "\x1b_Ga=d,d=C\x1b\\"])
        elif what < .85:
            more = "\x1b[33H" + "".join(f"\r\nline {step}.{n}" for n in range(rng.randrange(1, 9)))
        elif what < .9:
            more = rng.choice(["\x1b[?1049h", "\x1b[?1049l"])
        else:
            more = rng.choice(["\x1b[2J", "\x1b[5;20r\x1b[20H\n\n\x1b[r", "\x1b[8H\x1b[2L", "\x1b[8H\x1b[3M"])
        text += more
        with open(path, "a") as f:
            f.write(more if step else text)
        want = alone(text, 93, 33)
        why = [""]

        def same_pixels():
            why[0] = differs(part(host(t.app), *PANE), want)
            return not why[0]
        try:
            settle(t, same_pixels, 5)
        except Failed:
            raise Failed(f"step {step}, {more[:90]!r}: {why[0]}\n{t.app.text()}") from None
