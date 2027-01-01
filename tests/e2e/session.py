"""jane and its core: agents, leaving, and a core that goes away."""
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
    t.see("connection to hc is gone", 10)
    t.core("start", t.root)
    t.gone("connection to hc is gone", 15)
    t.act("c")
    t.see(r"^.{26}.*[$#%]$")


def test_an_agent_shows_its_state(t):
    t.ready()
    t.act("c")
    t.see(r"^.{27,40} 2 ")
    t.wait(0.5)
    t.send("printf '\\033]7501;state=working:app=pi\\033\\\\'\r")
    t.see(r"~ · working")
    t.send("printf '\\033]7501;state=blocked:app=pi\\033\\\\'\r")
    t.see(r"~ · blocked")


def test_a_layout_made_elsewhere_shows(t):
    t.ready()
    t.hc("run", "--bg", "sleep 300")
    t.wait(3)
    if t.app.ended:
        raise Failed("jane ended")
    t.see(r"ready>")
