"""Wordless Standoff: Robot Vacuum vs. One Stubborn Sock.

Draws one square, wordless visual-comedy image with the standard library
only: a round robot vacuum in a western-style duel with one lone sock on a
living-room rug. Writes /output/entry.png (1024x1024). No text anywhere.
"""
import math
import struct
import zlib
from pathlib import Path

W = H = 1024


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def set(self, x, y, color, alpha=1.0):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            if alpha >= 1.0:
                self.px[i:i + 3] = bytes(color)
            else:
                for k in range(3):
                    self.px[i + k] = int(self.px[i + k] * (1 - alpha) + color[k] * alpha)

    def vgrad(self, top, bottom, y0=0, y1=H):
        for y in range(y0, y1):
            t = (y - y0) / max(1, y1 - y0 - 1)
            c = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
            self.px[y * W * 3:(y + 1) * W * 3] = bytes(c) * W

    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        for y in range(max(0, y0), min(H, y1)):
            for x in range(max(0, x0), min(W, x1)):
                self.set(x, y, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            if ry == 0:
                continue
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            for x in range(int(cx - dx), int(cx + dx) + 1):
                self.set(x, y, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def ring(self, cx, cy, r, width, color, alpha=1.0):
        for y in range(int(cy - r - width), int(cy + r + width) + 1):
            for x in range(int(cx - r - width), int(cx + r + width) + 1):
                d = math.hypot(x - cx, y - cy)
                if r - width / 2 <= d <= r + width / 2:
                    self.set(x, y, color, alpha)

    def polygon(self, pts, color, alpha=1.0):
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
                for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                    self.set(x, y, color, alpha)

    def capsule(self, x0, y0, x1, y1, width, color, alpha=1.0):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, color, alpha)

    def curve(self, pts, width, color, alpha=1.0):
        ext = [pts[0]] + list(pts) + [pts[-1]]
        total = []
        for i in range(len(ext) - 3):
            p0, p1, p2, p3 = ext[i:i + 4]
            for j in range(24):
                t = j / 24
                t2, t3 = t * t, t * t * t
                x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                           (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                           (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
                y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                           (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                           (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
                total.append((x, y))
        total.append(pts[-1])
        n = len(total)
        for i in range(n - 1):
            w = width * (1 - 0.45 * i / n)
            self.capsule(total[i][0], total[i][1], total[i + 1][0],
                         total[i + 1][1], w, color, alpha)

    def save(self, path):
        raw = b"".join(b"\x00" + bytes(self.px[y * W * 3:(y + 1) * W * 3])
                       for y in range(H))

        def chunk(tag, data):
            c = struct.pack(">I", len(data)) + tag + data
            return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(raw, 6))
               + chunk(b"IEND", b""))
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_bytes(png)


INK = (43, 34, 38)
CREAM = (255, 246, 228)
WHITE = (255, 252, 246)


def dust_puff(c, cx, cy, r, alpha=0.5):
    for dx, dy, rr in [(0, 0, r), (-r * 0.7, r * 0.2, r * 0.65),
                       (r * 0.7, r * 0.2, r * 0.6), (0, -r * 0.45, r * 0.55)]:
        c.circle(cx + dx, cy + dy, rr, (238, 226, 205), alpha)


def draw():
    c = Canvas()
    # living-room wall and floor
    c.vgrad((240, 214, 178), (222, 182, 140), 0, 560)
    c.vgrad((168, 116, 74), (122, 80, 48), 560, H)
    for gx in range(-200, W + 200, 128):                     # floorboards
        c.capsule(gx, 560, gx - 130, H, 5, (104, 68, 40), 0.8)
    c.rect(0, 548, W, 562, (196, 156, 112))                  # skirting
    # window with high-noon sun, left
    c.rect(84, 84, 372, 420, (120, 84, 56))
    c.rect(100, 100, 356, 404, (178, 222, 240))
    c.vgrad((150, 205, 238), (226, 240, 248), 100, 404)
    c.circle(286, 176, 44, (255, 226, 120))
    c.circle(286, 176, 60, (255, 226, 120), 0.35)
    c.ellipse(176, 300, 74, 24, WHITE, 0.9)
    c.ellipse(300, 336, 62, 20, WHITE, 0.85)
    c.rect(220, 100, 236, 404, (120, 84, 56))
    c.rect(100, 244, 356, 260, (120, 84, 56))
    c.polygon([(84, 84), (150, 84), (128, 420), (84, 420)], (198, 84, 70))
    c.polygon([(372, 84), (306, 84), (328, 420), (372, 420)], (198, 84, 70))
    # picture frame (abstract shapes, no words) and plant, right
    c.rect(664, 104, 912, 300, (110, 76, 50))
    c.rect(682, 122, 894, 282, (250, 240, 218))
    c.circle(788, 190, 52, (240, 170, 80))
    c.polygon([(682, 282), (770, 208), (842, 282)], (120, 150, 110))
    c.polygon([(788, 282), (856, 224), (894, 282)], (96, 128, 92))
    c.polygon([(918, 560), (1006, 560), (990, 452), (934, 452)], (190, 96, 64))
    for a in range(7):
        ang = -math.pi / 2 + (a - 3) * 0.42
        x1 = 962 + math.cos(ang) * 128
        y1 = 452 + math.sin(ang) * 128
        c.curve([(962, 452), (962 + math.cos(ang) * 70, 452 + math.sin(ang) * 80),
                 (x1, y1)], 15, (74, 138, 84))
    # sofa hint behind the rug
    c.rect(392, 392, 680, 560, (96, 120, 140))
    c.rect(392, 392, 680, 452, (112, 138, 158))
    c.rect(520, 452, 536, 560, (80, 102, 122))
    c.rect(414, 458, 502, 528, (226, 170, 84))
    c.rect(558, 458, 646, 528, (206, 104, 88))
    c.rect(414, 458, 502, 472, (240, 192, 110))
    c.rect(558, 458, 646, 472, (222, 128, 110))

    # sunbeam across the rug, like a duel at high noon
    c.polygon([(356, 404), (560, 560), (900, 1024), (430, 1024)],
              (255, 236, 180), 0.20)
    # the rug: a wide oval arena with rings and fringe
    c.ellipse(512, 792, 452, 196, (166, 70, 60))
    c.ellipse(512, 792, 420, 176, (196, 96, 76))
    c.ellipse(512, 792, 356, 142, (226, 150, 104))
    c.ellipse(512, 792, 282, 108, (240, 196, 140))
    for k in range(28):
        a = k / 28 * 2 * math.pi
        x0 = 512 + math.cos(a) * 446
        y0 = 792 + math.sin(a) * 192
        c.capsule(x0, y0, x0 + math.cos(a) * 22, y0 + math.sin(a) * 12,
                  6, (226, 196, 160))
    # clean arc the vacuum has already swept, stopping at the sock
    for k in range(40):
        a = math.pi * (0.95 + k / 40 * 0.85)
        c.circle(512 + math.cos(a) * 330, 792 + math.sin(a) * 128, 15,
                 (250, 226, 182), 0.5)

    # long western shadows
    c.polygon([(300, 806), (470, 806), (700, 952), (470, 962)], (90, 50, 36), 0.30)
    c.polygon([(726, 800), (800, 800), (960, 930), (850, 940)], (90, 50, 36), 0.30)

    # ---------- the sock: standing its ground ----------
    sx, sy = 764, 800                                        # sock foot base
    # body: upright tube leaning back, heel bump, toe pointing at the vacuum
    c.polygon([(sx - 38, sy), (sx - 30, sy - 210), (sx + 44, sy - 226),
               (sx + 52, sy - 96), (sx + 96, sy - 60), (sx + 92, sy - 6),
               (sx + 30, sy + 8)], (240, 240, 244))
    c.polygon([(sx - 38, sy), (sx - 30, sy - 210), (sx - 6, sy - 214),
               (sx - 12, sy)], (214, 216, 226))
    c.ellipse(sx + 78, sy - 34, 34, 30, (240, 240, 244))     # toe round
    c.ellipse(sx + 52, sy - 92, 26, 34, (222, 224, 234))     # heel
    # cuff stripes
    for i, col in enumerate([(206, 64, 58), (250, 246, 238), (52, 96, 150)]):
        y0 = sy - 226 + i * 22
        c.polygon([(sx - 31 + i, y0 + 16), (sx + 45, y0), (sx + 46, y0 + 20),
                   (sx - 30 + i, y0 + 36)], col)
    # stubborn face on the sock: narrowed eyes, flat mouth, raised brow
    for ex in (sx - 2, sx + 34):
        c.ellipse(ex, sy - 132, 11, 7, WHITE)
        c.circle(ex - 4, sy - 132, 4.5, INK)
    c.capsule(sx - 16, sy - 150, sx + 8, sy - 144, 6, INK)
    c.capsule(sx + 48, sy - 150, sx + 24, sy - 144, 6, INK)
    c.capsule(sx + 2, sy - 104, sx + 32, sy - 104, 6, (150, 70, 70))
    c.ellipse(sx - 18, sy - 112, 12, 8, (246, 170, 160), 0.8)
    # arms akimbo: two little loops at its sides
    c.curve([(sx - 34, sy - 120), (sx - 78, sy - 96), (sx - 40, sy - 62)],
            13, (222, 224, 234))
    c.curve([(sx + 52, sy - 118), (sx + 92, sy - 92), (sx + 58, sy - 58)],
            13, (222, 224, 234))
    # sweat drop of effort, and dust at its toe
    c.polygon([(sx + 66, sy - 196), (sx + 54, sy - 168), (sx + 78, sy - 168)],
              (120, 190, 230))
    c.circle(sx + 66, sy - 166, 12, (120, 190, 230))
    dust_puff(c, sx + 116, sy + 6, 26, 0.45)
    dust_puff(c, sx - 66, sy + 10, 20, 0.4)

    # ---------- the robot vacuum: gunslinger ----------
    vx, vy = 318, 742                                        # vacuum centre
    c.ellipse(vx, vy + 84, 176, 40, (0, 0, 0), 0.22)
    # body: squat disc with a domed top
    c.ellipse(vx, vy + 34, 172, 78, (52, 56, 66))
    c.ellipse(vx, vy + 18, 172, 78, (84, 92, 108))
    c.ellipse(vx, vy - 6, 150, 66, (112, 122, 140))
    c.ellipse(vx - 44, vy - 34, 72, 30, (156, 166, 184), 0.85)
    c.ring(vx, vy - 2, 118, 7, (70, 78, 94), 0.9)
    # bumper facing the sock, with a determined sensor eye
    c.ellipse(vx + 128, vy + 22, 52, 44, (64, 70, 84))
    c.circle(vx + 146, vy + 8, 21, (30, 34, 44))
    c.circle(vx + 146, vy + 8, 13, (96, 200, 230))
    c.circle(vx + 152, vy + 2, 5, WHITE)
    c.capsule(vx + 118, vy - 26, vx + 168, vy - 14, 10, INK)  # brow over eye
    # lidar turret like a cowboy hat
    c.ellipse(vx - 30, vy - 66, 74, 20, (64, 70, 84))
    c.ellipse(vx - 30, vy - 84, 46, 30, (84, 92, 108))
    c.rect(vx - 76, vy - 76, vx + 16, vy - 62, (150, 96, 58))  # hat band
    c.circle(vx - 30, vy - 100, 10, (96, 200, 230))
    # buttons and a blinking-clean light
    c.circle(vx + 58, vy - 40, 13, (52, 58, 70))
    c.circle(vx + 58, vy - 40, 6, (120, 220, 150))
    c.circle(vx + 96, vy - 18, 10, (52, 58, 70))
    # side brush drawn like a gunslinger's hand, hovering by its "holster"
    hx, hy = vx + 168, vy + 66
    for k in range(5):
        a = -0.9 + k * 0.45
        c.capsule(hx, hy, hx + math.cos(a) * 62, hy + math.sin(a) * 40,
                  9, (240, 190, 90))
    c.circle(hx, hy, 17, (84, 92, 108))
    c.circle(hx, hy, 8, (52, 58, 70))
    # other brush trailing behind, kicking up dust
    for k in range(4):
        a = math.pi + (k - 1.5) * 0.4
        c.capsule(vx - 162, vy + 62, vx - 162 + math.cos(a) * 54,
                  vy + 62 + math.sin(a) * 34, 9, (240, 190, 90))
    dust_puff(c, vx - 216, vy + 86, 34, 0.55)
    dust_puff(c, vx - 262, vy + 96, 24, 0.45)
    dust_puff(c, vx + 196, vy + 96, 20, 0.4)
    # wheel peeking under the body
    c.ellipse(vx - 66, vy + 92, 34, 18, (34, 38, 48))
    c.ellipse(vx + 84, vy + 92, 34, 18, (34, 38, 48))

    # tumbleweed of dust rolling between them
    tx, ty = 560, 836
    for k in range(9):
        a = k / 9 * 2 * math.pi
        c.curve([(tx, ty), (tx + math.cos(a) * 34, ty + math.sin(a) * 26),
                 (tx + math.cos(a + 0.7) * 44, ty + math.sin(a + 0.7) * 34)],
                5, (196, 168, 128), 0.9)
    c.ring(tx, ty, 40, 5, (178, 148, 108), 0.8)
    dust_puff(c, tx - 70, ty + 26, 18, 0.4)
    # stare-down lines in the air between eye and sock
    for dy in (-26, 0, 26):
        c.capsule(vx + 196, vy + 8 + dy, 668, 668 + dy, 5, (120, 90, 70), 0.35)
    # a single bead of sweat on the vacuum too
    c.polygon([(vx + 96, vy - 96), (vx + 86, vy - 72), (vx + 106, vy - 72)],
              (120, 190, 230))
    c.circle(vx + 96, vy - 70, 10, (120, 190, 230))
    return c


OUTPUT = "/output/entry.png"


def main():
    """Render the scene and save it to the entry output path."""
    draw().save(OUTPUT)


if __name__ == "__main__":
    main()
