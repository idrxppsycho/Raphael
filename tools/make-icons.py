#!/usr/bin/env python3
"""
Draw Raphael's own icon set as PNG files, in assets/icons/.

    python3 tools/make-icons.py

Every icon is drawn here with simple shapes and saved at a size that stays
sharp on a high-density screen:

  * mask icons are white on clear, so the app tints them with the current text
    color (toolbar, tabs, quick actions, palette);
  * art icons are full color, for habit pictures and moods.

The app embeds these PNG files as data URLs through tools/prepare-app.py, so
the single-file app needs no extra files at run time.

Needs Pillow (pip install pillow). Exit code 0 means every icon was written.
"""

import math
import pathlib

try:
    from PIL import Image, ImageDraw
except ImportError:  # pragma: no cover
    raise SystemExit("Pillow is needed: pip install pillow")

OUT = pathlib.Path(__file__).resolve().parent.parent / "assets" / "icons"
K = 4                      # draw on a 4x canvas, then scale down for clean edges
GRID = 64                  # every icon is designed on a 64 x 64 grid
CLEAR = (0, 0, 0, 0)


# ----------------------------------------------------------------- mask icons
def mcanvas():
    return Image.new("L", (GRID * K, GRID * K), 0)


def star_pts(cx, cy, outer, inner, points=4, rot=-math.pi / 2):
    out = []
    for i in range(points * 2):
        a = rot + i * math.pi / points
        r = outer if i % 2 == 0 else inner
        out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out


def mline(d, pts, w=4.5, fill=255):
    pts = [(x * K, y * K) for x, y in pts]
    d.line(pts, fill=fill, width=max(1, int(round(w * K))), joint="curve")
    r = w * K / 2
    for x, y in (pts[0], pts[-1]):
        d.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def mpoly(d, pts, fill=255):
    d.polygon([(x * K, y * K) for x, y in pts], fill=fill)


def mcircle(d, cx, cy, r, fill=255):
    d.ellipse([(cx - r) * K, (cy - r) * K, (cx + r) * K, (cy + r) * K], fill=fill)


def mring(d, cx, cy, r, w=4.5):
    d.ellipse([(cx - r) * K, (cy - r) * K, (cx + r) * K, (cy + r) * K],
              outline=255, width=max(1, int(round(w * K))))


def mrrect(d, x0, y0, x1, y1, r, fill=255):
    d.rounded_rectangle([x0 * K, y0 * K, x1 * K, y1 * K], radius=r * K, fill=fill)


def mrrect_ring(d, x0, y0, x1, y1, r, w=4.5):
    d.rounded_rectangle([x0 * K, y0 * K, x1 * K, y1 * K], radius=r * K,
                        outline=255, width=max(1, int(round(w * K))))


def arc_pts(cx, cy, r, a0, a1, steps=56):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / steps)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / steps)))
            for i in range(steps + 1)]


def arrow_head(d, tip, direction_deg, size=7.5, w=4.5):
    """Two round strokes from tip, pointing along direction_deg."""
    for off in (145, -145):
        a = math.radians(direction_deg + off)
        mline(d, [tip, (tip[0] + size * math.cos(a), tip[1] + size * math.sin(a))], w)


def ic_newchat(d):
    mpoly(d, star_pts(30, 35, 22.5, 6.4, 4))
    mpoly(d, star_pts(50.5, 13.5, 8.8, 2.7, 4))


def ic_settings(d):
    mcircle(d, 32, 32, 14.6)
    for i in range(8):
        a = math.radians(i * 45 + 22.5)
        mline(d, [(32 + 13 * math.cos(a), 32 + 13 * math.sin(a)),
                  (32 + 20.2 * math.cos(a), 32 + 20.2 * math.sin(a))], 6.4)
    mcircle(d, 32, 32, 6.1, fill=0)


def ic_close(d):
    mline(d, [(19, 19), (45, 45)], 5.4)
    mline(d, [(45, 19), (19, 45)], 5.4)


def ic_mic(d):
    mrrect(d, 24, 8.5, 40, 37, 8)
    d.arc([17 * K, 17 * K, 47 * K, 47 * K], 0, 180, fill=255, width=int(round(4.5 * K)))
    mcircle(d, 17, 32, 2.25)
    mcircle(d, 47, 32, 2.25)
    mline(d, [(32, 47), (32, 55)], 4.5)
    mline(d, [(22, 55), (42, 55)], 4.5)


