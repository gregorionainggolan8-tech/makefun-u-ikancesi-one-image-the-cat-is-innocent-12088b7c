#!/usr/bin/env python3
"""One Image: The Cat Is Innocent.

A grey cat sits up very straight, halo on, eyes huge and blameless --
while a goldfish tail still wiggles out of the corner of its mouth and
the empty fishbowl drips beside it, wet pawprints leading straight to
the suspect. Pure stdlib: a tiny scanline rasteriser renders at 2x and
box-downsamples for anti-aliasing, then writes a PNG by hand.
"""
import math
import os
import struct
import zlib

W = H = 1024
S = 2                      # supersample factor
IW, IH = W * S, H * S
buf = bytearray(IW * IH * 3)


def put_span(y, x0, x1, rgb):
    if y < 0 or y >= IH:
        return
    x0 = max(0, x0)
    x1 = min(IW - 1, x1)
    if x1 < x0:
        return
    i = (y * IW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(rgb) * (x1 - x0 + 1)


def rect(x, y, w, h, rgb):
    for yy in range(int(y * S), int((y + h) * S)):
        put_span(yy, int(x * S), int((x + w) * S) - 1, rgb)


def ellipse(cx, cy, rx, ry, rgb):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        put_span(yy, int(cx - dx), int(cx + dx), rgb)


def ring(cx, cy, rx, ry, thick, rgb):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    irx, iry = rx - thick * S, ry - thick * S
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        ti = (yy - cy) / iry if iry else 2
        if abs(ti) < 1:
            di = irx * math.sqrt(1 - ti * ti)
            put_span(yy, int(cx - dx), int(cx - di), rgb)
            put_span(yy, int(cx + di), int(cx + dx), rgb)
        else:
            put_span(yy, int(cx - dx), int(cx + dx), rgb)


def poly(points, rgb):
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= yy < y1) or (y1 <= yy < y0):
                xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            put_span(yy, int(xs[i]), int(xs[i + 1]), rgb)


def line(x0, y0, x1, y1, thick, rgb):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * 2))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                thick / 2, thick / 2, rgb)


def arc(cx, cy, r, a0, a1, thick, rgb):
    steps = max(8, int(abs(a1 - a0) * r / 3))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        ellipse(cx + r * math.cos(a), cy + r * math.sin(a),
                thick / 2, thick / 2, rgb)


# palette
WALL = (23, 63, 79)
WALL_D = (16, 47, 60)
CREAM = (250, 238, 205)
FLOOR = (222, 164, 96)
FLOOR_D = (198, 140, 74)
GREY = (138, 147, 166)
GREY_D = (104, 113, 132)
GREY_DD = (74, 82, 100)
WHITE = (252, 250, 244)
PINK = (244, 164, 178)
GOLD = (245, 176, 65)
GOLD_D = (222, 138, 32)
GLASS = (168, 216, 232)
WATER = (92, 178, 214)
WET = (52, 110, 130)
INK = (38, 42, 54)


