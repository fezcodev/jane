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
| Blocks without a terminal | done | A folder shows what is in it, read again every five seconds while it is on the screen. What only Herdr's app can draw has a note in its place. |
| Zoom, focus, shown workspace and tab belong to this client | done | Kept over a restart. |
| Agents and their state (blocked, working, done, idle) | done | From what the program reports to `hc`. |
| Child agents without a pane | done | They hang under the agent that started them, in the sidebar, the narrow layout and the finder, and the most urgent one raises its parent. A click opens one in a popup. Closing the popup ends nothing. |
| Seen marks, shared with other clients | done | |
| Terminals outlive jane | done | After `hc` was stopped, or its machine started again, each pane shows the shell that `hc` started anew. |
| Several clients on one core | done | Changes made at the same time all count. `./dev twins` tests it at random. |
| Named sessions | done | `--session NAME`, or `HC_SESSION`. Also with `--remote`. |
| Linked machines | done | Their workspaces and agents show among those of this machine, each under a line for its machine, and work like them. A machine that is away keeps its last screens, faint, and nothing else waits for it. |

## Modes

| | Status | Notes |
|---|---|---|
| Terminal | done | Keys are encoded by Ghostty's library for what the program asked for. What is pasted arrives whole or not at all, up to 16 MB, and never turns into keys. |
| Prefix | done | Twice sends it, also in copy mode, which stays. |
| Navigate | done | Up, down, enter, tab, digits, own keys, and the bare key of every prefix binding. With several machines, left and right fold, and escape on a machine makes it the one for new work until you go to a workspace. |
| Resize | done | A key moves a border by a twentieth of its row or column. |
| Copy | done | All of Herdr's keys: words, paragraphs, pages, whole lines, search in both directions. Every match in view is marked, and the line at the bottom counts them. That line moves to the top while the cursor would be under it. What is marked stays on its text while more is printed. |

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
| `reload_config` | done | Bindable. |
| `settings` | done | Bindable. |
| `machines` | done | Bindable. Not with `--remote`, where the machines belong to the other side. |
| `new_worktree`, `open_worktree`, `remove_worktree` | done | Bindable. Only `new_worktree` has a default, as in Herdr. |
| `switch_workspace`, `focus_agent`, `resize_pane_*` | done | Bindable, no default, as in Herdr. |
| `move_tab_previous`, `move_tab_next`, `edit_scrollback`, `clear_pane` | done | Bindable, no default but for `edit_scrollback`. `clear_pane` clears here only: `hc` keeps its own copy. |
| `remote_image_paste` | done | `ctrl+v` in every pane and popup: the image on the clipboard goes to the machine of the terminal, and its path is pasted. Without an image the program gets the key. |
| `[keys.indexed]` (an older form) | done | |
| `[[keys.command]]` of type `shell`, `pane`, `popup` | done | They run on the machine of the focused pane, with `HERDR_ACTIVE_WORKSPACE_ID`, `_TAB_ID`, `_PANE_ID` and `_PANE_CWD`. One in the background that fails is told. |
| `[[keys.command]]` of type `plugin_action` | not planned | jane has no plugins. |

## Screen

| | Status | Notes |
|---|---|---|
| Sidebar, tab bar, panes | done | |
| Narrow layout for phones | done | Up to `ui.mobile_width_threshold` columns (64): a header to touch, and one list of agents, workspaces, tabs and the menu. |
| Line at the bottom for modes and errors | done | |
| Sidebar: workspaces with state, git branch, and commits ahead and behind | done | With own rows and rules (`ui.sidebar.spaces`), groups of worktrees that fold, scrolling, and its width by mouse. |
| Sidebar: agents, by workspace or the most urgent first | done | With own rows and rules, also by agent, and `$name` for a label of the terminal (`ui.sidebar.agents`). |
| Collapsed sidebar: a rail of four columns, or none | done | |
| Glyph styles for states | done | `ui.status_indicators`. |
| Wordmark | done | jane's own, in one row, without a line under it. It writes itself at the start, and a click lets light run through it. `ui.logo_motion = false` keeps it still. |
| Tab bar: names, new-tab button, arrows when they do not fit, entries on the right, at the bottom | done | The clock knows the usual signs of `strftime`. |
| Pane borders, title in the border | done | |
| Scrollbar | done | Click and drag. |
| Marked text, cursor of copy mode | done | |
| Links: hover and click | done | With ctrl, as in Herdr: links that a program names (OSC 8), and addresses in the text, also over several rows. |
| Popup terminals | done | For commands, the scrollback in an editor, and child agents. The title of a command is its description, or else the command itself. Text in them can be selected. In a window that is too small to show it, a popup gets no keys. |
| Toasts and banners | done | Cards for news, short notes, and lines at the top right for what lasts, such as a problem in the config. Errors show in the line at the bottom. |
| Images in panes | done | On host terminals with the kitty graphics protocol, and in popups, too. A terminal keeps its newest 64 MB for each screen. Windows, bars and marked text cut them. Not shown in the view of all terminals and in animations that run by themselves. |
| No connection | done | The last screen stays, faded, until each pane has its new one. Keys are off meanwhile, and jane connects again by itself. |

## Windows

