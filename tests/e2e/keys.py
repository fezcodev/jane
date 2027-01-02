"""What the keys of the config do."""


def test_two_prefixes_and_numbered_keys(t):
    t.config('[keys]\nprefix = ["backtick", "ctrl+a"]\nswitch_workspace = "ctrl+alt+1..9"\n')
    t.ready()
    t.send("echo FI''RST\r")
    t.see("FIRST")
    t.send("`N")
    t.gone("FIRST")
    t.send("\x1b[49;7u")  # ctrl+alt+1
    t.see("FIRST")
    t.send("\x01c")
    t.see("new tab")
    t.send("\r")
    t.see(r"^.{27,40} 2 ")
    # The prefix twice types it.
    t.see(r"^.{26}.*[$#%]$")
    t.send("PS1='ready> '; clear\r")
    t.see(r"^.{26}ready>$")
    t.send("echo ``")
    t.see(r"echo `$")


def test_navigate_mode_stays_for_moves_and_ends_with_an_action(t):
    t.config('[keys]\nnavigate_workspace_down = "ctrl+n"\n')
    t.ready()
    t.send("echo FI''RST\r")
    t.see("FIRST")
    t.act("N")
    t.gone("FIRST")
    t.act("w")
    t.see("NAVIGATE")
    t.send("\x0e9u")  # down, a workspace that is not there, a key without a meaning
    t.wait(0.3)
    t.see("NAVIGATE")
    t.send("\r")
    t.see("FIRST")
    t.gone("NAVIGATE")
    t.act("w")
    t.send("2")
    t.gone("FIRST")
    t.gone("NAVIGATE")


def test_closing_in_navigate_mode_is_about_the_marked_workspace(t):
    t.ready()
    t.act("W")
    t.send("\x15alpha\r")
    t.see(r"^ . alpha")
    t.act("N")
    t.see(r"^ . ~")
    t.act("W")
    t.send("\x15beta\r")
    t.see(r"^ . beta")
    t.act("w")
    t.send("\x1b[A")
    t.wait(0.2)
    t.send("W")
    t.see("rename workspace")
    t.send("\x15gamma\r")
    t.see(r"^ . gamma")
    t.act("w")
    t.send("\x1b[A")
    t.wait(0.2)
    t.send("D")
    t.see("gamma — 1 pane")
    t.send("\r")
    t.gone("gamma")
    t.see(r"^ . beta")


def test_a_pane_can_be_resized_without_the_mode(t):
    t.config('[keys]\nresize_pane_left = "ctrl+alt+h"\n')
    t.ready()
    t.act("v")
    t.see("┐┌")
    before, _ = t.find("┐┌")
    t.act("h")
    t.send("\x1b[104;7u")
    t.until("the border moved", lambda: t.find("┐┌")[0] < before)


def test_a_theme_and_an_own_color_show(t):
    t.config('[theme]\nname = "nord"\n[theme.custom]\nmauve = "#010203"\n')
    t.ready()
    t.act("?")
    t.see("keybinds")
    x, y = t.find("keybinds")
    title = t.app.cells()[y][x]
    assert (title[1].fg.r, title[1].fg.g, title[1].fg.b) == (0xEC, 0xEF, 0xF4) and title[2] == (0x2E, 0x34, 0x40)
    x, y = t.find("prefix\\+a")
    key = t.app.cells()[y][x][1].fg
    assert (key.r, key.g, key.b) == (1, 2, 3)


def test_a_value_of_the_wrong_kind_keeps_the_defaults(t):
    t.config('[keys]\nprefix = "ctrl+a"\n[ui]\nconfirm_close = "no"\n')
    t.start()
    t.see("ui.confirm_close must be true or false; jane uses its defaults")
    t.see(r"[$#%]$", 15)
    t.act("c")
    t.see(r"^.{27,40} 2 ")


def test_the_theme_follows_the_terminal(t):
    t.config('[theme]\nname = "terminal"\nauto_switch = true\nlight_name = "nord"\n[theme.custom.dark]\ntext = "#010203"\n')
    t.ready()
    t.act("?")
    t.see("keybinds")
    x, y = t.find("keybinds")

    def title():
        fg = t.app.cells()[y][x][1].fg
        return fg.r, fg.g, fg.b

    t.until("the dark colors", lambda: title() == (1, 2, 3))
    t.send("\x1b[?997;2n")
    t.until("the light theme", lambda: title() == (0xEC, 0xEF, 0xF4))
    t.send("\x1b[?997;1n")
    t.until("the dark colors again", lambda: title() == (1, 2, 3))


def test_ctrl_h_of_an_older_terminal_is_no_backspace(t):
    t.config('[keys]\nfocus_pane_left = "ctrl+alt+h"\n')
    t.ready()
    t.send("echo LE''FT\r")
    t.see("LEFT")
    t.act("v")
    t.see("┐┌")
    t.wait(0.5)
    t.send("stty raw -echo; cat -v\r")
    t.wait(0.5)
    t.send("a\x08b\x7fc")
    t.see(r"a\^Hb\^\?c")
    t.send("\x1b\x08")
    t.wait(0.3)
    t.send("echo he''re\r")
    t.see(r"^.{26}│here")
