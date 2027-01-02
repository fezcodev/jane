"""A program in a pty, and its screen as Ghostty's library reads it."""
import ctypes as C, fcntl, os, pty, select, signal, struct, sys, termios, time


class Color(C.Structure):
    _fields_ = [("tag", C.c_uint8), ("r", C.c_uint8), ("g", C.c_uint8), ("b", C.c_uint8)]


class Style(C.Structure):
    _fields_ = [("fg", Color), ("bg", Color), ("line", Color), ("flags", C.c_uint16), ("reserved", C.c_uint16)]

    BOLD, ITALIC, FAINT, BLINK, INVERSE, INVISIBLE, STRIKE, OVERLINE, UNDERLINE = 1, 2, 4, 8, 16, 32, 64, 128, 0x700

    def has(self, flag):
        return self.flags & flag != 0


class Buffer(C.Structure):
    _fields_ = [("ptr", C.c_char_p), ("cap", C.c_size_t), ("len", C.c_size_t)]


def library():
    tools = os.environ["JANE_TOOLS"]
    version = os.environ["GHOSTTY_VT_VERSION"]
    lib = C.CDLL(f"{tools}/ghostty-vt-{version}/lib/libghostty-vt.{'dylib' if sys.platform == 'darwin' else 'so'}")
    lib.ghostty_render_state_row_iterator_next.restype = C.c_bool
    lib.ghostty_render_state_row_cells_next.restype = C.c_bool
    return lib


lib = library()
P = C.c_void_p
WRITE = C.CFUNCTYPE(None, P, P, C.POINTER(C.c_uint8), C.c_size_t)
CELL_W, CELL_H = 10, 20
IMAGE_BYTES = 320_000_000


def sized(cols, rows, images=True):
    """A terminal that keeps as many images as Ghostty does, or that knows nothing of images."""
    term, most = P(), C.c_uint64(IMAGE_BYTES if images else 0)
    assert lib.ghostty_terminal_new(None, C.byref(term), C.c_uint16(cols), C.c_uint16(rows)) == 0
    assert lib.ghostty_terminal_set(term, C.c_int(16), C.byref(most)) == 0
    lib.ghostty_terminal_resize(term, C.c_uint16(cols), C.c_uint16(rows), C.c_uint32(CELL_W), C.c_uint32(CELL_H))
    return term


