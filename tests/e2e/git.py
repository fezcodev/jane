"""What git says about the folders of workspaces."""
import os, subprocess
from bed import Failed


def repository(path, branch):
    os.makedirs(path)
    subprocess.run(["git", "init", "-q", "-b", branch, path], check=True, env={"PATH": os.environ["PATH"], "HOME": path})


def spaces(c, folders):
    """A workspace in each folder, made by another program."""
    terms = [c.call("terminal.run", argv=["/bin/cat"], cwd=f, keep=True)["address"] for f in folders]
    c.change(lambda d: d["spaces"].extend({"id": f"sp{n}", "name": "", "folder": f, "tabs": [{"id": f"tb{n}", "name": "", "root": {"id": f"tb{n}", "type": "row", "children": [
        {"id": f"p{n}", "type": "block", "content": {"terminal": terms[n]}}]}}]} for n, f in enumerate(folders)))


def test_branches_on_a_linked_machine_with_a_slow_folder(t):
    far = t.link("box")
    for name, branch in (("one", "main-one"), ("two", "main-two"), ("slow", "main-slow")):
        repository(f"{far}/{name}", branch)
    os.makedirs(far + "/one/below")
    # git takes three seconds in one of the folders.
    with open(far + "/bin/git", "w") as f:
        f.write(f'#!/bin/sh\necho "$*" >>{far}/asked\ncase "$*" in *slow*rev-parse*) sleep 3 ;; esac\nexec /usr/bin/git "$@"\n')
        os.fchmod(f.fileno(), 0o755)
    spaces(t.client("box"), [far + "/one/below", far + "/two", far + "/slow"])
    t.start(rows=50)
    t.see("^ +main-one", 4)
    t.see("^ +main-two", 1)
    # Its name is that of the checkout, not of the folder.
    t.see(r"^ +. one\b")
    if "main-slow" in t.app.text():
        raise Failed("nothing was slow")
    t.see("^ +main-slow", 9)
    t.wait(11)
    t.see("^ +main-slow", 9)
    with open(far + "/asked") as f:
        rounds = sum("one/below rev-parse" in line for line in f)
    if not 2 <= rounds <= 3:
        raise Failed(f"asked {rounds} times in about 20 seconds")


def test_keys_follow_the_order_of_the_list_in_a_narrow_window(t):
    repository(t.root + "/shop", "main")
    env = {"PATH": os.environ["PATH"], "HOME": t.root, "GIT_AUTHOR_NAME": "a", "GIT_AUTHOR_EMAIL": "a@b", "GIT_COMMITTER_NAME": "a", "GIT_COMMITTER_EMAIL": "a@b"}
    for args in (["commit", "-q", "--allow-empty", "-m", "one"], ["worktree", "add", "-q", "-b", "fix", t.root + "/shop-fix"]):
        subprocess.run(["git", "-C", t.root + "/shop", *args], check=True, env=env)
    os.mkdir(t.root + "/other")
    spaces(t.client(), [t.root + "/shop", t.root + "/other", t.root + "/shop-fix"])
    # The sidebar puts the worktree under its repository. The list does not.
    t.start()
    t.see("└─ . ")
    # The arrow that folds them lies on the row of the workspace, and a right click there opens its menu, too.
    x, y = t.find("▾")
    t.click(x, y, 2)
    t.see("Close group")
    t.send("\x1b")
    t.start(cols=48, rows=40)
    t.act("w")
    t.see("fix · ")
    t.send("2")
    t.gone("close")
    t.see("other")
    t.act("w")
    t.send("\x1b[B\r")
    t.gone("close")
    t.see("shop-fix")
