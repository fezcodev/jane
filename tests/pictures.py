"""Images in a terminal: making them, and reading the pixels that a terminal shows."""
import base64, ctypes as C, struct, zlib
from screen import CELL_H, CELL_W, Screen, lib, sized

lib.ghostty_render_state_image_iterator_next.restype = C.c_bool
lib.ghostty_kitty_graphics_image.restype = C.c_void_p
lib.ghostty_alloc.restype = C.c_void_p
lib.ghostty_alloc.argtypes = [C.c_void_p, C.c_size_t]
P = C.c_void_p


class Decoded(C.Structure):
    _fields_ = [("w", C.c_uint32), ("h", C.c_uint32), ("at", C.c_void_p), ("len", C.c_size_t)]


class Borrowed(C.Structure):
    _fields_ = [("at", C.c_void_p), ("len", C.c_size_t)]


class Picture:
    """`w` by `h` pixels, each a tuple of 4 numbers."""

    def __init__(self, w, h, pixel):
        self.w, self.h = w, h
        self.data = b"".join(bytes(pixel(x, y)) for y in range(h) for x in range(w))

    def png(self):
        def part(kind, body):
            return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
        rows = b"".join(b"\0" + self.data[y * self.w * 4:(y + 1) * self.w * 4] for y in range(self.h))
        head = struct.pack(">IIBBBBB", self.w, self.h, 8, 6, 0, 0, 0)
        return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", head) + part(b"IDAT", zlib.compress(rows)) + part(b"IEND", b"")

    def command(self, keys="a=T", how="png"):
        """What a program prints to show it: as a `png`, `raw`, or as a `zlib` stream, in pieces like pi's."""
        size = f",s={self.w},v={self.h}"
        control, data = {"png": ("f=100", self.png()), "raw": ("f=32" + size, self.data), "zlib": ("f=32,o=z" + size, zlib.compress(self.data))}[how]
        text = base64.b64encode(data).decode()
        pieces = [text[i:i + 4096] for i in range(0, len(text), 4096)]
        out = ""
        for i, piece in enumerate(pieces):
            more = f"m={int(i + 1 < len(pieces))}"
            out += f"\x1b_G{keys + ',' + control + ',q=2,' if i == 0 else ''}{more};{piece}\x1b\\"
        return out


