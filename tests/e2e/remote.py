"""`jane --remote`: how it starts, what it says when it cannot, and the compression of the line."""
import os, re, time
from bed import Failed, same

SHELL = r"[$#%]$"


def perl(t, body):
    """A stand-in for Perl on the far side."""
    os.makedirs(t.root + "/bin", exist_ok=True)
    with open(t.root + "/bin/perl", "w") as f:
        f.write("#!/bin/sh\n" + body)
    os.chmod(t.root + "/bin/perl", 0o755)


def works(t):
    t.see(SHELL, 15)
    t.send("echo sum-$((40+2))\r")
    t.see(r"^.{26}sum-42")


def test_it_opens_the_session_over_there(t):
    t.remote(session="t")
    works(t)
    same(len(t.terminals()), 1)
    t.act("q")
    t.until("jane ends", lambda: t.app.ended)
    t.remote()
    t.see("sum-42")


def test_it_says_what_is_wrong_and_tries_again(t):
    t.remote('[ -e "$HOME/up" ] || { echo "ssh: connect to host box port 22: Connection refused" >&2; exit 255; }')
    t.see("box: connecting")
    t.see("cannot reach box: ssh: connect to host box port 22: Connection refused")
    open(t.root + "/up", "w").close()
    works(t)


def test_a_machine_without_hc_waits_for_a_key(t):
    t.remote('[ -e "$HOME/up" ] || PATH=/usr/bin:/bin')
    t.see("herdr-core is not installed on box")
    t.see("press r to try again")
    dials = len(t.dials())
    t.wait(1)
    same(len(t.dials()), dials)
    open(t.root + "/up", "w").close()
    t.send("r")
    works(t)


ASKS = """
if [ -e "$HOME/locked" ]; then
  [ $asks = 1 ] || { echo "me@box: Permission denied (publickey,password)." >&2; exit 255; }
  printf "me@box's password: " > /dev/tty
  read -r word < /dev/tty
  [ "$word" = secret ] || { echo "me@box: Permission denied (publickey,password)." >&2; exit 255; }
fi
"""


def test_ssh_asks_for_a_password_in_the_terminal(t):
    open(t.root + "/locked", "w").close()
    t.remote(ASKS)
    t.see("me@box's password:$")
    if "bridge" in t.app.text():
        raise Failed(t.app.text())
    t.send("secret\r")
    works(t)
    # The line is lost, and the login asks again: only after a key, as the user may be busy elsewhere.
    for pid in t.dials():
        try:
            os.kill(pid, 9)
        except ProcessLookupError:
            pass
    t.see("cannot log in to box: me@box: Permission denied")
    t.see("press r to try again")
    t.send("r")
    t.see("me@box's password:$")
    t.send("wrong\r")
    t.see("press r to try again")
    t.send("r")
    t.see("me@box's password:$")
    t.send("secret\r")
    t.see("sum-42")
    works(t)


def test_a_wrong_password_ends_jane_with_the_reason(t):
    open(t.root + "/locked", "w").close()
    t.remote(ASKS)
    t.see("me@box's password:$")
    t.send("wrong\r")
    t.until("jane ends", lambda: t.app.ended)
    t.see("jane: cannot log in to box: me@box: Permission denied")
    same(t.app.close(), 1)


def test_a_terminal_that_stands_still_after_the_password(t):
    open(t.root + "/locked", "w").close()
    t.remote(ASKS)
    t.see("me@box's password:$")
    t.app.fill()
    t.send("secret\r")
    time.sleep(1)
    works(t)


def packs(t):
    """Whether the far side of the last dial packs what it sends."""
    import subprocess

    out = subprocess.run(["ps", "-eo", "ppid,args"], capture_output=True, text=True).stdout
    pid = t.dials()[-1]
    return bool(re.search(rf"^ *{pid} .*jane-gzip-1", out, re.M))


def test_the_far_side_packs_what_it_sends(t):
    t.remote()
    works(t)
    same(packs(t), True)
    t.send("seq 1 200000\r")
    t.see(r"^.{26}200000", 20)
    t.remote(env=["JANE_REMOTE_COMPRESS=0"])
    t.see("200000")
    same(packs(t), False)


def test_a_machine_without_the_zlib_module(t):
    perl(t, 'exec /usr/bin/env -u PERL5OPT PERL5LIB="$HOME/lib" /usr/bin/perl "$@"\n')
    os.makedirs(t.root + "/lib/Compress/Raw")
    with open(t.root + "/lib/Compress/Raw/Zlib.pm", "w") as f:
        f.write("die 'none';\n")
    t.remote()
    works(t)
    same((packs(t), len(t.dials())), (False, 1))


def test_a_perl_that_fails_costs_a_second_dial(t):
    perl(t, "echo broken >&2; exit 1\n")
    t.remote()
    works(t)
    same(len(t.dials()), 2)


def test_a_perl_that_hangs_costs_half_a_second(t):
    perl(t, "exec sleep 60\n")
    t.remote()
    works(t)
    same((packs(t), len(t.dials())), (False, 2))


def test_a_perl_that_hangs_after_a_password_makes_ssh_ask_once_more(t):
    perl(t, "exec sleep 60\n")
    open(t.root + "/locked", "w").close()
    t.remote(ASKS)
    t.see("me@box's password:$")
    t.send("secret\r")
    t.see(r"(?s)password:.*me@box's password:$")
    t.send("secret\r")
    works(t)
    same(packs(t), False)


def test_a_stream_that_breaks_is_replaced_by_a_plain_line(t):
    """The child that packs ends in the middle, twice."""
    t.remote()
    works(t)
    import subprocess

    for n in (2, 3):
        subprocess.run(["pkill", "-9", "-P", str(t.dials()[-1])])
        # `connect` notices when it next writes.
        t.send(" ")
        t.until("another dial", lambda: len(t.dials()) == n)
        t.gone("keys are off")
        works(t)
    same(packs(t), False)


def test_git_is_asked_on_the_other_machine(t):
    os.makedirs(t.root + "/near")
    with open(t.root + "/near/git", "w") as f:
        f.write("#!/bin/sh\necho from-here\n")
    os.chmod(t.root + "/near/git", 0o755)
    t.remote()
    works(t)
    t.send("git init -q -b over-there work && cd work\r")
    t.see(r"^   over-there", 15)


def test_banners_of_the_far_shell_do_not_matter(t):
    t.remote('echo "Welcome to box"; echo "Last login: never"; echo "a word on errors" >&2')
    works(t)
