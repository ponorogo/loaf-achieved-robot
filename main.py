"""Loaf Achieved: A Flour-Dusted Robot's First Sourdough.

Pure standard library. A small supersampling rasterizer (scanline polygon
fill, ellipse spans, capsule strokes, Catmull-Rom blobs) draws one
deterministic 1024x1024 cartoon PNG: a tiny kitchen robot, dusted white
from its fight with the flour sack, proudly hoisting a lopsided sourdough
that is sagging off the board while the cat watches.

Writes entry.png to $MAKEFUN_OUTPUT_DIR, else /output.
"""
import math
import os
import struct
import zlib

SS = 2                      # supersampling factor
W = H = 1024 * SS           # internal canvas; downsampled to 1024
PIX = bytearray(W * H * 3)

# ------------------------------------------------------------------ palette
INK    = (74, 44, 26)       # warm dark-brown outline
CREAM  = (255, 243, 224)
PEACH  = (255, 224, 189)
TEAL   = (43, 133, 131)
TEAL_D = (30, 96, 97)
MINT   = (168, 216, 200)
AMBER  = (255, 176, 32)
PINK   = (244, 141, 128)
RED    = (199, 62, 52)
WHITE  = (255, 252, 246)
FLOUR  = (253, 250, 242)
CRUST  = (201, 118, 44)
CRUST_D = (160, 84, 32)
CRUMB  = (246, 217, 168)
WOOD   = (176, 106, 59)
WOOD_D = (140, 78, 40)
SACK   = (222, 196, 152)
CAT    = (240, 150, 80)
CAT_D  = (205, 110, 52)


def _s(v):
    return v * SS


# ------------------------------------------------------------------ spans
def span(x0, x1, y, color, alpha=255):
    """Fill one horizontal run (internal coords, inclusive)."""
    if y < 0 or y >= H:
        return
    x0 = max(0, int(round(x0)))
    x1 = min(W - 1, int(round(x1)))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 255:
        PIX[i:i + n * 3] = bytes(color) * n
    elif alpha > 0:
        inv = 255 - alpha
        r, g, b = color
        for j in range(i, i + n * 3, 3):
            PIX[j] = (r * alpha + PIX[j] * inv) // 255
            PIX[j + 1] = (g * alpha + PIX[j + 1] * inv) // 255
            PIX[j + 2] = (b * alpha + PIX[j + 2] * inv) // 255


def rect(x0, y0, x1, y1, color, alpha=255):
    for y in range(int(round(_s(y0))), int(round(_s(y1))) + 1):
        span(_s(x0), _s(x1), y, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=255):
    cx, cy, rx, ry = _s(cx), _s(cy), _s(rx), _s(ry)
    y0, y1 = int(cy - ry), int(cy + ry)
    for y in range(y0, y1 + 1):
        t = (y - cy) / ry if ry else 0.0
        if -1.0 <= t <= 1.0:
            dx = rx * math.sqrt(1.0 - t * t)
            span(cx - dx, cx + dx, y, color, alpha)


def poly(points, color, alpha=255):
    """Scanline even-odd polygon fill; points in 1024-space."""
    pts = [(_s(x), _s(y)) for x, y in points]
    ys = [p[1] for p in pts]
    y0, y1 = max(0, int(min(ys))), min(H - 1, int(max(ys)))
    n = len(pts)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x_a, y_a = pts[i]
            x_b, y_b = pts[(i + 1) % n]
            if (y_a <= yc < y_b) or (y_b <= yc < y_a):
                xs.append(x_a + (yc - y_a) * (x_b - x_a) / (y_b - y_a))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(xs[i], xs[i + 1], y, color, alpha)


def blob(points, color, alpha=255, outline=0, ink=INK):
    """Closed Catmull-Rom spline through points -> smooth cartoon blob."""
    pts = list(points)
    n = len(pts)
    curve = []
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        for k in range(10):
            t = k / 10.0
            t2, t3 = t * t, t * t * t
            curve.append((
                0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
                0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3),
            ))
    if outline:
        stroke(curve + [curve[0]], outline * 2, ink, alpha)
    poly(curve, color, alpha)


def stroke(points, width, color, alpha=255):
    """Thick polyline with round joints (capsule segments)."""
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
              (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], color, alpha)
        ellipse(x0, y0, width / 2, width / 2, color, alpha)
    ellipse(points[-1][0], points[-1][1], width / 2, width / 2, color, alpha)


