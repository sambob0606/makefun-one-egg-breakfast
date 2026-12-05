#!/usr/bin/env python3
"""Generate one plated one-egg breakfast image for the make.fun gate.

The picture is drawn with the Python standard library only. It writes a
1024 by 1024 PNG to /output/entry.png, the artifact path named by the
competition rules.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024
PIXELS = bytearray(W * H * 3)


def clamp(value, lo=0, hi=255):
    if value < lo:
        return lo
    if value > hi:
        return hi
    return int(value)


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    return (
        clamp(lerp(c1[0], c2[0], t)),
        clamp(lerp(c1[1], c2[1], t)),
        clamp(lerp(c1[2], c2[2], t)),
    )


def blend(x, y, color, alpha=1.0):
    if x < 0 or y < 0 or x >= W or y >= H:
        return
    i = (y * W + x) * 3
    if alpha >= 1.0:
        PIXELS[i] = clamp(color[0])
        PIXELS[i + 1] = clamp(color[1])
        PIXELS[i + 2] = clamp(color[2])
        return
    inv = 1.0 - alpha
    PIXELS[i] = clamp(PIXELS[i] * inv + color[0] * alpha)
    PIXELS[i + 1] = clamp(PIXELS[i + 1] * inv + color[1] * alpha)
    PIXELS[i + 2] = clamp(PIXELS[i + 2] * inv + color[2] * alpha)


def fill_background():
    top = (42, 25, 17)
    bottom = (116, 72, 39)
    for y in range(H):
        t = y / (H - 1)
        base = mix(top, bottom, t)
        for x in range(W):
            dx = x - 315
            dy = y - 205
            glow = max(0.0, 1.0 - (dx * dx + dy * dy) / 520000.0) * 22.0
            grain = ((x * 37 + y * 91 + ((x ^ y) >> 3)) & 3) - 1
            wood = math.sin((x * 0.006) + (y * 0.021)) * 2.0
            wood += math.sin((x - y) * 0.004) * 1.2
            blend(x, y, (base[0] + glow + wood + grain,
                         base[1] + glow * 0.72 + wood + grain,
                         base[2] + glow * 0.42 + grain))


def ellipse(cx, cy, rx, ry, color, alpha=1.0, wobble=0.0, phase=0.0,
            inner=None):
    x0 = max(0, int(cx - rx - 4))
    x1 = min(W - 1, int(cx + rx + 4))
    y0 = max(0, int(cy - ry - 4))
    y1 = min(H - 1, int(cy + ry + 4))
    for y in range(y0, y1 + 1):
        ny = (y - cy) / ry
        for x in range(x0, x1 + 1):
            nx = (x - cx) / rx
            r = math.sqrt(nx * nx + ny * ny)
            limit = 1.0
            if wobble:
                angle = math.atan2(ny, nx)
                limit += wobble * math.sin(3.0 * angle + phase)
                limit += 0.025 * math.sin(7.0 * angle + phase * 0.7)
            if r <= limit:
                c = color
                if inner is not None:
                    c = mix(inner, color, min(1.0, r / max(limit, 0.001)))
                blend(x, y, c, alpha)


def rounded_rect(cx, cy, width, height, radius, angle, color, alpha=1.0):
    ca = math.cos(angle)
    sa = math.sin(angle)
    reach = int(math.hypot(width, height) * 0.5 + 4)
    hw = width * 0.5
    hh = height * 0.5
    for y in range(max(0, int(cy - reach)), min(H, int(cy + reach + 1))):
        for x in range(max(0, int(cx - reach)), min(W, int(cx + reach + 1))):
            dx = x - cx
            dy = y - cy
            lx = dx * ca + dy * sa
            ly = -dx * sa + dy * ca
            qx = abs(lx) - (hw - radius)
            qy = abs(ly) - (hh - radius)
            outside = math.hypot(max(qx, 0.0), max(qy, 0.0))
            inside = min(max(qx, qy), 0.0)
            if outside + inside <= radius:
                blend(x, y, color, alpha)


def thick_line(x1, y1, x2, y2, width, color, alpha=1.0):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1)))
    r = width * 0.5
    for s in range(steps + 1):
        t = s / steps
        ellipse(lerp(x1, x2, t), lerp(y1, y2, t), r, r, color, alpha)


def curve(cx, y_start, length, sway, width, color, alpha):
    steps = 90
    for s in range(steps + 1):
        t = s / steps
        x = cx + math.sin(t * math.pi * 2.2) * sway * (0.35 + t)
        y = y_start - t * length
        r = width * (1.0 - 0.45 * t)
        ellipse(x, y, r, r * 0.72, color, alpha * (1.0 - 0.55 * t))


def potato_cube(cx, cy, angle):
    rounded_rect(cx + 3, cy + 5, 44, 33, 9, angle, (92, 48, 20), 0.55)
    rounded_rect(cx, cy, 44, 33, 9, angle, (205, 126, 48))
    rounded_rect(cx - 5, cy - 5, 29, 19, 7, angle, (249, 196, 96), 0.92)
    ellipse(cx + 10, cy + 6, 8, 4, (128, 66, 24), 0.55)
    ellipse(cx - 12, cy + 8, 5, 3, (255, 222, 142), 0.55)


def bean(cx, cy, angle):
    ca = math.cos(angle)
    sa = math.sin(angle)
    ellipse(cx + 2, cy + 3, 20, 12, (84, 32, 18), 0.35)
    ellipse(cx - 5 * ca, cy - 2 * sa, 13, 10, (226, 190, 132))
    ellipse(cx + 6 * ca, cy + 2 * sa, 13, 10, (242, 210, 155))
    ellipse(cx - 5 * ca, cy - 4 * sa, 7, 3, (255, 240, 196), 0.8)


def draw_plate_and_toast():
    ellipse(540, 592, 410, 348, (18, 10, 6), 0.48)
    ellipse(512, 548, 394, 334, (238, 226, 198), inner=(255, 250, 238))
    ellipse(512, 548, 350, 292, (226, 211, 181), 0.72)
    ellipse(512, 548, 322, 266, (247, 238, 216), inner=(255, 252, 242))
    ellipse(390, 410, 150, 54, (255, 255, 248), 0.28)
    ellipse(512, 760, 250, 42, (196, 178, 146), 0.28)

    rounded_rect(526, 606, 624, 372, 74, -0.08, (112, 58, 24), 0.55)
    rounded_rect(514, 592, 612, 362, 72, -0.08, (151, 88, 36))
    rounded_rect(514, 586, 556, 312, 62, -0.08, (239, 190, 111))
    rounded_rect(514, 578, 482, 250, 54, -0.08, (248, 205, 130), 0.72)
    ellipse(430, 716, 120, 22, (255, 226, 150), 0.42)
    ellipse(620, 724, 96, 18, (255, 218, 132), 0.34)
    for x, y in [(300, 690), (360, 724), (660, 704), (716, 650), (286, 612)]:
        ellipse(x, y, 20, 8, (169, 102, 42), 0.5)


def draw_sauce_and_kitchen_bits():
    ellipse(512, 548, 306, 216, (158, 35, 22), wobble=0.075, phase=0.4,
            inner=(236, 96, 36))
    ellipse(430, 500, 150, 82, (244, 116, 43), 0.55, wobble=0.08, phase=1.2)
    ellipse(610, 610, 170, 86, (126, 26, 18), 0.42, wobble=0.07, phase=2.0)
    ellipse(520, 650, 210, 64, (255, 139, 55), 0.32, wobble=0.05, phase=0.8)
    ellipse(338, 516, 74, 96, (176, 42, 24), 0.9, wobble=0.08, phase=1.7)
    ellipse(700, 528, 82, 100, (176, 42, 24), 0.9, wobble=0.08, phase=2.4)
    ellipse(512, 374, 190, 52, (196, 52, 28), 0.82, wobble=0.06, phase=0.9)
    ellipse(438, 724, 92, 34, (176, 42, 24), 0.72, wobble=0.07, phase=1.1)
    for x, y, rx, ry in [(386, 470, 54, 16), (642, 500, 62, 18),
                         (452, 664, 76, 18), (596, 430, 48, 13)]:
        ellipse(x, y, rx, ry, (255, 176, 92), 0.28)
    for x, y in [(356, 596), (414, 496), (474, 684), (560, 612), (646, 548),
                 (706, 620), (330, 486), (690, 438), (520, 452), (600, 690)]:
        ellipse(x, y, 7, 4, (255, 132, 66), 0.5)
        ellipse(x + 11, y + 6, 4, 3, (112, 24, 16), 0.42)

    for x, y, r in [(330, 540, 28), (398, 632, 24), (690, 520, 30),
                    (640, 668, 22), (452, 408, 20), (584, 430, 24)]:
        ellipse(x, y, r, r * 0.72, (205, 52, 30), 0.9)
        ellipse(x - r * 0.25, y - r * 0.25, r * 0.34, r * 0.2,
                (255, 150, 92), 0.55)

    for args in [(350, 470, 430, 430, 13, (45, 126, 55)),
                 (650, 448, 726, 512, 12, (42, 118, 52)),
                 (330, 620, 410, 676, 11, (196, 48, 34)),
                 (628, 646, 704, 612, 11, (214, 66, 38)),
                 (452, 690, 540, 704, 10, (52, 132, 60))]:
        thick_line(args[0], args[1], args[2], args[3], args[4], args[5], 0.92)

    for x, y, a in [(360, 570, 0.4), (414, 452, -0.3), (676, 578, 0.8),
                    (590, 690, -0.5), (472, 656, 0.2), (708, 452, -0.7)]:
        bean(x, y, a)

    for x, y, a in [(286, 528, -0.3), (742, 560, 0.4), (390, 712, 0.2),
                    (654, 712, -0.4), (520, 392, 0.1), (250, 630, 0.5)]:
        potato_cube(x, y, a)

    for x, y in [(382, 520), (438, 610), (604, 470), (668, 624), (520, 704),
                 (306, 650), (716, 500), (478, 438)]:
        ellipse(x, y, 8, 4, (66, 150, 66), 0.9)
        ellipse(x + 7, y + 3, 5, 3, (38, 104, 48), 0.85)


def draw_egg():
    ellipse(526, 516, 166, 116, (74, 24, 12), 0.28, wobble=0.08, phase=0.3)
    ellipse(514, 506, 168, 116, (196, 118, 42), 0.62, wobble=0.11, phase=0.1)
    ellipse(512, 500, 160, 110, (244, 231, 202), wobble=0.07, phase=0.2,
            inner=(255, 251, 238))
    ellipse(430, 506, 88, 58, (250, 242, 222), 0.9, wobble=0.05, phase=1.4)
    ellipse(598, 508, 84, 56, (250, 242, 222), 0.9, wobble=0.05, phase=2.1)
    ellipse(512, 554, 106, 46, (248, 238, 214), 0.88, wobble=0.05, phase=0.6)
    ellipse(448, 468, 72, 34, (255, 255, 248), 0.5, wobble=0.05, phase=1.0)
    ellipse(574, 540, 66, 28, (232, 214, 178), 0.45, wobble=0.05, phase=2.0)
    ellipse(386, 536, 28, 12, (214, 140, 54), 0.5)
    ellipse(638, 512, 24, 10, (214, 140, 54), 0.42)
    for x, y, r in [(428, 522, 8), (590, 472, 6), (548, 558, 5), (470, 556, 4)]:
        ellipse(x, y, r, r * 0.7, (255, 255, 250), 0.55)

    ellipse(512, 502, 66, 62, (218, 96, 0), inner=(255, 176, 32))
    ellipse(512, 500, 52, 48, (255, 150, 18), 0.9, inner=(255, 190, 48))
    ellipse(488, 477, 23, 13, (255, 244, 190), 0.82)
    ellipse(532, 524, 13, 7, (255, 214, 92), 0.42)
    ellipse(512, 548, 42, 12, (176, 76, 0), 0.28)
    for x, y, r in [(552, 540, 10), (572, 558, 9), (590, 578, 8),
                    (604, 596, 7)]:
        ellipse(x, y, r, r * 0.72, (245, 124, 8), 0.88)
    ellipse(612, 604, 24, 13, (248, 139, 18), 0.82)
    ellipse(604, 598, 8, 4, (255, 205, 88), 0.65)


def finish_light():
    for x, y in [(420, 442), (500, 424), (590, 448), (452, 612), (642, 560)]:
        ellipse(x, y, 5, 3, (42, 128, 54), 0.9)
    for x, y in [(386, 560), (626, 500), (548, 664), (466, 486), (692, 650)]:
        ellipse(x, y, 3, 2, (190, 28, 18), 0.9)
        ellipse(x + 8, y + 5, 2, 2, (35, 22, 16), 0.75)

    curve(452, 398, 132, 20, 9, (255, 250, 238), 0.1)
    curve(524, 390, 150, 26, 11, (255, 252, 244), 0.12)
    curve(596, 402, 122, 18, 8, (255, 250, 238), 0.09)

    for y in range(H):
        for x in range(W):
            i = (y * W + x) * 3
            dx = (x - 512) / 512.0
            dy = (y - 512) / 512.0
            vignette = 1.0 - 0.16 * max(0.0, dx * dx + dy * dy - 0.35)
            grain = (((x * 31 + y * 17 + ((x ^ y) >> 4)) & 3) - 1)
            PIXELS[i] = clamp(PIXELS[i] * vignette + grain)
            PIXELS[i + 1] = clamp(PIXELS[i + 1] * vignette + grain)
            PIXELS[i + 2] = clamp(PIXELS[i + 2] * vignette + grain)


def png_bytes():
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(PIXELS[y * stride:(y + 1) * stride])

    def chunk(kind, data):
        return (struct.pack('>I', len(data)) + kind + data +
                struct.pack('>I', zlib.crc32(kind + data) & 0xffffffff))

    ihdr = struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) +
            chunk(b'IDAT', zlib.compress(bytes(raw), 9)) +
            chunk(b'IEND', b''))


def main():
    fill_background()
    rounded_rect(150, 900, 430, 150, 36, -0.18, (214, 190, 150), 0.16)
    draw_plate_and_toast()
    draw_sauce_and_kitchen_bits()
    draw_egg()
    finish_light()

    output = os.environ.get('ENTRY_PNG', '/output/entry.png')
    folder = os.path.dirname(output)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(output, 'wb') as fh:
        fh.write(png_bytes())


if __name__ == '__main__':
    main()
