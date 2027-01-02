"""The check for updates, the window that tells of them, and the update of hc. The releases are files of the test."""
import os
from bed import same


def start(t, jane=None, hc=None, line="exit 1", **more):
    t.start(env=t.newer(hc, line, jane), **more)
    t.see(r"[$#%]$", 15)


def open_notice(t):
    t.see("● menu", 15)
    t.click(*t.find("● menu"))
    t.see("keybinds")
    t.click(*t.find("● update ready"))
    t.see("esc close")


def test_a_new_release_shows_with_its_notes(t):
    t.config('[ui.toast]\ndelivery = "herdr"\n')
    start(t, jane="99.0.0")
    t.see("● jane 99.0.0 is ready", 15)
    open_notice(t)
    t.see(r"jane  \d+\.\d+\.\d+ → 99\.0\.0")
    t.see(r"run `jane update`")
    t.see("Faster. All of it.")
    same("update hc" in t.app.text(), False)
    t.send("\x1b")
    t.gone("update ready")


def test_the_notes_scroll_in_a_small_window(t):
    start(t, jane="99.0.0", cols=90, rows=13)
    open_notice(t)
    same("another thing" in t.app.text(), False)
    t.send("G")
    t.see("another thing")
    t.send("g")
    t.see("99.0.0")
    for _ in range(9):
        t.app.mouse(65, 40, 6)
    t.see("another thing")


def test_nothing_new_shows_nothing(t):
    start(t, jane="0.0.1", hc="0.0.1")
    t.wait(8)
    same("● menu" in t.app.text(), False)


def test_the_config_turns_the_check_off(t):
    os.makedirs(t.root + "/config/jane")
    with open(t.root + "/config/jane/config.toml", "w") as f:
        f.write("[update]\nversion_check = false\n")
    start(t, jane="99.0.0")
    t.wait(8)
    same("● menu" in t.app.text(), False)


def test_hc_updates_from_the_window(t):
    start(t, hc="99.0.0", line='sleep 1; echo \'{"now": "hc 99.0.0"}\'')
    open_notice(t)
    t.see("hc  .* → 99.0.0")
    t.send("u")
    t.see("Updating hc")
    t.gone("● menu", 10)
    with open(t.root + "/asked") as f:
        same(f.read(), f"update --json {t.socket}\n")


def test_an_update_of_hc_that_fails_says_why(t):
    start(t, hc="99.0.0", line='echo \'{"error": {"kind": "refused", "message": "no room left", "hint": "make some"}}\' >&2; exit 1')
    open_notice(t)
    t.click(*t.find("u update hc"))
    t.see(r"That failed: no room left \(make some\)")
    t.see("u try again")


def test_ctrl_u_does_not_update_hc(t):
    start(t, hc="99.0.0", line="exit 1")
    open_notice(t)
    t.send("\x15")
    t.wait(1)
    same(os.path.exists(t.root + "/asked"), False)


def test_leaving_during_an_update_still_tells_that_it_failed(t):
    start(t, hc="99.0.0", line='sleep 3; echo \'{"error": {"kind": "refused", "message": "no room left"}}\' >&2; exit 1')
    open_notice(t)
    t.send("u")
    t.see("Updating hc")
    t.send("\x1b")
    t.gone("update ready")
    t.act("q")
    t.see("waiting until hc is updated")
    t.see("hc was not updated: no room left", 10)


def test_over_ssh_it_updates_the_hc_over_there(t):
    env = t.newer("99.0.0", "exit 9")
    # Over there, hc is real until it is to update itself.
    with open(t.root + "/bin/herdr-core", "w") as f:
        f.write(f'#!/bin/sh\n[ "$1" = update ] || exec "{os.environ["HC_BIN"]}" "$@"\necho "$* $HC_SESSION" >>"{t.root}/there"\necho no room over there; exit 1\n')
        os.fchmod(f.fileno(), 0o755)
    t.remote(session="t", env=env[:2])
    t.see(r"[$#%]$", 15)
    open_notice(t)
    t.see(r"hc on box  .* → 99\.0\.0")
    t.send("u")
    t.see("That failed: no room over there")
    with open(t.root + "/there") as f:
        same(f.read(), "update --json t\n")
    same(os.path.exists(t.root + "/asked"), False)


def test_a_new_release_shows_in_navigate_mode_and_in_a_narrow_window(t):
    start(t, jane="99.0.0")
    t.see("● menu", 15)
    t.act("w")
    t.see("NAVIGATE .* update ready$")
    t.start(env=t.newer(None, "exit 1", "99.0.0"), cols=48, rows=30)
    t.act("w")
    t.see("● update ready", 15)
    t.click(*t.find("● update ready"))
    t.see("run `jane update`")
