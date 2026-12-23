#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug

A single square illustration, rasterized from scratch with the Python
standard library only (no PIL, no dependencies). Shapes are painted as
scanline spans on a 2x supersampled canvas, box-downsampled to
1024x1024, and encoded as PNG with zlib. Fully deterministic:
byte-identical output on every run.
"""
import math
import os
import struct
import zlib

SS = 2                      # supersampling factor
SIZE = 1024
W = SIZE * SS
INK = (74, 47, 36)          # warm brown used for outlines
px = bytearray(W * W * 3)


def _span(y, x0, x1, c):
    if y < 0 or y >= W:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    px[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, c):
    x0, y0, x1, y1 = int(x0 * SS), int(y0 * SS), int(x1 * SS), int(y1 * SS)
    for y in range(max(0, y0), min(W, y1 + 1)):
        _span(y, x0, x1, c)


def vgrad(x0, y0, x1, y1, top, bottom):
    """Vertical gradient rectangle."""
    steps = max(1, int(y1 - y0))
    for i in range(steps + 1):
        t = i / steps
        c = tuple(round(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
        rect(x0, y0 + i, x1, y0 + i + 1, c)


def ell(cx, cy, rx, ry, c):
    cx, cy, rx, ry = cx * SS, cy * SS, max(1.0, rx * SS), max(1.0, ry * SS)
    for dy in range(-int(ry), int(ry) + 1):
        t = 1.0 - (dy / ry) ** 2
        if t < 0:
            continue
        dx = rx * math.sqrt(t)
        _span(int(cy) + dy, int(cx - dx), int(cx + dx), c)


def oell(cx, cy, rx, ry, c, w=5, ink=INK):
    """Ellipse with an ink outline."""
    ell(cx, cy, rx + w, ry + w, ink)
    ell(cx, cy, rx, ry, c)


def ring(cx, cy, rx, ry, w, c):
    cx, cy, rx, ry, w = cx * SS, cy * SS, rx * SS, ry * SS, w * SS
    irx, iry = max(1.0, rx - w), max(1.0, ry - w)
    for dy in range(-int(ry), int(ry) + 1):
        t = 1.0 - (dy / ry) ** 2
        if t < 0:
            continue
        dx = rx * math.sqrt(t)
        y = int(cy) + dy
        ti = 1.0 - (dy / iry) ** 2
        if ti <= 0:
            _span(y, int(cx - dx), int(cx + dx), c)
        else:
            idx = irx * math.sqrt(ti)
            _span(y, int(cx - dx), int(cx - idx), c)
            _span(y, int(cx + idx), int(cx + dx), c)


def poly(pts, c):
    pts = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(W, int(max(ys)) + 1)):
        xs = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, int(xs[i]), int(xs[i + 1]), c)


def disc(cx, cy, r, c):
    ell(cx, cy, r, r, c)


def line(p0, p1, w, c):
    """Thick round-capped segment."""
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    d = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / d * w / 2, dx / d * w / 2
    poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
          (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], c)
    disc(x0, y0, w / 2, c)
    disc(x1, y1, w / 2, c)


def stroke(pts, w, c):
    """Thick polyline through sampled points."""
    for a, b in zip(pts, pts[1:]):
        line(a, b, w, c)


def curve(pts, w, c):
    """Smooth thick stroke: Catmull-Rom spline through pts."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(len(p) - 3):
        p0, p1, p2, p3 = p[i], p[i + 1], p[i + 2], p[i + 3]
        steps = max(4, int(math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / 6))
        for s in range(steps):
            t = s / steps
            t2, t3 = t * t, t * t * t
            out.append(tuple(
                0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t
                       + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                       + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3)
                for k in (0, 1)))
    out.append(pts[-1])
    stroke(out, w, c)


def arc(cx, cy, rx, ry, a0, a1, w, c):
    """Elliptical arc stroke, angles in degrees (0 = right, CCW positive
    in math convention but y grows downward, so positive sweeps clockwise
    on screen)."""
    steps = max(8, int(abs(a1 - a0) / 3))
    pts = [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / steps)),
            cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / steps)))
           for i in range(steps + 1)]
    stroke(pts, w, c)


