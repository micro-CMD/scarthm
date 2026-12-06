# -*- coding: utf-8 -*-
"""Generate modern UI assets for the refactored rhythm game sb3."""
import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build", "assets")
os.makedirs(OUT, exist_ok=True)

SS = 2  # supersampling factor

CYAN = (57, 231, 255)
MAGENTA = (255, 77, 216)
AMBER = (255, 200, 87)
VIOLET = (155, 123, 255)
GREEN = (80, 255, 170)
RED = (255, 74, 120)
WHITE = (242, 248, 255)
MUTED = (142, 162, 196)
DARK = (7, 9, 18)

LANE_COLORS = [CYAN, MAGENTA, AMBER, VIOLET]

FONT_TITLE = "C:/Windows/Fonts/bahnschrift.ttf"
FONT_BOLD = "C:/Windows/Fonts/segoeuib.ttf"
FONT_BODY = "C:/Windows/Fonts/segoeui.ttf"
FONT_MONO = "C:/Windows/Fonts/CascadiaMono.ttf"
FONT_GLYPH = "C:/Windows/Fonts/bahnschrift.ttf"


def sc(v):
    return int(round(v * SS))


def font(path, size):
    try:
        return ImageFont.truetype(path, sc(size))
    except Exception:
        return ImageFont.truetype(FONT_BOLD, sc(size))


def new_canvas(w, h):
    return Image.new("RGBA", (sc(w), sc(h)), (0, 0, 0, 0))


def save(img, name, w, h):
    img = img.resize((w, h), Image.LANCZOS)
    img.save(os.path.join(OUT, name))
    print("wrote", name, img.size)


def rgba(c, a=255):
    return (c[0], c[1], c[2], a)


def text_width(draw, s, f, tracking=0):
    if not s:
        return 0
    w = sum(draw.textlength(ch, font=f) for ch in s) + tracking * sc(1) * (len(s) - 1)
    return w


def draw_tracked(draw, xy, s, f, fill, tracking=0, anchor="la", stroke_width=0, stroke_fill=None):
    """Draw text with letter spacing. anchor is one of la/lm/ls/ma/mm/ms/ra/rm/rs."""
    if not s:
        return
    x, y = xy
    tr = tracking * sc(1)
    widths = [draw.textlength(ch, font=f) for ch in s]
    total = sum(widths) + tr * (len(s) - 1)
    if anchor[0] == "m":
        x -= total / 2
    elif anchor[0] == "r":
        x -= total
    vanchor = "l" + anchor[1]
    for ch, w in zip(s, widths):
        draw.text((x, y), ch, font=f, fill=fill, anchor=vanchor,
                  stroke_width=sc(stroke_width) if stroke_width else 0,
                  stroke_fill=stroke_fill)
        x += w + tr


def text_layer(size, xy, s, f, fill, tracking=0, anchor="la", stroke_width=0, stroke_fill=None):
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    draw_tracked(d, xy, s, f, fill, tracking, anchor, stroke_width, stroke_fill)
    return layer


def add_glow_text(img, xy, s, f, color, tracking=0, anchor="la", blur=10, passes=2, stroke_width=0, glow_alpha=170):
    size = img.size
    for _ in range(passes):
        layer = text_layer(size, xy, s, f, rgba(color, glow_alpha), tracking, anchor, stroke_width)
        layer = layer.filter(ImageFilter.GaussianBlur(sc(blur)))
        img.alpha_composite(layer)
    img.alpha_composite(text_layer(size, xy, s, f, rgba(color, 255), tracking, anchor, stroke_width))
    return img


def add_glow_rect(img, box, radius, color, blur=12, width=0, fill=None):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([sc(box[0]), sc(box[1]), sc(box[2]), sc(box[3])],
                        radius=sc(radius), outline=rgba(color, 190) if width else None,
                        width=sc(width) if width else 0, fill=fill)
    layer = layer.filter(ImageFilter.GaussianBlur(sc(blur)))
    img.alpha_composite(layer)
    return img


def add_glow_line(img, pts, color, blur=10, width=2):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.line([(sc(x), sc(y)) for x, y in pts], fill=rgba(color, 220), width=sc(width))
    layer = layer.filter(ImageFilter.GaussianBlur(sc(blur)))
    img.alpha_composite(layer)
    return img


def base_gradient(w, h, top=(5, 6, 13), bottom=(11, 16, 32)):
    yy = np.linspace(0, 1, sc(h))[:, None]
    arr = np.array(top, dtype=np.float32) * (1 - yy) + np.array(bottom, dtype=np.float32) * yy
    arr = np.repeat(arr[:, None, :], sc(w), axis=1)
    return Image.fromarray(np.uint8(np.clip(arr, 0, 255)), "RGB").convert("RGBA")


def add_radial(img, cx, cy, r, color, strength=1.0, power=2.0):
    w, h = img.size
    Y, X = np.mgrid[0:h, 0:w]
    d = np.sqrt((X - sc(cx)) ** 2 + (Y - sc(cy)) ** 2) / sc(r)
    a = np.clip(1 - d, 0, 1) ** power * strength
    layer = np.zeros((h, w, 4), dtype=np.uint8)
    layer[..., 0] = color[0]
    layer[..., 1] = color[1]
    layer[..., 2] = color[2]
    layer[..., 3] = np.uint8(np.clip(a * 255, 0, 255))
    return Image.alpha_composite(img, Image.fromarray(layer, "RGBA"))


