# The config of jane

jane reads one TOML file. Its format is that of Herdr 0.9.5, so a config of Herdr works as it is. Every setting is optional.

```sh
jane --default-config       # every setting, with what it does and its default
jane config check           # what is wrong in your file
jane config reset-keys      # takes [keys] out of your file, and keeps the old one beside it
```

These settings are read and do nothing, because `hc` does their work or jane has no use for them: `onboarding`, `[session]`, `[server]`, `remote.manage_ssh_config`, `update.channel`, `update.manifest_check` and `experimental.pane_history`. `experimental.switch_ascii_input_source_in_prefix` does nothing yet.

## The file

`~/.config/jane/config.toml`, or `$XDG_CONFIG_HOME/jane/config.toml`. `JANE_CONFIG_PATH` or `--config FILE` names another.

On the first start, when that file is not there, jane copies the config of rodeo (`~/.config/rodeo/config.toml`), or else the one of Herdr (`~/.config/herdr/config.toml`). `RODEO_CONFIG_PATH` and `HERDR_CONFIG_PATH` name others. The old file never changes. With `--config`, nothing is copied.

To start from the defaults instead:

```sh
mkdir -p ~/.config/jane && jane --default-config > ~/.config/jane/config.toml
```

Every line in there is commented out. Take away the `# ` in front of a setting to change it.

## When something is wrong

- **At the start** it is all or nothing. One value of the wrong kind, such as `confirm_close = "no"`, and jane uses its defaults for everything. A line at the top right says which value it was, for as long as it is wrong.
- **`ctrl+b R`** (`prefix+shift+r`) reads the file again. Now each section counts by itself: one with a wrong value stays as it was, and the others change. When the file is no TOML at all, everything stays as it was.
- A name that jane does not know, a color that is none, or a key that cannot be used is told too, and the rest of the file counts.
- A change of `terminal.kitty_graphics` counts from the next start, and one of `advanced.scrollback_limit_bytes` for terminals that open after it.

What you pick in jane's settings is written into the file. Your comments, the order and everything else in it stay.

## Keys

```toml
[keys]
prefix = "ctrl+a"                               # instead of ctrl+b
split_vertical = ["prefix+v", "prefix+backslash"]
switch_workspace = "alt+1..9"
zoom = ""                                       # no key
```

- `prefix+x` is the prefix, then `x`. A key without `prefix+` works at any time, so it needs a modifier other than shift: otherwise you could not type it any more.
- Modifiers: `ctrl`, `shift`, `alt`, `cmd`, `hyper`. Keys: any character, and `enter`, `esc`, `tab`, `backspace`, `space`, `up`, `down`, `left`, `right`, `f1` to `f35`, `minus`, `plus`, `comma`, `period`, `slash`, `backslash`, `quote`, `double_quote`, `semicolon`, `colon`, `percent`, `ampersand`, `backtick`.
- `1..9` stands for nine keys. Only `switch_tab`, `switch_workspace` and `focus_agent` take it.
- One key, or a list of keys. `""` and `[]` mean none.
- `prefix` takes a list too. The prefix twice goes to the program.
- What you bind wins over a default. When you bind one key twice, jane says which action has it.
- The `navigate_*` keys work in navigate mode (`prefix+w`) only, and without the prefix.

`ctrl+b ?` shows the keys as they are now. `jane --default-config` has the names of all actions.

Your own commands get keys with `[[keys.command]]`:

```toml
[[keys.command]]
key = "prefix+y"
type = "popup"              # or "shell" in the background, or "pane"
command = "lazygit"
description = "lazygit"
width = "80%"
height = "80%"
```

## Colors

```toml
[theme]
name = "tokyo-night"
```

There are `catppuccin` (the default), `catppuccin-latte`, `tokyo-night`, `tokyo-night-day`, `dracula`, `nord`, `gruvbox`, `gruvbox-light`, `one-dark`, `one-light`, `solarized`, `solarized-light`, `kanagawa`, `kanagawa-lotus`, `rose-pine`, `rose-pine-dawn`, `vesper`, and `terminal`, which uses the 16 colors of your terminal.

`auto_switch = true` follows your terminal between dark and light. `dark_name` and `light_name` say which themes that are. Without them, they are the dark and the light form of `name`. A theme that you pick in jane's settings is then only for the mode that shows.

`[theme.custom]` changes single colors, and `[theme.custom.dark]` and `[theme.custom.light]` do so for one mode, while `auto_switch` is on:

```toml
[theme]
name = "terminal"
auto_switch = true

[theme.custom]
accent = "#8fb8a0"

[theme.custom.dark]
surface0 = "#281e30"

[theme.custom.light]
surface0 = "#e8e0c8"
```

A color is `"#rrggbb"`, `"#rgb"`, `"rgb(1, 2, 3)"`, a name such as `"blue"` or `"lightred"`, or `"reset"` for the one of your terminal. These can be changed: `accent`, `panel_bg`, `sidebar_bg`, `active_row_bg`, `selection_bg`, `surface0`, `surface1`, `surface_dim`, `overlay0`, `overlay1`, `text`, `subtext0`, `mauve`, `green`, `yellow`, `red`, `blue`, `teal`, `peach`.

## What jane remembers by itself

jane keeps two small files for each session in `~/.local/state/jane/preferences/` (or under `$XDG_STATE_HOME`). One has what you changed in the sidebar, which wins over the config. The other has what was on the screen, so that jane opens where you left it. Delete them to forget it.

## Environment

| Variable | |
|---|---|
| `JANE_CONFIG_PATH` | The config file. |
| `RODEO_CONFIG_PATH`, `HERDR_CONFIG_PATH` | What the first start copies. |
| `XDG_CONFIG_HOME`, `XDG_STATE_HOME` | In place of `~/.config` and `~/.local/state`. |
| `JANE_DISABLE_SOUND`, `HERDR_DISABLE_SOUND` | No sounds. |