def blend_ell(cx, cy, rx, ry, c, alpha):
    """Translucent ellipse (soft shadows, glosses, light patches)."""
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for dy in range(-int(ry), int(ry) + 1):
        t = 1.0 - (dy / ry) ** 2
        if t < 0:
            continue
        dx = rx * math.sqrt(t)
        y = int(cy) + dy
        if y < 0 or y >= W:
            continue
        for x in range(max(0, int(cx - dx)), min(W, int(cx + dx) + 1)):
            i = (y * W + x) * 3
            for k in range(3):
                px[i + k] = int(px[i + k] * (1 - alpha) + c[k] * alpha)


def heart(cx, cy, s, c):
    pts = []
    for i in range(48):
        t = 2 * math.pi * i / 48
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t)
             - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * s / 16, cy - y * s / 16))
    poly(pts, c)


def sparkle(cx, cy, s, c):
    poly([(cx, cy - s), (cx + s * 0.22, cy - s * 0.22), (cx + s, cy),
          (cx + s * 0.22, cy + s * 0.22), (cx, cy + s),
          (cx - s * 0.22, cy + s * 0.22), (cx - s, cy),
          (cx - s * 0.22, cy - s * 0.22)], c)


def leaf(cx, cy, length, angle, c, width=0.34):
    """Pointed leaf shape rotated by angle degrees."""
    a = math.radians(angle)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for side in (1, -1):
        rng = range(13) if side == 1 else range(12, -1, -1)
        for i in rng:
            t = i / 12
            lx = (t - 0.5) * length
            ly = side * math.sin(math.pi * t) * length * width / 2
            pts.append((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca))
    poly(pts, c)


def bean(cx, cy, angle, c=(110, 66, 38)):
    """A coffee bean: rotated ellipse with a centre crease."""
    a = math.radians(angle)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for i in range(28):
        t = 2 * math.pi * i / 28
        lx, ly = 17 * math.cos(t), 11 * math.sin(t)
        pts.append((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca))
    poly(pts, c)
    crease = []
    for i in range(9):
        t = i / 8
        lx = (t - 0.5) * 30
        ly = math.sin(t * math.pi * 2) * 3.5
        crease.append((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca))
    stroke(crease, 3.5, (74, 42, 24))


def paw_print(cx, cy, s, c, angle=0):
    a = math.radians(angle)
    ca, sa = math.cos(a), math.sin(a)

    def rot(dx, dy):
        return cx + dx * ca - dy * sa, cy + dx * sa + dy * ca

    ex, ey = rot(0, s * 0.25)
    ell(ex, ey, s * 0.52, s * 0.42, c)
    for dx, dy in ((-0.62, -0.28), (-0.22, -0.52), (0.22, -0.52), (0.62, -0.28)):
        tx, ty = rot(dx * s, dy * s)
        ell(tx, ty, s * 0.2, s * 0.26, c)