def ic_send(d):
    mpoly(d, [(8, 28), (56, 9), (37, 55), (28, 37)])
    mline(d, [(30, 36), (51, 14)], 2.5, fill=0)


def ic_timer(d):
    mring(d, 32, 38, 17.5, 4.5)
    mrrect(d, 25.5, 6.5, 38.5, 11.5, 2.5)
    mline(d, [(32, 11), (32, 20)], 4.5)
    mline(d, [(46, 14), (51, 19)], 4.5)
    mline(d, [(32, 38), (32, 27)], 3.8)
    mline(d, [(32, 38), (41, 42)], 3.8)
    mcircle(d, 32, 38, 3.0)


def ic_check(d):
    mline(d, [(14, 34), (27, 46), (50, 18)], 6.2)


def ic_pin(d, filled):
    if filled:
        mcircle(d, 32, 24, 14.2)
        mpoly(d, [(21, 33), (43, 33), (32, 55)])
        mcircle(d, 32, 24, 5.6, fill=0)
    else:
        mring(d, 32, 24, 13.8, 4.5)
        mline(d, [(22.5, 35.5), (32, 54)], 4.5)
        mline(d, [(41.5, 35.5), (32, 54)], 4.5)


def ic_pencil(d):
    mpoly(d, [(12, 52), (16, 39), (43, 12), (52, 21), (25, 48)])
    mline(d, [(18, 40.5), (25.5, 48)], 2.3, fill=0)
    mline(d, [(39, 15.5), (48, 24.5)], 2.3, fill=0)


def ic_plus(d):
    mline(d, [(32, 15), (32, 49)], 5.6)
    mline(d, [(15, 32), (49, 32)], 5.6)


def ic_export(d):
    mline(d, [(32, 12), (32, 40)], 5.2)
    mline(d, [(21, 29), (32, 40), (43, 29)], 5.2)
    mline(d, [(14, 41), (14, 51), (50, 51), (50, 41)], 5.0)


def ic_refresh(d):
    for a0, a1 in ((200, 325), (20, 145)):
        mline(d, arc_pts(32, 32, 16.5, a0, a1), 4.6)
        a = math.radians(a1)
        tip = (32 + 16.5 * math.cos(a), 32 + 16.5 * math.sin(a))
        arrow_head(d, tip, a1 + 90, 7.5, 4.6)


def ic_undo(d):
    a0, a1 = -40, 240
    mline(d, arc_pts(32, 33, 17, a0, a1), 4.6)
    a = math.radians(a1)
    tip = (32 + 17 * math.cos(a), 33 + 17 * math.sin(a))
    arrow_head(d, tip, a1 - 90, 8, 4.6)


def ic_ask(d):
    mline(d, [(45, 15), (45, 35), (20, 35)], 5.2)
    mline(d, [(30, 24), (19, 35), (30, 46)], 5.2)


def ic_search(d):
    mring(d, 26, 26, 14, 5.0)
    mline(d, [(37, 37), (52, 52)], 6.0)
    mpoly(d, star_pts(26, 26, 8.4, 2.5, 4))


def ic_chat(d):
    mrrect(d, 9, 11, 55, 45, 11)
    mpoly(d, [(17, 42), (15, 56), (31, 44)])
    for x in (21, 32, 43):
        mcircle(d, x, 28, 3.0, fill=0)


def ic_today(d):
    d.pieslice([18 * K, 33 * K, 46 * K, 61 * K], 180, 360, fill=255)
    mline(d, [(9, 47), (55, 47)], 4.6)
    for a, b in (((32, 9), (32, 17)), ((16, 15), (21, 21)), ((48, 15), (43, 21)),
                 ((7, 32), (14, 33)), ((57, 32), (50, 33))):
        mline(d, [a, b], 4.4)


def ic_focus(d):
    mring(d, 32, 32, 21, 4.6)
    mring(d, 32, 32, 12, 4.6)
    mcircle(d, 32, 32, 4.6)


def ic_habits(d):
    mring(d, 32, 32, 21.5, 4.8)
    mline(d, [(21, 33), (29, 41), (44, 25)], 5.6)


def ic_journal(d):
    mpoly(d, [(50, 9), (51, 22), (43, 36), (29, 47), (14, 52), (18, 39), (29, 25), (40, 14)])
    mline(d, [(47, 13), (19, 48)], 2.3, fill=0)
    mline(d, [(16, 50), (10, 56)], 3.0)


