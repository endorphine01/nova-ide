"""Basic 2D software render library for Nova (headless, no dependencies).

Draw shapes into an RGBA pixel canvas and save it as a PNG file.
Coordinates use pixels, origin at the top-left, y grows down.
"""
import math, os, struct, zlib

NAMED_COLORS = {
    "black": (0, 0, 0, 255), "white": (255, 255, 255, 255),
    "red": (255, 0, 0, 255), "green": (0, 128, 0, 255), "lime": (0, 255, 0, 255),
    "blue": (0, 0, 255, 255), "yellow": (255, 255, 0, 255),
    "cyan": (0, 255, 255, 255), "aqua": (0, 255, 255, 255),
    "magenta": (255, 0, 255, 255), "fuchsia": (255, 0, 255, 255),
    "gray": (128, 128, 128, 255), "grey": (128, 128, 128, 255),
    "silver": (192, 192, 192, 255), "maroon": (128, 0, 0, 255),
    "olive": (128, 128, 0, 255), "navy": (0, 0, 128, 255),
    "purple": (128, 0, 128, 255), "teal": (0, 128, 128, 255),
    "orange": (255, 165, 0, 255), "pink": (255, 192, 203, 255),
    "brown": (165, 42, 42, 255), "gold": (255, 215, 0, 255),
    "violet": (238, 130, 238, 255), "indigo": (75, 0, 130, 255),
    "transparent": (0, 0, 0, 0), "none": (0, 0, 0, 0),
}


def _clamp_byte(v):
    v = int(round(float(v)))
    return 0 if v < 0 else 255 if v > 255 else v


def parse_color(v):
    """Parse a color -> (r,g,b,a) bytes 0..255.

    Accepts: named color ("red"), "#rgb", "#rgba", "#rrggbb", "#rrggbbaa",
    bare hex ("rrggbb", "0xrrggbb"), "rgb(r,g,b)", "rgba(r,g,b,a)",
    int 0xRRGGBB / 0xRRGGBBAA, or [r,g,b]/[r,g,b,a]
    (floats 0..1 when all values <= 1, otherwise bytes 0..255).
    """
    if isinstance(v, str):
        s = v.strip().lower()
        if s in NAMED_COLORS:
            return NAMED_COLORS[s]
        h = None
        if s.startswith("#"):
            h = s[1:]
        elif s.startswith("0x"):
            h = s[2:]
        elif len(s) in (3, 4, 6, 8) and all(c in "0123456789abcdef" for c in s):
            h = s
        if h is not None:
            if len(h) == 3:
                h = "".join(c * 2 for c in h) + "ff"
            elif len(h) == 4:
                h = "".join(c * 2 for c in h)
            elif len(h) == 6:
                h = h + "ff"
            if len(h) != 8 or not all(c in "0123456789abcdef" for c in h):
                raise ValueError("bad hex color: " + v)
            return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4, 6))
        if s.startswith("rgb"):
            inner = s[s.find("(") + 1:s.rfind(")")]
            parts = [p.strip() for p in inner.replace("/", ",").split(",") if p.strip()]
            if len(parts) not in (3, 4):
                raise ValueError("bad rgb color: " + v)
            vals = []
            for p in parts:
                if p.endswith("%"):
                    vals.append(_clamp_byte(float(p[:-1]) * 2.55))
                else:
                    vals.append(_clamp_byte(float(p)))
            if len(vals) == 3:
                vals.append(255)
            return tuple(vals)
        raise ValueError("unknown color: " + v)
    if isinstance(v, bool):
        raise ValueError("bad color: " + str(v))
    if isinstance(v, int):
        if v < 0 or v <= 0xFFFFFF:
            return ((v >> 16) & 255, (v >> 8) & 255, v & 255, 255)
        if v <= 0xFFFFFFFF:
            return ((v >> 24) & 255, (v >> 16) & 255, (v >> 8) & 255, v & 255)
        raise ValueError("bad color: " + str(v))
    if isinstance(v, (list, tuple)):
        if len(v) not in (3, 4):
            raise ValueError("color list needs 3 or 4 values")
        nums = [float(x) for x in v]
        if max(nums[:3]) <= 1.0 and min(nums) >= 0.0:
            rgb = [_clamp_byte(x * 255.0) for x in nums[:3]]
            a = _clamp_byte((nums[3] if len(nums) == 4 else 1.0) * 255.0)
        else:
            rgb = [_clamp_byte(x) for x in nums[:3]]
            a = _clamp_byte(nums[3] if len(nums) == 4 else 255)
        return (rgb[0], rgb[1], rgb[2], a)
    raise ValueError("bad color: " + str(v))