def outlined_ellipse(cx, cy, rx, ry, color, outline=6, alpha=255, ink=INK):
    if outline:
        ellipse(cx, cy, rx + outline, ry + outline, ink, alpha)
    ellipse(cx, cy, rx, ry, color, alpha)


def rrect(x0, y0, x1, y1, r, color, alpha=255, outline=0, ink=INK):
    def pts(a, b, c, d, rr):
        out = []
        for cx, cy, start in ((c - rr, b + rr, -90), (c - rr, d - rr, 0),
                              (a + rr, d - rr, 90), (a + rr, b + rr, 180)):
            for k in range(7):
                ang = math.radians(start + k * 15)
                out.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
        return out
    if outline:
        poly(pts(x0 - outline, y0 - outline, x1 + outline, y1 + outline,
                 r + outline), ink, alpha)
    poly(pts(x0, y0, x1, y1, r), color, alpha)


def arc(cx, cy, rx, ry, a0, a1, width, color, alpha=255):
    steps = max(8, int(abs(a1 - a0) / 6))
    pts = []
    for k in range(steps + 1):
        ang = math.radians(a0 + (a1 - a0) * k / steps)
        pts.append((cx + rx * math.cos(ang), cy + ry * math.sin(ang)))
    stroke(pts, width, color, alpha)


def glow(cx, cy, rx, ry, color, peak=90, rings=7):
    for i in range(rings, 0, -1):
        t = i / rings
        ellipse(cx, cy, rx * t, ry * t, color, int(peak * (1 - t) ** 1.5) + 4)


def speckle(cx, cy, rx, ry, count, color, seed, rmin=1.5, rmax=4.0, alpha=200):
    """Deterministic flour-dust dots inside an ellipse."""
    state = seed
    for _ in range(count):
        state = (state * 1103515245 + 12345) % (2 ** 31)
        a = state / 2 ** 31 * 2 * math.pi
        state = (state * 1103515245 + 12345) % (2 ** 31)
        d = math.sqrt(state / 2 ** 31)
        state = (state * 1103515245 + 12345) % (2 ** 31)
        r = rmin + (rmax - rmin) * (state / 2 ** 31)
        ellipse(cx + rx * d * math.cos(a), cy + ry * d * math.sin(a),
                r, r * 0.8, color, alpha)


