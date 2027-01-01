# What blocks in jane

jane is a terminal interface for herdr-core, written in Blood, with a small layer that calls C. This repository is public.

Blocking:

- **Something private in the change.** A real person's machine, host, address, account, home folder, session name or
  terminal content, or a credential. This holds for code, tests, docs, pictures and the pull request's own text. Say where
  it stands, and do not repeat it in the review. The names in `LICENSE` are meant to be there.
- **A pointer that crosses the border to C without a clear owner.** Freed twice, never freed, used after the other side
  freed or moved it, or kept longer than the call that lent it.
- **A key that waits for slow work.** A process, a slow call, an upload or a large paste on the path from a key to its program.
- **A frame drawn for nothing.** Drawing for a hidden pane, for a key that only goes to a program, or when nothing that
  shows has changed. Idle means asleep.
- **Keys or processes gone wrong.** Keys sent to the wrong program, or sent twice, also after a lost connection. A program
  ended that the user did not mean.
- **A layout write that loses somebody's change.** Another client may have changed the layout since jane read it.
- **Workflows that open a door.** A self-hosted runner, `pull_request_target`, or a secret or write access that a
  stranger's pull request could reach.
- **Code, sounds or pictures without a fitting license,** or without their entry in `THIRD-PARTY-NOTICES.md`.

Not blocking: wording, style, test style, and refactors that keep behavior.

Blood is young, and you may not know it. A claim about what the language, its compiler or its packages do needs proof:
its documentation, or a green or red check on this commit. Memory of other languages is no proof. When the checks compile
and run the code that you doubt, believe the checks.
