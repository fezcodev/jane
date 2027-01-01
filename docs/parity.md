# What jane does, and what is missing

Measured against Herdr's own TUI, version 0.9.5, plus what a client of `hc` can do beyond it. A change that finishes a line here updates it.

- **done**: works, and a test covers the main case.
- **part**: some of it works; the note says what is missing.
- **missing**: planned.
- **not planned**: the note says why.

"Herdr" below is Herdr's TUI. The layout is the shared `herdr-app` document that every client of a core reads and writes.

## Concepts

| | Status | Notes |
|---|---|---|
| Workspaces, tabs, panes from the shared layout | done | Members of the layout that jane does not know are kept. |
| Workspace name | done | Own name, else the top folder of the git checkout of its first terminal, else the folder itself. |
| Tab name | done | Own name, else its number. |
| Last workspace closed | done | Closing it makes a new one. When another client closed it, the empty screen says how to begin. |
| Name of a pane | done | |
| Blocks without a terminal | part | A placeholder. Missing: a file tree for folders. |
| Zoom, focus, shown workspace and tab belong to this client | part | Missing: kept over a restart. |
| Agents and their state (blocked, working, done, idle) | done | From what the program reports to `hc`. |
| Child agents without a pane | part | They hang under the agent that started them, in the sidebar and in the narrow layout, and the most urgent one raises its parent. Missing: looking into one. |
| Seen marks, shared with other clients | done | |
| Terminals outlive jane | done | |
| Several clients on one core | done | Changes made at the same time all count. `./dev twins` tests it at random. |
| Named sessions | done | `--session NAME`, or `HC_SESSION`. Also with `--remote`. |
| Linked machines | part | Their workspaces and agents show among those of this machine, each under a line for its machine, and work like them. A machine that is away keeps its last screens, faint. Missing: the windows to add, hide and repair machines. |

## Modes

| | Status | Notes |
|---|---|---|
| Terminal | done | Keys are encoded by Ghostty's library for what the program asked for. |
| Prefix | done | Twice sends it. |
| Navigate | done | Up, down, enter, tab, digits, own keys, and the bare key of every prefix binding. With several machines, left and right fold, and escape on a machine makes it the one for new work until you go to a workspace. |
| Resize | done | |
| Copy | part | Moving, selecting, copying. Missing: search, words, whole lines. |

## Key bindings

Names and defaults are Herdr's. "Bindable" means that the config can change the keys.

| | Status | Notes |
|---|---|---|
| Binding syntax: modifiers, named keys, `1..9`, lists, unbinding | done | |
| Conflicts and unsafe bindings are told | done | |
| `prefix`, `extra_prefixes` | done | One key or a list. |
| `help`, `detach`, `goto`, `toggle_sidebar`, `workspace_picker` | done | Bindable. |
| `wall` | done | Only in jane: `prefix+a` shows all terminals at once, live. |
| `new_workspace`, `rename_workspace`, `close_workspace` | done | Bindable. |
| `previous_workspace`, `next_workspace`, `previous_agent`, `next_agent`, `last_pane` | done | Bindable, no default, as in Herdr. |
| `new_tab`, `rename_tab`, `previous_tab`, `next_tab`, `switch_tab`, `close_tab` | done | Bindable. |
| `split_vertical`, `split_horizontal`, `close_pane`, `rename_pane`, `zoom`, `copy_mode`, `resize_mode` | done | Bindable. |
| `focus_pane_*`, `swap_pane_*`, `cycle_pane_*` | done | Bindable. |
| `navigate_*` | done | Bindable, without the prefix. |
| `open_notification_target` | done | Bindable. |
| `settings`, `machines`, `reload_config` | missing | They have their keys, which say that jane cannot do it yet. |
| `new_worktree`, `open_worktree`, `remove_worktree` | missing | As above. |
| `switch_workspace`, `focus_agent`, `resize_pane_*` | done | Bindable, no default, as in Herdr. |
| `move_tab_previous`, `move_tab_next`, `edit_scrollback`, `clear_pane` | missing | As above. |
| `remote_image_paste` | missing | |
| `[keys.indexed]` (an older form) | done | |
| `[[keys.command]]` of type `shell`, `pane`, `popup` | part | Read and bound. Missing: running them. |
| `[[keys.command]]` of type `plugin_action` | not planned | jane has no plugins. |

## Screen

| | Status | Notes |
|---|---|---|
| Sidebar, tab bar, panes | done | |
| Narrow layout for phones | done | Up to `ui.mobile_width_threshold` columns (64): a header to touch, and one list of agents, workspaces, tabs and the menu. |
| Line at the bottom for modes and errors | done | |
| Sidebar: workspaces with state and git branch | part | With own rows and rules (`ui.sidebar.spaces`), folding groups, scrolling, and its width by mouse. Missing: the git data for ahead and behind and for the groups of worktrees. |
| Sidebar: agents, by workspace or the most urgent first | done | With own rows and rules, also by agent, and `$name` for a label of the terminal (`ui.sidebar.agents`). |
| Collapsed sidebar: a rail of four columns, or none | done | |
| Glyph styles for states | done | `ui.status_indicators`. |
| Wordmark | done | jane's own, in one row, without a line under it. It writes itself at the start, and a click lets light run through it. `ui.logo_motion = false` keeps it still. |
| Tab bar: names, new-tab button, arrows when they do not fit, entries on the right, at the bottom | done | The clock knows the usual signs of `strftime`. |
| Pane borders, title in the border | done | |
| Scrollbar | part | Shown. Missing: click and drag. |
| Marked text, cursor of copy mode | done | |
| Links: hover and click | missing | |
| Popup terminals | missing | |
| Toasts and banners | done | Cards for news, short notes, and lines at the top right for what lasts, such as a problem in the config. Errors show in the line at the bottom. |
| Images in panes | missing | Programs hear that there are none. |
| No connection | done | The last screen stays, faded, until each pane has its new one. Keys are off meanwhile, and jane connects again by itself. |