| | Status | Notes |
|---|---|---|
| List of keys | done | As bound now, with a filter. |
| Finder for workspaces, tabs, panes and agents | done | Searches names, titles, folders and machines, and filters by state. A key takes less than a millisecond with 200 tabs. |
| All terminals at once, live | done | Only in jane. The same search and filters, keys and the mouse, and it scrolls when there are more than fit. In the global menu too. |
| Rename, and a name for what is new (`ui.prompt_new_*`) | done | |
| Confirm before closing | done | `ui.confirm_close`. Escape leads to navigate mode, as in Herdr. |
| Menus: workspace, tab, pane, agent, global | done | |
| Settings: theme, glyphs, sound, notifications | done | A theme shows while it is chosen. What is chosen is written into the config. |
| Worktrees: new, open, remove | done | On the machine of the workspace. A slow git holds up nothing, and escape leaves it to work on. A checkout with changes needs a second yes. |
| Machine manager | done | List, add, log in, update `hc` there, rename, remove, reconnect, hide. What may ask something runs in a popup, as `hc machine ...`. Hidden machines stay hidden after a restart and tell nothing. |
| Update notice | done | Newer releases of jane and `hc` with their notes; `u` updates `hc`. It shows as a dot before `menu`, in navigate mode and in the narrow layout, and once for each release as a card, when `ui.toast.delivery` is `herdr`. |
| Agent integrations, onboarding, product news | not planned | They belong to Herdr's app and to `hc`. |

## Mouse

| | Status | Notes |
|---|---|---|
| Click on workspaces, tabs, panes, agents | done | |
| Drag pane borders | done | The layout changes when the button is let go. |
| Drag the sidebar's edge, its two parts, its scrollbars, workspaces and tabs | done | |
| Wheel in panes | done | Programs that ask for the mouse get it. |
| Wheel in windows | done | |
| Wheel in the sidebar and on the tabs | done | |
| Select by dragging, by words after a double click, copied at once | done | With `ui.copy_on_select = false`, ctrl+c copies. Shift selects where the program has the mouse. |
| Right click, and passing it on | done | `ui.right_click_passthrough_modifier`, or "Send right-clicks to pane" in the menu of a pane. |
| `mouse_capture = false` | done | From the next start. |

## Titles, notifications, sounds

| | Status | Notes |
|---|---|---|
| Title of jane's window (`ui.window_title`) | done | `{hostname}` is the machine of the workspace that shows. |
| Titles of terminals | done | A spinner that turns in front of a title draws nothing. |
| Agents that need somebody or are done: `off`, `herdr`, `terminal`, `system` | done | Also for what happened while the connection was gone. A click on a notification of the system does not open the pane. |
| Programs that notify by OSC 9, 99 or 777 | done | They go the same way, without a sound. Agents are told by their state instead. |
| Sounds per state and per agent (`ui.sound`) | done | jane computes its own two sounds. `path`, `done_path` and `request_path` name others, as MP3. `JANE_DISABLE_SOUND` or `HERDR_DISABLE_SOUND` turns them off. |
| Several clients on one machine | done | Of those that share a core, one plays the sounds and asks the system. |
| Bell, and OSC 52 for the clipboard | done | Programs cannot read the clipboard. |
| Light and dark themes by the host's background | done | `theme.auto_switch`. |

## Config

`~/.config/jane/config.toml`, or `--config FILE`. [config.md](config.md) is the guide. After a value of the wrong kind the defaults count, as in Herdr. Anything else that makes no sense is told at the start, and the rest counts.

| | Status | Notes |
|---|---|---|
| `[keys]` | done | See above. |
| `[theme]` `name`, `custom` | done | All 18 themes, and each of the 19 colors by itself. |
| `[theme]` `auto_switch`, `dark_name`, `light_name`, `custom.dark`, `custom.light` | done | Follows what the terminal says about its mode, or else about its background. |
| The sidebar, the tab bar, the borders and the narrow layout in `[ui]` | done | Also `[ui.sidebar]`. A color of a token may also be a name. Tokens, entries and rules with a key that jane does not know are told, and still count. |
| `ui.accent` (an older form) | done | |
| `ui.toast`, `ui.sound`, `ui.window_title` | done | |
| `ui.host_cursor`, `ui.redraw_on_focus_gained` | done | |
| `[terminal]`: shell and folder of new terminals | done | Popups, and commands of the config that have no pane, start in the folder of the focused terminal. |
| `terminal.kitty_graphics` | done | |
| `[update]` | done | `version_check`. `channel` and `manifest_check` are accepted and do nothing. |
| `worktrees.directory` | done | |
| `advanced.scrollback_limit_bytes` | done | For each pane. A change counts for terminals that open after it. |
| `experimental.allow_nested` | done | For another `hc` than the one around it. In its own it never opens, because it would show itself in itself. |
| Cursor settings for CJK input | done | |
| `experimental.switch_ascii_input_source_in_prefix` | missing | Accepted, and does nothing. Possible through C on macOS; nobody has tried. |
| `[session]`, `[server]`, `[remote]`, `onboarding`, `experimental.pane_history` | not planned | They belong to `hc`. They are accepted without a complaint. |
| Reload | done | Section by section: one with a mistake keeps what it had. |
| First start without a config | done | Copies the one of rodeo, or else of Herdr. |
| Settings written into the file | done | Comments and order stay. |
| Kept over a restart | done | What was on the screen, and the sidebar: its width, its parts, its order, what is folded in it, and the hidden machines. |

## Command line

| | Status | Notes |
|---|---|---|
| `jane --socket PATH` | done | |
| `jane` without arguments opens the default session, `--session NAME` | done | It starts `hc` when it does not run. |
| `jane --remote HOST`, with `--session NAME` | done | Over ssh, compressed. Leaves a dead line after about 2.5 s. |
| `--default-config`, `config check`, `config reset-keys` | done | |
| `--version`, `--help` | done | |
| Install script, releases, `jane update` | part | All of it is built and tried by a workflow. Missing: the first release. |
| Plugins, socket API, layout commands | not planned | `hc` covers programs, Herdr's app covers the layout. |