def parse_points(points):
    if isinstance(points, (list, tuple)):
        if not points:
            return []
        if isinstance(points[0], (list, tuple)):
            out = []
            for p in points:
                if len(p) < 2:
                    raise ValueError("each point needs x and y")
                out.append((float(p[0]), float(p[1])))
            return out
        if len(points) % 2 != 0:
            raise ValueError("points need an even number of coordinates (x1,y1,x2,y2,...)")
        return [(float(points[i]), float(points[i + 1])) for i in range(0, len(points), 2)]
    raise ValueError("points must be a list")


class RenderHandle:
    """Marker object for the global Render library object."""
    pass


class NovaCanvas:
    def __init__(self, w, h):
        self.w = max(1, int(w))
        self.h = max(1, int(h))
        self.buf = bytearray(self.w * self.h * 4)
        self.auto_created = False
        self.window_resizable = False

    def __repr__(self):
        return f"<canvas {self.w}x{self.h}>"
    __str__ = __repr__

    def crop_to_content(self):
        """Trim transparent borders; keeps the drawn pixels at exact size."""
        x0 = self.w; y0 = self.h; x1 = -1; y1 = -1
        buf = self.buf; w = self.w
        for y in range(self.h):
            row = y * w * 4
            for x in range(self.w):
                if buf[row + x * 4 + 3] > 0:
                    if x < x0: x0 = x
                    if x > x1: x1 = x
                    if y < y0: y0 = y
                    if y > y1: y1 = y
        if x1 < 0:
            return self
        nw = x1 - x0 + 1; nh = y1 - y0 + 1
        if nw == self.w and nh == self.h:
            return self
        new = bytearray(nw * nh * 4)
        for y in range(nh):
            src = ((y0 + y) * self.w + x0) * 4
            dst = y * nw * 4
            new[dst:dst + nw * 4] = buf[src:src + nw * 4]
        self.buf = new; self.w = nw; self.h = nh
        return self

    def _blend(self, x, y, r, g, b, a):
        if x < 0 or y < 0 or x >= self.w or y >= self.h or a <= 0:
            return
        i = (y * self.w + x) * 4
        buf = self.buf
        if a >= 255:
            buf[i] = r; buf[i + 1] = g; buf[i + 2] = b; buf[i + 3] = 255
            return
        da = buf[i + 3]
        if da == 0:
            buf[i] = r; buf[i + 1] = g; buf[i + 2] = b; buf[i + 3] = a
            return
        sa = a / 255.0
        daf = da / 255.0
        oa = sa + daf * (1.0 - sa)
        if oa <= 0:
            return
        buf[i] = _clamp_byte((r * sa + buf[i] * daf * (1.0 - sa)) / oa)
        buf[i + 1] = _clamp_byte((g * sa + buf[i + 1] * daf * (1.0 - sa)) / oa)
        buf[i + 2] = _clamp_byte((b * sa + buf[i + 2] * daf * (1.0 - sa)) / oa)
        buf[i + 3] = _clamp_byte(oa * 255.0)

    def _blend_cov(self, x, y, r, g, b, a, cov):
        if cov <= 0:
            return
        if cov > 1.0:
            cov = 1.0
        aa = a if cov >= 1.0 else int(a * cov + 0.5)
        self._blend(x, y, r, g, b, aa)

    # ---- basic pixels ----
    def clear(self, color="#000000"):
        r, g, b, a = parse_color(color)
        if a >= 255:
            self.buf[:] = bytes((r, g, b, 255)) * (self.w * self.h)
        else:
            row = bytes((r, g, b, a)) * self.w
            self.buf[:] = row * self.h
        if a == 0:
            self.buf[:] = bytes(self.w * self.h * 4)
        return self

    def pixel(self, x, y, color="white"):
        r, g, b, a = parse_color(color)
        self._blend(int(math.floor(x)), int(math.floor(y)), r, g, b, a)
        return self

    def get_pixel(self, x, y):
        x = int(x); y = int(y)
        if x < 0 or y < 0 or x >= self.w or y >= self.h:
            return [0.0, 0.0, 0.0, 0.0]
        i = (y * self.w + x) * 4
        return [self.buf[i] / 255.0, self.buf[i + 1] / 255.0, self.buf[i + 2] / 255.0, self.buf[i + 3] / 255.0]

    # ---- shapes ----
    def rect(self, x, y, w, h, color="white", resizable=None):
        if resizable is not None:
            self.window_resizable = bool(resizable)
        r, g, b, a = parse_color(color)
        x = float(x); y = float(y); w = float(w); h = float(h)
        if w < 0:
            x += w; w = -w
        if h < 0:
            y += h; h = -h
        if w == 0 or h == 0:
            return self
        x0 = max(0, int(math.floor(x))); x1 = min(self.w, int(math.ceil(x + w)))
        y0 = max(0, int(math.floor(y))); y1 = min(self.h, int(math.ceil(y + h)))
        for py in range(y0, y1):
            cy = min(py + 1.0, y + h) - max(float(py), y)
            if cy <= 0:
                continue
            for px in range(x0, x1):
                cx = min(px + 1.0, x + w) - max(float(px), x)
                if cx <= 0:
                    continue
                self._blend_cov(px, py, r, g, b, a, cx * cy)
        return self

    def roundRect(self, x, y, w, h, radius, color="white"):
        x = float(x); y = float(y); w = float(w); h = float(h)
        if w < 0:
            x += w; w = -w
        if h < 0:
            y += h; h = -h
        if w == 0 or h == 0:
            return self
        rad = max(0.0, min(float(radius), w / 2.0, h / 2.0))
        if rad <= 0.0:
            return self.rect(x, y, w, h, color)
        r, g, b, a = parse_color(color)
        cx = x + w / 2.0; cy = y + h / 2.0
        hw = w / 2.0; hh = h / 2.0
        x0 = max(0, int(math.floor(x - 2))); x1 = min(self.w, int(math.ceil(x + w + 2)))
        y0 = max(0, int(math.floor(y - 2))); y1 = min(self.h, int(math.ceil(y + h + 2)))
        for py in range(y0, y1):
            dy = abs((py + 0.5) - cy) - (hh - rad)
            qy = dy if dy > 0 else 0.0
            for px in range(x0, x1):
                dx = abs((px + 0.5) - cx) - (hw - rad)
                qx = dx if dx > 0 else 0.0
                d = math.hypot(qx, qy) + min(max(dx, dy), 0.0) - rad
                self._blend_cov(px, py, r, g, b, a, 0.5 - d)
        return self

    roundedRect = roundRect

    def circle(self, cx, cy, r, color="white"):
        cx = float(cx); cy = float(cy); r = float(r)
        if r <= 0:
            return self
        cr, cg, cb, ca = parse_color(color)
        x0 = max(0, int(math.floor(cx - r - 2))); x1 = min(self.w, int(math.ceil(cx + r + 2)))
        y0 = max(0, int(math.floor(cy - r - 2))); y1 = min(self.h, int(math.ceil(cy + r + 2)))
        for py in range(y0, y1):
            dy = (py + 0.5) - cy
            for px in range(x0, x1):
                dx = (px + 0.5) - cx
                d = math.hypot(dx, dy) - r
                self._blend_cov(px, py, cr, cg, cb, ca, 0.5 - d)
        return self

    def ellipse(self, cx, cy, rx, ry, color="white"):
        cx = float(cx); cy = float(cy); rx = float(rx); ry = float(ry)
        if rx <= 0 or ry <= 0:
            raise ValueError("ellipse radii must be positive")
        cr, cg, cb, ca = parse_color(color)
        k = min(rx, ry)
        x0 = max(0, int(math.floor(cx - rx - 2))); x1 = min(self.w, int(math.ceil(cx + rx + 2)))
        y0 = max(0, int(math.floor(cy - ry - 2))); y1 = min(self.h, int(math.ceil(cy + ry + 2)))
        for py in range(y0, y1):
            ny = ((py + 0.5) - cy) / ry
            for px in range(x0, x1):
                nx = ((px + 0.5) - cx) / rx
                d = (math.hypot(nx, ny) - 1.0) * k
                self._blend_cov(px, py, cr, cg, cb, ca, 0.5 - d)
        return self

    def ring(self, cx, cy, rOuter, rInner, color="white"):
        cx = float(cx); cy = float(cy)
        rOuter = float(rOuter); rInner = float(rInner)
        if rInner > rOuter:
            rInner, rOuter = rOuter, rInner
        if rOuter <= 0:
            return self
        cr, cg, cb, ca = parse_color(color)
        mid = (rOuter + rInner) / 2.0
        half = (rOuter - rInner) / 2.0
        x0 = max(0, int(math.floor(cx - rOuter - 2))); x1 = min(self.w, int(math.ceil(cx + rOuter + 2)))
        y0 = max(0, int(math.floor(cy - rOuter - 2))); y1 = min(self.h, int(math.ceil(cy + rOuter + 2)))
        for py in range(y0, y1):
            dy = (py + 0.5) - cy
            for px in range(x0, x1):
                dx = (px + 0.5) - cx
                d = abs(math.hypot(dx, dy) - mid) - half
                self._blend_cov(px, py, cr, cg, cb, ca, 0.5 - d)
        return self

    def line(self, x1, y1, x2, y2, color="white", thickness=1):
        x1 = float(x1); y1 = float(y1); x2 = float(x2); y2 = float(y2)
        t = float(thickness)
        if t <= 0:
            return self
        cr, cg, cb, ca = parse_color(color)
        half = t / 2.0
        margin = half + 2.0
        x0 = max(0, int(math.floor(min(x1, x2) - margin)))
        x1b = min(self.w, int(math.ceil(max(x1, x2) + margin)))
        y0 = max(0, int(math.floor(min(y1, y2) - margin)))
        y1b = min(self.h, int(math.ceil(max(y1, y2) + margin)))
        dx = x2 - x1; dy = y2 - y1
        seg2 = dx * dx + dy * dy
        for py in range(y0, y1b):
            pyc = py + 0.5
            for px in range(x0, x1b):
                pxc = px + 0.5
                if seg2 <= 1e-12:
                    d = math.hypot(pxc - x1, pyc - y1)
                else:
                    u = ((pxc - x1) * dx + (pyc - y1) * dy) / seg2
                    if u < 0.0:
                        u = 0.0
                    elif u > 1.0:
                        u = 1.0
                    d = math.hypot(pxc - (x1 + u * dx), pyc - (y1 + u * dy))
                self._blend_cov(px, py, cr, cg, cb, ca, half - d + 0.5)
        return self

    def polyline(self, points, color="white", thickness=1):
        pts = parse_points(points)
        if not pts:
            return self
        if len(pts) == 1:
            return self.circle(pts[0][0], pts[0][1], float(thickness) / 2.0, color)
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], color, thickness)
        return self

    def _fill_polygon(self, pts, r, g, b, a):
        if len(pts) < 3:
            return self
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        x0 = max(0, int(math.floor(min(xs)))); x1 = min(self.w, int(math.ceil(max(xs))))
        y0 = max(0, int(math.floor(min(ys)))); y1 = min(self.h, int(math.ceil(max(ys))))
        n = len(pts)
        samples = ((0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75))
        for py in range(y0, y1):
            for px in range(x0, x1):
                hits = 0
                for ox, oy in samples:
                    qx = px + ox; qy = py + oy
                    inside = False
                    j = n - 1
                    for i in range(n):
                        xi, yi = pts[i]; xj, yj = pts[j]
                        if (yi > qy) != (yj > qy):
                            if qx < (xj - xi) * (qy - yi) / (yj - yi) + xi:
                                inside = not inside
                        j = i
                    if inside:
                        hits += 1
                if hits:
                    self._blend_cov(px, py, r, g, b, a, hits / 4.0)
        return self

    def polygon(self, points, color="white"):
        r, g, b, a = parse_color(color)
        pts = parse_points(points)
        return self._fill_polygon(pts, r, g, b, a)

    def triangle(self, x1, y1, x2, y2, x3, y3, color="white"):
        r, g, b, a = parse_color(color)
        return self._fill_polygon([(float(x1), float(y1)), (float(x2), float(y2)), (float(x3), float(y3))], r, g, b, a)

    def arc(self, cx, cy, r, startDeg, endDeg, color="white", thickness=1):
        cx = float(cx); cy = float(cy); r = float(r)
        start = float(startDeg); end = float(endDeg)
        if r <= 0:
            return self
        span = end - start
        if span == 0:
            return self
        if abs(span) >= 360:
            span = 360.0 if span > 0 else -360.0
        steps = max(8, int(abs(span) / 3.0))
        pts = []
        for i in range(steps + 1):
            ang = math.radians(start + span * i / steps)
            pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
        return self.polyline(pts, color, thickness)

    def linearGradient(self, x, y, w, h, color1, color2, vertical=False):
        c1 = parse_color(color1); c2 = parse_color(color2)
        x = float(x); y = float(y); w = float(w); h = float(h)
        if w < 0:
            x += w; w = -w
        if h < 0:
            y += h; h = -h
        if w == 0 or h == 0:
            return self
        x0 = max(0, int(math.floor(x))); x1 = min(self.w, int(math.ceil(x + w)))
        y0 = max(0, int(math.floor(y))); y1 = min(self.h, int(math.ceil(y + h)))
        for py in range(y0, y1):
            cy = max(0.0, min(py + 1.0, y + h) - max(float(py), y))
            if cy <= 0:
                continue
            for px in range(x0, x1):
                cx = max(0.0, min(px + 1.0, x + w) - max(float(px), x))
                if cx <= 0:
                    continue
                if vertical:
                    t = ((py + 0.5) - y) / h
                else:
                    t = ((px + 0.5) - x) / w
                t = 0.0 if t < 0 else 1.0 if t > 1 else t
                r = int(c1[0] + (c2[0] - c1[0]) * t + 0.5)
                g = int(c1[1] + (c2[1] - c1[1]) * t + 0.5)
                b = int(c1[2] + (c2[2] - c1[2]) * t + 0.5)
                a = int(c1[3] + (c2[3] - c1[3]) * t + 0.5)
                self._blend_cov(px, py, r, g, b, a, cx * cy)
        return self

    def radialGradient(self, cx, cy, r, innerColor, outerColor):
        cx = float(cx); cy = float(cy); r = float(r)
        if r <= 0:
            raise ValueError("radial gradient radius must be positive")
        c1 = parse_color(innerColor); c2 = parse_color(outerColor)
        x0 = max(0, int(math.floor(cx - r - 2))); x1 = min(self.w, int(math.ceil(cx + r + 2)))
        y0 = max(0, int(math.floor(cy - r - 2))); y1 = min(self.h, int(math.ceil(cy + r + 2)))
        for py in range(y0, y1):
            dy = (py + 0.5) - cy
            for px in range(x0, x1):
                dx = (px + 0.5) - cx
                dist = math.hypot(dx, dy)
                cov = 0.5 - (dist - r)
                if cov <= 0:
                    continue
                t = dist / r
                t = 0.0 if t < 0 else 1.0 if t > 1 else t
                cr = int(c1[0] + (c2[0] - c1[0]) * t + 0.5)
                cg = int(c1[1] + (c2[1] - c1[1]) * t + 0.5)
                cb = int(c1[2] + (c2[2] - c1[2]) * t + 0.5)
                ca = int(c1[3] + (c2[3] - c1[3]) * t + 0.5)
                self._blend_cov(px, py, cr, cg, cb, ca, cov)
        return self

    # ---- output ----
    def to_window(self, win):
        if win is None:
            raise ValueError("toWindow needs a Glfw window")
        fb = win.ensure_fb()
        for y in range(win.h):
            row = fb[y]
            for x in range(win.w):
                if x < self.w and y < self.h:
                    i = (y * self.w + x) * 4
                    row[x] = [self.buf[i] / 255.0, self.buf[i + 1] / 255.0, self.buf[i + 2] / 255.0, self.buf[i + 3] / 255.0]
                else:
                    row[x] = [0.0, 0.0, 0.0, 1.0]
        return win

    def to_png_bytes(self):
        raw = bytearray()
        stride = self.w * 4
        for y in range(self.h):
            raw.append(0)
            raw.extend(self.buf[y * stride:(y + 1) * stride])

        def chunk(tag, data):
            return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

        sig = b"\x89PNG\r\n\x1a\n"
        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 6, 0, 0, 0)
        return sig + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b"")

    def show(self):
        return self

    def save(self, path="render.png"):
        if getattr(self, "auto_created", False):
            self.crop_to_content()
        p = str(path)
        if not os.path.isabs(p):
            base = os.environ.get("NOVA_OUTPUT_DIR") or ""
            if base:
                p = os.path.join(base, p)
        p = os.path.abspath(p)
        d = os.path.dirname(p)
        if d:
            os.makedirs(d, exist_ok=True)
        with open(p, "wb") as f:
            f.write(self.to_png_bytes())
        return p

