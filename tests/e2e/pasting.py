"""Pasting an image: its file goes to the machine of the pane, and its path into the program."""
import os, re, signal, subprocess, sys
from bed import COPIED, Failed, same
from pictures import noise

CTRL_V = "\x16"


def clipboard(t, *images, start=None, **how):
    t.clipboard(*images, **how)
    (start or t.start)(env=COPIED)


def plain(t):
    """A program that shows each byte that it gets."""
    t.see(r"[$#%]$", 15)
    t.send("clear; stty raw -echo; cat -v\r")
    t.gone("clear")
    t.wait(0.5)


def shown(t):
    """What the program got, of all its lines."""
    return "".join(line[26:119].ljust(93) for line in t.app.lines()[1:]).rstrip()


def paths(t, n, seconds=10):
    """The files whose paths were pasted."""
    def found():
        return re.findall(r"/\S*?clipboard\S*?\.\w+", shown(t))
    t.until(f"{n} paths", lambda: len(found()) == n, seconds)
    return found()


def content(path):
    with open(path, "rb") as f:
        return f.read()


def test_the_path_of_an_image_is_pasted(t):
    small, large = noise(30, 20).png(), noise(900, 700).png() + os.urandom(900_000)
    clipboard(t, small, large)
    plain(t)
    t.send("a" + CTRL_V + "b")
    first = paths(t, 1)[0]
    same(content(first), small)
    same(shown(t), f"ab{first}")
    # A terminal pastes nothing when an image is copied, as with cmd+v.
    t.send("\x1b[200~\x1b[201~")
    same(content(paths(t, 2)[1]), large)


def test_an_image_goes_to_a_linked_machine_and_into_a_popup(t):
    far, image = t.link("box"), noise(300, 200).png() + os.urandom(200_000)
    term = t.client("box").call("terminal.run", argv=["sh", "-c", "stty raw -echo; echo far-away; cat -v"], cwd="/usr", keep=True, size={"cols": 80, "rows": 24})["address"]
    t.client("box").change(lambda d: d["spaces"].append({"id": "sp1", "name": "far-work", "folder": "/usr", "tabs": [{"id": "tb1", "name": "", "root": {"id": "tb1", "type": "row", "children": [
        {"id": "p1", "type": "block", "content": {"terminal": term}}]}}]}))
    t.config('[[keys.command]]\nkey = "prefix+y"\ntype = "popup"\ncommand = "stty raw -echo; echo popup-here; cat -v"\nwidth = "100%"\n')
    clipboard(t, image, image)
    t.see("far-work", 15)
    t.click(*t.find("far-work"))
    t.see("far-away")
    t.send(CTRL_V)
    path = paths(t, 1)[0]
    same(path.startswith(far), True)
    same(content(path), image)
    t.act("N")
    t.click(*t.find("~"))
    t.act("y")
    t.see("popup-here")
    t.send(CTRL_V)
    t.see(r"│ */\S*clipboard")


def test_without_an_image_the_key_goes_to_the_program_before_later_ones(t):
    clipboard(t, look=0.3)
    plain(t)
    t.send("a" + CTRL_V + "jj")
    t.wait(0.1)
    t.send("k" + CTRL_V + "l")
    t.until("all keys in order", lambda: shown(t) == "a^Vjjk^Vl")
    t.send("\x1b[200~text\x1b[201~")
    t.until("text", lambda: shown(t) == "a^Vjjk^Vltext")


def test_a_clipboard_that_hangs_holds_nothing_up_for_long(t):
    clipboard(t, noise(4, 4).png(), look=100)
    plain(t)
    t.send(CTRL_V + "abc")
    t.until("the keys", lambda: shown(t) == "^Vabc", 3)


def test_many_presses_wait_for_one_look(t):
    clipboard(t, look=0.5)
    plain(t)
    t.send(CTRL_V * 6 + "x")
    t.until("the keys", lambda: shown(t) == "^V" * 6 + "x", 1)