def noise(w, h, seed=1):
    """No two places alike, so that a shift by a pixel shows."""
    return Picture(w, h, lambda x, y: ((x * 7 + seed * 31) % 256, (y * 5 + x // 50) % 256, (x * y + seed) % 256, 255))


def decode(_user, allocator, data, size, out):
    """Reads what `Picture.png` makes."""
    data, at, packed = C.string_at(data, size), 8, b""
    w, h = struct.unpack(">II", data[16:24])
    while at < len(data):
        n = struct.unpack(">I", data[at:at + 4])[0]
        if data[at + 4:at + 8] == b"IDAT":
            packed += data[at + 8:at + 8 + n]
        at += n + 12
    rows = zlib.decompress(packed)
    pixels = b"".join(rows[y * (w * 4 + 1) + 1:(y + 1) * (w * 4 + 1)] for y in range(h))
    out[0] = Decoded(w, h, lib.ghostty_alloc(allocator, len(pixels)), len(pixels))
    C.memmove(out[0].at, pixels, len(pixels))
    return True


decoder = C.CFUNCTYPE(C.c_bool, P, P, P, C.c_size_t, C.POINTER(Decoded))(decode)
assert lib.ghostty_sys_set(C.c_int(2), decoder) == 0


def shown(term, cols, rows, state=None):
    """The pixels of all images on the screen of a terminal: rows of `None` or (r, g, b, a)."""
    it, own = P(), state is None
    if own:
        state = P()
        lib.ghostty_render_state_new(None, C.byref(state))
    lib.ghostty_render_state_image_iterator_new(None, C.byref(it))
    lib.ghostty_render_state_update(state, term)
    lib.ghostty_render_state_get(state, C.c_int(22), C.byref(it))
    canvas = [[None] * (cols * CELL_W) for _ in range(rows * CELL_H)]
    found = []
    while lib.ghostty_render_state_image_iterator_next(it):
        def get(key, kind=C.c_uint32):
            out = kind()
            assert lib.ghostty_render_state_image_get(it, C.c_int(key), C.byref(out)) == 0
            return out.value
        found.append([get(5, C.c_int32), get(2), get(6, C.c_int32), get(7, C.c_int32)] + [get(k) for k in range(10, 18)])
    images, held = P(), {}
    lib.ghostty_terminal_get(term, C.c_int(30), C.byref(images))
    for z, image, col, row, left, top, w, h, sx, sy, sw, sh in sorted(found):
        if image not in held:
            handle = P(lib.ghostty_kitty_graphics_image(images, C.c_uint32(image)))
            size, kind, pixels = C.c_uint32(), C.c_int(), Borrowed()
            for key, out in ((3, size), (5, kind), (7, pixels)):
                assert lib.ghostty_kitty_graphics_image_get(handle, C.c_int(key), C.byref(out)) == 0
            held[image] = size.value, {0: 3, 1: 4}[kind.value], C.string_at(pixels.at, pixels.len)
        wide, deep, data = held[image]
        x0, y0 = col * CELL_W + left, row * CELL_H + top
        for y in range(max(y0, 0), min(y0 + h, len(canvas))):
            line = (sy + (2 * (y - y0) + 1) * sh // (2 * h)) * wide
            for x in range(max(x0, 0), min(x0 + w, len(canvas[0]))):
                at = (line + sx + (2 * (x - x0) + 1) * sw // (2 * w)) * deep
                canvas[y][x] = tuple(data[at:at + deep]) + (255,) * (4 - deep)
    lib.ghostty_render_state_image_iterator_free(it)
    if own:
        lib.ghostty_render_state_free(state)
    return canvas


def alone(text, cols, rows):
    """The pixels that a terminal of this size shows after `text`, with no jane around it."""
    term = sized(cols, rows)
    data = text.encode() if isinstance(text, str) else text
    lib.ghostty_terminal_vt_write(term, data, C.c_size_t(len(data)))
    out = shown(term, cols, rows)
    lib.ghostty_terminal_free(term)
    return out


def part(canvas, x, y, w, h):
    """The pixels in some cells."""
    return [line[x * CELL_W:(x + w) * CELL_W] for line in canvas[y * CELL_H:(y + h) * CELL_H]]


def beside(p, q):
    """Whether two pixels of a `noise` are the same one or touch. A cut within a scaled pixel cannot be nearer."""
    def off(i):
        return min((p[i] - q[i]) % 256, (q[i] - p[i]) % 256)
    return p is not None and q is not None and off(0) in (0, 7) and off(1) in (0, 1, 4, 5, 6) and p[3] == q[3]


def differs(got, want, covered=(), scaled=False):
    """Where the pixels differ first, in words, or nothing. Cells of `covered`, as (x, y, w, h), must show no image."""
    for y, (a, b) in enumerate(zip(got, want, strict=True)):
        if a == b and not covered:
            continue
        for x, (p, q) in enumerate(zip(a, b, strict=True)):
            cx, cy = x // CELL_W, y // CELL_H
            if any(c[0] <= cx < c[0] + c[2] and c[1] <= cy < c[1] + c[3] for c in covered):
                q = None
            if p != q and not (scaled and beside(p, q)):
                return f"pixel {x}, {y} in cell {cx}, {cy} is {p}, not {q}"
    return ""


def host(app):
    # A second state would take away what this one still has to learn: the terminal tells its changes once.
    return shown(app.term, app.cols, app.rows, app.state)


__all__ = ["Picture", "Screen", "alone", "differs", "host", "noise", "part", "shown"]
