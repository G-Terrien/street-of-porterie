"""Sprites v3 de Street of Porterie — pixel art procédural riche, budget 16 couleurs.
Héros : art 48x48 (16 frames) centré dans frames 64x64 ; ennemis 8 frames, boss 6.
Rendu : contour global, 3 tons par matériau (base/light/dark), dithering,
visages (yeux/sourcils), plis de vêtements, smears d'impact sur les attaques.
"""
import json
import os
from PIL import Image, ImageDraw

OUTDIR = "/workspace/porterie/graphics"
GLOBAL_OUTLINE = (24, 20, 30)
WHITE = (245, 245, 245)

def light(base, k=55):
    return tuple(min(c + k, 255) for c in base)

def dark(base, k=45):
    return tuple(max(c - k, 0) for c in base)

class Pen:
    """Peintre pixel : blocs ombrés avec contour global et liserés."""
    def __init__(self, w, h):
        self.im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def _o(self):
        return GLOBAL_OUTLINE + (255,)

    def block(self, x0, y0, x1, y1, base, tones=3):
        """Bloc : contour + base + highlight haut + ombre bas/droite."""
        if x1 < x0 or y1 < y0:
            return
        o = self._o()
        b = base + (255,)
        lt = light(base) + (255,)
        dk = dark(base) + (255,)
        self.d.rectangle((x0, y0, x1, y1), fill=o)
        if x1 - x0 >= 2 and y1 - y0 >= 2:
            self.d.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), fill=b)
        if tones >= 2 and y1 - y0 >= 4:
            self.d.rectangle((x0 + 1, y0 + 1, x1 - 1, y0 + 2), fill=lt)
        if tones >= 3 and y1 - y0 >= 6:
            self.d.rectangle((x0 + 1, y1 - 2, x1 - 1, y1 - 1), fill=dk)
            if x1 - x0 >= 6:
                self.d.rectangle((x1 - 2, y0 + 2, x1 - 1, y1 - 2), fill=dk)

    def plain(self, x0, y0, x1, y1, col):
        if x1 < x0:
            x0, x1 = x1, x0
        self.d.rectangle((x0, y0, x1, y1), fill=tuple(col) + (255,))

    def px(self, x, y, col):
        self.plain(x, y, x, y, col)

    def dither(self, x0, y0, x1, y1, col, step=2):
        c = tuple(col) + (255,)
        for y in range(y0, y1 + 1):
            for x in range(x0 + (y % step), x1 + 1, step):
                self.d.rectangle((x, y, x, y), fill=c)

    def outline_only(self, x0, y0, x1, y1):
        self.d.rectangle((x0, y0, x1, y1), fill=self._o())

    def smear(self, x0, y0, x1, y1):
        """Traits de vitesse blancs derrière un coup."""
        for y in range(y0, y1 + 1, 3):
            self.d.rectangle((x0, y, x1, y + 1), fill=WHITE + (255,))