def loses_the_line(t, seconds, **how):
    """What waits for the clipboard when the line is lost must not reach the program later."""
    clipboard(t, noise(5, 5).png(), start=t.remote, **how)
    plain(t)
    t.send(CTRL_V + "abc")
    t.wait(seconds)
    before = shown(t)
    os.kill(t.dials()[-1], signal.SIGKILL)
    t.wait(3.5)
    # A message at the bottom may say so.
    same(shown(t).split(" ERROR ")[0].rstrip(), before)
    t.send("d")
    t.until("a new key", lambda: shown(t) == before + "d")


def test_keys_behind_a_look_are_dropped_with_the_line(t):
    loses_the_line(t, 0.1, look=0.9)


def test_an_image_that_is_being_read_is_dropped_with_the_line(t):
    loses_the_line(t, 0.5, read=2.5)


def test_typing_goes_on_while_an_image_is_read(t):
    images = [noise(10 + i, 10).png() for i in range(3)]
    clipboard(t, *images, read=0.7)
    plain(t)
    for key in "abc":
        t.send(key + CTRL_V)
    t.send("d")
    t.until("the keys", lambda: shown(t) == "abcd", 0.6)
    same([content(p) for p in paths(t, 3)], images)


def test_it_says_why_there_is_no_path(t):
    clipboard(t, b"\x89PNG\r\n\x1a\n" + bytes(9 << 20), b"no image", b"")
    plain(t)
    t.send(CTRL_V)
    t.see("cannot paste the image: it is larger than 8 MB")
    for _ in range(2):
        t.send("x")
        t.gone("cannot paste")
        t.send(CTRL_V)
        t.see("cannot paste the image: the clipboard did not give it")
    same(shown(t)[:2], "xx")


def test_a_slow_and_a_lost_line_are_told(t):
    clipboard(t, noise(20, 20).png(), noise(300, 300).png(), start=t.remote)
    plain(t)
    t.send(CTRL_V)
    paths(t, 1)
    if "uploading" in t.app.text():
        raise Failed(t.app.text())
    line = t.dials()[-1]
    os.kill(line, signal.SIGSTOP)
    t.send(CTRL_V)
    t.see("uploading the image", 4)
    os.kill(line, signal.SIGKILL)
    t.see("cannot paste the image: the connection was lost")
    t.gone("uploading the image")
    t.wait(1)
    same(len(re.findall("clipboard", shown(t))), 1)


def test_another_key_can_be_bound_to_it(t):
    t.config('[keys]\nremote_image_paste = "ctrl+y"\n')
    clipboard(t, noise(5, 5).png())
    plain(t)
    t.send(CTRL_V)
    t.until("the key", lambda: shown(t) == "^V")
    t.send("\x19")
    paths(t, 1)


def test_the_real_clipboard_of_macos(t):
    """Only where nobody has copied something: on GitHub's machines."""
    if sys.platform != "darwin" or not os.environ.get("GITHUB_ACTIONS"):
        return
    picture = noise(40, 30)
    with open(f"{t.root}/copied.png", "wb") as f:
        f.write(picture.png())
    subprocess.run(["sips", "-s", "format", "tiff", f"{t.root}/copied.png", "--out", f"{t.root}/copied.tiff"], check=True, capture_output=True)
    os.remove(f"{t.root}/bin/osascript")
    t.start()
    plain(t)
    subprocess.run(["osascript", "-e", 'set the clipboard to "words"'], check=True)
    t.send(CTRL_V + "a")
    t.until("the key", lambda: shown(t) == "^Va", 5)
    for i, (name, kind) in enumerate((("copied.png", "«class PNGf»"), ("copied.tiff", "TIFF picture"))):
        subprocess.run(["osascript", "-e", f'set the clipboard to (read (POSIX file "{t.root}/{name}") as {kind})'], check=True)
        t.send(CTRL_V)
        data = content(paths(t, i + 1, 15)[i])
        if not data.startswith(b"\x89PNG\r\n\x1a\n") or data[16:24] != picture.png()[16:24]:
            raise Failed(f"not the picture: {data[:40]}")
        if i == 0:
            same(data, picture.png())
