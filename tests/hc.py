"""A small client of hc for tests: what another program on the same core would do."""
import base64, json, socket, struct, threading, time


class Refused(Exception):
    def __init__(self, error):
        super().__init__(error.get("message"))
        self.kind = (error.get("data") or {}).get("kind")


class Client:
    def __init__(self, path):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.connect(path)
        self.file = self.sock.makefile("rb")
        self.sock.sendall(b'{"jsonrpc":"2.0","id":0,"method":"hello","params":{"generation":1,"framed":true}}\n')
        self.hello = json.loads(self.file.readline())["result"]
        self.next, self.answers, self.frames, self.changed = 1, {}, [], threading.Condition()
        threading.Thread(target=self.listen, daemon=True).start()

    def listen(self):
        while head := self.file.read(9):
            channel, kind, size = struct.unpack("<IBI", head)
            data = self.file.read(size)
            with self.changed:
                if channel == 0:
                    answer = json.loads(data)
                    self.answers[answer.get("id")] = answer
                else:
                    self.frames.append((time.monotonic(), channel, kind, data))
                self.changed.notify_all()
            if channel and kind == 0:
                self.send(channel, 1, struct.pack("<I", size))

    def send(self, channel, kind, data):
        self.sock.sendall(struct.pack("<IBI", channel, kind, len(data)) + data)

    def ask(self, method, **params):
        """Sends a request and returns its number."""
        with self.changed:
            n, self.next = self.next, self.next + 1
        self.send(0, 0, json.dumps({"jsonrpc": "2.0", "id": n, "method": method, "params": params}).encode())
        return n

    def answer(self, n, seconds=20):
        with self.changed:
            if not self.changed.wait_for(lambda: n in self.answers, seconds):
                raise TimeoutError(f"no answer in {seconds} s")
            answer = self.answers.pop(n)
        if "error" in answer:
            raise Refused(answer["error"])
        return answer["result"]

    def call(self, method, seconds=20, **params):
        return self.answer(self.ask(method, **params), seconds)

    def exec(self, line, **params):
        return base64.b64decode(self.call("machine.exec", line=line, **params)["stdout"]).decode()

    def layout(self, **on):
        """The shared layout and its version."""
        got = self.call("doc.get", name="herdr-app", **on)
        return got["value"], got["version"]

    def change(self, edit, **on):
        """Changes the layout the way a good client does: again on the new one when somebody was faster."""
        while True:
            value, version = self.layout(**on)
            value = value or {"spaces": []}
            if edit(value) is False:
                return version
            try:
                return self.call("doc.set", name="herdr-app", value=value, version=version, **on)["version"]
            except Refused as e:
                if e.kind != "conflict":
                    raise

    def close(self):
        self.sock.close()
