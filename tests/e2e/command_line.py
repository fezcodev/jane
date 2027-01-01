"""The command line: what jane prints, and how it finds hc and starts it."""
import os, subprocess
from bed import CORE, HERE, Failed, same
from screen import Screen

JANE = os.environ.get("JANE", HERE + "/jane")


def run(t, *words, env=()):
    """Runs jane without a terminal. Returns its exit code, its output and its errors."""
    done = subprocess.run([CORE, "run", t.root, "env", *env, JANE, *words], capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    return done.returncode, done.stdout, done.stderr


def opens(t, *words, env=()):
    t.leave()
    t.app = Screen([CORE, "run", t.root, "env", *env, JANE, *words], 120, 34)


def says(t, want):
    t.until(want, lambda: want in t.app.text().replace("\n", "") and t.app.ended)
    if t.app.close() == 0:
        raise Failed("it ended as if all was well")


def own_hc(t):
    """Puts hc into PATH, before any other of this machine."""
    os.makedirs(t.root + "/bin", exist_ok=True)
    os.symlink(os.environ["HC_BIN"], t.root + "/bin/herdr-core")
    return [f"PATH={t.root}/bin:/usr/bin:/bin"]


def test_it_prints_its_version_and_its_help(t):
    code, out, err = run(t, "--version")
    same((code, err, out.startswith("jane "), out.count("\n")), (0, "", True, 1))
    code, out, err = run(t, "--help")
    same((code, err, "--session NAME" in out), (0, "", True))


def test_a_wrong_argument_is_told(t):
    for words, want in [(["--fly"], "no argument --fly"), (["--session"], "--session needs a name"), (["update", "soon"], "soon is no version"), (["--session", "x", "--socket", "/y"], "not both")]:
        code, out, err = run(t, *words)
        same((code, out, want in err), (2, "", True))


def test_without_a_terminal_it_says_so_and_starts_nothing(t):
    code, _, err = run(t, "--session", "other", env=own_hc(t))
    same((code, "needs a terminal" in err), (1, True))
    same(os.path.exists(t.root + "/state/herdr-core/other"), False)


def test_it_opens_the_session_of_the_environment(t):
    opens(t)
    t.see(r"[$#%]$", 15)
    same(len(t.terminals()), 1)


def test_it_starts_hc_for_a_session(t):
    opens(t, "--session", "other", env=own_hc(t))
    try:
        t.see(r"[$#%]$", 30)
        same(t.terminals(), [])
    finally:
        t.leave()
        done = subprocess.run([CORE, "run", t.root, "env", "HC_SESSION=other", os.environ["HC_BIN"], "ls"], capture_output=True, text=True, timeout=30)
        for part in done.stdout.split('"address":"')[1:]:
            subprocess.run([CORE, "run", t.root, "env", "HC_SESSION=other", os.environ["HC_BIN"], "kill", part.split('"')[0]], capture_output=True, timeout=30)
        subprocess.run([CORE, "run", t.root, "env", "HC_SESSION=other", os.environ["HC_BIN"], "server", "stop"], capture_output=True, timeout=30)


def test_without_hc_it_says_where_to_get_it(t):
    if any(os.path.exists(f"{d}/{n}") for d in ("/usr/local/bin", "/usr/bin", "/bin", "/opt/homebrew/bin", "/run/current-system/sw/bin") for n in ("hc", "herdr-core")):
        return  # This machine has one that jane would find.
    os.makedirs(t.root + "/.local/bin")
    with open(t.root + "/.local/bin/hc", "w") as f:
        f.write("#!/bin/sh\necho another program\n")
    os.chmod(t.root + "/.local/bin/hc", 0o755)
    opens(t, "--session", "other")
    says(t, "hc is not on this machine")


def test_inside_hc_it_opens_only_when_the_config_allows_it(t):
    here = ("HC_TERMINAL_ID=t1", "HC_TERMINAL_SOCKET=" + t.socket)
    opens(t, env=here)
    says(t, "would show itself in itself")
    there = ("HC_TERMINAL_ID=t1", "HC_TERMINAL_SOCKET=/another.sock")
    opens(t, env=there)
    says(t, "set allow_nested = true")
    os.makedirs(t.root + "/config/jane")
    with open(t.root + "/config/jane/config.toml", "w") as f:
        f.write("[experimental]\nallow_nested = true\n")
    opens(t, env=there)
    t.see(r"[$#%]$", 15)