## Windows

| | Status | Notes |
|---|---|---|
| List of keys | part | As bound now. Missing: the filter. |
| Finder for panes | part | Missing: filters by state. |
| Rename | done | |
| Confirm before closing | part | For a workspace. Missing: for the last tab or pane. |
| Menus: workspace, tab, pane, agent, global | missing | |
| Settings | missing | |
| Worktrees | missing | |
| Machine manager | missing | |
| Update notice | part | Newer releases of jane and `hc` with their notes; `u` updates `hc`. It shows as a dot before `menu`, in navigate mode and in the narrow layout. Missing: a short message. |
| Agent integrations, onboarding, product news | not planned | They belong to Herdr's app and to `hc`. |

## Mouse

| | Status | Notes |
|---|---|---|
| Click on workspaces, tabs, panes, agents | done | |
| Drag pane borders | done | |
| Drag the sidebar's edge, its two parts, its scrollbars, workspaces and tabs | done | |
| Wheel in panes | done | Programs that ask for the mouse get it. |
| Wheel in windows | done | |
| Wheel in the sidebar and on the tabs | done | |
| Select by dragging, a word by double click, copied at once | part | Missing: the setting that turns copying off. |
| Right click, and passing it on | missing | |
| `mouse_capture = false` | done | From the next start. |

## Titles, notifications, sounds

| | Status | Notes |
|---|---|---|
| Title of jane's window (`ui.window_title`) | done | `{hostname}` is the name of the core. |
| Titles of terminals | done | A spinner that turns in front of a title draws nothing. |
| Agents that need somebody or are done: `off`, `herdr`, `terminal`, `system` | done | Also for what happened while the connection was gone. A click on a notification of the system does not open the pane. |
| Programs that notify by OSC 9, 99 or 777 | done | They go the same way, without a sound. Agents are told by their state instead. |
| Sounds per state and per agent (`ui.sound`) | done | jane computes its own two sounds. `path`, `done_path` and `request_path` name others, as MP3. `JANE_DISABLE_SOUND` or `HERDR_DISABLE_SOUND` turns them off. |
| Several clients on one machine | done | Of those that share a core, one plays the sounds and asks the system. |
| Bell, and OSC 52 for the clipboard | done | Programs cannot read the clipboard. |
| Light and dark themes by the host's background | done | `theme.auto_switch`. |

## Config

`~/.config/jane/config.toml`, or `--config FILE`. After a value of the wrong kind the defaults count, as in Herdr. Anything else that makes no sense is told at the start, and the rest counts.

| | Status | Notes |
|---|---|---|
| `[keys]` | part | See above. |
| `[theme]` `name`, `custom` | done | All 18 themes, and each of the 19 colors by itself. |
| `[theme]` `auto_switch`, `dark_name`, `light_name`, `custom.dark`, `custom.light` | done | Follows what the terminal says about its mode, or else about its background. |
| The sidebar, the tab bar, the borders and the narrow layout in `[ui]` | done | Also `[ui.sidebar]`. A color of a token may also be a name. Tokens, entries and rules with a key that jane does not know are told, and still count. |
| `ui.accent` (an older form) | done | |
| `ui.toast`, `ui.sound`, `ui.window_title` | done | |
| Every other setting below | part | Read and checked, and a mistake in it is told. Missing: what it does. |
| `[terminal]`: shell, folder of new terminals, images | missing | New terminals start in the folder of the focused one. |
| `[update]` | done | `version_check`. `channel` and `manifest_check` have no meaning here and are accepted. |
| `worktrees.directory`, `advanced.scrollback_limit_bytes` | missing | The scrollback holds 10 MB for each pane. |
| `experimental.allow_nested` | part | For another `hc` than the one around it. In its own it never opens, because it would show itself in itself. |
| Cursor settings for CJK input | missing | |
| `experimental.switch_ascii_input_source_in_prefix` | missing | Possible through C on macOS; nobody has tried. |
| `[session]`, `[server]`, `[remote]`, `onboarding` | not planned | They belong to `hc`. They are accepted without a complaint. |
| Reload, preferences kept over a restart | missing | The width of the sidebar, its parts, its order and what is folded in it last as long as jane runs. |

## Command line

| | Status | Notes |
|---|---|---|
| `jane --socket PATH` | done | |
| `jane` without arguments opens the default session, `--session NAME` | done | It starts `hc` when it does not run. |
| `jane --remote HOST`, with `--session NAME` | done | Over ssh, compressed. Leaves a dead line after about 2.5 s. Missing: preferences for each machine, as there are none yet. |
| `--default-config`, `config check`, `config reset-keys` | missing | |
| `--version`, `--help` | done | |
| Install script, releases, `jane update` | part | All of it is built and tried by a workflow. Missing: the first release. |
| Plugins, socket API, layout commands | not planned | `hc` covers programs, Herdr's app covers the layout. |
