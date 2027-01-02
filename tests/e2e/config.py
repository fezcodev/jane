"""The config while jane runs, what jane remembers, and the commands for the config."""
import json, os, subprocess
from bed import CORE, HERE, PREFIX, same

RELOAD = PREFIX + "R"


def reload(t, text):
    t.config(text)
    t.send(RELOAD)


def jane(t, *args, **env):
    """Runs a command of jane that ends by itself."""
    program = os.environ.get("JANE", HERE + "/jane")
    return subprocess.run([CORE, "run", t.root, "env", *(f"{k}={v}" for k, v in env.items()), program, *args], capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL)


def put(t, path, text):
    path = f"{t.root}/{path}"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    return path


def title_color(t):
    """The color of the name in the corner."""
    c = t.app.cells()[0][1][1].fg
    return c and (c.r, c.g, c.b)


def test_a_reload_changes_keys_and_colors_at_once(t):
    t.config('[theme]\nname = "nord"\n')
    t.ready()
    before = title_color(t)
    reload(t, '[theme]\nname = "dracula"\n[keys]\nprefix = "ctrl+a"\n')
    t.see("reloaded config · using config.toml")
    t.until("other colors", lambda: title_color(t) != before)
    t.send("\x01?")
    t.see(r"ctrl\+a +the prefix")
    t.send("\x1b")
    t.gone(r"ctrl\+a +the prefix")
    # Without the file the defaults count.
    os.remove(t.root + "/config/jane/config.toml")
    t.send("\x01R")
    t.wait(0.5)
    t.act("?")
    t.see(r"ctrl\+b +the prefix")


def test_a_reload_keeps_what_the_new_text_gets_wrong(t):
    t.config('[keys]\nprefix = "ctrl+a"\n')
    t.ready()
    t.config('[keys]\nprefix = 3\n[ui]\nsidebar_width = 20\n')
    t.send("\x01R")
    t.see("reloaded config · with warnings")
    t.see(r"keys.prefix .*; \[keys\] stays as it was")
    t.see(r"^.{20}ready>$")
    t.config("[keys\n")
    t.send("\x01R")
    t.see("config reload failed; keeping current config")
    t.see(r"^.{20}ready>$")
    t.config('[ui]\ntab_bar_right = [{ type = "datetime", format = "year %Y" }]\n')
    t.send("\x01R")
    t.see(r"^.{26}ready>$")
    t.see(r"year 20\d\d")
    t.gone(r"stays as it was|keeps its settings")


def test_jane_opens_where_it_was_left(t):
    t.ready()
    t.act("v")
    t.see("┐┌")
    t.wait(.3)
    t.send("PS1=; clear; echo right\r")
    t.see("│right ")
    t.act("h")
    t.act("z")
    t.gone("┐┌")
    t.act("b")
    t.see(r"^.{4,6}│ready> +│$")
    t.act("q")
    t.wait(1)
    t.start()
    t.see(r"^.{4,6}│ready> +│$")
    t.wait(0.5)
    t.see(r"^.{4,6}│ready> +│$")
    t.act("z")
    t.see("│right ")
    with open(t.root + "/state/jane/preferences/t.json") as f:
        same(json.load(f)["sidebar_collapsed"], True)


def test_the_first_start_takes_over_an_older_config(t):
    put(t, "config/herdr/config.toml", '[keys]\nprefix = "ctrl+f"\n')
    older = put(t, "config/rodeo/config.toml", '# mine\n[keys]\nprefix = "ctrl+a"\n')
    t.ready()
    t.see("copied .*rodeo/config.toml")
    t.send("\x01?")
    t.see(r"ctrl\+a +the prefix")
    mine = t.root + "/config/jane/config.toml"
    same(open(mine).read(), open(older).read())
    # Only once.
    put(t, "config/rodeo/config.toml", "")
    t.start()
    t.wait(1)
    assert "# mine" in open(mine).read()


def test_commands_for_the_config(t):
    text = jane(t, "--default-config")
    assert text.returncode == 0 and '\n# prefix = "ctrl+b"\n' in text.stdout, text
    mine = f"{t.root}/config/jane/config.toml"
    done = jane(t, "config", "check")
    same((done.returncode, done.stdout), (0, f"config: ok ({mine})\n"))
    t.config('[ui]\nsidebar_widht = 3\nconfirm_close = "no"\n')
    done = jane(t, "config", "check")
    assert done.returncode == 1 and "ui.confirm_close must be true or false" in done.stdout and "ui.sidebar_widht" in done.stdout, done
    done = jane(t, "config", "reset-keys")
    same((done.returncode, done.stdout), (0, f"no key settings in {mine}\n"))
    # A link to the config somewhere else stays one.
    real = put(t, "dotfiles/jane.toml", '# mine\n[ui]\nsidebar_width = 30\n\n[keys]\nprefix = "ctrl+a"\n')
    os.remove(mine)
    os.symlink(real, mine)
    done = jane(t, "config", "reset-keys")
    same(done.returncode, 0)
    assert os.path.islink(mine)
    same(open(real).read(), "# mine\n[ui]\nsidebar_width = 30\n")
    backups = [f for f in os.listdir(os.path.dirname(mine)) if f.startswith("config.toml.bak-keys-")]
    same(len(backups), 1)
    assert "ctrl+a" in open(f"{os.path.dirname(mine)}/{backups[0]}").read()
    done = jane(t, "config", "check", JANE_CONFIG_PATH=put(t, "other.toml", "x = 1\n"))
    assert done.returncode == 1 and "other.toml" in done.stdout, done