def scene():
    # wall + floor
    rect(0, 0, W, 712, WALL)
    rect(0, 712, W, H - 712, FLOOR)
    rect(0, 700, W, 14, WALL_D)
    for x in range(0, W + 1, 128):
        line(x, 714, x - 60, H, 4, FLOOR_D)
    line(0, 820, W, 820, 4, FLOOR_D)
    line(0, 940, W, 940, 4, FLOOR_D)
    # innocent spotlight
    ellipse(408, 470, 360, 400, (33, 82, 99))
    ellipse(408, 470, 300, 345, (44, 99, 116))

    # ---- fishbowl on a stand, right side, EMPTY ----
    rect(716, 688, 190, 18, (120, 76, 44))          # tabletop
    rect(742, 706, 16, 150, (100, 62, 36))
    rect(864, 706, 16, 150, (100, 62, 36))
    ellipse(811, 548, 148, 148, GLASS)              # bowl
    ellipse(811, 548, 132, 132, (196, 232, 244))
    # low leftover water at the bottom of the bowl
    poly([(700, 612), (922, 612), (880, 672), (742, 672)], WATER)
    ellipse(811, 612, 111, 16, WATER)
    ellipse(811, 430, 96, 20, WHITE)                # rim opening
    ellipse(811, 430, 84, 14, (120, 190, 220))
    arc(745, 520, 92, math.radians(150), math.radians(215), 12, WHITE)
    # drips + puddle under the bowl
    ellipse(700, 700, 7, 13, WATER)
    ellipse(905, 716, 6, 11, WATER)
    ellipse(811, 880, 150, 30, WET)
    ellipse(811, 874, 120, 22, WATER)

    # wet pawprints: bowl -> cat (the visual path of the crime)
    for (px, py, a) in [(688, 938, -0.4), (604, 962, 0.3),
                        (524, 940, -0.35)]:
        ellipse(px, py, 17, 13, WET)
        for k in (-1, 0, 1):
            ellipse(px + k * 15 + 6 * math.sin(a), py - 17, 6.5, 8, WET)

    # ---- the cat: sitting up very, very straight ----
    # tail curled neatly around the front
    arc(408, 806, 196, math.radians(15), math.radians(168), 46, GREY_D)
    arc(408, 806, 196, math.radians(15), math.radians(60), 46, GREY_DD)
    # body
    ellipse(408, 700, 168, 190, GREY)
    ellipse(408, 736, 104, 140, WHITE)              # chest
    # haunches + neat front paws together
    ellipse(272, 836, 74, 58, GREY)
    ellipse(544, 836, 74, 58, GREY)
    ellipse(366, 872, 46, 30, WHITE)
    ellipse(450, 872, 46, 30, WHITE)
    line(366, 852, 366, 884, 5, GREY_D)
    line(450, 852, 450, 884, 5, GREY_D)
    # front legs straight down, side by side (butter wouldn't melt)
    rect(336, 700, 52, 168, GREY)
    rect(428, 700, 52, 168, GREY)
    ellipse(362, 872, 40, 26, WHITE)
    ellipse(454, 872, 40, 26, WHITE)

    # ears
    poly([(252, 330), (268, 158), (392, 252)], GREY)
    poly([(564, 330), (548, 158), (424, 252)], GREY)
    poly([(282, 302), (292, 206), (362, 262)], PINK)
    poly([(534, 302), (524, 206), (454, 262)], PINK)
    # head
    ellipse(408, 408, 206, 188, GREY)
    # forehead stripes
    for dx in (-64, 0, 64):
        line(408 + dx, 232, 408 + dx, 292, 17, GREY_D)
    # cheek stripes
    line(214, 430, 272, 448, 14, GREY_D)
    line(602, 430, 544, 448, 14, GREY_D)
    # muzzle
    ellipse(408, 508, 104, 72, WHITE)
    # huge blameless eyes, looking up at the viewer
    for ex in (322, 494):
        ellipse(ex, 404, 52, 62, WHITE)
        ellipse(ex, 398, 34, 46, (52, 130, 92))     # green iris
        ellipse(ex, 398, 17, 34, INK)               # pupil
        ellipse(ex - 12, 374, 11, 14, WHITE)        # highlight
        ellipse(ex + 13, 420, 6, 8, WHITE)
    # raised innocent brows
    arc(322, 330, 46, math.radians(205), math.radians(335), 10, GREY_DD)
    arc(494, 330, 46, math.radians(205), math.radians(335), 10, GREY_DD)
    # nose + tiny polite smile
    poly([(388, 478), (428, 478), (408, 500)], PINK)
    arc(382, 498, 27, math.radians(15), math.radians(140), 7, INK)
    arc(434, 498, 27, math.radians(40), math.radians(165), 7, INK)
    # rosy cheeks: the picture of innocence
    ellipse(268, 492, 34, 20, (240, 178, 186))
    ellipse(548, 492, 34, 20, (240, 178, 186))
    # whiskers
    for (x0, y0, x1, y1) in [(300, 492, 196, 470), (300, 516, 200, 522),
                             (300, 540, 214, 572)]:
        line(x0, y0, x1, y1, 6, WHITE)

    # ---- THE CLUE: goldfish tail wiggling out of the mouth ----
    # forked tail fin poking from the right corner of the mouth:
    # narrow base at the lips, two curved pointed lobes, notch between
    poly([(466, 518), (520, 478), (572, 452), (620, 436), (606, 486),
          (578, 522), (550, 542), (578, 572), (604, 612), (614, 656),
          (562, 632), (514, 596), (472, 564)], GOLD)
    # fin rays fanning from the base
    for (tx, ty) in [(596, 462), (566, 512), (566, 578), (588, 630)]:
        line(492, 540, tx, ty, 7, GOLD_D)
    ellipse(474, 541, 24, 21, GOLD_D)               # fish body stub
    ellipse(474, 541, 13, 12, GOLD)
    # wiggle motion arcs clear of the bowl
    arc(636, 470, 34, math.radians(-60), math.radians(35), 9, CREAM)
    arc(636, 624, 34, math.radians(-35), math.radians(60), 9, CREAM)
    # one guilty droplet on the chin
    ellipse(452, 596, 8, 13, WATER)

    # ---- halo, slightly tilted, sparkles ----
    ring(408, 128, 118, 30, 17, GOLD)
    ring(408, 128, 118, 30, 7, (255, 214, 110))
    for (sx, sy, r) in [(238, 128, 17), (580, 104, 14), (408, 52, 12),
                        (168, 238, 11), (648, 226, 11)]:
        poly([(sx, sy - r), (sx + r // 3, sy - r // 3), (sx + r, sy),
              (sx + r // 3, sy + r // 3), (sx, sy + r),
              (sx - r // 3, sy + r // 3), (sx - r, sy),
              (sx - r // 3, sy - r // 3)], CREAM)


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * IW * 3
        r1 = (2 * y + 1) * IW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] +
                          buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] +
                          buf[i1 + 2] + buf[i1 + 5]) >> 2
    return out


def write_png(path, pixels):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    scene()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downsample())


if __name__ == "__main__":
    main()
