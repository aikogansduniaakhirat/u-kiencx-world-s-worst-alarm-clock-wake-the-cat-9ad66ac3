"""Render the entry image for "World's Worst Alarm Clock: Wake the Cat".

Pillow is available on the operator box only; the graded sandbox runs the
stdlib-only main.py, which copies this finished PNG. Drawn as flat vector
shapes at 3x (3072 px) and reduced once with LANCZOS, which is where the
smooth edges come from.
"""

from __future__ import annotations

import math
from PIL import Image, ImageDraw, ImageFilter

S = 3                     # supersample factor
W = H = 1024              # final size the gate demands
CW, CH = W * S, H * S

INK = (58, 34, 28, 255)
ORANGE = (239, 143, 60, 255)
ORANGE_DARK = (196, 96, 33, 255)
CREAM = (251, 232, 206, 255)
PLUM = (108, 66, 92, 255)
PLUM_LIGHT = (134, 88, 114, 255)
PINK = (240, 154, 158, 255)
STEEL = (198, 206, 214, 255)
RED = (206, 62, 52, 255)
WHITE = (255, 253, 247, 255)


def p(*v):
    """Scale a 1024-space coordinate or size into supersampled space."""
    return tuple(round(x * S) for x in v)


def ellipse(d, box, fill, outline=INK, width=7):
    d.ellipse(p(*box), fill=fill, outline=outline, width=round(width * S))


def rounded(d, box, radius, fill, outline=INK, width=7):
    d.rounded_rectangle(p(*box), radius=round(radius * S), fill=fill,
                        outline=outline, width=round(width * S))


def poly(d, points, fill, outline=INK, width=7):
    pts = [p(x, y) for x, y in points]
    d.polygon(pts, fill=fill)
    if width:
        d.line(pts + [pts[0]], fill=outline, width=round(width * S), joint="curve")


def band(d, points, width, fill, caps=True):
    """Thick stroke with round caps — used for tails, arms, whiskers."""
    pts = [p(x, y) for x, y in points]
    d.line(pts, fill=fill, width=round(width * S), joint="curve")
    if caps:
        for x, y in pts:
            r = width * S / 2
            d.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def arc(d, box, start, end, fill, width=8):
    d.arc(p(*box), start=start, end=end, fill=fill, width=round(width * S))


