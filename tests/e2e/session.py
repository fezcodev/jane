"""jane and its core: agents, leaving, settings, and a core that goes away."""
from bed import Failed


def test_quit_leaves_the_terminals_running(t):
    t.ready()
    t.send("echo ST''AYS\r")
    t.see("STAYS")
    t.act("q")
    t.until("jane ends", lambda: t.app.ended)
    t.start()
    t.see("STAYS")


def test_the_core_goes_away_and_comes_back(t):
    t.ready()
    t.hc("server", "stop")
    t.see("reconnecting", 10)
    t.core("start", t.root)
    t.gone("reconnecting", 15)
    # hc started the shell again, and its pane takes keys.
    t.see(r"^.{26}[^│]*[$#%]$")
    t.send("echo sum-$((40+2))\r")
    t.see(r"^.{26}sum-42")
    t.act("c")
    t.see(r"^.{26}.*[$#%]$")


def test_copy_mode_outlasts_a_core_that_was_stopped(t):
    t.ready()
    t.send("echo LA''ST\r")
    t.see("LAST")
    t.hc("server", "stop")
    t.see("reconnecting", 10)
    t.act("[")
    t.see(" COPY ")
    t.core("start", t.root)
    t.until("hc has a shell again", lambda: t.client().call("terminal.list")["terminals"], 15)
    for _ in range(20):
        t.send("kj")
        t.wait(0.1)
    t.see(" COPY ")
    t.see("LAST")
    # Then the new shell shows, and has got none of these keys.
    t.send("q")
    t.gone("LAST")
    t.gone("reconnecting", 15)
    t.see(r"^.{26}[^│]*[$#%]$")
    t.send("echo sum-$((40+2))\r")
    t.see(r"^.{26}sum-42")
    t.gone("kj")


def test_an_agent_shows_its_state(t):
    t.config('[ui.sidebar.agents]\nrows = [["state_icon", "workspace", "state_text"]]\n')
    t.ready()
    t.act("c")
    t.see(r"^.{27,40} 2 ")
    t.wait(0.5)
    # A program of its own, as an agent is. What the shell itself prints, hc takes back within half a second.
    t.send("sh -c 'for s in working blocked; do printf \"\\033]7501;state=$s:app=pi\\007\"; read x; done'\r")
    t.see(r"~ · working")
    t.send("\r")
    t.see(r"~ · blocked")


def test_a_layout_made_elsewhere_shows(t):
    t.ready()
    t.hc("run", "--bg", "sleep 300")
    t.wait(3)
    if t.app.ended:
        raise Failed("jane ended")
    t.see(r"ready>")


def test_the_sidebar_shows_the_git_branch(t):
    t.ready()
    t.send("git init -q -b some-branch work && cd work\r")
    t.see(r"^   some-branch", 15)


def test_the_config_changes_the_keys(t):
    import os

    os.makedirs(t.root + "/config/jane")
    with open(t.root + "/config/jane/config.toml", "w") as f:
        f.write('[ui]\nprompt_new_tab_name = false\n[keys]\nprefix = "backtick"\nnew_tab = ["prefix+t", "ctrl+alt+t"]\nfly = "prefix+f"\n')
    t.start()
    t.see("jane does not know keys.fly")
    t.see(r"[$#%]$", 15)
    t.send("`t")
    t.see(r"^.{27,40} 2 ")
    t.send("\x1b\x14")
    t.see(r"^.{35,50} 3 ")
    t.send("`?")
    t.see("keybinds")
    t.send("/new tab")
    t.see("t / ctrl\\+alt\\+t")


def test_a_home_behind_a_link_is_still_home(t):
    import os

    os.makedirs(t.root + "/real/home")
    os.symlink("real/../real/home", t.root + "/link")
    t.start(home=t.root + "/link")
    t.see(r"[$#%]$", 15)
    t.send("cd -P " + t.root + "/link\r")
    t.see(r"^ . ~ +│")
