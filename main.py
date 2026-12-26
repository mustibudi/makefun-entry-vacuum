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
    cx, cy = 305, 605
    # wheels tucked under the disc
    for dx in (-108, 108):
        cv.ellipse(cx + dx, cy + 122, 46, 19, INK)
        cv.ellipse(cx + dx, cy + 118, 31, 11, (58, 70, 74))
    # flat round body: wide and low, so it reads as a disc, not an egg
    cv.ellipse(cx, cy, 218, 128, INK)
    cv.ellipse(cx, cy, 204, 115, CREAM)
    # dark front bumper crescent with sensor dots along it
    cv.ellipse(cx, cy + 64, 190, 62, (37, 48, 52))
    cv.ellipse(cx, cy + 30, 190, 62, CREAM)
    for dx in (-132, -66, 0, 66, 132):
        cv.circle(cx + dx, cy + 104 - abs(dx) * 0.14, 9, TEAL)
    # spinning side brush poking out at the front corner, nearest the sock
    bx, by = 468, 728
    for ang in (0.5, 2.6, 4.7):
        ex, ey = bx + 60 * math.cos(ang), by + 34 * math.sin(ang)
        cv.capsule(bx, by, ex, ey, 19, INK)
        cv.capsule(bx, by, ex, ey, 12, YELLOW)
        cv.circle(ex, ey, 10, CREAM)
    cv.circle(bx, by, 20, INK)
    cv.circle(bx, by, 13, TEAL)
    # top deck: silver ring, teal trim, pale lid
    cv.ellipse(cx, cy - 52, 168, 78, INK)
    cv.ellipse(cx, cy - 52, 156, 68, SILVER)
    cv.ellipse(cx, cy - 56, 128, 52, TEAL)
    cv.ellipse(cx, cy - 56, 112, 42, CREAM)
    cv.arc(cx, cy - 52, 142, math.pi * 0.15, math.pi * 0.85, 6, TEAL_DARK, 0.8)
    # power button on the lid
    cv.circle(cx + 52, cy - 72, 15, INK)
    cv.circle(cx + 52, cy - 72, 11, TEAL)
    cv.arc(cx + 52, cy - 72, 6, -2.2, 0.9, 4, CREAM)
    # lidar turret standing clear on the right of the deck, sensor
    # window turned toward the sock with its red eye lit
    lx, ly = 398, 486
    cv.ellipse(lx, ly + 22, 60, 20, INK)
    cv.rrect(lx - 54, ly - 34, lx + 54, ly + 22, 16, INK)
    cv.rrect(lx - 46, ly - 34, lx + 46, ly + 16, 13, TEAL_DARK)
    cv.ellipse(lx, ly - 34, 54, 21, INK)
    cv.ellipse(lx, ly - 34, 46, 16, SILVER)
    cv.ellipse(lx, ly - 36, 26, 9, TEAL)
    cv.rrect(lx + 12, ly - 20, lx + 46, ly + 8, 9, INK)
    cv.circle(lx + 31, ly - 6, 8, CORAL)
    cv.circle(lx + 28, ly - 9, 3, (255, 255, 255))
    # cowboy hat tipped over the left of the deck, clear of the turret
    cv.capsule(94, 496, 302, 454, 56, INK)
    cv.ellipse(190, 436, 82, 64, INK)
    cv.ellipse(190, 436, 72, 55, BROWN)
    cv.capsule(96, 494, 300, 452, 38, BROWN)
    cv.capsule(124, 466, 260, 440, 21, CORAL_DARK)
    cv.capsule(158, 398, 224, 392, 13, BROWN_DARK, 0.85)
    # cliff sensor on the rim, facing the foe
    cv.ellipse(cx + 188, cy + 28, 21, 31, INK)
    cv.circle(cx + 194, cy + 28, 8, CORAL)
    # face low on the front, pupils hard over toward the sock
    eye(cv, cx - 44, cy + 42, 34, 17)
    eye(cv, cx + 48, cy + 42, 34, 17)
    cv.capsule(cx - 94, cy - 16, cx - 14, cy + 6, 20, INK)
    cv.capsule(cx + 100, cy - 16, cx + 28, cy + 6, 20, INK)
    cv.capsule(cx + 14, cy + 96, cx + 64, cy + 93, 10, CREAM)