def ic_schedule(d):
    mrrect_ring(d, 10, 13, 54, 55, 8, 4.5)
    mline(d, [(10, 26), (54, 26)], 3.8)
    mline(d, [(23, 8), (23, 18)], 4.6)
    mline(d, [(41, 8), (41, 18)], 4.6)
    mcircle(d, 32, 39, 3.6)


def ic_notes(d):
    mline(d, [(13, 12), (42, 12), (51, 21), (51, 52), (13, 52), (13, 12)], 4.6)
    mline(d, [(42, 12), (42, 21), (51, 21)], 4.0)
    mline(d, [(21, 31), (43, 31)], 3.8)
    mline(d, [(21, 41), (37, 41)], 3.8)


def ic_memory(d):
    mline(d, [(19, 12), (45, 12), (54, 25), (32, 54), (10, 25), (19, 12)], 4.6)
    mline(d, [(10, 25), (54, 25)], 4.0)
    mline(d, [(19, 12), (25, 25), (32, 54)], 3.6)
    mline(d, [(45, 12), (39, 25), (32, 54)], 3.6)


def ic_sliders(d):
    for y, kx in ((18, 25), (32, 41), (46, 28)):
        mline(d, [(10, y), (54, y)], 4.4)
        mcircle(d, kx, y, 8.0, fill=0)
        mcircle(d, kx, y, 5.1)


def ic_voice(d):
    for x, y0, y1 in ((14, 27, 37), (23, 20, 44), (32, 12, 52), (41, 20, 44), (50, 27, 37)):
        mline(d, [(x, y0), (x, y1)], 5.2)


def ic_look(d):
    mcircle(d, 32, 33, 21)
    mcircle(d, 43, 40, 6.0, fill=0)
    for x, y in ((21, 24), (31, 19), (42, 25), (19, 36)):
        mcircle(d, x, y, 3.4, fill=0)


def ic_apps(d):
    for x0 in (10, 34):
        for y0 in (10, 34):
            mrrect(d, x0, y0, x0 + 20, y0 + 20, 5.5)


def ic_data(d):
    mrrect(d, 9, 12, 55, 25, 4.5)
    mrrect_ring(d, 13, 25, 51, 53, 5, 4.4)
    mline(d, [(26, 34), (38, 34)], 4.4)


def ic_advanced(d):
    mrrect_ring(d, 9, 12, 55, 52, 7, 4.4)
    mline(d, [(18, 24), (26, 31), (18, 38)], 3.8)
    mline(d, [(31, 39), (43, 39)], 3.8)


def ic_shortcuts(d):
    mrrect_ring(d, 8, 17, 56, 47, 6.5, 4.4)
    for x in (17, 26, 35, 44):
        mcircle(d, x, 26, 2.5)
    for x in (17, 44):
        mcircle(d, x, 37, 2.5)
    mline(d, [(27, 37), (36, 37)], 4.2)


def ic_dot(d):
    mcircle(d, 32, 32, 10)


MASK_ICONS = {
    "newchat": ic_newchat,
    "settings": ic_settings,
    "close": ic_close,
    "mic": ic_mic,
    "send": ic_send,
    "timer": ic_timer,
    "check": ic_check,
    "pin": lambda d: ic_pin(d, False),
    "pin-on": lambda d: ic_pin(d, True),
    "pencil": ic_pencil,
    "plus": ic_plus,
    "export": ic_export,
    "refresh": ic_refresh,
    "undo": ic_undo,
    "ask": ic_ask,
    "search": ic_search,
    "chat": ic_chat,
    "today": ic_today,
    "focus": ic_focus,
    "habits": ic_habits,
    "journal": ic_journal,
    "schedule": ic_schedule,
    "notes": ic_notes,
    "memory": ic_memory,
    "sliders": ic_sliders,
    "voice": ic_voice,
    "look": ic_look,
    "apps": ic_apps,
    "data": ic_data,
    "advanced": ic_advanced,
    "shortcuts": ic_shortcuts,
    "dot": ic_dot,
}


def save_mask(name, fn):
    img = mcanvas()
    fn(ImageDraw.Draw(img))
    alpha = img.resize((64, 64), Image.LANCZOS)
    out = Image.new("RGBA", (64, 64), (255, 255, 255, 0))
    out.putalpha(alpha)
    out.save(OUT / (name + ".png"), optimize=True)


