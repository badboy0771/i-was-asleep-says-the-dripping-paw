#!/usr/bin/env python3
# placeholder, scene added below
"""I Was Asleep, Says the Dripping Paw.

A dramatically guilty orange tabby sits on the kitchen table beside a
freshly toppled mug, one paw frozen in the air still dripping coffee,
bowtie coffee-stained, coffee pawprints trailing back to it, insisting
in a speech bubble that it was asleep. A goldfish witness stares.

Pure standard library: a tiny scanline rasteriser + zlib PNG writer,
so the grader needs no third-party packages (no Pillow there).
Writes one 1024x1024 PNG to /output/entry.png.
"""
import math
import os
import struct
import zlib

S = 2  # supersample, final 1024x1024
W = H = 1024 * S
OUT = os.environ.get("ENTRY_OUT", "/output/entry.png")

INK = (58, 36, 30)
WALL = (250, 226, 178)
WALL2 = (246, 205, 150)
TILE = (122, 190, 178)
TILE_D = (92, 158, 148)
WOOD = (176, 112, 62)
WOOD_D = (140, 82, 42)
WOOD_L = (205, 144, 88)
CAT = (244, 150, 58)
CAT_D = (205, 104, 34)
CAT_L = (252, 186, 104)
CREAM = (255, 240, 214)
PINK = (248, 150, 152)
PINK_D = (224, 104, 116)
RED = (206, 48, 52)
RED_D = (158, 30, 40)
COFFEE = (92, 48, 24)
COFFEE_L = (140, 82, 40)
COFFEE_D = (58, 28, 14)
TEAL = (36, 132, 140)
TEAL_D = (24, 98, 108)
WHITE = (255, 255, 255)
GREY = (150, 140, 132)
GOLD = (250, 190, 64)
WATER = (168, 220, 232)
GREEN = (74, 158, 92)
BLUE = (96, 160, 220)


def sc(v):
    return [x * S for x in v]


class _Rect:
    def __init__(self, canvas):
        self.c = canvas

    def rectangle(self, box, fill):
        x0, y0, x1, y1 = [int(v) for v in box]
        for y in range(max(0, y0), min(H, y1)):
            self.c.span(y, x0, x1, fill)