class Screen:
    """Runs `argv` in a terminal of `cols` by `rows`, which calls itself `name`."""

    def __init__(self, argv, cols=120, rows=36, env=None, name=None, images=True):
        self.cols, self.rows = cols, rows
        self.term, self.state, self.row_it, self.cell_it = sized(cols, rows, images), P(), P(), P()
        assert lib.ghostty_render_state_new(None, C.byref(self.state)) == 0
        assert lib.ghostty_render_state_row_iterator_new(None, C.byref(self.row_it)) == 0
        assert lib.ghostty_render_state_row_cells_new(None, C.byref(self.cell_it)) == 0
        self.name = name
        self.on_reply = WRITE(lambda _t, _u, data, n: self.reply(bytes(data[:n])))
        assert lib.ghostty_terminal_set(self.term, C.c_int(2), self.on_reply) == 0
        self.slow = False
        self.raw, self.bytes, self.pixels, self.ended, self.status = b"", 0, False, False, None
        ready, go = os.pipe()
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            os.read(ready, 1)
            try:
                os.execvpe(argv[0], argv, os.environ if env is None else env)
            finally:
                os._exit(127)
        self.winsize()
        os.set_blocking(self.fd, False)
        self.started = time.perf_counter()
        os.write(go, b"x")
        os.close(go)
        os.close(ready)

    def reply(self, data):
        if self.name and data.startswith(b"\x1bP>|"):
            data = b"\x1bP>|" + self.name.encode() + b"\x1b\\"
        self.send(data)

    def winsize(self, scale=1):
        """Tells the program the size, with cells `scale` times as large as they are here."""
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", self.rows, self.cols, self.cols * CELL_W * scale, self.rows * CELL_H * scale))

    def resize(self, cols, rows):
        self.cols, self.rows = cols, rows
        lib.ghostty_terminal_resize(self.term, C.c_uint16(cols), C.c_uint16(rows), C.c_uint32(CELL_W), C.c_uint32(CELL_H))
        self.winsize()

    def feed(self, data):
        self.bytes += len(data)
        self.raw = (self.raw + data)[-400000:]
        for mode in (b"\x1b[?1016h", b"\x1b[?1016l"):
            if mode in data:
                self.pixels = mode.endswith(b"h")
        lib.ghostty_terminal_vt_write(self.term, data, C.c_size_t(len(data)))

    def pump(self, seconds=0.3, until=None):
        """Reads output for `seconds`, or until `until()` holds. False means that it never did, or that the program ended.
        It asks only between two frames: macOS hands out a large one in pieces."""
        end = time.monotonic() + seconds
        while True:
            if until and self.whole() and until():
                return True
            left = end - time.monotonic()
            if left <= 0 or self.ended:
                return until is None and not self.ended
            if select.select([self.fd], [], [], min(left, 0.05))[0]:
                self.take()

    def whole(self):
        """Whether the last frame is there to its end."""
        return self.raw.rfind(b"\x1b[?2026h") <= self.raw.rfind(b"\x1b[?2026l")

    def take(self):
        """Reads the output that is there."""
        if self.slow:
            time.sleep(0.0001)
        try:
            data = os.read(self.fd, 1024 if self.slow else 1 << 16)
        except BlockingIOError:
            return
        except OSError:
            data = b""
        if data:
            self.feed(data)
        else:
            self.ended = True

    def step(self, seconds=0.5):
        """Reads the next frame, if one comes in time: all that the program writes in one go."""
        before = self.bytes
        self.pump(seconds, lambda: self.bytes > before)

    def send(self, data):
        data = data.encode() if isinstance(data, str) else data
        while data and not self.ended:
            try:
                data = data[os.write(self.fd, data):]
            except BlockingIOError:
                # macOS takes 1 kB at a time, so a long text goes on as soon as there is room.
                if select.select([self.fd], [self.fd], [], 0.05)[0]:
                    self.take()
            except OSError:
                self.ended = True

    def fill(self):
        """Prints dots until the terminal's buffer is full. It stays full until the next `pump`, as when a terminal
        stands still for a moment."""
        libc = C.CDLL(None)
        libc.ptsname.restype = C.c_char_p
        tty = os.open(libc.ptsname(self.fd), os.O_RDWR | os.O_NONBLOCK | os.O_NOCTTY)
        was = termios.tcgetattr(tty)
        # Linux keeps some room back from a terminal that is not in raw mode.
        termios.tcsetattr(tty, termios.TCSANOW, [was[0], was[1] & ~termios.OPOST, *was[2:]])
        for size in (100, 1) * 20:
            try:
                while True:
                    os.write(tty, b"." * size)
            except BlockingIOError:
                time.sleep(0.002)
        termios.tcsetattr(tty, termios.TCSANOW, was)
        os.close(tty)

    def mouse(self, button, x, y, up=False):
        if self.pixels:
            x, y = x * CELL_W + CELL_W // 2, y * CELL_H + CELL_H // 2
        self.send(f"\x1b[<{button};{x + 1};{y + 1}{'m' if up else 'M'}")

    def get(self, key, kind):
        out = kind()
        lib.ghostty_render_state_get(self.state, C.c_int(key), C.byref(out))
        return out.value

    def look(self):
        """A new render state each time: one that is updated can keep old rows when the scrollback is erased."""
        lib.ghostty_render_state_free(self.state)
        self.state = P()
        assert lib.ghostty_render_state_new(None, C.byref(self.state)) == 0
        lib.ghostty_render_state_update(self.state, self.term)

    def cells(self):
        """The rows, each a list of (text, style, background)."""
        self.look()
        lib.ghostty_render_state_get(self.state, C.c_int(4), C.byref(self.row_it))
        rows, room = [], C.create_string_buffer(1024)
        while lib.ghostty_render_state_row_iterator_next(self.row_it):
            lib.ghostty_render_state_row_get(self.row_it, C.c_int(3), C.byref(self.cell_it))
            row = []
            while lib.ghostty_render_state_row_cells_next(self.cell_it):
                text = Buffer(C.cast(room, C.c_char_p), 1024, 0)
                lib.ghostty_render_state_row_cells_get(self.cell_it, C.c_int(9), C.byref(text))
                style = Style()
                lib.ghostty_render_state_row_cells_get(self.cell_it, C.c_int(2), C.byref(style))
                bg = (C.c_uint8 * 3)()
                has = lib.ghostty_render_state_row_cells_get(self.cell_it, C.c_int(5), bg) == 0
                row.append((room.raw[:text.len].decode(), style, tuple(bg) if has else None))
            rows.append(row)
        return rows

    def lines(self):
        return ["".join(c[0] or " " for c in row).rstrip() for row in self.cells()]

    def text(self):
        return "\n".join(self.lines())

    def cursor(self):
        self.look()
        if not (self.get(11, C.c_bool) and self.get(14, C.c_bool)):
            return None
        return self.get(15, C.c_uint16), self.get(16, C.c_uint16)

    def close(self):
        """Ends the program if it still runs. Returns its exit code, or minus the signal that ended it."""
        if self.status is not None:
            return self.status
        if not self.ended:
            try:
                os.kill(self.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            self.pump(0.3)
        os.close(self.fd)
        for _ in range(150):
            pid, status = os.waitpid(self.pid, os.WNOHANG)
            if pid:
                break
            time.sleep(0.02)
        else:
            os.kill(self.pid, signal.SIGKILL)
            _, status = os.waitpid(self.pid, 0)
        self.status = os.waitstatus_to_exitcode(status)
        lib.ghostty_render_state_row_cells_free(self.cell_it)
        lib.ghostty_render_state_row_iterator_free(self.row_it)
        lib.ghostty_render_state_free(self.state)
        lib.ghostty_terminal_free(self.term)
        return self.status