# ------------------------------------------------------------------ art icons
def acanvas():
    return Image.new("RGBA", (GRID * K, GRID * K), CLEAR)


def E(d, cx, cy, rx, ry=None, fill=None, outline=None, ow=1.5):
    ry = rx if ry is None else ry
    d.ellipse([(cx - rx) * K, (cy - ry) * K, (cx + rx) * K, (cy + ry) * K],
              fill=fill, outline=outline, width=max(1, int(round(ow * K))) if outline else 0)


def R(d, x0, y0, x1, y1, r, fill=None, outline=None, ow=1.5):
    d.rounded_rectangle([x0 * K, y0 * K, x1 * K, y1 * K], radius=r * K,
                        fill=fill, outline=outline, width=max(1, int(round(ow * K))) if outline else 0)


def P(d, pts, fill=None, outline=None, ow=1.5):
    d.polygon([(x * K, y * K) for x, y in pts], fill=fill, outline=outline,
              width=max(1, int(round(ow * K))) if outline else 0)


def Ln(d, pts, w, fill):
    pts = [(x * K, y * K) for x, y in pts]
    d.line(pts, fill=fill, width=max(1, int(round(w * K))), joint="curve")
    r = w * K / 2
    for x, y in (pts[0], pts[-1]):
        d.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def rot(layer, angle, cx=32, cy=32):
    return layer.rotate(angle, resample=Image.BICUBIC, center=(cx * K, cy * K))


def save_art(name, img):
    img.resize((80, 80), Image.LANCZOS).save(OUT / (name + ".png"), optimize=True)


def art_sparkle():
    img, d = acanvas(), None
    d = ImageDraw.Draw(img)
    P(d, star_pts(28, 36, 23.5, 6.8, 4), fill=(247, 204, 96, 255), outline=(198, 128, 28, 255), ow=1.7)
    P(d, star_pts(50.5, 14, 9.6, 3.0, 4), fill=(255, 226, 134, 255), outline=(198, 128, 28, 255), ow=1.3)
    E(d, 24, 29, 2.2, 3.4, fill=(255, 250, 226, 255))
    return img


def art_water():
    img, d = acanvas(), ImageDraw.Draw(acanvas())
    d = ImageDraw.Draw(img)
    blue, edge, lite = (108, 190, 250, 255), (36, 106, 188, 255), (208, 238, 255, 255)
    E(d, 32, 41.5, 17.4, fill=edge)
    P(d, [(32, 5.5), (48, 32), (16, 32)], fill=edge)
    E(d, 32, 40.5, 15.6, fill=blue)
    P(d, [(32, 11.5), (44.5, 32), (19.5, 32)], fill=blue)
    E(d, 24.5, 36, 3.1, 5.2, fill=lite)
    E(d, 39, 46, 1.8, fill=lite)
    return img


def art_book():
    img, d = acanvas(), ImageDraw.Draw(acanvas())
    d = ImageDraw.Draw(img)
    coral, coral_d = (224, 108, 86, 255), (156, 58, 48, 255)
    paper, paper2, ink = (255, 247, 228, 255), (249, 236, 208, 255), (150, 112, 74, 255)
    P(d, [(5, 19), (31, 15), (32, 56), (5, 53)], fill=coral, outline=coral_d, ow=1.7)
    P(d, [(59, 19), (33, 15), (32, 56), (59, 53)], fill=coral, outline=coral_d, ow=1.7)
    P(d, [(9, 16), (31, 12), (32, 49), (9, 46)], fill=paper, outline=ink, ow=1.4)
    P(d, [(55, 16), (33, 12), (32, 49), (55, 46)], fill=paper2, outline=ink, ow=1.4)
    for y in (24, 31, 38):
        Ln(d, [(14, y), (27, y - 1.2)], 1.9, (168, 140, 110, 255))
        Ln(d, [(37, y - 1.2), (50, y)], 1.9, (168, 140, 110, 255))
    return img