class Canvas:
    def __init__(self):
        self.px = bytearray(bytes(WALL) * (W * H))
        self.d = _Rect(self)

    def span(self, y, x0, x1, col):
        x0 = max(0, int(x0))
        x1 = min(W, int(x1))
        if x1 <= x0 or y < 0 or y >= H:
            return
        i = (y * W + x0) * 3
        self.px[i:i + (x1 - x0) * 3] = bytes(col) * (x1 - x0)

    def _ellipse_fill(self, box, col):
        x0, y0, x1, y1 = [v * S for v in box]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = max(1.0, (x1 - x0) / 2), max(1.0, (y1 - y0) / 2)
        for y in range(int(y0), int(y1) + 1):
            t = (y - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(y, cx - dx, cx + dx, col)

    def ell(self, box, fill, outline=INK, width=7):
        if outline:
            self._ellipse_fill(box, outline)
            inner = [box[0] + width, box[1] + width,
                     box[2] - width, box[3] - width]
            self._ellipse_fill(inner, fill)
        else:
            self._ellipse_fill(box, fill)

    def _rrect_fill(self, box, rad, col):
        x0, y0, x1, y1 = [v * S for v in box]
        r = rad * S
        for y in range(int(y0), int(y1) + 1):
            dy = max(y0 + r - y, y - (y1 - r), 0)
            if dy > r:
                continue
            inset = r - math.sqrt(max(0.0, r * r - dy * dy)) if dy else 0
            self.span(y, x0 + inset, x1 - inset, col)

    def rrect(self, box, rad, fill, outline=INK, width=7):
        if outline:
            self._rrect_fill(box, rad, outline)
            inner = [box[0] + width, box[1] + width,
                     box[2] - width, box[3] - width]
            self._rrect_fill(inner, max(1, rad - width), fill)
        else:
            self._rrect_fill(box, rad, fill)

    def poly(self, pts, fill, outline=INK, width=7):
        p = [(x * S, y * S) for x, y in pts]
        ys = [q[1] for q in p]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]):
                if (ay <= y < by) or (by <= y < ay):
                    xs.append(ax + (y - ay) * (bx - ax) / (by - ay))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, xs[i], xs[i + 1], fill)
        if outline:
            for a, b in zip(pts, pts[1:] + pts[:1]):
                self.line([a, b], fill=outline, width=width)

    def line(self, pts, fill=INK, width=8):
        r = width * S / 2
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            ax, ay, bx, by = ax * S, ay * S, bx * S, by * S
            dx, dy = bx - ax, by - ay
            length = math.hypot(dx, dy) or 1.0
            steps = int(length) + 1
            for i in range(steps + 1):
                cx = ax + dx * i / steps
                cy = ay + dy * i / steps
                for y in range(int(cy - r), int(cy + r) + 1):
                    t = (y - cy) / r
                    if abs(t) < 1:
                        half = r * math.sqrt(1 - t * t)
                        self.span(y, cx - half, cx + half, fill)

    def curve(self, pts, fill=INK, width=8):
        if len(pts) < 3:
            self.line(pts, fill=fill, width=width)
            return
        ext = [pts[0]] + list(pts) + [pts[-1]]
        sampled = []
        for i in range(len(ext) - 3):
            p0, p1, p2, p3 = ext[i:i + 4]
            for j in range(14):
                t = j / 14
                t2, t3 = t * t, t * t * t
                x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                           (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                           (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
                y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                           (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                           (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
                sampled.append((x, y))
        sampled.append(pts[-1])
        self.line(sampled, fill=fill, width=width)

    def _sector(self, box, a0, a1, col, ring_width=None):
        x0, y0, x1, y1 = [v * S for v in box]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = max(1.0, (x1 - x0) / 2), max(1.0, (y1 - y0) / 2)
        for y in range(int(y0), int(y1) + 1):
            t = (y - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            x = int(cx - dx)
            while x <= cx + dx:
                ang = math.degrees(
                    math.atan2((y - cy) / ry, (x - cx) / rx)) % 360
                if a0 <= ang <= a1:
                    if ring_width is None:
                        self.span(y, x, cx + dx, col)
                        break
                    rr = math.hypot((x - cx) / rx, (y - cy) / ry)
                    if rr >= 1 - ring_width * S / min(rx, ry):
                        self.span(y, x, x + 1, col)
                x += 1

    def arc(self, box, a0, a1, fill=INK, width=8):
        self._sector(box, a0, a1, fill, ring_width=width)

    def pieslice(self, box, a0, a1, fill, outline=INK, width=6):
        if outline:
            self._sector(box, a0, a1, outline)
            inner = [box[0] + width, box[1] + width,
                     box[2] - width, box[3] - width]
            self._sector(inner, a0, a1, fill)
        else:
            self._sector(box, a0, a1, fill)

    def dot(self, cx, cy, r, fill, outline=None, width=5):
        self.ell([cx - r, cy - r, cx + r, cy + r], fill,
                 outline=outline, width=width)

    def blob(self, cx, cy, rx, ry, wobbles, fill, outline=INK, width=6):
        pts = []
        n = len(wobbles)
        for i, w in enumerate(wobbles):
            a = 2 * math.pi * i / n
            pts.append((cx + rx * w * math.cos(a),
                        cy + ry * w * math.sin(a)))
        self.poly(pts, fill, outline=outline, width=width)
        return pts


FONT = {
    "I": ["111", "010", "010", "010", "111"],
    "W": ["10001", "10001", "10001", "10101", "01010"],
    "A": ["01110", "10001", "11111", "10001", "10001"],
    "S": ["01111", "10000", "01110", "00001", "11110"],
    "L": ["10000", "10000", "10000", "10000", "11111"],
    "E": ["11111", "10000", "11110", "10000", "11111"],
    "P": ["11110", "10001", "11110", "10000", "10000"],
    ".": ["0", "0", "0", "0", "1"],
    " ": ["000", "000", "000", "000", "000"],
}


def draw_text(c, text, cx, cy, px=7, fill=INK):
    widths = [len(FONT[ch][0]) for ch in text]
    total = (sum(widths) + len(text) - 1) * px
    x = cx - total / 2
    for ch, w in zip(text, widths):
        for row, line in enumerate(FONT[ch]):
            for col, bit in enumerate(line):
                if bit == "1":
                    c.rrect([x + col * px - 1, cy + row * px - 1,
                             x + (col + 1) * px + 1,
                             cy + (row + 1) * px + 1],
                            2, fill, outline=None)
        x += (w + 1) * px


def draw_background(c):
    d = c.d
    d.rectangle(sc([0, 0, 1024, 430]), fill=WALL)
    d.rectangle(sc([0, 430, 1024, 720]), fill=WALL2)
    # teal tile backsplash
    d.rectangle(sc([0, 540, 1024, 720]), fill=TILE)
    for x in range(0, 1025, 128):
        c.line([(x, 540), (x, 720)], fill=TILE_D, width=5)
    for y in (600, 660):
        c.line([(0, y), (1024, y)], fill=TILE_D, width=5)
    c.line([(0, 540), (1024, 540)], fill=INK, width=6)
    # crooked picture frame, knocked askew (mid left, below the alibi)
    c.poly([(28, 452), (150, 434), (162, 548), (40, 566)], WOOD_D,
           outline=INK, width=6)
    c.poly([(46, 466), (136, 452), (144, 534), (56, 548)],
           (190, 226, 238), outline=None)
    c.dot(88, 486, 17, GOLD)
    c.poly([(54, 544), (92, 498), (118, 530), (140, 508), (144, 532)],
           GREEN, outline=None)
    # window with morning light, top right behind the fish
    c.rrect([716, 52, 986, 356], 18, (196, 230, 244), outline=INK, width=8)
    c.dot(918, 122, 42, GOLD, outline=INK, width=5)
    for x, y in [(770, 110), (830, 86), (760, 180)]:
        c.ell([x - 44, y - 18, x + 44, y + 18], WHITE, outline=None)
    c.line([(851, 52), (851, 356)], fill=INK, width=7)
    c.line([(716, 204), (986, 204)], fill=INK, width=7)
    c.poly([(716, 52), (786, 52), (756, 356), (716, 356)], RED,
           outline=INK, width=6)
    c.poly([(986, 52), (920, 52), (950, 356), (986, 356)], RED,
           outline=INK, width=6)
    # pendant lamp: interrogation spotlight on the suspect
    c.line([(500, 0), (500, 74)], fill=INK, width=8)
    c.poly([(500, 52), (408, 150), (592, 150)], TEAL_D, outline=INK, width=7)
    c.ell([438, 132, 562, 172], GOLD, outline=INK, width=6)
    # table top + front
    c.poly([(0, 720), (1024, 720), (1024, 1024), (0, 1024)], WOOD,
           outline=None)
    c.poly([(0, 720), (1024, 720), (1024, 770), (0, 770)], WOOD_L,
           outline=None)
    c.line([(0, 720), (1024, 720)], fill=INK, width=8)
    for y in (850, 936):
        c.line([(0, y), (1024, y)], fill=WOOD_D, width=6)
    for x, y, ln in [(120, 810, 220), (560, 892, 300), (180, 978, 360),
                     (700, 800, 200)]:
        c.curve([(x, y), (x + ln * 0.4, y - 8), (x + ln, y)],
                fill=WOOD_D, width=5)


def draw_fishbowl(c):
    # the witness: goldfish staring at the cat, mouth a shocked O,
    # perched high enough to see over the mug handle
    c.ell([748, 330, 974, 574], WATER, outline=INK, width=8)
    c.ell([748, 330, 974, 574], WATER, outline=None)
    c.ell([768, 350, 954, 554], (196, 238, 246), outline=None)
    c.arc([748, 330, 974, 574], 180, 360, fill=INK, width=8)
    c.ell([794, 318, 928, 364], (196, 238, 246), outline=INK, width=7)
    # gravel + plant
    c.ell([792, 512, 930, 568], (240, 214, 160), outline=None)
    for x in (812, 858, 906):
        c.curve([(x, 542), (x - 16, 482), (x + 6, 434)], fill=GREEN, width=11)
    # fish body facing left, toward the cat
    c.ell([812, 400, 922, 484], (250, 140, 44), outline=INK, width=6)
    c.poly([(914, 442), (962, 400), (962, 484)], (250, 140, 44),
           outline=INK, width=6)
    c.arc([858, 408, 898, 476], 90, 270, fill=INK, width=5)
    c.dot(842, 430, 17, WHITE, outline=INK, width=5)
    c.dot(836, 430, 8, INK)
    c.dot(818, 458, 11, WHITE, outline=INK, width=5)   # shocked O mouth
    for x, y, r in [(806, 384, 9), (792, 356, 12)]:
        c.dot(x, y, r, WHITE, outline=GREY, width=4)
    c.ell([778, 562, 944, 598], WOOD_D, outline=INK, width=6)
    c.rrect([826, 590, 896, 724], 8, WOOD_D, outline=INK, width=6)


def pawprint(c, cx, cy, scale=1.0, angle=0.0):
    ca, sa = math.cos(angle), math.sin(angle)
    def rot(dx, dy):
        return (cx + (dx * ca - dy * sa) * scale,
                cy + (dx * sa + dy * ca) * scale)
    x, y = rot(0, 8)
    c.ell([x - 17 * scale, y - 13 * scale, x + 17 * scale, y + 13 * scale],
          COFFEE, outline=None)
    for dx, dy in [(-20, -10), (-7, -18), (7, -18), (20, -10)]:
        x, y = rot(dx, dy)
        c.dot(x, y, 7 * scale, COFFEE)


def draw_spill_and_mug(c):
    # big glossy coffee pool spreading from the mug toward the cat
    for box in [(470, 806, 980, 946), (540, 786, 920, 920),
                (620, 826, 1010, 966), (430, 842, 760, 940)]:
        c.ell(box, COFFEE, outline=None)
    for box in [(560, 812, 900, 892), (640, 796, 860, 868)]:
        c.ell(box, COFFEE_L, outline=None)
    c.ell([580, 820, 760, 852], (196, 140, 88), outline=None)
    # coffee dripping over the front edge of the table
    c.rrect([856, 900, 892, 1006], 16, COFFEE, outline=None)
    c.dot(874, 1008, 17, COFFEE)
    # pawprints in the foreground leading straight back to the suspect
    pawprint(c, 348, 962, 1.05, -0.4)
    pawprint(c, 448, 928, 1.0, -0.55)
    pawprint(c, 540, 966, 0.95, -0.35)
    for x, y, r in [(420, 852, 12), (486, 936, 15), (640, 952, 18),
                    (880, 930, 14), (958, 862, 11)]:
        c.dot(x, y, r, COFFEE)
    # toppled red mug on its side, mouth facing the cat, still pouring;
    # its handle sticks up in the air, unmistakably a mug
    c.poly([(668, 640), (908, 612), (930, 812), (690, 842)], RED,
           outline=INK, width=8)
    c.curve([(748, 632), (782, 540), (872, 522), (908, 606)],
            fill=INK, width=40)
    c.curve([(748, 632), (782, 540), (872, 522), (908, 606)],
            fill=RED, width=27)
    c.poly([(700, 656), (896, 632), (904, 690), (706, 716)], RED_D,
           outline=None)
    c.poly([(716, 726), (912, 700), (918, 748), (722, 776)], CREAM,
           outline=None)
    # mug base (right end) and open mouth (left end)
    c.ell([862, 606, 952, 820], RED_D, outline=INK, width=8)
    c.ell([884, 634, 936, 792], RED, outline=None)
    c.ell([612, 628, 736, 856], CREAM, outline=INK, width=8)
    c.ell([634, 652, 718, 832], COFFEE_D, outline=None)
    c.ell([650, 676, 706, 806], COFFEE, outline=None)
    c.ell([660, 700, 694, 772], COFFEE_L, outline=None)
    # coffee stream pouring from the mouth into the pool, splash crown
    c.poly([(646, 796), (688, 812), (700, 884), (630, 884)], COFFEE,
           outline=None)
    c.curve([(664, 820), (666, 866)], fill=COFFEE_L, width=10)
    for x, y in [(612, 862), (646, 846), (700, 850), (726, 868)]:
        c.dot(x, y, 11, COFFEE)
    # frozen splash droplets + steam curls: it JUST happened
    for x, y, r in [(596, 748, 13), (566, 700, 10), (620, 668, 9),
                    (540, 776, 9), (742, 586, 10), (788, 556, 8)]:
        c.dot(x, y, r, COFFEE)
        c.dot(x - r // 3, y - r // 3, max(3, r // 3), COFFEE_L)
    # one steam curl rising off the fresh pool beside the mug
    c.curve([(968, 800), (948, 772), (980, 744), (962, 714)],
            fill=GREY, width=8)
    # fallen spoon
    c.curve([(842, 906), (922, 876)], fill=GREY, width=12)
    c.ell([918, 846, 982, 896], (200, 204, 210), outline=INK, width=5)
    c.dot(950, 871, 8, COFFEE)


def draw_cat(c):
    # tail curled round the front, tip trailing in the coffee
    c.curve([(196, 812), (300, 896), (470, 900), (596, 862)],
            fill=INK, width=58)
    c.curve([(196, 812), (300, 896), (470, 900), (596, 862)],
            fill=CAT, width=44)
    for x, y in [(300, 884), (392, 896), (484, 888)]:
        c.line([(x, y - 20), (x + 10, y + 18)], fill=CAT_D, width=13)
    c.dot(604, 860, 27, COFFEE)          # coffee-soaked tail tip
    # haunches + body, sitting very primly
    c.ell([128, 640, 330, 896], CAT, outline=INK, width=8)
    c.ell([420, 640, 606, 896], CAT, outline=INK, width=8)
    c.ell([196, 500, 556, 896], CAT, outline=INK, width=8)
    c.ell([272, 586, 486, 878], CREAM, outline=None)
    for x, y, a in [(214, 700, 0.5), (540, 716, -0.5), (226, 792, 0.4),
                    (532, 800, -0.4)]:
        c.line([(x - 26 * math.cos(a), y - 26 * math.sin(a)),
                (x + 26 * math.cos(a), y + 26 * math.sin(a))],
               fill=CAT_D, width=14)
    # hind feet planted wide, toe beans showing
    for cx in (216, 520):
        c.ell([cx - 74, 830, cx + 74, 904], CAT_L, outline=INK, width=7)
        for dx in (-38, 0, 38):
            c.line([(cx + dx, 846), (cx + dx, 878)], fill=INK, width=6)
    # left forepaw pressed to chest: "who, me?"
    c.curve([(282, 640), (252, 742), (300, 800)], fill=INK, width=64)
    c.curve([(282, 640), (252, 742), (300, 800)], fill=CAT, width=50)
    c.ell([262, 610, 356, 700], CAT_L, outline=INK, width=7)
    for dx in (-24, 0, 24):
        c.line([(309 + dx, 626), (309 + dx, 656)], fill=INK, width=6)
    # flattened ears, folded out sideways and down in alarm
    c.poly([(248, 272), (78, 392), (196, 452), (252, 404)], CAT,
           outline=INK, width=8)
    c.poly([(222, 322), (128, 392), (202, 420)], PINK, outline=None)
    c.poly([(516, 272), (686, 392), (568, 452), (512, 404)], CAT,
           outline=INK, width=8)
    c.poly([(542, 322), (636, 392), (562, 420)], PINK, outline=None)
    # big head
    c.ell([172, 196, 592, 592], CAT, outline=INK, width=9)
    c.ell([238, 398, 526, 586], CREAM, outline=None)
    # forehead stripes
    for x in (322, 382, 442):
        c.line([(x, 214), (x, 272)], fill=CAT_D, width=16)
    for x, y in [(206, 452), (558, 452)]:
        c.line([(x, y), (x + (34 if x < 382 else -34), y + 8)],
               fill=CAT_D, width=13)
    # coffee splatter on one cheek: evidence
    for x, y, r in [(516, 470, 13), (542, 502, 9), (492, 508, 8),
                    (530, 438, 7)]:
        c.dot(x, y, r, COFFEE)
    # huge eyes, pupils slid hard sideways toward the mug
    for cx in (298, 466):
        c.ell([cx - 66, 306, cx + 66, 452], WHITE, outline=INK, width=8)
        c.dot(cx + 34, 372, 30, (86, 160, 84), outline=INK, width=5)
        c.dot(cx + 40, 372, 16, INK)
        c.dot(cx + 48, 358, 7, WHITE)
    # worried brows: inner ends hauled up, outer ends drooping
    c.curve([(236, 300), (298, 278), (358, 262)], fill=INK, width=13)
    c.curve([(528, 300), (466, 278), (406, 262)], fill=INK, width=13)
    # nose + wavy grimace with little teeth
    c.poly([(356, 462), (408, 462), (382, 492)], PINK_D, outline=INK,
           width=6)
    c.rrect([316, 508, 448, 556], 16, WHITE, outline=INK, width=7)
    for x in (349, 382, 415):
        c.line([(x, 512), (x, 552)], fill=INK, width=5)
    c.curve([(316, 532), (349, 520), (382, 534), (415, 520), (448, 532)],
            fill=INK, width=6)
    # drooping whiskers
    for sx, sy, ex, ey in [(252, 476, 118, 512), (252, 502, 126, 556),
                           (512, 476, 646, 512), (512, 502, 638, 556)]:
        c.curve([(sx, sy), ((sx + ex) / 2, (sy + ey) / 2 + 14), (ex, ey)],
                fill=INK, width=6)
    # sweat drops flying off
    for x, y in [(128, 268), (620, 242), (656, 322)]:
        c.poly([(x, y - 30), (x - 17, y + 16), (x + 17, y + 16)], BLUE,
               outline=INK, width=5)
        c.dot(x, y + 12, 16, BLUE, outline=INK, width=5)
    # bowtie, one wing coffee-stained
    c.poly([(382, 590), (292, 548), (292, 632)], TEAL, outline=INK, width=7)
    c.poly([(382, 590), (472, 548), (472, 632)], TEAL_D, outline=INK,
           width=7)
    c.dot(452, 606, 20, COFFEE)
    c.dot(428, 578, 10, COFFEE)
    c.rrect([360, 566, 404, 614], 12, GOLD, outline=INK, width=6)
    # right forepaw frozen mid-air, coated and dripping coffee
    c.curve([(492, 648), (576, 606), (632, 548)], fill=INK, width=66)
    c.curve([(492, 648), (576, 606), (632, 548)], fill=CAT, width=52)
    c.ell([584, 468, 700, 588], CAT_L, outline=INK, width=8)
    c.ell([596, 500, 688, 580], COFFEE, outline=None)
    for dx in (-32, 0, 32):
        c.dot(642 + dx, 500, 15, PINK, outline=INK, width=5)
    c.dot(642, 548, 20, PINK, outline=INK, width=5)
    for x, y in [(612, 612), (652, 640), (688, 606)]:
        c.poly([(x, y - 22), (x - 12, y + 12), (x + 12, y + 12)], COFFEE,
               outline=None)
        c.dot(x, y + 10, 12, COFFEE)


def draw_speech(c):
    # the alibi, delivered with a straight face, clear of the face
    c.rrect([28, 30, 392, 176], 46, WHITE, outline=INK, width=8)
    c.poly([(268, 168), (348, 238), (196, 172)], WHITE, outline=None)
    c.line([(268, 168), (348, 238)], fill=INK, width=7)
    c.line([(348, 238), (196, 172)], fill=INK, width=7)
    draw_text(c, "I WAS", 210, 52, px=9)
    draw_text(c, "ASLEEP", 210, 106, px=9)


def draw_scene(c):
    draw_background(c)
    draw_fishbowl(c)
    draw_spill_and_mug(c)
    draw_cat(c)
    draw_speech(c)


def write_png(px, path):
    """Downsample the 2x buffer to 1024x1024 and write a PNG with zlib."""
    out_w = out_h = 1024
    raw = bytearray()
    for y in range(out_h):
        raw.append(0)
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        for x in range(out_w):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            for ch in range(3):
                raw.append((px[i0 + ch] + px[i0 + 3 + ch] +
                            px[i1 + ch] + px[i1 + 3 + ch] + 2) // 4)

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", out_w, out_h,
                                      8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    c = Canvas()
    draw_scene(c)
    parent = os.path.dirname(OUT)
    if parent:
        os.makedirs(parent, exist_ok=True)
    write_png(c.px, OUT)
    os.chmod(OUT, 0o644)


if __name__ == "__main__":
    main()