def sparkle(cx, cy, r, color=(255, 226, 140)):
    poly([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
          (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
          (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
          (cx - r * 0.22, cy - r * 0.22)], color)


def handprint(cx, cy, scale, color, alpha, rot=0.0):
    """Palm + four finger ovals: the floury evidence."""
    ca, sa = math.cos(rot), math.sin(rot)

    def place(dx, dy):
        return cx + (dx * ca - dy * sa) * scale, cy + (dx * sa + dy * ca) * scale

    px, py = place(0, 6)
    ellipse(px, py, 13 * scale, 15 * scale, color, alpha)
    for dx, dy, r in ((-14, -10, 5), (-5, -16, 5.5), (5, -16, 5.5), (14, -9, 4.6)):
        fx, fy = place(dx, dy)
        ellipse(fx, fy, r * scale, r * 1.5 * scale, color, alpha)
    tx, ty = place(19, 6)
    ellipse(tx, ty, 5 * scale, 8 * scale, color, alpha)


# ------------------------------------------------------------------ scene
def background():
    # warm wall gradient
    top, bottom = (250, 222, 178), (240, 183, 124)
    for y in range(int(_s(762))):
        t = y / _s(762)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        span(0, W - 1, y, c)
    # floor boards
    rect(0, 762, 1024, 1024, WOOD)
    for i, y in enumerate(range(762, 1024, 52)):
        rect(0, y, 1024, y + 4, WOOD_D)
        for x in ((i * 317) % 900 + 60, (i * 317) % 900 + 560):
            rect(x, y, x + 4, y + 52, WOOD_D)
    rect(0, 748, 1024, 766, (255, 238, 210))          # baseboard
    glow(480, 420, 620, 520, (255, 214, 150), peak=70)  # warm centre light

    # window, left: morning light and a checked curtain
    rrect(64, 84, 292, 356, 26, (146, 90, 52), outline=7)
    rrect(82, 102, 274, 338, 18, (255, 226, 160))
    glow(178, 200, 130, 130, (255, 244, 200), peak=110)
    ellipse(150, 168, 34, 34, (255, 214, 110))        # sun
    blob([(96, 300), (150, 262), (214, 292), (262, 268), (274, 338), (82, 338)],
         (150, 176, 110))
    rect(170, 102, 186, 338, (146, 90, 52))
    rect(82, 212, 274, 228, (146, 90, 52))
    for x in range(64, 292, 28):                      # curtain valance
        ellipse(x + 14, 96, 17, 22, RED)
    rect(52, 352, 304, 372, (146, 90, 52))            # sill
    blob([(220, 320), (256, 320), (250, 352), (226, 352)], TEAL, outline=4)       # herb pot
    for dx, dy in ((-12, -22), (0, -30), (12, -22)):
        ellipse(238 + dx, 322 + dy, 9, 14, (96, 160, 92))

    # shelf with jars, right
    rect(688, 196, 972, 214, WOOD_D)
    rect(688, 196, 972, 204, WOOD)
    for x, w, h, c in ((716, 44, 62, (233, 196, 130)), (782, 38, 50, (214, 120, 84)),
                       (838, 48, 70, (250, 240, 220)), (912, 40, 56, (150, 190, 160))):
        rrect(x, 196 - h, x + w, 196, 8, c, outline=4)
        rect(x + 3, 196 - h - 10, x + w - 3, 196 - h + 2, WOOD_D)
    # hanging utensils under the shelf
    for x, kind in ((792, "whisk"), (864, "spatula"), (936, "spoon")):
        stroke([(x, 214), (x, 252)], 6, INK)
        if kind == "ladle":
            outlined_ellipse(x, 278, 24, 24, (196, 200, 204), 4)
            ellipse(x, 278, 15, 15, (160, 166, 172))
        elif kind == "whisk":
            for dx in (-16, -6, 6, 16):
                arc(x, 292, abs(dx) + 4, 42, 180 if dx < 0 else 0,
                    360 if dx < 0 else 180, 4, (170, 176, 182))
        elif kind == "spatula":
            rrect(x - 20, 252, x + 20, 306, 10, RED, outline=4)
            for dx in (-9, 0, 9):
                rect(x + dx - 2, 264, x + dx + 2, 292, (160, 44, 38))
        else:
            outlined_ellipse(x, 282, 17, 26, WOOD, 4)

    # oven, right: glowing window, knobs, mitt on the handle
    rrect(736, 428, 978, 752, 22, (58, 74, 78), outline=7)
    rrect(736, 428, 978, 486, 22, (44, 58, 62))
    for x in (786, 852, 918):
        outlined_ellipse(x, 458, 17, 17, (220, 224, 226), 4)
        stroke([(x, 458), (x + 9, 449)], 5, INK)
    rrect(772, 516, 942, 672, 16, (70, 36, 22), outline=6)
    glow(857, 594, 120, 92, (255, 140, 40), peak=150)
    ellipse(857, 606, 62, 34, (255, 176, 70), 190)
    ellipse(857, 612, 40, 20, (255, 214, 120), 200)
    for y in (552, 594, 636):                         # oven racks
        stroke([(786, y), (928, y)], 7, (52, 30, 20), 210)
    stroke([(756, 500), (958, 500)], 12, (196, 200, 204))
    blob([(908, 512), (944, 508), (956, 548), (958, 596), (934, 618),
          (902, 606), (894, 562), (876, 544), (888, 522), (902, 534)],
         RED, outline=5)                              # oven mitt, thumb out
    rrect(904, 494, 950, 518, 6, CREAM, outline=4)
    # flour-fight evidence: a white handprint slapped on the oven door
    # and a splat on the wall where the sack burst
    handprint(802, 562, 0.85, FLOUR, 200, rot=-0.35)
    blob([(140, 462), (178, 442), (198, 470), (182, 500), (146, 502), (128, 484)],
         FLOUR, alpha=125)
    speckle(164, 474, 66, 54, 40, FLOUR, seed=97, alpha=170)
    handprint(252, 560, 0.85, FLOUR, 165, rot=0.4)

    # string lights across the top
    pts = [(x, 26 + 34 * math.sin(x / 1024 * math.pi)) for x in range(0, 1025, 32)]
    stroke(pts, 4, (120, 78, 48))
    for i, x in enumerate(range(70, 1000, 118)):
        y = 26 + 34 * math.sin(x / 1024 * math.pi)
        glow(x, y + 22, 30, 30, (255, 206, 110), peak=90, rings=5)
        ellipse(x, y + 22, 9, 12, (255, 214, 120))

    # rug
    ellipse(500, 918, 372, 78, (176, 78, 58))
    ellipse(500, 918, 330, 64, (204, 104, 72))
    ellipse(500, 918, 262, 48, (226, 140, 96))
    ellipse(500, 918, 180, 32, (240, 176, 128))


def flour_sack():
    ellipse(196, 912, 190, 34, (90, 50, 26), 90)      # shadow
    # spilled mound + trail toward the robot
    blob([(238, 896), (300, 862), (372, 880), (404, 906), (360, 926), (262, 924)],
         FLOUR, outline=4, ink=(214, 198, 172))
    blob([(120, 918), (200, 894), (268, 908), (250, 932), (150, 936)],
         FLOUR, alpha=235)
    speckle(320, 902, 130, 26, 60, WHITE, seed=7, alpha=220)
    handprint(438, 918, 0.9, FLOUR, 200, rot=0.5)     # evidence on the floor
    handprint(352, 946, 0.7, FLOUR, 170, rot=-0.4)
    # the sack itself, tipped on its side, mouth toward the robot
    blob([(84, 760), (150, 716), (238, 728), (292, 788), (288, 862),
          (218, 902), (120, 898), (74, 838)], SACK, outline=7)
    blob([(238, 752), (300, 776), (306, 830), (262, 866), (226, 826), (224, 778)],
         (196, 166, 118), outline=6)                  # folded-open mouth
    ellipse(266, 820, 24, 32, (120, 92, 58))          # dark sack opening
    blob([(248, 846), (282, 838), (300, 866), (276, 888), (246, 878)],
         FLOUR, outline=3, ink=(214, 198, 172))       # flour spilling out
    stroke([(104, 786), (196, 764), (262, 800)], 5, (196, 166, 118))
    stroke([(98, 846), (190, 872), (256, 852)], 5, (196, 166, 118))
    # wheat emblem (no text)
    stroke([(168, 856), (168, 772)], 6, (166, 120, 62))
    for k in range(4):
        y = 842 - k * 18
        arc(168, y, 26, 15, 200, 320, 6, (190, 140, 72))
        arc(168, y, 26, 15, 220, 340, 6, (190, 140, 72))
    speckle(180, 800, 90, 70, 46, FLOUR, seed=11, alpha=210)
    # floury footprints: the robot's retreat from sack to centre stage
    for cx, cy, rot in ((322, 906, 0.4), (392, 932, -0.3), (462, 910, 0.35)):
        ellipse(cx, cy, 17, 10, FLOUR, 190)
        for k in range(3):
            ellipse(cx + 16, cy - 9 + k * 9, 5, 4.4, FLOUR, 190)
    # casualties of the fight: rolling pin and an overturned bowl
    stroke([(86, 962), (238, 936)], 30, (222, 178, 128))
    stroke([(86, 962), (238, 936)], 30, FLOUR, 110)
    stroke([(58, 968), (92, 960)], 13, WOOD_D)
    stroke([(232, 938), (266, 930)], 13, WOOD_D)
    # dust puffs still hanging in the air
    for cx, cy, r in ((318, 800, 46), (362, 742, 34), (116, 694, 40), (268, 684, 28),
                      (404, 796, 26)):
        for dx, dy, rr in ((0, 0, r), (-r * 0.6, 8, r * 0.7), (r * 0.6, 10, r * 0.75)):
            ellipse(cx + dx, cy + dy, rr, rr * 0.78, FLOUR, 88)


def cat():
    ellipse(846, 924, 104, 24, (90, 50, 26), 90)
    # tail curling up, tip twitching toward the loaf
    arc(922, 858, 52, 74, -70, 130, 26, CAT)
    arc(922, 858, 52, 74, -70, 130, 26, CAT)  # (drawn twice: same colour)
    ellipse(896, 790, 17, 17, CAT_D)
    # sitting body + head, gaze up at the drooping loaf
    blob([(786, 918), (778, 846), (812, 796), (872, 792), (908, 844), (902, 918)],
         CAT, outline=6)
    ellipse(846, 884, 40, 44, (252, 226, 196))        # belly
    # one paw raised, ready to catch whatever the droop drops
    stroke([(806, 862), (756, 800)], 30, CAT)
    outlined_ellipse(750, 792, 19, 17, CAT, 5)
    for dx in (-9, 0, 9):
        ellipse(750 + dx, 780, 5, 6, (252, 226, 196))
    speckle(750, 792, 16, 14, 10, FLOUR, seed=29, alpha=210)
    for dx in (-26, 26):                              # front paws
        outlined_ellipse(846 + dx, 918, 20, 13, CAT, 5)
    handprint(716, 936, 0.55, FLOUR, 175, rot=0.9)    # floury paw print
    outlined_ellipse(846, 748, 56, 50, CAT, 6)
    poly([(800, 722), (792, 668), (834, 700)], CAT)   # ears
    poly([(892, 722), (900, 668), (858, 700)], CAT)
    stroke([(800, 722), (792, 668), (834, 700)], 9, INK)
    stroke([(892, 722), (900, 668), (858, 700)], 9, INK)
    poly([(804, 712), (800, 684), (824, 702)], PINK)
    poly([(888, 712), (892, 684), (868, 702)], PINK)
    for dx in (-20, 0, 20):                           # forehead stripes
        stroke([(846 + dx, 706), (846 + dx, 722)], 6, CAT_D)
    for dx in (-24, 24):                              # wide eyes, up-left
        ellipse(846 + dx, 746, 13, 15, WHITE)
        ellipse(846 + dx - 4, 739, 7, 9, INK)
        ellipse(846 + dx - 6, 735, 2.6, 2.6, WHITE)
    poly([(840, 764), (852, 764), (846, 772)], PINK)  # nose
    arc(838, 772, 9, 7, 20, 160, 4, INK)
    arc(854, 772, 9, 7, 20, 160, 4, INK)
    for dy in (-6, 4):                                # whiskers
        stroke([(800, 762 + dy), (762, 756 + dy * 2)], 3.5, (255, 240, 220))
        stroke([(892, 762 + dy), (930, 756 + dy * 2)], 3.5, (255, 240, 220))
    speckle(846, 730, 44, 34, 16, FLOUR, seed=23, alpha=200)  # flour on cat too


def robot_body():
    ellipse(478, 916, 196, 32, (90, 50, 26), 100)     # shadow
    # wobbling legs: left planted, right knee bent, tiptoe
    stroke([(428, 776), (404, 838)], 40, TEAL_D)      # left thigh
    stroke([(404, 838), (412, 884)], 34, TEAL)        # left shin
    outlined_ellipse(404, 838, 21, 21, MINT, 5)       # knee joint
    blob([(368, 884), (448, 884), (462, 908), (440, 922), (374, 920), (358, 902)],
         RED, outline=6)                              # left shoe
    stroke([(536, 776), (588, 826)], 40, TEAL_D)      # right thigh
    stroke([(588, 826), (556, 876)], 34, TEAL)        # right shin
    outlined_ellipse(588, 826, 21, 21, MINT, 5)
    blob([(528, 872), (600, 858), (626, 878), (606, 900), (540, 898), (522, 886)],
         RED, outline=6)                              # right shoe, heel up
    for cx, cy in ((356, 836), (640, 820)):           # wobble motion arcs
        arc(cx, cy, 30, 44, 110, 250, 6, (255, 240, 214), 190)
        arc(cx, cy, 48, 64, 120, 240, 5, (255, 240, 214), 130)
    # torso
    blob([(372, 592), (452, 556), (548, 560), (606, 610), (600, 742),
          (548, 796), (428, 796), (366, 740)], TEAL, outline=7)
    ellipse(486, 640, 104, 66, (62, 156, 152), 160)   # enamel sheen
    # apron, flour-dusted, with handprints and a spoon in the pocket
    blob([(408, 606), (486, 588), (562, 606), (578, 720), (540, 788),
          (436, 788), (394, 718)], CREAM, outline=6)
    stroke([(424, 600), (452, 560)], 12, CREAM)       # apron straps
    stroke([(548, 600), (524, 560)], 12, CREAM)
    rrect(448, 700, 528, 772, 12, (255, 238, 214), outline=5)   # pocket
    stroke([(512, 706), (540, 646)], 11, WOOD)        # wooden spoon
    outlined_ellipse(544, 636, 15, 20, WOOD, 4)
    handprint(462, 684, 0.95, (216, 196, 166), 255, rot=-0.35)
    handprint(550, 724, 0.8, (216, 196, 166), 255, rot=0.45)
    # left shoe lost the flour fight too
    blob([(364, 894), (398, 886), (416, 898), (402, 914), (372, 914), (358, 904)],
         FLOUR, alpha=232)
    speckle(486, 690, 84, 92, 70, FLOUR, seed=31, alpha=215)
    blob([(408, 620), (452, 606), (470, 640), (436, 668), (404, 652)],
         FLOUR, alpha=190)                            # big flour smear
    # self-awarded gold medal for First Loaf, pinned over the apron
    poly([(424, 652), (446, 652), (452, 696), (438, 684), (428, 698)], RED)
    poly([(446, 652), (464, 652), (462, 698), (450, 686), (452, 696)], TEAL)
    outlined_ellipse(444, 638, 27, 27, AMBER, 5)
    ellipse(444, 638, 19, 19, (255, 205, 84))
    sparkle(444, 638, 13, (255, 246, 210))
    # neck ring + collar
    rrect(448, 540, 528, 576, 14, TEAL_D, outline=5)
    ellipse(488, 558, 16, 12, AMBER)


def robot_head():
    # ear caps + antenna
    outlined_ellipse(316, 448, 30, 44, TEAL, 6)
    outlined_ellipse(660, 448, 30, 44, TEAL, 6)
    ellipse(316, 448, 13, 20, AMBER)
    ellipse(660, 448, 13, 20, AMBER)
    stroke([(488, 316), (470, 262)], 10, TEAL_D)
    glow(468, 252, 34, 34, (255, 196, 80), peak=120, rings=5)
    outlined_ellipse(468, 252, 16, 16, AMBER, 5)
    # head shell + face plate
    rrect(322, 306, 654, 566, 92, MINT, outline=8)
    ellipse(410, 360, 96, 44, (206, 238, 224), 170)   # sheen
    rrect(356, 342, 620, 532, 70, PEACH, outline=6)
    # flour all over the face: forehead smear, cheek patch, dust
    blob([(386, 356), (470, 338), (540, 362), (512, 402), (428, 404), (384, 388)],
         FLOUR, alpha=215)
    blob([(540, 452), (600, 446), (614, 492), (572, 518), (536, 496)],
         FLOUR, alpha=200)
    speckle(488, 436, 118, 84, 60, FLOUR, seed=41, alpha=200)
    handprint(398, 486, 0.85, FLOUR, 190, rot=0.3)
    # cheeks
    ellipse(404, 478, 30, 18, PINK, 165)
    ellipse(576, 478, 30, 18, PINK, 165)
    # brows raised in hope
    arc(432, 398, 34, 20, 200, 330, 9, INK)
    arc(548, 398, 34, 20, 210, 340, 9, INK)
    # left eye: glowing, squinting shut with pride
    glow(432, 438, 52, 40, (255, 190, 70), peak=130, rings=6)
    arc(432, 446, 36, 26, 185, 355, 17, INK)
    arc(432, 446, 36, 26, 185, 355, 10, AMBER)
    # right eye: wide, glowing, gazing up at the loaf
    glow(548, 438, 54, 46, (255, 190, 70), peak=130, rings=6)
    outlined_ellipse(548, 438, 34, 38, WHITE, 6)
    ellipse(540, 426, 20, 23, AMBER)
    ellipse(538, 424, 10, 12, INK)
    ellipse(532, 416, 5, 5, WHITE)
    ellipse(548, 434, 3, 3, WHITE)
    # tiny nose + proud open smile
    ellipse(490, 466, 9, 7, (232, 160, 120))
    blob([(452, 492), (488, 484), (526, 492), (516, 526), (488, 536), (462, 524)],
         (122, 44, 40), outline=5)
    blob([(470, 518), (488, 510), (508, 518), (500, 534), (480, 534)],
         (240, 130, 130))
    rect(462, 488, 514, 500, WHITE)                   # top teeth
    sparkle(518, 492, 11, (255, 255, 255))            # proud tooth glint
    # one heroic sweat drop flying off the temple
    blob([(592, 362), (606, 384), (602, 402), (586, 402), (582, 384)],
         (150, 214, 240), outline=4, ink=(90, 150, 190))
    sparkle(500, 222, 13)
    sparkle(434, 238, 9)
    # rivets
    for x, y in ((344, 340), (632, 340), (344, 536), (632, 536)):
        ellipse(x, y, 6, 6, TEAL_D)
    # tiny chef hat, knocked sideways by the flour fight
    blob([(268, 398), (238, 340), (274, 294), (332, 302), (348, 356), (308, 402)],
         WHITE, outline=6)
    ellipse(290, 320, 37, 29, WHITE)
    stroke([(260, 390), (338, 366)], 15, (226, 214, 192))
    speckle(294, 348, 42, 36, 22, (238, 228, 208), seed=53, alpha=220)


def arms_and_loaf():
    # arms stretched high, trembling under the weight
    stroke([(386, 612), (312, 452)], 44, TEAL_D)
    stroke([(312, 452), (330, 300)], 38, TEAL)
    outlined_ellipse(312, 452, 24, 24, MINT, 5)       # elbow
    outlined_ellipse(386, 612, 30, 30, TEAL_D, 5)     # shoulder
    stroke([(592, 606), (668, 470)], 44, TEAL_D)
    stroke([(668, 470), (648, 350)], 38, TEAL)
    outlined_ellipse(668, 470, 24, 24, MINT, 5)
    outlined_ellipse(592, 606, 30, 30, TEAL_D, 5)
    speckle(330, 380, 30, 90, 26, FLOUR, seed=61, alpha=200)
    speckle(656, 410, 30, 80, 26, FLOUR, seed=67, alpha=200)
    # strain marks at the elbows
    for cx, cy in ((262, 452), (718, 470)):
        for dy in (-26, 0, 26):
            stroke([(cx, cy + dy), (cx + (26 if cx < 400 else -26), cy + dy - 8)],
                   6, (255, 240, 214), 200)

    # board, tilted steeply down to the right: the loaf is escaping
    board = [(214, 244), (800, 356), (792, 390), (208, 280)]
    poly([(x, y + 10) for x, y in board], WOOD_D)
    poly(board, (206, 152, 92))
    stroke(board + [board[0]], 7, INK)
    for t in (0.25, 0.55, 0.82):                     # board grain
        x = 214 + (800 - 214) * t
        y = 244 + (356 - 244) * t
        stroke([(x - 60, y + 22), (x + 60, y + 34)], 4, WOOD, 170)
    # flour skid marks: where the loaf has already slid downhill
    for off, alpha in ((6, 215), (16, 170), (26, 130)):
        stroke([(236, 252 + off), (430, 289 + off), (624, 326 + off)],
               7, FLOUR, alpha)
    for cx, cy in ((268, 262), (356, 282), (470, 304), (580, 326)):
        ellipse(cx, cy, 7, 5, CRUMB)                  # crumbs left behind
    # hands gripping under the board
    outlined_ellipse(332, 300, 34, 26, MINT, 6)
    outlined_ellipse(648, 362, 34, 26, MINT, 6)
    # speed lines off the loaf's uphill side: it is on the move
    for y, x1 in ((176, 252), (216, 238), (256, 246)):
        stroke([(x1 - 58, y + 10), (x1, y)], 7, (255, 240, 214), 200)

    # THE LOAF: high dome on the left, then a long neck of dough
    # stretching down into a bulbous droop well past the board's edge
    loaf = [(262, 272), (286, 206), (356, 152), (478, 118), (598, 132),
            (684, 186), (742, 258), (778, 356), (788, 452), (754, 514),
            (700, 502), (668, 440), (650, 360), (640, 318),
            (556, 294), (418, 274), (312, 284)]
    blob(loaf, CRUST, outline=8)
    # baked shading: darker base, golden crown
    blob([(300, 262), (420, 244), (560, 264), (640, 300), (628, 330),
          (420, 292), (322, 292)], CRUST_D, alpha=150)
    blob([(330, 196), (420, 140), (540, 132), (620, 168), (560, 206),
          (420, 210), (348, 228)], (226, 152, 76), alpha=170)
    # the droop: stretched, glossy, hanging far below the board
    blob([(692, 318), (756, 370), (770, 462), (730, 502), (690, 454), (674, 368)],
         (214, 132, 58), alpha=200)
    # pale stretch slashes across the neck, like dough giving up
    for x0, y0, x1, y1 in ((688, 356, 738, 342), (694, 402, 744, 390),
                           (692, 448, 736, 438)):
        stroke([(x0, y0), (x1, y1)], 7, CRUMB, 160)
    # a drip strand elongating off the tip, crumbs already falling
    blob([(718, 498), (738, 498), (734, 538), (724, 552), (714, 536)],
         CRUST, outline=4)
    ellipse(724, 560, 9, 12, CRUST_D)
    for cx, cy, r in ((688, 548, 8), (756, 584, 10), (714, 620, 7), (764, 640, 6)):
        ellipse(cx, cy, r, r * 0.8, CRUMB)
        stroke([(cx, cy - r - 13), (cx, cy - r - 5)], 4, (255, 240, 214), 140)
    blob([(292, 272), (420, 256), (548, 278), (560, 296), (420, 286), (306, 290)],
         CRUMB, alpha=200)                            # pale crumb underside
    # score marks: pale slashes opening along the crown
    for cx, cy, ln in ((392, 182, 80), (496, 160, 92), (592, 186, 76)):
        arc(cx, cy + 26, ln / 2, 34, 205, 335, 24, CRUST_D)
        arc(cx, cy + 26, ln / 2, 34, 205, 335, 15, CRUMB)
    # flour dusting on the crust
    blob([(368, 156), (438, 136), (488, 150), (448, 174), (384, 178)],
         FLOUR, alpha=150)
    speckle(500, 210, 190, 80, 80, FLOUR, seed=71, alpha=190)
    speckle(500, 220, 200, 86, 46, CRUST_D, seed=73, rmin=2, rmax=5, alpha=130)
    # fingers curled over the board's front edge
    for hx, hy in ((332, 286), (648, 348)):
        for dx in (-24, -8, 8, 24):
            outlined_ellipse(hx + dx, hy, 10, 17, MINT, 4)
    # victory flag planted in the crown: conquered, droop and all
    stroke([(424, 152), (410, 82)], 7, WOOD_D)
    poly([(410, 82), (472, 94), (414, 120)], RED)
    stroke([(410, 82), (472, 94), (414, 120), (410, 82)], 5, INK)
    sparkle(432, 100, 9, (255, 246, 210))
    # steam curls + sparkles: fresh from the oven, somehow
    for cx, cy in ((540, 66), (648, 96)):
        pts = [(cx + 20 * math.sin(k / 3.2), cy + 40 - k * 8) for k in range(8)]
        stroke(pts, 10, (255, 246, 232), 105)
    for cx, cy, r in ((262, 150, 22), (716, 140, 18), (596, 84, 15), (330, 96, 14),
                      (806, 300, 14)):
        sparkle(cx, cy, r)


def finish():
    # a little self-thrown confetti for the occasion
    confetti = ((300, 64, AMBER), (690, 62, PINK), (962, 120, TEAL),
                (96, 420, AMBER), (896, 330, RED), (170, 620, TEAL),
                (300, 700, PINK))
    for i, (cx, cy, c) in enumerate(confetti):
        a = i * 0.7
        dx, dy = 13 * math.cos(a), 13 * math.sin(a)
        stroke([(cx - dx, cy - dy), (cx + dx, cy + dy)], 7, c, 215)
    # drifting flour motes in the warm light
    speckle(512, 470, 470, 420, 130, (255, 248, 234), seed=83,
            rmin=1.2, rmax=3.2, alpha=110)
    # gentle vignette
    for i in range(26):
        a = int(3.2 * (26 - i))
        rect(0, i * 3, 1024, i * 3 + 3, (120, 62, 30), a // 3)
        rect(0, 1024 - i * 3 - 3, 1024, 1024 - i * 3, (120, 62, 30), a // 2)


def downsample():
    """Box-average the supersampled canvas to 1024x1024 RGB rows."""
    rows = []
    src = PIX
    stride = W * 3
    for y in range(1024):
        row = bytearray(1024 * 3)
        base0 = (2 * y) * stride
        base1 = base0 + stride
        for x in range(1024):
            i0 = base0 + x * 6
            i1 = base1 + x * 6
            j = x * 3
            row[j] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) >> 2
            row[j + 1] = (src[i0 + 1] + src[i0 + 4] + src[i1 + 1] + src[i1 + 4]) >> 2
            row[j + 2] = (src[i0 + 2] + src[i0 + 5] + src[i1 + 2] + src[i1 + 5]) >> 2
        rows.append(bytes(row))
    return rows


def write_png(path, rows):
    raw = b"".join(b"\x00" + row for row in rows)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    background()
    flour_sack()
    cat()
    robot_body()
    robot_head()
    arms_and_loaf()
    finish()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, downsample())
    print(f"wrote {path} ({size} bytes)")


if __name__ == "__main__":
    main()