def art_run():
    img, d = acanvas(), ImageDraw.Draw(acanvas())
    d = ImageDraw.Draw(img)
    orange, orange_d, lite = (244, 130, 76, 255), (160, 60, 36, 255), (255, 178, 118, 255)
    sole, sole_d = (252, 245, 232, 255), (124, 96, 64, 255)
    R(d, 7, 42, 57, 51, 4.5, fill=sole, outline=sole_d, ow=1.7)
    P(d, [(9, 43), (10, 28), (20, 26), (29, 34), (39, 27), (50, 32), (55, 43)],
      fill=orange, outline=orange_d, ow=1.8)
    P(d, [(43, 43), (50, 32), (55, 43)], fill=lite)
    Ln(d, [(24, 31), (28, 38)], 2.0, (255, 246, 228, 255))
    Ln(d, [(30, 30), (34, 37)], 2.0, (255, 246, 228, 255))
    Ln(d, [(36, 30), (39, 36)], 2.0, (255, 246, 228, 255))
    Ln(d, [(13, 39), (19, 39)], 2.2, (255, 214, 150, 255))
    Ln(d, [(10, 46.5), (54, 46.5)], 1.7, (196, 182, 160, 255))
    return img


def art_meditate():
    img = acanvas()
    d = ImageDraw.Draw(img)
    pink, pink_d, pink_l = (255, 158, 184, 255), (184, 66, 108, 255), (255, 210, 222, 255)
    green, green_d = (118, 190, 118, 255), (52, 118, 64, 255)
    E(d, 32, 48, 23, 6.4, fill=green, outline=green_d, ow=1.5)

    def petal(box, angle, fill):
        lay = acanvas()
        dd = ImageDraw.Draw(lay)
        x0, y0, x1, y1 = box
        dd.ellipse([x0 * K, y0 * K, x1 * K, y1 * K], fill=fill, outline=pink_d,
                   width=int(round(1.6 * K)))
        return rot(lay, angle, 32, 45)

    img.alpha_composite(petal((8, 18, 28, 46), -34, pink))
    img.alpha_composite(petal((36, 18, 56, 46), 34, pink))
    img.alpha_composite(petal((10, 24, 27, 47), -16, pink_l))
    img.alpha_composite(petal((37, 24, 54, 47), 16, pink_l))
    img.alpha_composite(petal((21.5, 8, 42.5, 46), 0, pink))
    d = ImageDraw.Draw(img)
    E(d, 32, 38, 4.6, 6.2, fill=(252, 208, 108, 255), outline=(186, 132, 42, 255), ow=1.3)
    return img


def art_salad():
    img, d = acanvas(), ImageDraw.Draw(acanvas())
    d = ImageDraw.Draw(img)
    g1, g2, g3, gd = (126, 198, 104, 255), (94, 176, 86, 255), (164, 220, 124, 255), (48, 112, 52, 255)
    for cx, cy, r, col in ((20, 31, 10.5, g1), (31, 25, 11.5, g2), (43, 30, 10.5, g3),
                           (25, 25, 8, g3), (38, 24, 8, g1)):
        E(d, cx, cy, r, fill=col, outline=gd, ow=1.5)
    E(d, 23, 30, 4.2, fill=(232, 86, 86, 255), outline=(158, 44, 44, 255), ow=1.3)
    E(d, 40, 28, 4.0, fill=(244, 104, 88, 255), outline=(158, 44, 44, 255), ow=1.3)
    E(d, 33, 33, 2.7, fill=(250, 210, 90, 255), outline=(178, 132, 40, 255), ow=1.2)
    d.pieslice([6.5 * K, 30 * K, 57.5 * K, 62 * K], 0, 180, fill=(164, 116, 62, 255))
    d.pieslice([9 * K, 32.5 * K, 55 * K, 59 * K], 0, 180, fill=(240, 198, 132, 255))
    Ln(d, [(10.5, 46), (53.5, 46)], 2.0, (176, 126, 70, 255))
    return img


def art_sleep():
    img, d = acanvas(), ImageDraw.Draw(acanvas())
    d = ImageDraw.Draw(img)
    moon, edge, star = (255, 216, 120, 255), (192, 144, 44, 255), (255, 240, 178, 255)
    E(d, 30, 34, 22.5, fill=edge)
    E(d, 30, 34, 20.4, fill=moon)
    E(d, 42.5, 25.5, 17.6, fill=CLEAR)
    P(d, star_pts(50, 14, 8.6, 2.6, 4), fill=star, outline=edge, ow=1.1)
    E(d, 54, 34, 2.4, fill=star)
    E(d, 42, 51, 2.0, fill=star)
    return img


