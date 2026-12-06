# -*- coding: utf-8 -*-
"""Render HUD / result previews using the REAL digit slots of the built sb3.

The early preview used hard-coded coordinates from the abandoned build.js
"Conductor" layout, so it could look fine while the packaged artwork was
actually misaligned.  This version reads the hud.* / result.* lists straight
out of project.json and composites the exact glyph_*.png costume bitmaps at
the same stage coordinates as the runtime clones.  Any label/digit collision
therefore shows up immediately.
"""
import json
import math
import os
import zipfile

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ASSETS = os.path.join(ROOT, "assets")
OUT = os.path.join(ROOT, "build")
SB3 = os.path.join(ROOT, "scarthm_v2.sb3")

SS = 2  # every costume/backdrop is supersampled 2x


def stage_to_px(x, y):
    return ((float(x) + 240) * SS, (180 - float(y)) * SS)


def slot_lists():
    pj = json.loads(zipfile.ZipFile(SB3).read("project.json"))
    out = {}
    for target in pj["targets"]:
        for item in target["lists"].values():
            out[item[0]] = item[1]
    return out


def load(name):
    return Image.open(os.path.join(ASSETS, name)).convert("RGBA")


def paste(img, ch, x, y, size):
    if ch == " ":
        return
    if ch == ".":
        g = load("glyph_dot.png")
    elif ch == "%":
        g = load("glyph_pct.png")
    elif ch.isdigit():
        g = load("glyph_d%s.png" % ch)
    elif ch.isalpha():
        g = load("glyph_e%s.png" % ch.upper())
    else:
        return
    # 48x64 px at bitmapResolution 2 == 24x32 stage units at size 100.
    scale = float(size) / 100.0
    if scale != 1:
        g = g.resize((max(1, round(g.width * scale)),
                      max(1, round(g.height * scale))), Image.LANCZOS)
    px, py = stage_to_px(x, y)
    img.alpha_composite(g, (int(round(px - g.width / 2)),
                            int(round(py - g.height / 2))))


def preview_hud(L):
    img = load("bg_play.png")
    vals = {1: 35900, 2: 127, 3: 9342}      # score, combo, acc * 100
    judge = "PERFECT"
    field, pos = L["hud.field"], L["hud.pos"]
    xs, ys, sizes = L["hud.x"], L["hud.y"], L["hud.size"]
    place, kind = L["hud.place"], L["hud.kind"]

    for i in range(len(kind)):
        x, y, size = float(xs[i]), float(ys[i]), float(sizes[i])
        k = int(kind[i])
        if k == 4:                                   # judgement word letters
            p = int(pos[i])
            if p <= len(judge):
                x = (p - 1 - (len(judge) - 1) / 2) * 16.8
                paste(img, judge[p - 1], x, -138, size)
        elif k == 2:
            paste(img, ".", x, y, size)
        elif k == 3:
            paste(img, "%", x, y, size)
        elif k in (0, 1):                            # score / combo / accuracy
            f = int(field[i])
            p = int(place[i])
            v = vals[f]
            if k == 0:
                if p > 0 and v < 10 ** p:            # leading zero suppression
                    continue
                if f == 2 and v == 0:                # hide combo at zero
                    continue
                if f == 2:                           # combo is re-centred
                    x = (math.floor(math.log10(v) + 1e-7) / 2 - p) * 14.4
            paste(img, str((v // 10 ** p) % 10), x, y, size)

    path = os.path.join(OUT, "preview_hud_final.png")
    img.convert("RGB").save(path)
    print("wrote", path)


def preview_result(L):
    img = load("bg_result.png")
    values = ["95600", "66.77%", "44", "824", "0"]
    widths = [int(w) for w in L["result.widths"]]
    chars = "".join(v.rjust(w) for v, w in zip(values, widths))
    xs, ys, sizes = L["result.x"], L["result.y"], L["result.size"]
    assert len(chars) == len(xs) == len(ys) == len(sizes), (len(chars), len(xs))
    for i, ch in enumerate(chars):
        paste(img, ch, xs[i], ys[i], sizes[i])
    path = os.path.join(OUT, "preview_result_final.png")
    img.convert("RGB").save(path)
    print("wrote", path, "chars=" + repr(chars))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    lists = slot_lists()
    preview_hud(lists)
    preview_result(lists)
