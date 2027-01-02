"""Several programs change one layout at random: `twins.py SECONDS [SEED]`.

Two janes and a client of the test do, and with $OTHER set that program instead of the second jane. In the end all
must agree: nobody writes any more, every live terminal has exactly one pane, and every pane a live terminal."""
import os, random, subprocess, sys, time
from bed import CORE, PREFIX, Bed
from screen import Screen

KEYS = [PREFIX + k for k in "cccvv--xxXnpHJKLhjkl"] + [PREFIX + "N", PREFIX + "D\r", PREFIX + "w\x1b[B\r", PREFIX + "w\x1b[A\r", PREFIX + "rl\x1b", "\x04", "echo hi\r"]


def panes(node, out):
    if node.get("type") == "block":
        out.append(node)
    for kid in node.get("children", []):
        panes(kid, out)
    return out


def meddle(rng, client, layout):
    """One change that another client could make. Returns the terminals that it has to end."""
    spaces = layout["spaces"]
    if not spaces:
        return False, []
    space = rng.choice(spaces)
    tab = rng.choice(space["tabs"])
    what = rng.randrange(6)
    if what == 0:
        space["name"] = f"name {rng.randrange(100)}"
    elif what == 1:
        tab["name"] = f"tab {rng.randrange(100)}"
    elif what == 2:
        rng.shuffle(space["tabs"])
    elif what == 3:
        rng.shuffle(spaces)
    elif what == 4 and len(spaces) > 1:
        other = rng.choice([s for s in spaces if s is not space])
        space["tabs"].remove(tab)
        other["tabs"].append(tab)
        if not space["tabs"]:
            spaces.remove(space)
    elif what == 5 and len(space["tabs"]) > 1:
        space["tabs"].remove(tab)
        return True, [p["content"]["terminal"] for p in panes(tab["root"], [])]
    else:
        return False, []
    return True, []


def check(client):
    """What is wrong with the layout, or nothing."""
    layout, _ = client.layout()
    ids, shown = [], []
    for space in layout["spaces"]:
        ids.append(space["id"])
        for tab in space["tabs"]:
            found = panes(tab["root"], [])
            ids += [tab["id"]] + [p["id"] for p in found]
            shown += [p["content"].get("terminal") for p in found]
            if not found:
                return f"an empty tab: {tab}"
    live = {x["address"]: x for x in client.call("terminal.list")["terminals"] if x["state"] == "live" and x["labels"].get("herdr.space")}
    if len(set(ids)) != len(ids):
        return f"an id twice: {sorted(i for i in ids if ids.count(i) > 1)}"
    if sorted(shown) != sorted(live):
        return f"panes show {sorted(shown)}, but these live: {sorted(live)}; without a pane: {[x for a, x in live.items() if a not in shown]}"
    return ""


def main():
    seconds, seed = float(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else random.randrange(1 << 30)
    print("seed", seed, flush=True)
    rng, bed = random.Random(seed), Bed()
    try:
        first = bed.start(110, 32)
        bed.see(r"[$#%]$", 15)
        other = os.environ.get("OTHER")
        apps = [first, Screen([CORE, "run", bed.root, "env", f"HC_SOCKET={bed.socket}", other], 90, 28) if other else bed.another(90, 28)]
        apps[1].pump(2)
        client, steps, ended = bed.client(), 0, 0
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            steps += 1
            if rng.random() < .25:
                done = []

                def edit(layout):
                    ok, gone = meddle(rng, client, layout)
                    done[:] = gone
                    return ok

                client.change(edit)
                for address in done:
                    client.call("terminal.kill", terminal=address)
                    ended += 1
            else:
                rng.choice(apps).send(rng.choice(KEYS))
            for app in apps:
                app.pump(rng.choice([0, 0, .01, .05]))
                if app.ended:
                    print("one ended after", steps, "steps:\n", app.text())
                    return 1
        for app in apps:
            app.send("\x1b\x1b")
        # What somebody else closed is noticed after some seconds.
        for _ in range(16):
            for app in apps:
                app.pump(.5)
        why, before = check(client), client.layout()[1]
        for app in apps:
            app.pump(3)
        if not why and client.layout()[1] != before:
            why = "somebody still writes"
        for app in apps:
            if why:
                print(app.text(), "\n")
        print(why or f"all agree after {steps} steps and {before} versions")
        for app in apps:
            app.close()
        return 1 if why else 0
    finally:
        bed.stop()


sys.exit(main())
