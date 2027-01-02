"""Worktrees of a git repository, from the menu of a workspace and by keys."""
import os, signal, subprocess
from bed import Failed, same

ENV = {"PATH": "/usr/local/bin:/usr/bin:/bin", "GIT_AUTHOR_NAME": "a", "GIT_AUTHOR_EMAIL": "a@b.c", "GIT_COMMITTER_NAME": "a", "GIT_COMMITTER_EMAIL": "a@b.c", "GIT_CONFIG_GLOBAL": "/dev/null"}


def git(folder, *args):
    return subprocess.run(["git", "-C", folder, *args], check=True, env=ENV, capture_output=True, text=True).stdout


def repository(root):
    path = os.path.realpath(root) + "/app"
    os.mkdir(path)
    git(path, "init", "-q", "-b", "main")
    with open(path + "/file", "w") as f:
        f.write("one\n")
    git(path, "add", "file")
    git(path, "commit", "-q", "-m", "one")
    return path


def space_in(c, folder, name="app-space"):
    """A workspace in a folder, made by another program."""
    term = c.call("terminal.run", argv=["/bin/cat"], cwd=folder, keep=True, size={"cols": 80, "rows": 24})["address"]
    c.change(lambda d: d["spaces"].append({"id": "spa", "name": name, "folder": folder, "tabs": [{"id": "tba", "name": "", "root": {"id": "tba", "type": "row", "children": [
        {"id": "pa", "type": "block", "content": {"terminal": term}}]}}]}))


def round_trip(t, c, root):
    """Makes a worktree, closes its workspace, opens it again, and deletes it with a change in it."""
    path = repository(root)
    t.ready()
    space_in(c, path)
    t.see("^ +main", 15)
    x, y = t.find("app-space")
    t.app.mouse(2, x, y)
    t.see("Open worktree...")
    t.click(*t.find("New worktree"))
    t.see("new worktree")
    t.see(r" worktree/\w+-\w+-[0-9a-f]{4}")
    t.send("topic/one")
    t.see(r"/\.herdr/worktrees/app/topic-one")
    t.send("\r")
    t.until("a worktree", lambda: "topic-one" in git(path, "worktree", "list"))
    made = os.path.realpath(root) + "/.herdr/worktrees/app/topic-one"

    def folders():
        # The test's folder has two names where /tmp is a link.
        return [os.path.realpath(s["folder"]) for s in c.layout()[0]["spaces"]]

    t.until("its workspace", lambda: folders()[-1] == made)
    t.gone("create and open")
    # It hangs under the workspace of the repository.
    t.see("topic/one", 15)
    # New ones start from there only.
    t.act("G")
    t.see("made and opened from the workspace of the repository")
    # Its workspace closes, and comes back from the list.
    t.act("D")
    t.send("\r")
    t.until("no workspace for it", lambda: made not in folders())
    x, y = t.find("app-space")
    t.click(x, y)
    t.app.mouse(2, x, y)
    t.see("Open worktree...")
    t.click(*t.find("Open worktree..."))
    t.see("2 checkouts")
    t.see(r"main +open")
    t.send("/topic")
    t.see("1/2 checkouts")
    t.send("\r")
    t.until("its workspace again", lambda: made in folders())
    t.see("topic/one", 15)
    with open(made + "/file", "a") as f:
        f.write("two\n")
    t.app.mouse(2, *t.find("topic/one"))
    t.see("Delete worktree checkout")
    t.click(*t.find("Delete worktree checkout"))
    t.see("delete worktree checkout")
    t.see("worktrees/app/topic-one")
    t.send("\r")
    t.see("will be deleted for good")
    # A key that is still held down is no second yes.
    t.send("\r\r")
    t.wait(1)
    same(os.path.exists(made), True)
    t.send("y")
    t.until("no worktree", lambda: not os.path.exists(made))
    t.until("no workspace for it", lambda: made not in folders())
    if "topic/one" not in git(path, "branch"):
        raise Failed("the branch is gone")


def test_a_worktree_from_its_start_to_its_end(t):
    round_trip(t, t.client(), t.root)


def test_a_worktree_on_a_linked_machine(t):
    far = t.link("box")
    round_trip(t, t.client("box"), far)
    same(os.path.exists(t.root + "/.herdr"), False)


def test_a_worktree_window_says_what_is_wrong(t):
    path = repository(t.root)
    t.ready()
    space_in(t.client(), path)
    t.act("G")
    t.see("not in a git repository")
    t.see("app-space")
    t.click(*t.find("app-space"))
    t.act("G")
    t.see("new worktree")
    t.send("\x03\r")
    t.see("a branch is required")
    t.send("main\r")
    t.see("already (checked out|used by worktree)")
    t.send("\x1b")
    t.gone("new worktree")


def test_slow_git_holds_nothing_up(t):
    path = repository(t.root)
    with open(t.root + "/bin/git", "w") as f:
        f.write('#!/bin/sh\ncase "$*" in *"worktree add"*) sleep 2 ;; esac\nexec /usr/bin/git "$@"\n')
        os.fchmod(f.fileno(), 0o755)
    t.ready()
    space_in(t.client(), path)
    t.see("app-space")
    t.click(*t.find("app-space"))
    t.act("G")
    t.see("create and open")
    t.send("slow-one\r")
    t.see("creating")
    # The window goes, git goes on, and nothing jumps when it is done.
    t.send("\x1b")
    t.gone("creating")
    t.act("w")
    t.send("\x1b[A\r")
    t.see(r"ready>$")
    t.see("Worktree is ready", 6)
    t.send("echo st''ill\r")
    t.see("^.*still")
    same("slow-one" in str(t.client().layout()[0]), False)


def test_what_starts_while_git_deletes_goes_on(t):
    path = repository(t.root)
    git(path, "worktree", "add", "-q", "-b", "old", t.root + "/old")
    with open(t.root + "/bin/git", "w") as f:
        f.write('#!/bin/sh\ncase "$*" in *"worktree remove"*) sleep 2 ;; esac\nexec /usr/bin/git "$@"\n')
        os.fchmod(f.fileno(), 0o755)
    t.ready()
    space_in(t.client(), t.root + "/old", "old-space")
    t.see("old-space")
    t.click(*t.find("old-space"))
    t.until("git knows it", lambda: "old" in t.app.text().replace("old-space", ""), 15)
    t.app.mouse(2, *t.find("old-space"))
    t.see("Delete worktree checkout")
    t.click(*t.find("Delete worktree checkout"))
    t.see("remove +esc cancel")
    t.send("\r")
    t.see("removing")
    t.send("\x1b")
    t.gone("removing")
    before = len([x for x in t.terminals() if x["state"] == "live"])
    t.act("c")
    t.see("has a new pane and stays open", 6)
    same(os.path.exists(t.root + "/old"), False)
    same(len([x for x in t.terminals() if x["state"] == "live"]), before + 1)


def test_a_machine_that_hangs_holds_only_its_window_up(t):
    far = t.link("box")
    path = repository(far)
    c = t.client("box")
    t.ready()
    space_in(c, path)
    t.see("app-space")
    t.click(*t.find("app-space"))
    pid = c.call("server.status")["pid"]
    os.kill(pid, signal.SIGSTOP)
    try:
        t.act("G")
        t.see("asking git on box")
        t.send("\x1b")
        t.gone("asking git")
        t.act("w")
        t.send("\x1b[A\x1b[A\r")
        t.see(r"ready>$")
        t.send("echo st''ill\r")
        t.see("still", 1)
    finally:
        os.kill(pid, signal.SIGCONT)
    t.wait(1)
    t.gone("new worktree")