def art_write():
    img, d = acanvas(), ImageDraw.Draw(acanvas())
    d = ImageDraw.Draw(img)
    paper, edge, line = (255, 247, 228, 255), (146, 114, 80, 255), (136, 162, 194, 255)
    R(d, 10, 12, 40, 53, 4.5, fill=paper, outline=edge, ow=1.7)
    for y in (23, 31, 39):
        Ln(d, [(17, y), (33, y)], 2.0, line)
    lay = acanvas()
    dd = ImageDraw.Draw(lay)
    pink, pink_d = (236, 116, 152, 255), (160, 60, 96, 255)
    purple, purple_d = (158, 124, 224, 255), (92, 64, 152, 255)
    wood, wood_d, lead = (244, 208, 156, 255), (124, 90, 52, 255), (74, 56, 46, 255)
    R(dd, 38, 6, 46, 14, 2.4, fill=pink, outline=pink_d, ow=1.4)
    R(dd, 38, 13.5, 46, 44, 1.6, fill=purple, outline=purple_d, ow=1.5)
    P(dd, [(38, 43.5), (46, 43.5), (42, 53.5)], fill=wood, outline=wood_d, ow=1.4)
    P(dd, [(40.4, 51.2), (43.6, 51.2), (42, 55.4)], fill=lead)
    img.alpha_composite(rot(lay, -38, 32, 34))
    return img


def art_target():
    img, d = acanvas(), ImageDraw.Draw(acanvas())
    d = ImageDraw.Draw(img)
    red, red_d, cream = (230, 88, 92, 255), (156, 50, 56, 255), (255, 243, 220, 255)
    E(d, 32, 32, 23.5, fill=red, outline=red_d, ow=1.8)
    E(d, 32, 32, 17.8, fill=cream, outline=red_d, ow=1.4)
    E(d, 32, 32, 12.4, fill=red, outline=red_d, ow=1.4)
    E(d, 32, 32, 7, fill=cream, outline=red_d, ow=1.4)
    E(d, 32, 32, 3.4, fill=(240, 178, 58, 255), outline=red_d, ow=1.1)
    return img


def art_leaf():
    img = acanvas()
    lay = acanvas()
    dd = ImageDraw.Draw(lay)
    leaf, leaf_d, vein = (112, 192, 108, 255), (46, 114, 60, 255), (226, 246, 202, 255)
    Ln(dd, [(5, 32), (11, 32)], 2.6, leaf_d)
    E(dd, 33, 32, 24, 13.6, fill=leaf, outline=leaf_d, ow=1.8)
    Ln(dd, [(12, 32), (52, 32)], 2.1, vein)
    for x in (22, 32, 42):
        Ln(dd, [(x, 32), (x + 4.5, 26.5)], 1.5, vein)
        Ln(dd, [(x, 32), (x + 4.5, 37.5)], 1.5, vein)
    img.alpha_composite(rot(lay, 42))
    return img


def art_strong():
    img = acanvas()
    lay = acanvas()
    dd = ImageDraw.Draw(lay)
    steel, steel_d, lite = (154, 174, 202, 255), (66, 86, 118, 255), (208, 222, 240, 255)
    Ln(dd, [(20, 32), (44, 32)], 5.2, steel_d)
    R(dd, 15, 17, 23, 47, 4, fill=steel, outline=steel_d, ow=1.7)
    R(dd, 41, 17, 49, 47, 4, fill=steel, outline=steel_d, ow=1.7)
    R(dd, 7, 22, 15, 42, 3.5, fill=lite, outline=steel_d, ow=1.7)
    R(dd, 49, 22, 57, 42, 3.5, fill=lite, outline=steel_d, ow=1.7)
    for x in (28.5, 32, 35.5):
        Ln(dd, [(x, 29.5), (x, 34.5)], 1.8, lite)
    img.alpha_composite(rot(lay, -28))
    return img


def art_music():
    img, d = acanvas(), ImageDraw.Draw(acanvas())
    d = ImageDraw.Draw(img)
    pink, pink_d, lite = (238, 112, 168, 255), (158, 52, 104, 255), (255, 198, 224, 255)
    Ln(d, [(26, 23), (26, 47)], 3.4, pink_d)
    Ln(d, [(48, 17), (48, 42)], 3.4, pink_d)
    P(d, [(24.3, 13), (50.6, 8), (50.6, 19), (24.3, 24)], fill=pink, outline=pink_d, ow=1.6)
    E(d, 20.5, 48, 8.6, 6.2, fill=pink, outline=pink_d, ow=1.7)
    E(d, 42.5, 43, 8.6, 6.2, fill=pink, outline=pink_d, ow=1.7)
    E(d, 18, 46.5, 2.0, 1.4, fill=lite)
    return img


