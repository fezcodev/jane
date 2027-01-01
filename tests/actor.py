"""The programs inside the terminals of a bench.

actor.py echo MARK          answers every key with the next glyph of a long row, so that each answer is known by its glyph
actor.py full LINES MARK    fills its scrollback, and again at every Enter
actor.py eat MARK           takes pasted text, and says how much it was
actor.py stream MARK        prints 200 lines of text a second, as an agent does when it answers
actor.py noise MARK SEED     prints random text and terminal commands, a round for every Enter
actor.py agent MARK         draws like a busy coding agent: a spinner, a title that turns and text that streams
"""
import itertools, os, random, sys, termios, time, tty

# One cell wide, and in no text that a program around the terminal would draw itself.
GLYPHS, GLYPH_COUNT = 0x1401, 350
MARKS = GLYPHS + GLYPH_COUNT
# Stands beside the word "landmark", 1,000 lines above the end of what `full` prints.
FOUND = 239
WORDS = "the quick reading of a long file shows that each part was written for a reason and then changed again".split()


def glyph(n):
    return chr(GLYPHS + n % GLYPH_COUNT)


def mark(n):
    return chr(MARKS + n)


def write(text):
    data = text.encode()
    while data:
        data = data[os.write(1, data):]


def lines(start, count):
    out = []
    for n in range(start, start + count):
        words = " ".join(WORDS[(n * 7 + k * 3) % len(WORDS)] for k in range(6 + n % 9))
        out.append(f"\x1b[3{n % 7 + 1}m{n:7}\x1b[0m {words} \x1b[2m{n * 7919 % 100003}\x1b[0m\r\n")
    return out


def echo(own):
    write("\x1b[2J\x1b[H" + mark(own) + "\r\n")
    n = 0
    while data := os.read(0, 64):
        for _ in data:
            write(("\r\x1b[K" if n % 60 == 0 else "") + glyph(n))
            n += 1


def full(count, own):
    n = 0
    while True:
        for at in range(0, count, 500):
            write("".join(lines(n + at, min(500, count - at))))
            if at == count - 1500:
                write("here is the landmark " + mark(FOUND) + "\r\n")
        n += count
        write(mark(own))
        while b"\r" not in os.read(0, 64):
            pass
        write("\r\n")


def agent(own):
    n = own * 1000
    write("\x1b]7501;state=working:app=pi\x1b\\" + mark(own) + "\r\n\n\n\n")
    while True:
        spin = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"[n % 10]
        foot = f"\x1b[36m{spin}\x1b[0m thinking, {n} tokens\x1b[K\r\n\x1b[2m~/work (main)   {n % 100}% of the context\x1b[0m\x1b[K"
        text = "".join(f"{x[:-2]}\x1b[K\r\n" for x in lines(n, 2)) if n % 3 == 0 else ""
        write(f"\x1b]0;{spin} agent {own}\x1b\\\x1b[?2026h\x1b[1A\r{text}{foot}\x1b[?2026l")
        n += 1
        time.sleep(0.08)


def eat(own):
    write("\x1b[?2004h" + mark(own) + "\r\n")
    seen, count = b"", 0
    while data := os.read(0, 1 << 16):
        seen, count = (seen + data)[-6:], count + len(data)
        if seen == b"\x1b[201~":
            write(f"{glyph(0)} {count} {mark(own)}\r\n")
            seen, count = b"", 0


def stream(own):
    n, at = 0, time.perf_counter()
    while True:
        write(mark(own) + "".join(lines(n, 4)))
        n += 4
        at += 0.02
        time.sleep(max(0, at - time.perf_counter()))


def noise(own, seed):
    """Random output in rounds. Each ends with a mark of its own in the last row and goes on after a key."""
    rng = random.Random(seed)
    n = lambda most: rng.randint(1, most)
    text = lambda: rng.choice(["a few words ", "x", "漢字", "é", "── ", "a longer piece of text that may well wrap ", "\t", "   "])
    move = lambda: rng.choice([f"\x1b[{n(30)};{n(60)}H", f"\x1b[{n(9)}{rng.choice('ABCDEFG')}", "\r", "\b", "\r\n", "\r\n", "\n", "\x1bM"])
    edit = lambda: rng.choice([f"\x1b[{n(5)}{rng.choice('LMPX@ST')}", f"\x1b[{rng.randrange(3)}{rng.choice('JK')}"])
    mode = lambda: rng.choice([f"\x1b[{n(9)};{n(30) + 3}r", "\x1b[r", "\x1b[3J", "\x1b[?2026h", "\x1b[?2026l", "\x1b7", "\x1b8"])
    lines_ = lambda: "".join(lines(n(1000), n(60)))
    for round_ in itertools.count():
        for _ in range(120):
            write("".join(rng.choices([text, move, edit, mode, lines_], [50, 25, 8, 3, 1])[0]() for _ in range(n(40))))
            time.sleep(rng.choice([0, 0, 0.002, 0.01, 0.03]))
        write(f"\x1b[?2026l\x1b[r\x1b[999;1H\x1b[2K{mark(own + round_ % 20 * 10)}")
        while b"\r" not in os.read(0, 64):
            pass


if __name__ == "__main__":
    tty.setraw(0, termios.TCSANOW)
    {"echo": echo, "full": full, "agent": agent, "eat": eat, "stream": stream, "noise": noise}[sys.argv[1]](*map(int, sys.argv[2:]))