def draw_sock(cv):
    # ground shadow
    cv.ellipse(712, 752, 175, 30, (0, 0, 0), 0.25)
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
    eye(cv, 684, 532, 35, -17)
    eye(cv, 762, 532, 35, -17)
    cv.capsule(640, 478, 712, 500, 20, INK)
    cv.capsule(806, 478, 734, 500, 20, INK)
    # one nervous sweat drop, and the toe tapping
    cv.polygon([(842, 452), (826, 492), (858, 492)], INK)
    cv.circle(842, 494, 17, INK)
    cv.polygon([(842, 460), (831, 490), (853, 490)], (140, 205, 210))
    cv.circle(842, 493, 12, (140, 205, 210))
    cv.arc(566, 664, 58, math.pi * 0.75, math.pi * 1.25, 7, CREAM, 0.8)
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
    cv.vgrad((34, 29, 27), (13, 15, 17))
    # sunset through the living-room window behind the duel
    cv.rrect(288, 60, 736, 414, 18, BROWN_DARK)
    cv.rect(310, 82, 714, 392, (146, 84, 44))
    cv.rect(310, 82, 714, 180, (120, 66, 40))
    cv.circle(512, 308, 118, (196, 128, 62))
    cv.circle(512, 308, 94, (222, 158, 76))
    cv.rect(502, 82, 522, 392, BROWN_DARK)
    cv.rect(310, 226, 714, 242, BROWN_DARK)
    # floorboards under the rug
    for y in (852, 916, 972):
        cv.rect(0, y, 1024, y + 5, (0, 0, 0), 0.35)
    # the living-room rug: sandy rim, teal field, woven border, fringe
    cv.rrect(52, 398, 972, 884, 64, (172, 132, 84))
    cv.rrect(68, 414, 956, 868, 54, TEAL_DARK)
    cv.rrect(96, 442, 928, 840, 44, (22, 98, 92))
    for x in range(150, 900, 62):
        cv.polygon([(x, 424), (x + 14, 438), (x, 452), (x - 14, 438)], TAN, 0.85)
        cv.polygon([(x, 830), (x + 14, 844), (x, 858), (x - 14, 844)], TAN, 0.85)
    for x in range(96, 940, 34):
        cv.capsule(x, 884, x - 6, 912, 9, TAN, 0.9)
    # dust puffs kicked up behind it
    for dx, dy, r in ((-196, 62, 24), (-224, 40, 17)):
        cv.circle(305 + dx, 605 + dy, r, TAN, 0.35)
    # crumbs and grit still waiting on the sock side of the rug
    rng = random.Random(11)
    for _ in range(46):
        x = rng.uniform(500, 920)
        y = rng.uniform(700, 812)
        cv.circle(x, y, rng.uniform(3, 7), TAN if rng.random() < 0.6 else CREAM, 0.9)
    # long sunset shadows stretching toward the viewer
    cv.polygon([(150, 706), (452, 706), (318, 884), (34, 884)], (0, 0, 0), 0.34)
    cv.polygon([(596, 716), (826, 716), (986, 884), (748, 884)], (0, 0, 0), 0.34)
    # swept-clean path behind the vacuum, crumbs still ahead of it
    cv.ellipse(280, 676, 226, 88, (92, 176, 162), 0.55)
    cv.ellipse(280, 676, 182, 64, (116, 194, 178), 0.45)
    draw_vacuum(cv)
    draw_sock(cv)
    # one big tumbleweed rolling between them, low in the frame
    draw_tumbleweed(cv, 512, 812, 76)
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