def background():
    """Night-wall gradient plus a warm pool of light under the cat."""
    grad = Image.new("RGB", (1, CH))
    top, bottom = (36, 30, 58), (84, 58, 78)
    for y in range(CH):
        t = (y / (CH - 1)) ** 0.85
        grad.putpixel((0, y), tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    bg = grad.resize((CW, CH), Image.BICUBIC).convert("RGBA")

    glow = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse(p(150, 360, 880, 980), fill=(255, 198, 126, 54))
    glow = glow.filter(ImageFilter.GaussianBlur(CW * 0.05))
    return Image.alpha_composite(bg, glow)


def cushion(img):
    d = ImageDraw.Draw(img)
    # the mattress the cat has collapsed onto
    rounded(d, (46, 585, 980, 972), 96, PLUM, INK, 6)
    rounded(d, (60, 600, 966, 700), 70, PLUM_LIGHT, None, 0)
    # stitch line so the cushion reads as fabric, not a slab
    for x in range(150, 950, 118):
        arc(d, (x, 915, x + 70, 962), 200, 340, (76, 44, 66, 255), 5)


def pillow_and_cat(img):
    d = ImageDraw.Draw(img)

    # pillow behind the head
    rounded(d, (110, 500, 560, 706), 76, (186, 138, 158, 255), INK, 6)
    arc(d, (160, 586, 510, 688), 200, 340, (150, 104, 126, 255), 6)

    # body: one big orange loaf, slumped, leaving the right third to the clock
    ellipse(d, (300, 640, 772, 930), ORANGE, INK, 7)
    # stripes on the back, following the loaf's curve
    for i, (x0, x1) in enumerate(((370, 440), (470, 550), (580, 660))):
        arc(d, (x0, 662 + i * 6, x1, 762 + i * 6), 250, 330, ORANGE_DARK, 13)

    # tail: sweeps from the rear along the front of the cushion and lifts its
    # tip right beside the alarm clock, where the clock can reach it
    band(d, [(752, 862), (806, 924), (856, 928), (884, 892), (880, 848)], 40, ORANGE_DARK)
    band(d, [(752, 862), (806, 924), (856, 928), (884, 892), (880, 848)], 22, ORANGE, caps=False)

    # head
    ellipse(d, (196, 524, 474, 802), ORANGE, INK, 8)

    # ears: left one flopped, right one up
    poly(d, [(222, 574), (258, 486), (324, 554)], ORANGE, INK, 7)
    poly(d, [(240, 566), (262, 516), (302, 554)], PINK, None, 0)
    poly(d, [(366, 554), (418, 488), (452, 576)], ORANGE, INK, 7)
    poly(d, [(380, 558), (412, 516), (434, 570)], PINK, None, 0)

    # one paw flopped over the ear: the cat's whole answer to the noise
    ellipse(d, (392, 528, 486, 596), (252, 196, 160, 255), INK, 6)
    for x in (416, 442, 466):
        band(d, [(x, 560), (x - 2, 586)], 4, (188, 132, 104, 255), caps=False)

    # tucked front paws
    ellipse(d, (224, 756, 346, 830), (252, 196, 160, 255), INK, 6)
    ellipse(d, (326, 770, 444, 844), (252, 196, 160, 255), INK, 6)
    for x in (266, 294, 322):
        band(d, [(x, 802), (x + 4, 826)], 4, (188, 132, 104, 255), caps=False)
    for x in (366, 394, 422):
        band(d, [(x, 816), (x + 4, 840)], 4, (188, 132, 104, 255), caps=False)

    # face: closed blissful eyes, tiny nose, a smile that will not be moved
    arc(d, (246, 630, 314, 684), 188, 352, INK, 9)
    arc(d, (356, 630, 424, 684), 188, 352, INK, 9)
    poly(d, [(326, 696), (356, 696), (341, 714)], PINK, INK, 5)
    arc(d, (322, 690, 342, 726), 10, 170, INK, 7)
    arc(d, (340, 690, 360, 726), 10, 170, INK, 7)
    for dy in (-12, 8, 28):
        band(d, [(232, 700 + dy), (170, 690 + dy)], 4, (255, 236, 214, 255), caps=False)
        band(d, [(436, 700 + dy), (498, 690 + dy)], 4, (255, 236, 214, 255), caps=False)
    # cheek freckles
    for x, y in ((266, 720), (286, 734), (394, 722), (412, 736)):
        d.ellipse(p(x, y, x + 7, y + 7), fill=ORANGE_DARK)


def alarm_clock(img):
    d = ImageDraw.Draw(img)

    # shadow on the mattress
    d.ellipse(p(796, 792, 1012, 836), fill=(66, 38, 56, 255))

    # legs planted wide, body thrown into the shout
    band(d, [(848, 788), (826, 820)], 12, INK)
    band(d, [(962, 788), (986, 822)], 12, INK)

    # bells first, so the body outline sits on top of their stems
    band(d, [(860, 566), (866, 536)], 9, INK)
    band(d, [(946, 566), (940, 536)], 9, INK)
    ellipse(d, (824, 512, 890, 566), STEEL, INK, 6)
    ellipse(d, (916, 512, 982, 566), STEEL, INK, 6)
    band(d, [(870, 528), (900, 492), (936, 528)], 9, INK)   # hammer mid-swing

    # body and face plate
    rounded(d, (812, 556, 996, 792), 44, CREAM, INK, 8)
    rounded(d, (832, 578, 976, 772), 32, RED, INK, 6)
    ellipse(d, (848, 596, 960, 708), WHITE, INK, 6)

    # eyes: wide, pupils cranked towards the cat, eyebrows up in disbelief
    ellipse(d, (862, 620, 896, 662), WHITE, INK, 5)
    ellipse(d, (912, 620, 946, 662), WHITE, INK, 5)
    d.ellipse(p(866, 634, 882, 654), fill=INK)
    d.ellipse(p(916, 634, 932, 654), fill=INK)
    band(d, [(858, 610), (892, 598)], 7, INK, caps=False)
    band(d, [(918, 598), (952, 610)], 7, INK, caps=False)

    # mouth: mid-scream, tongue all the way out
    ellipse(d, (872, 674, 936, 726), (86, 40, 42, 255), INK, 5)
    d.ellipse(p(886, 700, 922, 720), fill=(232, 116, 126, 255))

    # arms: one hauling on the tail tip, one flung up in surrender
    band(d, [(822, 702), (858, 800), (874, 846)], 14, INK)
    d.ellipse(p(858, 830, 892, 864), fill=WHITE, outline=INK, width=round(5 * S))
    band(d, [(980, 692), (992, 654), (996, 640)], 14, INK)
    d.ellipse(p(976, 616, 1002, 642), fill=WHITE, outline=INK, width=round(5 * S))

    # ringing: short strokes flying off both bells, shake marks, sweat
    for cx in (857, 949):
        for dx, dy in ((-40, -40), (0, -48), (40, -40)):
            band(d, [(cx + dx * 0.72, 512 + dy * 0.55), (cx + dx, 512 + dy)], 9,
                 (255, 224, 150, 255))
    for dy in (-28, 0, 28):
        band(d, [(796, 660 + dy), (772, 652 + dy)], 8, (255, 224, 150, 255))
    for x, y, s in ((966, 752, 16), (988, 716, 12)):
        poly(d, [(x, y), (x + s * 0.6, y + s * 0.9), (x - s * 0.6, y + s * 0.9)],
             (150, 214, 240, 255), (44, 98, 130, 255), 4)


ZOOM = 1.16


def subjects():
    """Draw the scene on its own layer, then zoom it about the bottom-right corner.

    Drawing in plain 1024-space and pushing the finished layer through one
    LANCZOS resize keeps the composition filling the frame instead of sitting
    in the lower half under a big empty wall.
    """
    layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    cushion(layer)
    pillow_and_cat(layer)
    alarm_clock(layer)

    nw, nh = round(CW * ZOOM), round(CH * ZOOM)
    layer = layer.resize((nw, nh), Image.LANCZOS)
    left, top = nw - CW, nh - CH
    return layer.crop((left, top, left + CW, top + CH))


def finish(img):
    return img.resize((W, H), Image.LANCZOS).convert("RGB")


def main():
    img = background()
    img = Image.alpha_composite(img, subjects())
    out = finish(img)
    out.save("art/entry.png", optimize=True)
    print("wrote art/entry.png", out.size, out.mode)


if __name__ == "__main__":
    main()