def show_window(canvas, wait=True, title=None):
    """Open a native Windows (Win32 GDI) window showing the canvas at 1:1 pixels.

    wait=True blocks until the window is closed. wait=False opens it in a
    background thread. Returns True when a window was created.
    """
    if os.name != "nt":
        return False
    if getattr(canvas, "_window_open", False):
        return False
    if getattr(canvas, "auto_created", False):
        try:
            canvas.crop_to_content()
        except Exception:
            pass
    import ctypes, threading
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32
    kernel32 = ctypes.windll.kernel32

    w, h = int(canvas.w), int(canvas.h)
    # composite RGBA over a dark background (GDI BITMAP is BGRA, alpha ignored)
    bg = (30, 31, 34)
    buf = canvas.buf
    bgra = bytearray(w * h * 4)
    for i in range(0, len(buf), 4):
        a = buf[i + 3]
        if a == 255:
            r, g, b = buf[i], buf[i + 1], buf[i + 2]
        elif a == 0:
            r, g, b = bg
        else:
            inv = 255 - a
            r = (buf[i] * a + bg[0] * inv) // 255
            g = (buf[i + 1] * a + bg[1] * inv) // 255
            b = (buf[i + 2] * a + bg[2] * inv) // 255
        bgra[i] = b; bgra[i + 1] = g; bgra[i + 2] = r; bgra[i + 3] = 0

    LRESULT = ctypes.c_ssize_t
    WPARAM = ctypes.c_size_t
    LPARAM = ctypes.c_ssize_t
    WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, WPARAM, LPARAM)

    class WNDCLASSW(ctypes.Structure):
        _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", ctypes.c_void_p),
                    ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                    ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HICON),
                    ("hCursor", wintypes.HANDLE), ("hbrBackground", wintypes.HBRUSH),
                    ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR)]

    class RECT(ctypes.Structure):
        _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                    ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

    class MINMAXINFO(ctypes.Structure):
        _fields_ = [("ptReserved", wintypes.POINT), ("ptMaxSize", wintypes.POINT),
                    ("ptMaxPosition", wintypes.POINT), ("ptMinTrackSize", wintypes.POINT),
                    ("ptMaxTrackSize", wintypes.POINT)]

    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [("biSize", wintypes.DWORD), ("biWidth", ctypes.c_long),
                    ("biHeight", ctypes.c_long), ("biPlanes", wintypes.WORD),
                    ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                    ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", ctypes.c_long),
                    ("biYPelsPerMeter", ctypes.c_long), ("biClrUsed", wintypes.DWORD),
                    ("biClrImportant", wintypes.DWORD)]

    class BITMAPINFO(ctypes.Structure):
        _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]

    user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, WPARAM, LPARAM]
    user32.DefWindowProcW.restype = LRESULT
    user32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
    user32.RegisterClassW.restype = wintypes.ATOM
    user32.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
                                       ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                       wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, ctypes.c_void_p]
    user32.CreateWindowExW.restype = wintypes.HWND
    user32.AdjustWindowRectEx.argtypes = [ctypes.POINTER(RECT), wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    user32.LoadCursorW.argtypes = [wintypes.HINSTANCE, ctypes.c_void_p]
    user32.LoadCursorW.restype = wintypes.HANDLE
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.UpdateWindow.argtypes = [wintypes.HWND]
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.BringWindowToTop.argtypes = [wintypes.HWND]
    user32.DestroyWindow.argtypes = [wintypes.HWND]
    user32.PostQuitMessage.argtypes = [ctypes.c_int]
    user32.GetSystemMetrics.argtypes = [ctypes.c_int]
    user32.GetSystemMetrics.restype = ctypes.c_int
    user32.DefWindowProcW.restype = LRESULT
    gdi32.StretchDIBits.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                    ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT, wintypes.DWORD]
    gdi32.StretchDIBits.restype = ctypes.c_int

    class PAINTSTRUCT(ctypes.Structure):
        _fields_ = [("hdc", wintypes.HDC), ("fErase", wintypes.BOOL),
                    ("rcPaint", RECT), ("fRestore", wintypes.BOOL),
                    ("fIncUpdate", wintypes.BOOL), ("rgbReserved", ctypes.c_byte * 32)]

    class MSG(ctypes.Structure):
        _fields_ = [("hwnd", wintypes.HWND), ("message", wintypes.UINT),
                    ("wParam", WPARAM), ("lParam", LPARAM), ("time", wintypes.DWORD),
                    ("pt", wintypes.POINT), ("lPrivate", wintypes.DWORD)]

    user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(RECT)]
    user32.GetClientRect.restype = wintypes.BOOL
    user32.InvalidateRect.argtypes = [wintypes.HWND, ctypes.c_void_p, wintypes.BOOL]
    user32.BeginPaint.argtypes = [wintypes.HWND, ctypes.POINTER(PAINTSTRUCT)]
    user32.BeginPaint.restype = wintypes.HDC
    user32.EndPaint.argtypes = [wintypes.HWND, ctypes.POINTER(PAINTSTRUCT)]
    user32.GetMessageW.argtypes = [ctypes.POINTER(MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
    user32.GetMessageW.restype = ctypes.c_int
    user32.TranslateMessage.argtypes = [ctypes.POINTER(MSG)]
    user32.DispatchMessageW.argtypes = [ctypes.POINTER(MSG)]
    user32.DispatchMessageW.restype = LRESULT
    kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
    kernel32.GetModuleHandleW.restype = wintypes.HMODULE

    hinst = kernel32.GetModuleHandleW(None)
    class_name = "NovaRenderWindow_%d_%d" % (os.getpid(), id(canvas))
    cursor = user32.LoadCursorW(None, ctypes.c_void_p(32512))

    win_size = [0, 0]
    resizable = bool(getattr(canvas, "window_resizable", False))

    def wndproc(hwnd, msg, wparam, lparam):
        if msg == 0x0024 and win_size[0] > 0:  # WM_GETMINMAXINFO
            mmi = ctypes.cast(lparam, ctypes.POINTER(MINMAXINFO)).contents
            mmi.ptMinTrackSize.x = win_size[0]; mmi.ptMinTrackSize.y = win_size[1]
            if resizable:
                mmi.ptMaxTrackSize.x = 32767; mmi.ptMaxTrackSize.y = 32767
            else:
                mmi.ptMaxTrackSize.x = win_size[0]; mmi.ptMaxTrackSize.y = win_size[1]
            return 0
        if msg == 0x0005:  # WM_SIZE
            if int(wparam) != 1:
                user32.InvalidateRect(hwnd, None, False)
            return 0
        if msg == 0x000F:  # WM_PAINT
            ps = PAINTSTRUCT()
            hdc = user32.BeginPaint(hwnd, ctypes.byref(ps))
            if hdc:
                dw, dh = w, h
                if resizable:
                    cr = RECT()
                    if user32.GetClientRect(hwnd, ctypes.byref(cr)):
                        dw = max(1, cr.right - cr.left)
                        dh = max(1, cr.bottom - cr.top)
                gdi32.StretchDIBits(hdc, 0, 0, dw, dh, 0, 0, w, h,
                                    ctypes.cast(dib, ctypes.c_void_p), ctypes.byref(bmi), 0, 0x00CC0020)
                user32.EndPaint(hwnd, ctypes.byref(ps))
            return 0
        if msg == 0x0014:  # WM_ERASEBKGND
            return 1
        if msg == 0x0100 and int(wparam) == 0x1B:  # Esc closes
            user32.DestroyWindow(hwnd)
            return 0
        if msg == 0x0002:  # WM_DESTROY
            user32.PostQuitMessage(0)
            return 0
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

    def run():
        try:
            wc = WNDCLASSW()
            wc.style = 0
            wc.lpfnWndProc = ctypes.cast(proc_ref, ctypes.c_void_p)
            wc.cbClsExtra = 0; wc.cbWndExtra = 0
            wc.hInstance = hinst
            wc.hIcon = None
            wc.hCursor = cursor
            wc.hbrBackground = None
            wc.lpszMenuName = None
            wc.lpszClassName = class_name
            user32.RegisterClassW(ctypes.byref(wc))
            style = 0x00C00000 | 0x00080000  # WS_CAPTION | WS_SYSMENU
            if resizable:
                style |= 0x00040000 | 0x00010000 | 0x00020000  # WS_THICKFRAME | WS_MAXIMIZEBOX | WS_MINIMIZEBOX
            exstyle = 0x00040000  # WS_EX_APPWINDOW
            rc = RECT(0, 0, w, h)
            user32.AdjustWindowRectEx(ctypes.byref(rc), style, False, exstyle)
            ww = rc.right - rc.left; wh = rc.bottom - rc.top
            win_size[0] = ww; win_size[1] = wh
            sw = user32.GetSystemMetrics(0); sh = user32.GetSystemMetrics(1)
            x = max(0, (sw - ww) // 2); y = max(0, (sh - wh) // 2)
            win_title = title or ("Nova Render - %d x %d" % (w, h))
            hwnd = user32.CreateWindowExW(exstyle, class_name, win_title, style,
                                          x, y, max(1, ww), max(1, wh), None, None, hinst, None)
            if not hwnd:
                return
            canvas._window_open = True
            user32.ShowWindow(hwnd, 5)  # SW_SHOW
            user32.UpdateWindow(hwnd)
            try:
                user32.SetForegroundWindow(hwnd); user32.BringWindowToTop(hwnd)
            except Exception:
                pass
            m = MSG()
            while user32.GetMessageW(ctypes.byref(m), None, 0, 0) > 0:
                user32.TranslateMessage(ctypes.byref(m))
                user32.DispatchMessageW(ctypes.byref(m))
        finally:
            try:
                canvas._window_open = False
            except Exception:
                pass

    proc_ref = WNDPROC(wndproc)
    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth = w
    bmi.bmiHeader.biHeight = -h
    bmi.bmiHeader.biPlanes = 1
    bmi.bmiHeader.biBitCount = 32
    bmi.bmiHeader.biCompression = 0
    bmi.bmiHeader.biSizeImage = len(bgra)
    dib = (ctypes.c_ubyte * len(bgra)).from_buffer_copy(bgra)

    if wait:
        run()
        return True
    t = threading.Thread(target=run, daemon=True)
    t.start()
    return True