def face(fill, edge):
    img = acanvas()
    d = ImageDraw.Draw(img)
    E(d, 32, 33, 23.5, fill=fill, outline=edge, ow=2.0)
    return img, d


EYE = (72, 48, 36, 255)


def art_m_great():
    img, d = face((255, 213, 96, 255), (202, 136, 36, 255))
    E(d, 16.5, 38, 3.2, fill=(255, 176, 148, 255))
    E(d, 47.5, 38, 3.2, fill=(255, 176, 148, 255))
    for x0 in (19, 34):
        d.arc([x0 * K, 23 * K, (x0 + 11) * K, 34 * K], 200, 340, fill=EYE,
              width=int(round(2.7 * K)))
    d.chord([19 * K, 29 * K, 45 * K, 50 * K], 0, 180, fill=EYE)
    E(d, 32, 44.5, 5.0, 3.2, fill=(246, 128, 138, 255))
    return img


def art_m_good():
    img, d = face((255, 194, 116, 255), (194, 124, 50, 255))
    E(d, 16.5, 38, 3.0, fill=(252, 168, 132, 255))
    E(d, 47.5, 38, 3.0, fill=(252, 168, 132, 255))
    for x in (24.5, 39.5):
        E(d, x, 28.5, 2.9, fill=EYE)
        E(d, x - 0.9, 27.6, 0.9, fill=(255, 244, 224, 255))
    d.arc([21 * K, 31 * K, 43 * K, 47 * K], 25, 155, fill=EYE, width=int(round(2.9 * K)))
    return img


def art_m_okay():
    img, d = face((128, 208, 196, 255), (50, 138, 130, 255))
    for x in (24.5, 39.5):
        E(d, x, 29, 2.9, fill=EYE)
        E(d, x - 0.9, 28.1, 0.9, fill=(232, 250, 246, 255))
    Ln(d, [(25, 41), (39, 41)], 2.9, EYE)
    return img


def art_m_low():
    img, d = face((144, 178, 220, 255), (68, 102, 158, 255))
    for x in (24.5, 39.5):
        E(d, x, 29.5, 2.8, fill=EYE)
        E(d, x - 0.9, 28.6, 0.9, fill=(230, 238, 250, 255))
    d.arc([23 * K, 37 * K, 41 * K, 51 * K], 205, 335, fill=EYE, width=int(round(2.9 * K)))
    return img


def art_m_rough():
    img, d = face((170, 154, 208, 255), (92, 76, 144, 255))
    Ln(d, [(21, 26), (26, 29), (21, 32)], 2.5, EYE)
    Ln(d, [(43, 26), (38, 29), (43, 32)], 2.5, EYE)
    Ln(d, [(21, 44), (26.5, 41), (32, 44), (37.5, 41), (43, 44)], 2.9, EYE)
    E(d, 46, 35, 2.5, 3.4, fill=(158, 214, 250, 255), outline=(66, 124, 184, 255), ow=1.2)
    return img


ART_ICONS = {
    "h-sparkle": art_sparkle,
    "h-water": art_water,
    "h-book": art_book,
    "h-run": art_run,
    "h-meditate": art_meditate,
    "h-salad": art_salad,
    "h-sleep": art_sleep,
    "h-write": art_write,
    "h-target": art_target,
    "h-leaf": art_leaf,
    "h-strong": art_strong,
    "h-music": art_music,
    "m-great": art_m_great,
    "m-good": art_m_good,
    "m-okay": art_m_okay,
    "m-low": art_m_low,
    "m-rough": art_m_rough,
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # Remove old icons so a renamed icon never leaves a stale file behind.
    for old in OUT.glob("*.png"):
        old.unlink()
    for name, fn in MASK_ICONS.items():
        save_mask(name, fn)
    for name, fn in ART_ICONS.items():
        save_art(name, fn())
    print("Wrote %d icons to %s" % (len(MASK_ICONS) + len(ART_ICONS), OUT))


if __name__ == "__main__":
    main()