# ---------------------------------------------------------------- scene
def draw():
    GREY = (148, 154, 168)
    GREY_D = (104, 110, 128)
    CREAM = (248, 244, 234)

    # ---- kitchen wall
    vgrad(0, 0, 1024, 396, (214, 226, 206), (196, 214, 192))
    rect(0, 368, 1024, 398, (240, 236, 224))           # baseboard
    line((0, 398), (1024, 398), 6, (150, 158, 146))

    # window with morning light, top-left
    rect(84, 64, 344, 330, (120, 92, 64))
    rect(102, 82, 326, 312, (186, 224, 238))
    disc(272, 138, 32, (255, 216, 96))
    for cx, cy, s in ((152, 150, 30), (188, 140, 38), (164, 250, 26),
                      (200, 242, 32)):
        ell(cx, cy, s, s * 0.55, (255, 252, 246))
    line((214, 82), (214, 312), 9, (120, 92, 64))
    line((102, 198), (326, 198), 9, (120, 92, 64))
    rect(70, 330, 358, 354, (150, 114, 78))
    poly([(128, 330), (138, 288), (182, 288), (192, 330)], (198, 106, 70))
    for ang in (-125, -90, -55):
        leaf(160 + 26 * math.cos(math.radians(ang)),
             286 + 26 * math.sin(math.radians(ang)), 72, ang, (88, 162, 96))

    # framed fish picture + plain wall clock, right
    rect(596, 84, 790, 256, (120, 92, 64))
    rect(612, 100, 774, 240, (244, 238, 222))
    ell(682, 170, 58, 34, (96, 160, 190))              # fish body
    poly([(732, 170), (762, 140), (762, 200)], (96, 160, 190))
    disc(652, 160, 6, INK)
    arc(682, 170, 34, 30, -60, 60, 5, (70, 128, 156))
    oell(898, 158, 72, 72, (252, 250, 244), 7)
    line((898, 158), (898, 112), 8, INK)
    line((898, 158), (934, 178), 8, INK)
    disc(898, 158, 8, (214, 96, 84))

    # ---- tiled floor in perspective
    vgrad(0, 398, 1024, 1024, (226, 196, 160), (204, 168, 128))
    for y in (452, 528, 628, 756, 916):
        line((0, y), (1024, y), 5, (178, 144, 108))
    for i in range(-3, 9):
        line((512 + i * 96, 398), (512 + i * 230, 1024), 5, (178, 144, 108))
    # sun patch spilling from the window
    blend_ell(400, 590, 300, 200, (255, 238, 190), 0.40)

    # ---- round rug under the cat
    blend_ell(372, 856, 318, 104, (120, 84, 56), 0.30)
    oell(372, 838, 310, 108, (206, 120, 92), 6)
    ring(372, 838, 262, 88, 16, (232, 168, 128))
    ring(372, 838, 196, 62, 12, (186, 96, 74))

    # ---- tail curled neatly around the front paws
    curve([(512, 780), (566, 856), (470, 906), (330, 904), (238, 862)],
          52, GREY)
    curve([(512, 780), (566, 856), (470, 906), (330, 904), (238, 862)],
          52, GREY)
    for tx, ty in ((540, 836), (462, 884), (352, 888)):
        line((tx, ty - 20), (tx + 8, ty + 20), 12, GREY_D)

    # ---- cat body, sitting very properly
    oell(376, 688, 168, 196, GREY, 6)
    ell(376, 716, 96, 142, CREAM)                      # chest
    for sx, sy in ((252, 620), (244, 700), (500, 620), (508, 700)):
        arc(sx, sy, 34, 52, -50, 50, 11, GREY_D) if sx > 376 else \
            arc(sx, sy, 34, 52, 130, 230, 11, GREY_D)
    # front legs straight down, paws together: the picture of innocence
    for lx in (330, 422):
        oell(lx, 796, 36, 92, GREY, 5)
        oell(lx, 876, 42, 26, CREAM, 5)
        for dx in (-16, 0, 16):
            line((lx + dx, 864), (lx + dx, 882), 5, (170, 160, 148))

    # ---- ears
    for pts, inner in (
            ([(268, 420), (252, 268), (392, 344)], [(292, 396), (286, 312), (362, 356)]),
            ([(484, 420), (500, 268), (360, 344)], [(460, 396), (466, 312), (390, 356)])):
        poly(pts, GREY)
        stroke(pts + [pts[0]], 8, INK)
        poly(inner, (246, 178, 172))

    # ---- head, tilted ever so slightly, maximum innocence
    oell(376, 462, 156, 140, GREY, 6)
    ell(376, 532, 86, 56, CREAM)                       # muzzle
    for dx in (-44, 0, 44):                            # forehead stripes
        line((376 + dx, 336), (376 + dx, 378), 12, GREY_D)
    # huge round eyes gazing up at the viewer
    for ex in (312, 440):
        oell(ex, 458, 40, 46, (255, 255, 252), 5)
        ell(ex, 452, 24, 30, (64, 96, 72))
        ell(ex, 452, 13, 20, (34, 36, 34))
        disc(ex - 9, 438, 8, (255, 255, 255))
        disc(ex + 10, 468, 4, (255, 255, 255))
    arc(312, 398, 42, 26, 200, 340, 8, GREY_D)         # raised brows
    arc(440, 398, 42, 26, 200, 340, 8, GREY_D)
    poly([(362, 514), (390, 514), (376, 530)], (232, 128, 140))  # nose
    curve([(376, 530), (376, 542), (360, 550), (348, 542)], 6, INK)
    curve([(376, 530), (376, 542), (392, 550), (404, 542)], 6, INK)
    ell(282, 518, 30, 16, (248, 176, 164))             # blush
    ell(470, 518, 30, 16, (248, 176, 164))
    for side in (-1, 1):                               # whiskers
        for i, dy in enumerate((-14, 2, 18)):
            line((376 + side * 74, 522 + dy),
                 (376 + side * 168, 510 + dy * 2), 4, (240, 238, 232))

    # ---- the coffee spill, spreading from the fallen mug
    blend_ell(742, 902, 250, 66, (110, 72, 44), 0.25)
    poly([(596, 852), (668, 812), (782, 806), (884, 838), (924, 892),
          (872, 944), (736, 962), (624, 936), (580, 894)], (110, 66, 38))
    poly([(640, 862), (730, 836), (836, 848), (872, 888), (800, 924),
          (684, 918), (628, 892)], (132, 82, 46))
    curve([(656, 872), (740, 852), (824, 864)], 9, (196, 142, 96))
    curve([(690, 912), (776, 900), (838, 908)], 7, (196, 142, 96))
    for dx, dy, r in ((566, 902, 13), (540, 862, 9), (946, 856, 11),
                      (966, 910, 8), (700, 976, 10), (852, 972, 8)):
        disc(dx, dy, r, (110, 66, 38))                 # droplets
    paw_print(578, 888, 34, (86, 50, 28), angle=-24)   # one guilty print

    # ---- the knocked-over mug, on its side, mouth toward the cat
    blend_ell(796, 884, 150, 44, (110, 72, 44), 0.30)
    arc(832, 734, 42, 36, 190, 350, 15, INK)           # handle, up in the air
    arc(832, 734, 42, 36, 190, 350, 8, (44, 140, 152))
    poly([(692, 700), (872, 736), (856, 892), (676, 850)], (44, 140, 152))
    stroke([(692, 700), (872, 736), (856, 892), (676, 850), (692, 700)], 7, INK)
    poly([(716, 712), (760, 720), (748, 862), (706, 852)], (84, 172, 182))
    paw_print(792, 796, 42, (248, 244, 234), angle=14)  # mug logo
    ell(684, 776, 40, 78, (240, 236, 226))             # rim
    ring(684, 776, 46, 84, 8, INK)
    ell(684, 776, 28, 64, (96, 56, 32))                # last of the coffee
    ell(676, 748, 12, 26, (140, 92, 54))
    curve([(660, 838), (636, 862), (612, 872)], 10, (110, 66, 38))  # drip

    # ---- an untouched yarn ball, far from the scene of the crime
    blend_ell(128, 906, 62, 18, (120, 84, 56), 0.30)
    oell(128, 868, 54, 54, (214, 96, 116), 5)
    for a0 in (200, 250, 300):
        arc(128, 868, 50, 50, a0, a0 + 120, 6, (178, 70, 92))
    curve([(176, 900), (238, 928), (300, 912), (352, 936)], 6, (214, 96, 116))

    sparkle(560, 420, 18, (240, 186, 92))
    sparkle(934, 560, 15, (240, 186, 92))



def render():
    draw()
    # box-downsample SS x SS -> SIZE x SIZE
    out = bytearray(SIZE * SIZE * 3)
    for y in range(SIZE):
        for x in range(SIZE):
            o = (y * SIZE + x) * 3
            for k in range(3):
                total = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * W + x * SS) * 3 + k
                    for dx in range(SS):
                        total += px[base + dx * 3]
                out[o + k] = total // (SS * SS)
    raw = b"".join(b"\x00" + bytes(out[y * SIZE * 3:(y + 1) * SIZE * 3])
                   for y in range(SIZE))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    data = render()
    written = []
    # Primary contract location for the judge.
    try:
        os.makedirs("/output", exist_ok=True)
        with open("/output/entry.png", "wb") as f:
            f.write(data)
        written.append("/output/entry.png")
    except OSError:
        pass
    # Best-effort copy beside this script (the repo dir may be read-only
    # in the judging environment, hence the guard).
    try:
        here = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "entry.png")
        with open(here, "wb") as f:
            f.write(data)
        written.append(here)
    except OSError:
        pass
    print("wrote %d bytes to %s" % (len(data), ", ".join(written) or "nowhere"))


if __name__ == "__main__":
    main()