def add_vignette(img, strength=0.65, start=0.45):
    w, h = img.size
    Y, X = np.mgrid[0:h, 0:w]
    nx = (X - w / 2) / (w / 2)
    ny = (Y - h / 2) / (h / 2)
    d = np.sqrt(nx * nx + ny * ny)
    a = np.clip((d - start) / (1.2 - start), 0, 1) ** 1.7 * strength
    layer = np.zeros((h, w, 4), dtype=np.uint8)
    layer[..., 3] = np.uint8(np.clip(a * 255, 0, 255))
    return Image.alpha_composite(img, Image.fromarray(layer, "RGBA"))


def add_grid(img, step=40, color=CYAN, alpha=14, horizon=None):
    w, h = img.size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for x in range(0, w, sc(step)):
        d.line([(x, 0), (x, h)], fill=rgba(color, alpha), width=max(1, sc(0.5)))
    for y in range(0, h, sc(step)):
        d.line([(0, y), (w, y)], fill=rgba(color, alpha), width=max(1, sc(0.5)))
    if horizon is not None:
        for x in range(-w, w * 2, sc(step * 2)):
            d.line([(sc(480), sc(horizon)), (x, h)], fill=rgba(color, alpha // 2), width=max(1, sc(0.5)))
    img.alpha_composite(layer)
    return img


def add_stars(img, n=90, seed=7):
    random.seed(seed)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(n):
        x = random.uniform(0, img.size[0])
        y = random.uniform(0, img.size[1])
        r = random.uniform(0.4, 1.8) * SS
        a = random.randint(25, 110)
        c = random.choice([CYAN, MAGENTA, WHITE, VIOLET])
        d.ellipse([x - r, y - r, x + r, y + r], fill=rgba(c, a))
    img.alpha_composite(layer)
    return img


def rounded(draw, box, radius, fill=None, outline=None, width=1):
    draw.rounded_rectangle([sc(box[0]), sc(box[1]), sc(box[2]), sc(box[3])],
                           radius=sc(radius), fill=fill,
                           outline=outline, width=sc(width) if width else 0)


def crosshair(img, x, y, size=8, color=MUTED, alpha=90):
    d = ImageDraw.Draw(img)
    d.line([(sc(x - size), sc(y)), (sc(x + size), sc(y))], fill=rgba(color, alpha), width=max(1, sc(0.7)))
    d.line([(sc(x), sc(y - size)), (sc(x), sc(y + size))], fill=rgba(color, alpha), width=max(1, sc(0.7)))


def prism_logo(img, cx, cy, scale=1.0):
    # triangle + refracted rays
    tri = [(cx, cy - 58 * scale), (cx - 62 * scale, cy + 44 * scale), (cx + 62 * scale, cy + 44 * scale)]
    add_glow_line(img, tri + [tri[0]], CYAN, blur=14, width=3)
    d = ImageDraw.Draw(img)
    d.polygon([(sc(x), sc(y)) for x, y in tri], fill=(57, 231, 255, 18), outline=rgba(WHITE, 210), width=max(1, sc(1.4)))
    # inner facet
    d.line([(sc(cx), sc(cy - 58 * scale)), (sc(cx), sc(cy + 44 * scale))], fill=rgba(CYAN, 90), width=max(1, sc(0.8)))
    d.line([(sc(cx - 62 * scale), sc(cy + 44 * scale)), (sc(cx + 30 * scale), sc(cy - 20 * scale))], fill=rgba(MAGENTA, 60), width=max(1, sc(0.8)))
    # rays to the right
    ray_cols = [RED, AMBER, GREEN, CYAN, VIOLET]
    for i, c in enumerate(ray_cols):
        y0 = cy - 20 * scale + i * 9 * scale
        x0 = cx + 60 * scale
        x1 = cx + 150 * scale
        y1 = cy - 40 * scale + i * 20 * scale
        add_glow_line(img, [(x0, y0), (x1, y1)], c, blur=7, width=1.5)
    # rays to the left (faint)
    for i, c in enumerate(ray_cols[:3]):
        y0 = cy - 12 * scale + i * 10 * scale
        add_glow_line(img, [(cx - 58 * scale, y0), (cx - 130 * scale, y0 - 20 * scale)], c, blur=6, width=1)
    return img


# ---------------------------------------------------------------- backgrounds
def make_menu_bg():
    w, h = 480, 360
    img = base_gradient(w, h, (4, 5, 11), (12, 16, 34))
    img = add_radial(img, 120, 40, 260, CYAN, 0.28)
    img = add_radial(img, 400, 330, 300, MAGENTA, 0.20)
    img = add_radial(img, 240, 180, 220, VIOLET, 0.10)
    img = add_grid(img, 40, CYAN, 8, horizon=230)
    img = add_stars(img, 110, 11)
    img = add_vignette(img, 0.7)
    save(img, "menu_bg.png", 960, 720)


def make_game_bg():
    w, h = 480, 360
    img = base_gradient(w, h, (3, 4, 9), (8, 10, 22))
    img = add_radial(img, 240, 300, 280, CYAN, 0.12)
    img = add_radial(img, 60, 80, 220, VIOLET, 0.10)
    img = add_radial(img, 430, 120, 220, MAGENTA, 0.08)
    img = add_grid(img, 40, CYAN, 5, horizon=210)
    img = add_stars(img, 70, 23)
    img = add_vignette(img, 0.75)
    save(img, "game_bg.png", 960, 720)


def make_result_bg():
    w, h = 480, 360
    img = base_gradient(w, h, (4, 5, 12), (10, 14, 30))
    img = add_radial(img, 240, 180, 300, CYAN, 0.16)
    img = add_radial(img, 240, 180, 220, VIOLET, 0.12)
    img = add_radial(img, 420, 340, 240, MAGENTA, 0.14)
    img = add_grid(img, 40, CYAN, 7, horizon=200)
    img = add_stars(img, 90, 31)
    img = add_vignette(img, 0.72)
    save(img, "result_bg.png", 960, 720)


# ---------------------------------------------------------------- menu title
def make_menu_title():
    w, h = 480, 360
    img = new_canvas(w, h)
    d = ImageDraw.Draw(img)

    # corner tags
    f_tag = font(FONT_MONO, 11)
    draw_tracked(d, (sc(24), sc(26)), "RHYTHM / 01", f_tag, rgba(CYAN, 220), tracking=1.2, anchor="la")
    draw_tracked(d, (sc(456), sc(26)), "LUMEN AUDIO", f_tag, rgba(MUTED, 190), tracking=1.2, anchor="ra")
    d.line([(sc(24), sc(40)), (sc(120), sc(40))], fill=rgba(CYAN, 120), width=max(1, sc(0.7)))
    d.line([(sc(360), sc(40)), (sc(456), sc(40))], fill=rgba(MAGENTA, 90), width=max(1, sc(0.7)))

    prism_logo(img, 240, 88, 0.72)

    f_title = font(FONT_TITLE, 62)
    add_glow_text(img, (sc(240), sc(146)), "LUMEN", f_title, WHITE, tracking=9, anchor="ma", blur=10, passes=1, glow_alpha=70)
    add_glow_text(img, (sc(240), sc(208)), "REFRACT", f_title, CYAN, tracking=9, anchor="ma", blur=12, passes=1, glow_alpha=90)

    f_sub = font(FONT_MONO, 12)
    draw_tracked(d, (sc(240), sc(282)), "A FOUR-LANE RHYTHM EXPERIENCE", f_sub, rgba(MUTED, 220), tracking=3.0, anchor="ma")

    # start button
    add_glow_rect(img, (160, 300, 320, 338), 19, CYAN, blur=14, width=1.5, fill=rgba(CYAN, 16))
    rounded(d, (160, 300, 320, 338), 19, fill=(57, 231, 255, 18), outline=rgba(CYAN, 210), width=1.2)
    f_btn = font(FONT_MONO, 14)
    add_glow_text(img, (sc(240), sc(319)), "TAP TO START", f_btn, WHITE, tracking=3.2, anchor="mm", blur=5, passes=1, glow_alpha=60)

    # footer
    f_foot = font(FONT_MONO, 9)
    draw_tracked(d, (sc(24), sc(348)), "D / F / J / K", f_foot, rgba(MUTED, 190), tracking=1.0, anchor="la")
    draw_tracked(d, (sc(456), sc(348)), "TOUCH ENABLED", f_foot, rgba(MUTED, 190), tracking=1.0, anchor="ra")
    draw_tracked(d, (sc(240), sc(348)), "01 TRACK  ·  100 BPM", f_foot, rgba(MUTED, 150), tracking=1.0, anchor="ma")

    # decorative lines
    d.line([(sc(24), sc(290)), (sc(150), sc(290))], fill=rgba(CYAN, 55), width=max(1, sc(0.6)))
    d.line([(sc(330), sc(290)), (sc(456), sc(290))], fill=rgba(MAGENTA, 55), width=max(1, sc(0.6)))
    crosshair(img, 24, 328, 6, CYAN, 80)
    crosshair(img, 456, 328, 6, MAGENTA, 80)
    save(img, "menu_title.png", 960, 720)


# ---------------------------------------------------------------- cover art
def draw_cover(img, x, y, size):
    d = ImageDraw.Draw(img)
    # card background
    rounded(d, (x, y, x + size, y + size), 14, fill=(8, 11, 24, 235), outline=rgba(WHITE, 45), width=1)
    # inner gradient glows
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    rounded(ld, (x + 8, y + 8, x + size - 8, y + size - 8), 10, fill=(20, 28, 54, 255))
    img.alpha_composite(layer)
    # grid inside
    inner = Image.new("RGBA", img.size, (0, 0, 0, 0))
    idr = ImageDraw.Draw(inner)
    for i in range(1, 8):
        px = x + 8 + (size - 16) * i / 8
        py = y + 8 + (size - 16) * i / 8
        idr.line([(sc(px), sc(y + 8)), (sc(px), sc(y + size - 8))], fill=rgba(CYAN, 18), width=max(1, sc(0.5)))
        idr.line([(sc(x + 8), sc(py)), (sc(x + size - 8), sc(py))], fill=rgba(CYAN, 18), width=max(1, sc(0.5)))
    img.alpha_composite(inner)
    # small prism near the top of the card
    cx = x + size / 2
    prism_logo(img, cx, y + size * 0.40, 0.42)
    # big track number
    f_num = font(FONT_TITLE, 64)
    add_glow_text(img, (sc(cx), sc(y + size * 0.75)), "01", f_num, WHITE, tracking=0, anchor="mm", blur=9, passes=1, glow_alpha=70)
    # labels
    f_lbl = font(FONT_MONO, 8)
    draw_tracked(d, (sc(x + 16), sc(y + 16)), "ORIGINAL TRACK", f_lbl, rgba(CYAN, 200), tracking=1.1, anchor="la")
    draw_tracked(d, (sc(cx), sc(y + size - 16)), "LUMEN", f_lbl, rgba(MUTED, 200), tracking=1.4, anchor="ma")
    return img


# ---------------------------------------------------------------- menu select
def make_menu_select():
    w, h = 480, 360
    img = new_canvas(w, h)
    d = ImageDraw.Draw(img)

    f_tag = font(FONT_MONO, 11)
    draw_tracked(d, (sc(24), sc(26)), "SELECT TRACK", f_tag, rgba(CYAN, 220), tracking=1.4, anchor="la")
    draw_tracked(d, (sc(456), sc(26)), "01 / 01", f_tag, rgba(MUTED, 190), tracking=1.2, anchor="ra")
    d.line([(sc(24), sc(42)), (sc(456), sc(42))], fill=rgba(WHITE, 35), width=max(1, sc(0.6)))

    draw_cover(img, 36, 62, 156)

    # song info
    f_title = font(FONT_TITLE, 34)
    add_glow_text(img, (sc(214), sc(96)), "PRISM LIGHT", f_title, WHITE, tracking=1.6, anchor="lm", blur=9, passes=1, glow_alpha=70)
    f_artist = font(FONT_MONO, 12)
    draw_tracked(d, (sc(216), sc(122)), "LUMEN", f_artist, rgba(CYAN, 230), tracking=2.4, anchor="la")
    d.line([(sc(214), sc(140)), (sc(456), sc(140))], fill=rgba(WHITE, 35), width=max(1, sc(0.6)))

    f_lbl = font(FONT_MONO, 10)
    f_val = font(FONT_MONO, 13)
    rows = [("BPM", "100", WHITE), ("LENGTH", "2:09", WHITE), ("DIFFICULTY", "FUTURE 4", AMBER)]
    y = 158
    for label, val, col in rows:
        draw_tracked(d, (sc(216), sc(y)), label, f_lbl, rgba(MUTED, 210), tracking=1.2, anchor="la")
        draw_tracked(d, (sc(320), sc(y)), val, f_val, rgba(col, 240), tracking=1.0, anchor="la")
        y += 26
    # description
    f_desc = font(FONT_BODY, 10)
    draw_tracked(d, (sc(216), sc(244)), "A crystalline journey through", f_desc, rgba(MUTED, 200), tracking=0.2, anchor="la")
    draw_tracked(d, (sc(216), sc(260)), "light and refraction.", f_desc, rgba(MUTED, 200), tracking=0.2, anchor="la")

    # play button
    add_glow_rect(img, (176, 292, 360, 330), 19, CYAN, blur=16, width=1.5, fill=rgba(CYAN, 16))
    rounded(d, (176, 292, 360, 330), 19, fill=(57, 231, 255, 20), outline=rgba(CYAN, 220), width=1.2)
    f_play = font(FONT_MONO, 15)
    add_glow_text(img, (sc(268), sc(311)), "PLAY", f_play, WHITE, tracking=4.0, anchor="mm", blur=6, passes=1, glow_alpha=60)
    f_small = font(FONT_MONO, 8)
    draw_tracked(d, (sc(268), sc(346)), "CLICK / TAP TO START", f_small, rgba(MUTED, 170), tracking=1.6, anchor="ma")

    # back button
    rounded(d, (24, 304, 96, 332), 12, fill=(255, 255, 255, 8), outline=rgba(WHITE, 60), width=1)
    f_back = font(FONT_MONO, 10)
    draw_tracked(d, (sc(60), sc(318)), "‹ BACK", f_back, rgba(MUTED, 220), tracking=1.0, anchor="mm")

    crosshair(img, 24, 70, 6, CYAN, 70)
    crosshair(img, 456, 70, 6, MAGENTA, 70)
    save(img, "menu_select.png", 960, 720)


# ---------------------------------------------------------------- track
def make_track():
    w, h = 480, 360
    img = new_canvas(w, h)
    d = ImageDraw.Draw(img)

    # geometry in stage units -> image coords
    def ix(x):
        return 240 + x

    def iy(y):
        return 180 - y

    top_y = iy(160)
    judge_y = iy(-92)
    bottom_y = 360
    far = 0.22
    lane_near = [-186, -67, 67, 186]
    near_edges = [-253, -126.5, 0, 126.5, 253]
    far_edges = [e * far for e in near_edges]

    # outer trapezoid
    poly = [(ix(far_edges[0]), top_y), (ix(far_edges[-1]), top_y), (ix(near_edges[-1]), bottom_y), (ix(near_edges[0]), bottom_y)]
    d.polygon([(sc(x), sc(y)) for x, y in poly], fill=(10, 15, 30, 155))

    # lane fills (alternating)
    for i in range(4):
        a = (ix(far_edges[i]), top_y)
        b = (ix(far_edges[i + 1]), top_y)
        c = (ix(near_edges[i + 1]), bottom_y)
        e = (ix(near_edges[i]), bottom_y)
        col = LANE_COLORS[i]
        alpha = 14 if i % 2 == 0 else 8
        d.polygon([(sc(x), sc(y)) for x, y in [a, b, c, e]], fill=rgba(col, alpha))

    # lane divider glows
    for i in range(1, 4):
        add_glow_line(img, [(ix(far_edges[i]), top_y), (ix(near_edges[i]), bottom_y)], LANE_COLORS[i - 1], blur=9, width=1.2)
        d.line([(sc(ix(far_edges[i])), sc(top_y)), (sc(ix(near_edges[i])), sc(bottom_y))],
               fill=rgba(WHITE, 55), width=max(1, sc(0.6)))

    # outer rails
    add_glow_line(img, [(ix(far_edges[0]), top_y), (ix(near_edges[0]), bottom_y)], CYAN, blur=12, width=2.2)
    add_glow_line(img, [(ix(far_edges[-1]), top_y), (ix(near_edges[-1]), bottom_y)], MAGENTA, blur=12, width=2.2)
    d.line([(sc(ix(far_edges[0])), sc(top_y)), (sc(ix(near_edges[0])), sc(bottom_y))], fill=rgba(CYAN, 180), width=max(1, sc(0.9)))
    d.line([(sc(ix(far_edges[-1])), sc(top_y)), (sc(ix(near_edges[-1])), sc(bottom_y))], fill=rgba(MAGENTA, 180), width=max(1, sc(0.9)))

    # top fade
    fade = Image.new("RGBA", img.size, (0, 0, 0, 0))
    fd = ImageDraw.Draw(fade)
    for yy in range(sc(28), sc(100)):
        a = int(220 * (1 - (yy - sc(28)) / sc(72)))
        fd.line([(0, yy), (img.size[0], yy)], fill=(3, 4, 9, a))
    img.alpha_composite(fade)

    # scanlines
    sl = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sl)
    for yy in range(sc(top_y), sc(bottom_y), sc(4)):
        sd.line([(0, yy), (img.size[0], yy)], fill=rgba(CYAN, 5), width=max(1, sc(0.4)))
    img.alpha_composite(sl)

    # judge line
    add_glow_line(img, [(ix(-240), judge_y), (ix(240), judge_y)], CYAN, blur=14, width=3)
    d.line([(sc(ix(-240)), sc(judge_y)), (sc(ix(240)), sc(judge_y))], fill=rgba(WHITE, 235), width=max(1, sc(1.4)))
    # judge line lane accents
    for i in range(4):
        cx = lane_near[i]
        d.line([(sc(ix(cx - 26)), sc(judge_y)), (sc(ix(cx + 26)), sc(judge_y))],
               fill=rgba(LANE_COLORS[i], 220), width=max(1, sc(1.8)))
    # small ticks at boundaries
    for e in near_edges:
        d.line([(sc(ix(e)), sc(judge_y - 4)), (sc(ix(e)), sc(judge_y + 4))], fill=rgba(WHITE, 120), width=max(1, sc(0.7)))

    # key labels at bottom
    f_key = font(FONT_MONO, 18)
    f_hint = font(FONT_MONO, 7)
    for i, cx in enumerate(lane_near):
        x = ix(cx)
        y = 340
        rounded(d, (x - 15, y - 13, x + 15, y + 13), 6, fill=(6, 9, 18, 190), outline=rgba(LANE_COLORS[i], 120), width=0.8)
        draw_tracked(d, (sc(x), sc(y)), "DFJK"[i], f_key, rgba(WHITE, 220), tracking=0, anchor="mm")
    # (touch hint omitted: key labels are self-explanatory)

    # side beams
    for x, col in [(0, CYAN), (480, MAGENTA)]:
        add_glow_line(img, [(x, 40), (x, 360)], col, blur=18, width=1.5)

    # bottom fade
    fade2 = Image.new("RGBA", img.size, (0, 0, 0, 0))
    fd2 = ImageDraw.Draw(fade2)
    for yy in range(sc(320), sc(360)):
        a = int(180 * ((yy - sc(320)) / sc(40)))
        fd2.line([(0, yy), (img.size[0], yy)], fill=(3, 4, 9, a))
    img.alpha_composite(fade2)

    save(img, "track.png", 960, 720)


# ---------------------------------------------------------------- HUD
def make_hud():
    w, h = 480, 360
    img = new_canvas(w, h)
    d = ImageDraw.Draw(img)

    # The digit clones keep the ORIGINAL hud_x / hud_y slots (unchanged data),
    # so every label here is placed to frame those exact slots:
    #   combo  y=166 stage -> image y=14..24   (logical units below)
    #   score  y=150 stage -> image y=23..37   x=396..466
    #   acc    y=112 stage -> image y=61..75   x=396..466
    #   judge  y=-138      -> image y=309..327 x=184..296
    top = Image.new("RGBA", img.size, (0, 0, 0, 0))
    td = ImageDraw.Draw(top)
    for yy in range(0, sc(100)):
        a = int(140 * (1 - yy / sc(100)))
        td.line([(0, yy), (img.size[0], yy)], fill=(3, 4, 9, a))
    img.alpha_composite(top)

    f_lbl = font(FONT_MONO, 8)
    f_small = font(FONT_MONO, 7)

    # left: now-playing card.  No digit slots live in this area.
    add_glow_rect(img, (6, 4, 182, 62), 12, CYAN, blur=11, width=0.9,
                  fill=rgba((8, 12, 24), 190))
    rounded(d, (6, 4, 182, 62), 12, fill=(8, 12, 24, 200),
            outline=rgba(CYAN, 90), width=0.8)
    draw_tracked(d, (sc(16), sc(11)), "NOW PLAYING", f_lbl,
                 rgba(CYAN, 220), tracking=1.4, anchor="la")
    f_song = font(FONT_TITLE, 17)
    add_glow_text(img, (sc(16), sc(23)), "PRISM LIGHT", f_song, WHITE,
                  tracking=0.8, anchor="la", blur=6, passes=1, glow_alpha=50)
    draw_tracked(d, (sc(16), sc(49)), "100 BPM   /   4 LANE", f_small,
                 rgba(MUTED, 215), tracking=0.8, anchor="la")

    # centre: combo frame (digits sit at logical y 4..24)
    add_glow_rect(img, (196, 0, 284, 46), 16, VIOLET, blur=10, width=0.8,
                  fill=rgba((6, 9, 18), 150))
    rounded(d, (196, 0, 284, 46), 16, fill=(6, 9, 18, 170),
            outline=rgba(WHITE, 35), width=0.7)
    draw_tracked(d, (sc(240), sc(34)), "COMBO", f_small,
                 rgba(MUTED, 215), tracking=2.2, anchor="ma")

    # right: score / accuracy stack above their two digit rows
    add_glow_rect(img, (384, 4, 474, 88), 12, MAGENTA, blur=12, width=0.9,
                  fill=rgba((8, 12, 24), 195))
    rounded(d, (384, 4, 474, 88), 12, fill=(8, 12, 24, 205),
            outline=rgba(MAGENTA, 95), width=0.8)
    draw_tracked(d, (sc(390), sc(8)), "SCORE", f_small,
                 rgba(CYAN, 230), tracking=1.5, anchor="la")
    draw_tracked(d, (sc(390), sc(50)), "ACCURACY", f_small,
                 rgba(MAGENTA, 230), tracking=1.5, anchor="la")

    # judgement accents: the word itself is drawn by the HUD clones
    d.line([(sc(150), sc(322)), (sc(176), sc(322))], fill=rgba(CYAN, 130), width=max(1, sc(0.8)))
    d.line([(sc(304), sc(322)), (sc(330), sc(322))], fill=rgba(MAGENTA, 130), width=max(1, sc(0.8)))
    crosshair(img, 140, 322, 5, CYAN, 70)
    crosshair(img, 340, 322, 5, MAGENTA, 70)
    save(img, "hud.png", 960, 720)


# ---------------------------------------------------------------- result panel
def make_result_panel():
    w, h = 480, 360
    img = new_canvas(w, h)
    d = ImageDraw.Draw(img)

    # IMPORTANT: build_v2.py reuses the ORIGINAL res_x / res_y digit slots
    # verbatim, so the labels must line up with those fixed coordinates.
    # Stage -> bitmap (480x360, top-left origin, SS=2):
    #   SCORE    x -136..-16  y  32  ->  (208..448, 296)
    #   ACCURACY x -136..-16  y -52  ->  (208..448, 464)
    #   PERFECT  x  150..184  y  56  ->  (781..848, 248)
    #   GOOD     x  150..184  y  16  ->  (781..848, 328)
    #   MISS     x  150..184  y -24  ->  (781..848, 408)
    # The older "Conductor" layout (right-aligned x=200) belongs to the
    # abandoned build.js generator and must NOT be used here.
    add_glow_rect(img, (32, 26, 448, 338), 22, CYAN, blur=22, width=1.5,
                  fill=rgba((8, 12, 24), 210))
    rounded(d, (32, 26, 448, 338), 22, fill=(8, 12, 24, 228),
            outline=rgba(CYAN, 105), width=1.2)
    rounded(d, (34, 28, 446, 336), 20, outline=rgba(WHITE, 16), width=0.6)

    def P(x, y):
        return (sc(x + 240), sc(180 - y))

    # header
    f_head = font(FONT_TITLE, 30)
    add_glow_text(img, P(0, 138), "RESULT", f_head, WHITE,
                  tracking=6, anchor="ma", blur=10, passes=1, glow_alpha=70)
    f_sub = font(FONT_MONO, 8)
    draw_tracked(d, P(0, 110), "PERFORMANCE SUMMARY", f_sub,
                 rgba(MUTED, 180), tracking=2.2, anchor="ma")
    d.line([P(-120, 96), P(120, 96)], fill=rgba(CYAN, 45), width=max(1, sc(0.5)))

    # left column: labels above the two 6-digit rows
    f_lbl = font(FONT_MONO, 9)
    for label, y, col in (("SCORE", 106, CYAN), ("ACCURACY", 190, MAGENTA)):
        draw_tracked(d, (sc(92), sc(y)), label, f_lbl, rgba(col, 225),
                     tracking=1.6, anchor="la")
        d.line([(sc(92), sc(y + 12)), (sc(250), sc(y + 12))],
               fill=rgba(WHITE, 16), width=max(1, sc(0.4)))

    # right column: labels above the three 3-digit rows
    d.line([(sc(341), sc(96)), (sc(341), sc(277))],
           fill=rgba(WHITE, 20), width=max(1, sc(0.4)))
    for label, y in (("PERFECT", 96), ("GOOD", 136), ("MISS", 176)):
        draw_tracked(d, (sc(374), sc(y)), label, f_lbl, rgba(MUTED, 220),
                     tracking=1.2, anchor="la")
        d.line([(sc(374), sc(y + 12)), (sc(456), sc(y + 12))],
               fill=rgba(WHITE, 16), width=max(1, sc(0.4)))

    f_meta = font(FONT_MONO, 8)
    draw_tracked(d, (sc(92), sc(274)), "LUMEN  /  PRISM LIGHT", f_meta,
                 rgba(MUTED, 170), tracking=1.4, anchor="la")
    draw_tracked(d, (sc(374), sc(254)), "4 LANE  /  100 BPM", f_meta,
                 rgba(MUTED, 170), tracking=1.4, anchor="la")

    # footer
    d.line([(sc(150), sc(300)), (sc(330), sc(300))],
           fill=rgba(CYAN, 45), width=max(1, sc(0.5)))
    f_foot = font(FONT_MONO, 10)
    add_glow_text(img, P(0, -146), "TAP TO CONTINUE", f_foot, CYAN,
                  tracking=3.0, anchor="ma", blur=6, passes=1, glow_alpha=70)

    # corner marks
    for x, y in [(42, 36), (438, 36), (42, 328), (438, 328)]:
        d.line([(sc(x - 6), sc(y)), (sc(x + 6), sc(y))], fill=rgba(CYAN, 70), width=max(1, sc(0.6)))
        d.line([(sc(x), sc(y - 6)), (sc(x), sc(y + 6))], fill=rgba(CYAN, 70), width=max(1, sc(0.6)))
    save(img, "result_panel.png", 960, 720)


# ---------------------------------------------------------------- notes
def make_notes():
    w, h = 92, 18
    for i, col in enumerate(LANE_COLORS):
        img = new_canvas(w, h)
        d = ImageDraw.Draw(img)
        # glow
        add_glow_rect(img, (2, 2, w - 2, h - 2), 8, col, blur=6, width=0, fill=rgba(col, 70))
        # body
        rounded(d, (2, 2, w - 2, h - 2), 8, fill=rgba(col, 235))
        # inner highlight
        rounded(d, (5, 4, w - 5, h - 4), 6, fill=rgba(WHITE, 110))
        rounded(d, (8, 5, w - 8, h - 5), 5, fill=rgba(WHITE, 55))
        # side notches
        d.polygon([(sc(2), sc(h / 2)), (sc(9), sc(3)), (sc(9), sc(h - 3))], fill=rgba(WHITE, 160))
        d.polygon([(sc(w - 2), sc(h / 2)), (sc(w - 9), sc(3)), (sc(w - 9), sc(h - 3))], fill=rgba(WHITE, 160))
        save(img, f"note{i + 1}.png", 184, 36)

    # burst
    w, h = 80, 80
    for i, col in enumerate(LANE_COLORS):
        img = new_canvas(w, h)
        d = ImageDraw.Draw(img)
        cx, cy = w / 2, h / 2
        # rays
        for k in range(8):
            a = k * math.pi / 4
            x1 = cx + math.cos(a) * 10
            y1 = cy + math.sin(a) * 10
            x2 = cx + math.cos(a) * 34
            y2 = cy + math.sin(a) * 34
            add_glow_line(img, [(x1, y1), (x2, y2)], col, blur=5, width=1.6)
        # ring
        add_glow_rect(img, (cx - 18, cy - 18, cx + 18, cy + 18), 18, col, blur=8, width=2)
        d.ellipse([sc(cx - 16), sc(cy - 16), sc(cx + 16), sc(cy + 16)], outline=rgba(WHITE, 210), width=max(1, sc(1.4)))
        d.ellipse([sc(cx - 7), sc(cy - 7), sc(cx + 7), sc(cy + 7)], fill=rgba(WHITE, 220))
        save(img, f"burst{i + 1}.png", 160, 160)


def make_glow():
    w, h = 100, 40
    for i, col in enumerate(LANE_COLORS):
        img = new_canvas(w, h)
        # elliptical radial glow
        img = add_radial(img, w / 2, h / 2, 50, col, 0.9, 2.0)
        d = ImageDraw.Draw(img)
        # core line
        add_glow_line(img, [(8, h / 2), (w - 8, h / 2)], col, blur=4, width=2)
        d.line([(sc(8), sc(h / 2)), (sc(w - 8), sc(h / 2))], fill=rgba(WHITE, 180), width=max(1, sc(1.0)))
        save(img, f"glow{i + 1}.png", 200, 80)


# ---------------------------------------------------------------- glyphs
def make_glyphs():
    w, h = 32, 32
    f = font(FONT_GLYPH, 30)
    chars = list("0123456789") + [".", "%"]
    names = [f"g{i}" for i in range(10)] + ["gdot", "gpct"]
    for ch, name in zip(chars, names):
        img = new_canvas(w, h)
        d = ImageDraw.Draw(img)
        # soft shadow/glow
        layer = text_layer(img.size, (sc(w / 2), sc(h / 2)), ch, f, rgba(WHITE, 120), tracking=0, anchor="mm")
        layer = layer.filter(ImageFilter.GaussianBlur(sc(2)))
        img.alpha_composite(layer)
        d = ImageDraw.Draw(img)
        draw_tracked(d, (sc(w / 2), sc(h / 2)), ch, f, rgba(WHITE, 255), tracking=0, anchor="mm")
        save(img, f"{name}.png", 64, 64)


# ---------------------------------------------------------------- judge words
def make_judge():
    w, h = 240, 60
    specs = [("PERFECT", CYAN), ("GOOD", GREEN), ("MISS", RED)]
    for name, col in specs:
        img = new_canvas(w, h)
        f = font(FONT_TITLE, 34)
        add_glow_text(img, (sc(w / 2), sc(h / 2)), name, f, col, tracking=5, anchor="mm", blur=10, passes=1, glow_alpha=110)
        # underline
        d = ImageDraw.Draw(img)
        tw = text_width(d, name, f, tracking=5) / SS
        d.line([(sc(w / 2 - tw / 2), sc(h - 12)), (sc(w / 2 + tw / 2), sc(h - 12))],
               fill=rgba(col, 160), width=max(1, sc(1.2)))
        save(img, f"judge_{name.lower()}.png", 480, 120)


# ---------------------------------------------------------------- rank
def make_rank():
    w, h = 80, 80
    specs = [("S", AMBER), ("A", CYAN), ("B", GREEN), ("C", VIOLET), ("D", MUTED)]
    for name, col in specs:
        img = new_canvas(w, h)
        d = ImageDraw.Draw(img)
        # ring
        add_glow_rect(img, (6, 6, w - 6, h - 6), 34, col, blur=12, width=2)
        d.ellipse([sc(6), sc(6), sc(w - 6), sc(h - 6)], outline=rgba(col, 180), width=max(1, sc(1.6)))
        d.ellipse([sc(10), sc(10), sc(w - 10), sc(h - 10)], outline=rgba(WHITE, 30), width=max(1, sc(0.8)))
        f = font(FONT_TITLE, 44)
        add_glow_text(img, (sc(w / 2), sc(h / 2)), name, f, col, tracking=0, anchor="mm", blur=8, passes=1, glow_alpha=110)
        save(img, f"rank_{name}.png", 160, 160)


def make_blank():
    img = Image.new("RGBA", (4, 4), (0, 0, 0, 0))
    img.save(os.path.join(OUT, "blank.png"))
    print("wrote blank.png", img.size)


def make_click():
    # full-stage click catcher: almost transparent, but not fully, so Scratch hit-tests it.
    img = Image.new("RGBA", (960, 720), (0, 0, 0, 2))
    img.save(os.path.join(OUT, "click.png"))
    print("wrote click.png", img.size)


def make_compat():
    """Emit the exact costume/backdrop filenames consumed by build_v2.py.

    The generator above produces layered artwork (background + overlay).  A
    Scratch backdrop is a single bitmap, so flatten the layers here.  Glyphs
    are re-rendered at 48x64 px with bitmapResolution=2, i.e. 24x32 stage
    units, matching the original project's digits so that hud_x / res_x
    spacing keeps working unchanged.
    """
    import shutil
    compat = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
    compat = os.path.abspath(compat)
    os.makedirs(compat, exist_ok=True)

    def load(n):
        return Image.open(os.path.join(OUT, n)).convert("RGBA")

    def flatten(layers, dest):
        base = None
        for n in layers:
            im = load(n)
            if base is None:
                base = im
            else:
                base.alpha_composite(im)
        base.save(os.path.join(compat, dest))
        print("wrote", dest, base.size)

    flatten(["menu_bg.png", "menu_title.png"], "bg_title.png")
    flatten(["menu_bg.png", "menu_select.png"], "bg_select.png")
    flatten(["game_bg.png", "track.png", "hud.png"], "bg_play.png")
    flatten(["result_bg.png", "result_panel.png"], "bg_result.png")

    for i in range(1, 5):
        shutil.copyfile(os.path.join(OUT, "note%d.png" % i),
                        os.path.join(compat, "note%d.png" % i))
        burst = load("burst%d.png" % i).resize((68, 68), Image.LANCZOS)
        burst.save(os.path.join(compat, "hit%d.png" % i))
    print("wrote note1..4.png / hit1..4.png")

    cw, ch = 24, 32                       # logical units; SS=2 -> 48x64 px
    f = font(FONT_GLYPH, 27)

    def glyph(char, name):
        img = new_canvas(cw, ch)
        glow = text_layer(img.size, (sc(cw / 2), sc(ch / 2)), char, f,
                          rgba(WHITE, 110), tracking=0, anchor="mm")
        glow = glow.filter(ImageFilter.GaussianBlur(sc(1.3)))
        img.alpha_composite(glow)
        d = ImageDraw.Draw(img)
        draw_tracked(d, (sc(cw / 2), sc(ch / 2)), char, f,
                     rgba(WHITE, 255), tracking=0, anchor="mm")
        img.save(os.path.join(compat, name))

    for c in "0123456789":
        glyph(c, "glyph_d%s.png" % c)
    glyph(".", "glyph_dot.png")
    glyph("%", "glyph_pct.png")
    for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        glyph(c, "glyph_e%s.png" % c)
    print("wrote glyph_d0..d9 / glyph_dot / glyph_pct / glyph_eA..eZ")


def main():
    make_blank()
    make_click()
    make_menu_bg()
    make_game_bg()
    make_result_bg()
    make_menu_title()
    make_menu_select()
    make_track()
    make_hud()
    make_result_panel()
    make_notes()
    make_glow()
    make_glyphs()
    make_judge()
    make_rank()
    make_compat()


if __name__ == "__main__":
    main()
