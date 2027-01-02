"""Blocks of the layout that have no terminal."""
import os
from bed import far_space


def put_block(c, **content):
    def put(d):
        d["spaces"][-1]["tabs"][0]["root"]["children"].append({"id": "b1", "type": "block", "content": content})
    c.change(put)


def test_a_folder_beside_a_terminal(t):
    os.makedirs(t.root + "/some/Sub")
    os.makedirs(t.root + "/some/many")
    for n in range(60):
        open(f"{t.root}/some/many/f{n:02}", "w").close()
    open(t.root + "/some/a\x1bfile", "w").close()
    t.ready()
    put_block(t.client(), mod="files")
    t.send("cd some\r")
    t.see(r"│ *~/some *│?$", 10)
    t.see("├─ many/")
    t.see("├─ Sub/")
    t.see("└─ ")
    # It follows the terminal, and what happens in the folder.
    t.send("touch new-one\r")
    t.see("─ new-one", 8)
    t.send("cd many\r")
    t.see("~/some/many")
    t.see("├─ f00")
    t.see(r"└─ … \d+ more")
    t.act("l")
    t.see("~/some/many|~$")


def test_what_only_the_app_draws(t):
    t.ready()
    c = t.client()
    put_block(c, mod="clock", props={"zone": "UTC"})
    t.see("clock mod")
    t.see("shown in the Herdr app")
    t.act("v")
    t.until("a split", lambda: str(c.layout()[0]).count("'block'") == 3)
    assert "'props': {'zone': 'UTC'}" in str(c.layout()[0])


def test_a_folder_on_a_linked_machine(t):
    far = t.link("box")
    os.makedirs(far + "/there/below")
    c, _ = far_space(t, folder=far + "/there")
    put_block(c, mod="files")
    t.ready()
    t.click(*t.find("far-work"))
    t.see("└─ below/", 10)
    os.rename(far + "/there", far + "/moved")
    t.see("No such file|cannot access|(moved)", 10)
