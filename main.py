"""Wordless western standoff: round vacuum versus one stubborn sock.

Standard library only. Draws one square 1024x1024 picture with no text:
two big silhouettes face off at the centre of a simple dark arena.
Writes /output/entry.png when that folder exists, else ./entry.png.
"""
import math
import random
import struct
import zlib
from pathlib import Path

S = 2
W = H = 1024 * S
OUT = 1024

INK = (17, 20, 22)
CREAM = (240, 232, 214)
SILVER = (206, 218, 215)
TEAL = (27, 133, 126)
TEAL_DARK = (17, 84, 80)
CORAL = (233, 71, 43)
CORAL_DARK = (196, 52, 34)
YELLOW = (246, 184, 49)
BROWN = (150, 94, 48)
BROWN_DARK = (105, 63, 32)
TAN = (198, 156, 94)


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def _row(self, y, x0, x1, color, alpha=1.0):
        x0 = max(0, int(x0))
        x1 = min(W - 1, int(x1))
        y = int(y)
        if x1 < x0 or not (0 <= y < H):
            return
        i = (y * W + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 1.0:
            self.px[i:i + n * 3] = bytes(color) * n
        else:
            for k in range(n):
                j = i + k * 3
                for c in range(3):
                    self.px[j + c] = int(self.px[j + c] * (1 - alpha) + color[c] * alpha)

    def vgrad(self, top, bottom):
        for y in range(H):
            t = y / (H - 1)
            c = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
            self.px[y * W * 3:(y + 1) * W * 3] = bytes(c) * W

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        for y in range(int(y0 * S), int(y1 * S) + 1):
            self._row(y, x0 * S, x1 * S, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._row(y, cx - dx, cx + dx, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def polygon(self, pts, color, alpha=1.0):
        pts = [(x * S, y * S) for x, y in pts]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._row(y, nodes[i], nodes[i + 1], color, alpha)

    def capsule(self, x0, y0, x1, y1, width, color, alpha=1.0):
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                      (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], color, alpha)
        self.circle(x0, y0, width / 2, color, alpha)
        self.circle(x1, y1, width / 2, color, alpha)

    def rrect(self, x0, y0, x1, y1, r, color, alpha=1.0):
        self.rect(x0 + r, y0, x1 - r, y1, color, alpha)
        self.rect(x0, y0 + r, x1, y1 - r, color, alpha)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, color, alpha)

    def arc(self, cx, cy, r, a0, a1, width, color, alpha=1.0):
        steps = max(8, int(abs(a1 - a0) * r / 4))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.circle(cx + r * math.cos(a), cy + r * math.sin(a),
                        width / 2, color, alpha)

    def curve(self, p0, p1, p2, width, color, alpha=1.0):
        steps = 28
        prev = p0
        for i in range(1, steps + 1):
            t = i / steps
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
            self.capsule(prev[0], prev[1], x, y, width, color, alpha)
            prev = (x, y)


def eye(cv, cx, cy, r, look):
    cv.circle(cx, cy, r + 7, INK)
    cv.circle(cx, cy, r, (252, 250, 244))
    cv.circle(cx + look, cy - 2, r * 0.48, INK)
    cv.circle(cx + look - r * 0.16, cy - r * 0.3, r * 0.15, (255, 255, 255))


def draw_vacuum(cv):
    cx, cy = 315, 578
    # soft ground shadow
    cv.ellipse(cx, 742, 205, 34, (0, 0, 0), 0.38)
    # body: thick dark outline, cream shell
    cv.ellipse(cx, cy, 202, 160, INK)
    cv.ellipse(cx, cy, 188, 146, CREAM)
    # top deck: silver ring and teal plate peeking out round the hat
    cv.ellipse(cx - 6, cy - 48, 162, 112, INK)
    cv.ellipse(cx - 6, cy - 48, 150, 101, SILVER)
    cv.ellipse(cx - 6, cy - 56, 116, 72, TEAL)
    cv.ellipse(cx - 6, cy - 56, 100, 59, CREAM)
    # vent arcs on the deck ring, either side of the hat
    cv.arc(cx - 6, cy - 48, 132, math.pi * 0.92, math.pi * 1.28, 9, TEAL_DARK)
    cv.arc(cx - 6, cy - 48, 132, math.pi * 1.72, math.pi * 2.08, 9, TEAL_DARK)
    # front bumper crescent
    cv.ellipse(cx, cy + 58, 176, 88, (37, 48, 52))
    cv.ellipse(cx, cy + 28, 176, 88, CREAM)
    for dx in (-120, -60, 0, 60, 120):
        cv.circle(cx + dx, cy + 128 - abs(dx) * 0.16, 9, TEAL)
    # two stubby wheels under the bumper
    for dx in (-112, 112):
        cv.ellipse(cx + dx, cy + 158, 44, 20, INK)
        cv.ellipse(cx + dx, cy + 154, 30, 12, (58, 70, 74))
    # face: big eyes looking right, toward the sock
    eye(cv, cx - 38, cy + 6, 37, 14)
    eye(cv, cx + 52, cy + 6, 37, 14)
    # angry brows, sloping down toward the foe
    cv.capsule(cx - 92, cy - 58, cx - 6, cy - 34, 21, INK)
    cv.capsule(cx + 104, cy - 58, cx + 22, cy - 34, 21, INK)
    # grim mouth
    cv.capsule(cx - 6, cy + 66, cx + 66, cy + 62, 12, INK)
    # cowboy hat, perched high so the deck ring stays visible
    hx, hy = cx - 24, cy - 168
    cv.ellipse(hx, hy + 16, 178, 46, INK)
    cv.ellipse(hx, hy + 14, 166, 38, BROWN)
    cv.ellipse(hx, hy - 28, 102, 72, INK)
    cv.ellipse(hx, hy - 28, 91, 62, BROWN)
    cv.ellipse(hx, hy - 72, 48, 18, BROWN_DARK)
    cv.polygon([(hx - 92, hy - 8), (hx + 92, hy - 8),
                (hx + 98, hy + 18), (hx - 98, hy + 18)], CORAL_DARK)
    cv.ellipse(hx, hy + 40, 166, 25, BROWN)


def draw_sock(cv):
    # ground shadow
    cv.ellipse(712, 752, 175, 32, (0, 0, 0), 0.38)
    # silhouette: leg down, foot toe pointing left at the vacuum
    cv.capsule(722, 392, 722, 628, 196, INK)
    cv.capsule(722, 652, 612, 664, 176, INK)
    cv.capsule(722, 392, 722, 628, 164, CORAL)
    cv.capsule(722, 652, 612, 664, 144, CORAL)
    # heel patch tucked at the back of the foot
    cv.ellipse(786, 664, 34, 52, INK)
    cv.ellipse(786, 664, 25, 43, YELLOW)
    # toe cap as a crescent at the very tip of the foot
    cv.circle(598, 664, 62, INK)
    cv.circle(598, 664, 52, TEAL)
    cv.circle(634, 664, 58, CORAL)
    cv.arc(598, 664, 52, math.pi * 0.6, math.pi * 1.4, 7, CREAM)
    # cuff: cream block, thick outline, saturated stripes
    cv.rrect(624, 292, 820, 424, 34, INK)
    cv.rrect(638, 306, 806, 410, 26, CREAM)
    cv.rect(638, 330, 806, 358, CORAL)
    cv.rect(638, 364, 806, 388, TEAL)
    cv.rect(638, 392, 806, 410, YELLOW)
    # knit ticks on the cuff stripes
    for x in range(656, 800, 24):
        cv.capsule(x, 334, x, 354, 6, CREAM, 0.85)
    # face on the leg: big eyes looking left, toward the vacuum
    eye(cv, 684, 532, 35, -13)
    eye(cv, 762, 532, 35, -13)
    cv.capsule(640, 478, 712, 500, 20, INK)
    cv.capsule(806, 478, 734, 500, 20, INK)
    # stubborn grimace
    cv.capsule(688, 600, 762, 594, 12, INK)
    for x in (706, 726, 746):
        cv.capsule(x, 592, x, 606, 6, INK)


def draw_tumbleweed(cv, cx, cy, r):
    rng = random.Random(7)
    cv.ellipse(cx, cy + r * 0.92, r * 0.95, 16, (0, 0, 0), 0.32)
    for i in range(52):
        a0 = rng.uniform(0, math.tau)
        a1 = a0 + rng.uniform(1.4, 3.4)
        rr = r * rng.uniform(0.55, 1.0)
        p0 = (cx + rr * math.cos(a0), cy + rr * math.sin(a0) * 0.92)
        p2 = (cx + rr * math.cos(a1), cy + rr * math.sin(a1) * 0.92)
        mid = ((p0[0] + p2[0]) / 2 + rng.uniform(-34, 34),
               (p0[1] + p2[1]) / 2 + rng.uniform(-34, 34))
        color = TAN if i % 3 else BROWN_DARK
        cv.curve(p0, mid, p2, rng.uniform(6, 10), color)
    for i in range(10):
        a0 = rng.uniform(0, math.tau)
        cv.arc(cx, cy, r * rng.uniform(0.82, 1.0), a0,
               a0 + rng.uniform(0.7, 1.6), 8, TAN)


def draw():
    cv = Canvas()
    cv.vgrad((26, 34, 36), (11, 17, 19))
    # low muted sun disc behind the duel, nothing else back there
    cv.circle(512, 452, 332, (104, 80, 50))
    cv.circle(512, 452, 300, (122, 94, 56))
    # plain arena ellipse with a sandy rim
    cv.ellipse(512, 602, 462, 262, (172, 132, 84))
    cv.ellipse(512, 602, 446, 248, TEAL_DARK)
    cv.ellipse(512, 596, 402, 212, (22, 98, 92))
    draw_vacuum(cv)
    draw_sock(cv)
    # short tension dashes in the gap between the two faces
    cv.capsule(538, 498, 592, 498, 10, TAN, 0.85)
    cv.capsule(548, 540, 602, 540, 10, TAN, 0.85)
    # one big tumbleweed rolling between them, low in the frame
    draw_tumbleweed(cv, 512, 778, 88)
    return cv


def write_png(cv, path):
    raw = bytearray()
    px = cv.px
    for y in range(OUT):
        raw.append(0)
        row0 = (y * S) * W * 3
        row1 = (y * S + 1) * W * 3
        for x in range(OUT):
            i0 = row0 + x * S * 3
            i1 = row1 + x * S * 3
            for c in range(3):
                raw.append((px[i0 + c] + px[i0 + 3 + c] +
                            px[i1 + c] + px[i1 + 3 + c]) // 4)

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    Path(path).write_bytes(png)
    return len(png)


if __name__ == "__main__":
    canvas = draw()
    target = "/output/entry.png" if Path("/output").is_dir() else "entry.png"
    size = write_png(canvas, target)
    print(target, OUT, "x", OUT, size, "bytes")