def _merge_colors(colors, max_n):
    colors = list(colors)
    while len(colors) > max_n:
        best = None
        for i in range(len(colors)):
            for j in range(i + 1, len(colors)):
                d = sum((a - b) ** 2 for a, b in zip(colors[i], colors[j]))
                if best is None or d < best[0]:
                    best = (d, i, j)
        _, i, j = best
        a, b = colors[i], colors[j]
        colors[i] = tuple((x + y) // 2 for x, y in zip(a, b))
        del colors[j]
    return colors


def finalize(im, path, frame_h=None):
    colors = []
    counts = {}
    for c in im.getdata():
        if c[3] > 0 and c[:3] not in colors:
            colors.append(c[:3])
        if c[3] > 0:
            counts[c[:3]] = counts.get(c[:3], 0) + 1
    if len(colors) > 15:
        colors = _merge_colors(colors, 15)
    pal = [(255, 0, 255)] + colors
    while len(pal) < 16:
        pal.append((0, 0, 0))
    out = Image.new("P", im.size)
    out.putpalette([v for c in pal for v in c])
    po = out.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = im.getpixel((x, y))
            if a == 0:
                po[x, y] = 0
            elif (r, g, b) in colors:
                po[x, y] = 1 + colors.index((r, g, b))
            else:
                near = min(colors, key=lambda q: sum((u - v) ** 2 for u, v in zip((r, g, b), q)))
                po[x, y] = 1 + colors.index(near)
    out.save(path)
    h = frame_h if frame_h else im.height
    with open(path.replace(".bmp", ".json"), "w") as f:
        json.dump({"type": "sprite", "height": h}, f, indent=4)


def pad64(frames):
    out = []
    for f in frames:
        g = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        g.paste(f, (8, 8))
        out.append(g)
    return out


def sheet(frames, path, frame_h=None):
    im = Image.new("RGBA", (frames[0].width, frames[0].height * len(frames)))
    for i, f in enumerate(frames):
        im.paste(f, (0, i * f.height))
    finalize(im, path, frame_h)


# ============================================================ tête + visage
def draw_head(p, cx, cy, look, facing=1, hurt=False, shout=False):
    """Tête 12x12 : cheveux, visage, yeux, sourcil. cy = sommet du crâne."""
    hair, skin = look["hair"], look["skin"]
    sh = dark(skin)
    p.block(cx - 5, cy, cx + 5, cy + 9, skin, tones=2)          # visage
    p.plain(cx + (3 if facing > 0 else -5), cy + 4, cx + (5 if facing > 0 else -3), cy + 5, (30, 25, 35))  # œil
    if hurt:
        p.px(cx + (2 if facing > 0 else -3), cy + 3, (30, 25, 35))  # sourcil douloureux
    p.plain(cx + (2 if facing > 0 else -4), cy + 7, cx + (4 if facing > 0 else -2), cy + 8, sh)  # bouche
    if shout:
        p.plain(cx + (1 if facing > 0 else -3), cy + 6, cx + (4 if facing > 0 else -1), cy + 9, (60, 40, 40))
    if look.get("hat"):                                         # bonnet (Newa)
        p.block(cx - 6, cy - 2, cx + 6, cy + 3, look["hat"], tones=2)
        p.plain(cx + (5 if facing > 0 else -8), cy + 1, cx + (8 if facing > 0 else -6), cy + 3, dark(look["hat"]))
    else:                                                        # cheveux
        p.block(cx - 6, cy - 3, cx + 6, cy + 2, hair, tones=2)
        p.plain(cx - 6, cy + 2, cx + (2 if facing > 0 else -1), cy + 4, hair)
        if look.get("spiky"):
            for i, hx in enumerate(range(cx - 4, cx + 6, 3)):
                p.plain(hx, cy - 5 + (i % 2), hx + 1, cy - 3, light(hair))
    p.plain(cx - 5, cy + 10, cx + 5, cy + 10, dark(skin))        # cou/ombre


# ============================================================ héros 48x48
HERO_POSES = ["idle1", "idle2", "walk1", "walk2", "walk3", "walk4",
              "p_windup", "p_impact", "p_recover", "p2_impact",
              "finisher", "k_windup", "k_impact", "hurt", "special", "down"]

def hero48(look):
    """look: hair, skin, torso, pants, boots, hat, emblem, pattern, big, skin_top."""
    H, S, TO, PA, BO = look["hair"], look["skin"], look["torso"], look["pants"], look["boots"]
    EM = look.get("emblem")
    skin_top = look.get("skin_top", False)   # torse nu (Oize)
    FI = look.get("glove", S)                # gants de boxe (poings)
    frames = []
    for pose in HERO_POSES:
        p = Pen(48, 48)
        R = p.block
        cx, bob = 24, 0
        lean = 0
        arm_f, arm_b = "side", "side"          # poses de bras
        fist_f = None
        legs = "stand"

        if pose == "idle2":
            bob = 1
        elif pose in ("walk1", "walk3"):
            legs, bob = "step1", 1
        elif pose in ("walk2", "walk4"):
            legs, bob = "step2", 0
        elif pose == "p_windup":
            legs, lean, arm_f = "stand", -2, "windup"
        elif pose == "p_impact":
            legs, lean, arm_f = "lunge", 3, "punch"
        elif pose == "p_recover":
            legs, lean, arm_f = "lunge", 1, "extend"
        elif pose == "p2_impact":
            legs, lean, arm_f, arm_b = "lunge", 3, "punch", "back"
        elif pose == "finisher":
            legs, lean, arm_f = "lunge", 4, "punch"
            fist_f = "big"
        elif pose == "k_windup":
            legs, lean = "stand", -2
        elif pose == "k_impact":
            legs, lean = "kick", 2
        elif pose == "hurt":
            legs, lean, arm_f, arm_b = "stand", -3, "up", "up"
        elif pose == "special":
            legs, arm_f, arm_b = "stand", "side", "side"
        elif pose == "down":
            legs = "down"

        top = 14 + bob
        cxh = cx + lean

        # ---- jambes
        if legs == "step1":
            R(17, 30, 22, 41, PA); p.plain(18, 34, 21, 36, dark(PA))
            R(25, 30, 30, 38, PA)
            R(14, 41, 22, 46, BO, tones=2); R(24, 38, 31, 42, BO, tones=2)
        elif legs == "step2":
            R(18, 30, 23, 43, PA); R(25, 30, 29, 39, PA)
            R(15, 43, 23, 46, BO, tones=2); R(23, 39, 30, 43, BO, tones=2)
        elif legs == "lunge":
            R(14, 30, 21, 44, PA)
            R(26, 30, 33, 40, PA)
            R(10, 44, 20, 47, BO, tones=2); R(28, 40, 36, 44, BO, tones=2)
        elif legs == "kick":
            R(16, 30, 21, 43, PA)                       # jambe d'appui
            R(20, 26, 34, 29, PA)                        # jambe tendue
            R(32, 23, 40, 27, BO, tones=2)               # pied
            R(12, 43, 21, 47, BO, tones=2)
        elif legs == "down":
            p.d.rectangle((10, 38, 38, 47), fill=(0, 0, 0, 0))
            R(10, 38, 38, 45, look["torso"] if not skin_top else S)  # corps allongé
            R(8, 42, 18, 46, PA); R(30, 34, 38, 42, PA)  # jambes
            R(4, 43, 10, 47, BO); R(36, 32, 42, 36, BO)
        else:
            R(17, 30, 22, 43, PA); p.dither(18, 36, 21, 41, dark(PA))
            R(26, 30, 31, 43, PA)
            R(14, 43, 23, 47, BO, tones=2); R(25, 43, 34, 47, BO, tones=2)

        # ---- torse
        if legs == "down":
            pass  # déjà dessiné
        else:
            tw = 22 if look.get("big") else 17
            x0 = cxh - tw // 2
            if skin_top:
                R(x0, top, x0 + tw, 30, S, tones=3)
                p.plain(x0 + 2, top + 2, x0 + tw - 2, top + 4, light(S))   # pecs
                p.plain(cxh - 1, top + 6, cxh + 1, 28, dark(S))           # abdos
                p.plain(x0 + 1, 28, x0 + tw - 1, 30, dark(S))
            else:
                R(x0, top, x0 + tw, 30, TO, tones=3)
                p.dither(x0 + 2, top + 6, x0 + tw - 2, 27, light(TO), step=3)
                if EM and look.get("dino"):   # T-rex + crâne (Newa)
                    p.plain(cxh - 3, top + 3, cxh + 3, top + 5, WHITE)   # crâne
                    p.px(cxh - 2, top + 4, EM)                            # œil vert
                    p.px(cxh + 2, top + 4, EM)
                    p.plain(cxh - 4, top + 7, cxh + 3, top + 11, EM)     # corps dino
                    p.plain(cxh - 2, top + 8, cxh, top + 10, light(EM))
                    p.plain(cxh + 2, top + 11, cxh + 4, top + 12, EM)    # queue
                    p.plain(cxh - 4, top + 11, cxh - 1, top + 12, (208, 48, 52))  # gueule rouge
                elif EM:   # emblème simple
                    p.plain(cxh - 4, top + 4, cxh + 3, top + 8, EM)
                    p.plain(cxh - 2, top + 5, cxh - 1, top + 8, light(EM))
                    p.plain(cxh + 1, top + 3, cxh + 4, top + 5, EM)   # tête dino
            if look.get("hem"):       # liseré rouge à pois blancs (bas du pull)
                p.plain(x0 + 1, 28, x0 + tw - 1, 30, (198, 42, 46))
                for hx in range(x0 + 2, x0 + tw - 2, 4):
                    p.px(hx, 29, WHITE)
            if look.get("camo"):      # taches de camouflage sur le short
                for (ox, oy) in ((17, 31), (22, 33), (28, 32), (19, 38), (26, 37),
                                 (31, 39), (15, 35), (24, 41)):
                    p.px(ox, oy, (25, 60, 35))
                    p.px(ox + 1, oy, (25, 60, 35))
                    p.px(ox, oy + 1, (120, 150, 80))
            if look.get("pattern"):    # motif du short visible
                p.px(x0 + 3, 27, (225, 70, 70)); p.px(x0 + 8, 28, (90, 190, 100))
                p.px(x0 + 13, 27, (90, 190, 100)); p.px(x0 + 18, 28, (225, 70, 70))

        # ---- bras
        sh = top + 3
        if pose == "special":      # tournoi : bras étendus + traînée
            for side in (-1, 1):
                R(cxh + side * 4, sh, cxh + side * 17, sh + 4, TO if not skin_top else S, tones=2)
                p.plain(cxh + side * 17 - side, sh + 1, cxh + side * 19, sh + 3, FI)
            p.smear(6, sh - 2, 10, sh + 6)
            p.smear(38, sh - 2, 42, sh + 6)
        elif pose == "down":
            R(8, 34, 14, 38, S, tones=2)       # bras au sol
            R(34, 34, 40, 38, S, tones=2)
        elif arm_f == "punch" or arm_f == "extend":
            reach = 16 if arm_f == "punch" else 10
            y = sh + 1
            R(cxh + 4, y, cxh + 4 + reach, y + 4, TO if not skin_top else S, tones=2)
            fx = cxh + 4 + reach
            if fist_f == "big":
                R(fx - 1, y - 2, fx + 4, y + 6, FI, tones=3)   # gros poing
            else:
                R(fx, y, fx + 4, y + 4, FI, tones=2)
            if arm_f == "punch":
                p.smear(fx + 6, y - 3, fx + 12, y + 6)       # smear d'impact
            R(cxh - 8, sh + 2, cxh - 3, sh + 10, TO if not skin_top else S, tones=2)  # bras arrière
            p.plain(cxh - 9, sh + 9, cxh - 6, sh + 12, S)
        elif arm_f == "windup":
            R(cxh - 2, sh, cxh + 8, sh + 4, TO if not skin_top else S, tones=2)
            p.plain(cxh + 7, sh - 2, cxh + 11, sh + 2, FI)     # poing levé
            R(cxh - 9, sh + 2, cxh - 3, sh + 10, TO if not skin_top else S, tones=2)
        elif arm_f == "back":
            R(cxh - 6, sh, cxh + 2, sh + 4, TO if not skin_top else S, tones=2)
            p.plain(cxh + 1, sh + 1, cxh + 4, sh + 4, FI)
        elif arm_f == "up":      # hurt
            R(cxh - 9, sh - 4, cxh - 3, sh + 2, S, tones=2)
            R(cxh + 3, sh - 4, cxh + 9, sh + 2, S, tones=2)
        else:                    # garde / marche
            R(cxh + 5, sh + 1, cxh + 9, sh + 6, TO if not skin_top else S, tones=2)
            p.plain(cxh + 7, sh + 6, cxh + 10, sh + 9, FI)     # poing avant
            R(cxh - 9, sh + 1, cxh - 5, sh + 8, TO if not skin_top else S, tones=2)
            p.plain(cxh - 8, sh + 8, cxh - 5, sh + 11, FI)

        # ---- tête
        if legs == "down":
            draw_head(p, cxh - 8, 30, look, facing=1, hurt=True)
        else:
            draw_head(p, cxh, top - 11, look,
                      hurt=(pose == "hurt"), shout=(pose in ("p_impact", "finisher", "k_impact", "special")))

        frames.append(p.im)
    return frames


# ============================================================ ennemis 48x48
ENEMY_POSES = ["idle", "walk1", "walk2", "walk3", "atk_windup", "atk_impact", "hurt", "down"]

def enemy48(look):
    H, S, TO, PA, BO = look["hair"], look["skin"], look["torso"], look["pants"], look["boots"]
    EM = look.get("emblem")
    frames = []
    for pose in ENEMY_POSES:
        p = Pen(48, 48)
        R = p.block
        cx, bob, lean = 24, 0, 0
        legs = "stand"
        if pose in ("walk1", "walk3"):
            legs, bob = "step1", 1
        elif pose in ("walk2",):
            legs, bob = "step2", 0
        elif pose == "walk3":
            legs, bob = "step1", 1
        elif pose == "atk_windup":
            lean = -2
        elif pose == "atk_impact":
            lean = 3
        elif pose == "hurt":
            lean = -3
        elif pose == "down":
            legs = "down"
        top = 14 + bob
        cxh = cx + lean

        if legs == "down":
            R(10, 38, 38, 45, TO)
            R(8, 42, 18, 46, PA); R(30, 34, 38, 42, PA)
            R(4, 43, 10, 47, BO); R(36, 32, 42, 36, BO)
        else:
            if legs == "step1":
                R(17, 30, 22, 41, PA); R(25, 30, 30, 38, PA)
                R(14, 41, 22, 46, BO, tones=2); R(24, 38, 31, 42, BO, tones=2)
            elif legs == "step2":
                R(18, 30, 23, 43, PA); R(25, 30, 29, 39, PA)
                R(15, 43, 23, 46, BO, tones=2); R(23, 39, 30, 43, BO, tones=2)
            else:
                R(17, 30, 22, 43, PA); R(26, 30, 31, 43, PA)
                R(14, 43, 23, 47, BO, tones=2); R(25, 43, 34, 47, BO, tones=2)
            tw = 20 if look.get("big") else 16
            x0 = cxh - tw // 2
            R(x0, top, x0 + tw, 30, TO, tones=3)
            p.dither(x0 + 2, top + 5, x0 + tw - 2, 27, light(TO), step=3)
            if EM:
                p.plain(cxh - 3, top + 4, cxh + 3, top + 7, EM)
            if look.get("vest"):
                p.plain(x0, top, x0 + 2, 30, dark(TO))
                p.plain(x0 + tw - 2, top, x0 + tw, 30, dark(TO))

        # bras : windup / impact / levés / garde
        sh = top + 3
        if legs == "down":
            R(8, 34, 14, 38, S); R(34, 34, 40, 38, S)
        elif pose == "atk_windup":
            R(cxh - 2, sh, cxh + 8, sh + 4, TO, tones=2)
            p.plain(cxh + 7, sh - 3, cxh + 11, sh + 1, S)
            R(cxh - 9, sh + 2, cxh - 3, sh + 9, TO, tones=2)
        elif pose == "atk_impact":
            reach = 15 if look.get("weapon") else 13
            if look.get("weapon"):   # batte / caisse brandie
                R(cxh + 4, sh - 1, cxh + 4 + reach, sh + 3, EM if EM else TO, tones=2)
                p.plain(cxh + 4 + reach, sh - 3, cxh + 8 + reach, sh + 5, dark(EM if EM else TO))
            else:
                R(cxh + 4, sh + 1, cxh + 4 + reach, sh + 5, TO, tones=2)
                p.plain(cxh + 4 + reach, sh + 1, cxh + 8 + reach, sh + 5, S)
            p.smear(cxh + 6 + reach, sh - 3, cxh + 12 + reach, sh + 6)
            R(cxh - 9, sh + 2, cxh - 3, sh + 9, TO, tones=2)
        elif pose == "hurt":
            R(cxh - 9, sh - 4, cxh - 3, sh + 2, S, tones=2)
            R(cxh + 3, sh - 4, cxh + 9, sh + 2, S, tones=2)
        else:
            R(cxh + 5, sh + 1, cxh + 9, sh + 6, TO, tones=2)
            p.plain(cxh + 7, sh + 6, cxh + 10, sh + 9, S)
            R(cxh - 9, sh + 1, cxh - 5, sh + 8, TO, tones=2)
            p.plain(cxh - 8, sh + 8, cxh - 5, sh + 11, S)

        if legs == "down":
            draw_head(p, cxh - 8, 30, look, facing=1, hurt=True)
        else:
            draw_head(p, cxh, top - 11, look,
                      hurt=(pose == "hurt"), shout=(pose == "atk_impact"))
        frames.append(p.im)
    return frames


# ============================================================ boss 64x64
BOSS_POSES = ["idle", "walk1", "hurt", "attack", "special", "walk2"]

def boss64(look):
    H, S, TO, PA, BO = look["hair"], look["skin"], look["torso"], look["pants"], look["boots"]
    EM = look.get("emblem")
    frames = []
    for pose in BOSS_POSES:
        p = Pen(64, 64)
        R = p.block
        cx, bob, lean = 32, 0, 0
        legs = "stand"
        if pose in ("walk1", "walk2"):
            bob = 1 if pose == "walk1" else 0
            legs = "step1" if pose == "walk1" else "step2"
        elif pose == "attack":
            lean = 4
        elif pose == "hurt":
            lean = -4
        elif pose == "special":
            lean = 2
        top = 16 + bob
        cxh = cx + lean

        if legs == "step1":
            R(22, 40, 29, 56, PA); R(33, 40, 40, 52, PA)
            R(18, 56, 29, 61, BO, tones=2); R(31, 52, 41, 57, BO, tones=2)
        elif legs == "step2":
            R(24, 40, 31, 57, PA); R(33, 40, 38, 52, PA)
            R(20, 57, 31, 61, BO, tones=2); R(30, 52, 40, 56, BO, tones=2)
        else:
            R(22, 40, 29, 57, PA); R(33, 40, 40, 57, PA)
            R(18, 57, 29, 62, BO, tones=2); R(31, 57, 42, 62, BO, tones=2)

        # torse massif
        R(cxh - 13, top, cxh + 13, 40, TO, tones=3)
        p.dither(cxh - 10, top + 5, cxh + 10, 36, light(TO), step=3)
        if EM:
            p.plain(cxh - 6, top + 4, cxh + 6, top + 9, EM)
            p.plain(cxh - 4, top + 5, cxh - 1, top + 8, light(EM))

        sh = top + 3
        if pose == "attack":
            reach = 22
            R(cxh + 8, sh, cxh + 8 + reach, sh + 6, TO, tones=2)
            if look.get("weapon"):     # rame / broche
                p.plain(cxh + 8 + reach, sh - 5, cxh + 12 + reach, sh + 9, dark(EM if EM else TO))
            else:
                p.plain(cxh + 8 + reach, sh, cxh + 12 + reach, sh + 6, S)
            p.smear(cxh + 10 + reach, sh - 4, cxh + 16 + reach, sh + 8)
            R(cxh - 12, sh + 3, cxh - 5, sh + 13, TO, tones=2)
        elif pose == "special":
            for side in (-1, 1):
                R(cxh + side * 6, sh, cxh + side * 22, sh + 5, TO, tones=2)
                p.plain(cxh + side * 22, sh + 1, cxh + side * 25, sh + 4, S)
            p.smear(6, sh - 3, 12, sh + 8)
            p.smear(52, sh - 3, 58, sh + 8)
        elif pose == "hurt":
            R(cxh - 13, sh - 6, cxh - 5, sh + 3, S, tones=2)
            R(cxh + 5, sh - 6, cxh + 13, sh + 3, S, tones=2)
        else:
            R(cxh + 7, sh + 2, cxh + 12, sh + 8, TO, tones=2)
            p.plain(cxh + 9, sh + 8, cxh + 13, sh + 12, S)
            R(cxh - 12, sh + 2, cxh - 7, sh + 10, TO, tones=2)
            p.plain(cxh - 11, sh + 10, cxh - 7, sh + 14, S)

        draw_head(p, cxh, top - 12, look,
                  hurt=(pose == "hurt"), shout=(pose in ("attack", "special")))
        frames.append(p.im)
    return frames


# ============================================================ petits objets
def burger16():
    p = Pen(16, 16)
    R = p.block
    R(2, 3, 13, 6, (225, 160, 80), tones=3)       # pain haut
    p.dither(3, 3, 12, 5, (240, 190, 110), step=2)
    p.plain(4, 1, 11, 2, light((225, 160, 80)))   # sésame
    R(2, 7, 13, 8, (170, 90, 60))                  # steak
    R(3, 9, 12, 10, (110, 190, 90))               # salade
    R(2, 11, 13, 14, (225, 160, 80), tones=2)      # pain bas
    p.plain(3, 14, 12, 14, dark((225, 160, 80)))
    return p.im


def shadow32():
    p = Pen(32, 8)
    c = (35, 30, 40, 255)
    for x in range(4, 28):
        for y in range(1, 7):
            dx, dy = x - 16, y - 4
            if (dx * dx) / 144 + (dy * dy) / 9 <= 1:
                p.px(x, y, (35, 30, 40))
    return p.im


def impact16x3():
    frames = []
    for i in range(3):
        p = Pen(16, 16)
        r = 3 + i * 2
        for a in range(0, 360, 45):
            import math
            x = 8 + int((r + 1) * math.cos(math.radians(a)))
            y = 8 + int((r + 1) * math.sin(math.radians(a)))
            p.px(x, y, WHITE)
            if i == 2:
                p.px(8 + int(r * math.cos(math.radians(a))) // 2,
                     8 + int(r * math.sin(math.radians(a))) // 2, (255, 230, 120))
        frames.append(p.im)
    return frames


# ============================================================ looks
if __name__ == "__main__":
    # Newa : pull marine à dinosaure, bonnet rouge (hero1)
    newa = dict(hair=(139, 90, 43), skin=(244, 205, 168), torso=(30, 42, 74),
                pants=(224, 208, 164), boots=(212, 162, 122), emblem=(72, 176, 82),
                dino=True, hem=True)
    # Oize : torse nu, short à motif (hero2)
    oize = dict(hair=(55, 38, 28), skin=(245, 195, 155), torso=(245, 195, 155),
                pants=(70, 115, 65), boots=(212, 162, 122), skin_top=True,
                camo=True, big=True, spiky=True,
                glove=(240, 238, 230))

    sheet(pad64(hero48(newa)), f"{OUTDIR}/hero1.bmp", 64)
    sheet(pad64(hero48(oize)), f"{OUTDIR}/hero2.bmp", 64)

    # Ennemis : gamin trottinette / vendeur (caisse) / skateur / rugbyman
    gamin = dict(hair=(60, 45, 35), skin=(240, 200, 160), torso=(230, 120, 60),
                 pants=(70, 90, 160), boots=(240, 240, 240))
    vendeur = dict(hair=(120, 90, 60), skin=(220, 170, 130), torso=(160, 120, 90),
                  pants=(80, 70, 65), boots=(60, 50, 45), vest=True)
    skateur = dict(hair=(40, 40, 45), skin=(230, 185, 145), torso=(150, 60, 130),
                   pants=(50, 50, 60), boots=(230, 80, 60))
    rugbyman = dict(hair=(200, 160, 60), skin=(200, 150, 110), torso=(120, 130, 140),
                    pants=(20, 20, 30), boots=(20, 20, 30), big=True, vest=True)

    for look, name in ((gamin, "enemy_fonceur"), (vendeur, "enemy_defenseur"),
                       (skateur, "enemy_lanceur"), (rugbyman, "enemy_costaud")):
        sheet(pad64(enemy48(look)), f"{OUTDIR}/{name}.bmp", 64)

    # Boss : Le Rameur / La Marchande / Le Kebabier
    rameur = dict(hair=(50, 40, 35), skin=(220, 170, 125), torso=(180, 130, 60),
                  pants=(60, 55, 50), boots=(40, 35, 30), weapon=True,
                  emblem=(150, 100, 50))
    marchande = dict(hair=(140, 100, 70), skin=(235, 190, 150), torso=(200, 80, 90),
                     pants=(90, 60, 70), boots=(60, 45, 40), emblem=(240, 230, 180))
    kebabier = dict(hair=(35, 30, 30), skin=(210, 160, 115), torso=(230, 225, 215),
                    pants=(70, 70, 80), boots=(50, 45, 40), weapon=True,
                    emblem=(190, 70, 60))

    for look, name in ((rameur, "boss_delegue"), (marchande, "boss_cpe"),
                      (kebabier, "boss_chef")):
        sheet(boss64(look), f"{OUTDIR}/{name}.bmp", 64)

    sheet([burger16()], f"{OUTDIR}/burger.bmp", 16)
    sheet([shadow32()], f"{OUTDIR}/shadow.bmp", 8)
    sheet(impact16x3(), f"{OUTDIR}/impact.bmp", 16)
    print("sprites v3 OK")
