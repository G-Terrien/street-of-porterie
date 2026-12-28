"""Sprites v2 de Street of Porterie — rendu type Final Fight One, budget 16 couleurs.
Héros 48x48 (12 frames), ennemis 48x48 (8 frames), boss 64x64 (6 frames).
Contour global + 2 tons par matériau, réutilisation stricte des couleurs.
"""
import os
from PIL import Image, ImageDraw

OUTDIR = "/workspace/porterie/graphics"
GLOBAL_OUTLINE = (24, 20, 30)          # contour unique partagé
WHITE = (245, 245, 245)

def light(base):
    return tuple(min(c + 55, 255) for c in base)

def dark(base):
    return tuple(max(c - 45, 0) for c in base)

class Pen:
    def __init__(self, w, h):
        self.im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
    def block(self, x0, y0, x1, y1, base, use_light=False):
        """Contour global + base (+ liseré clair sur demande)."""
        c = base + (255,)
        l = light(base) + (255,) if use_light else c
        o = GLOBAL_OUTLINE + (255,)
        self.d.rectangle((x0, y0, x1, y1), fill=o)
        self.d.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), fill=c)
        if y1 - y0 >= 4:
            self.d.rectangle((x0 + 1, y0 + 1, x1 - 1, y0 + 2), fill=l)
    def plain(self, x0, y0, x1, y1, col):
        self.d.rectangle((x0, y0, x1, y1), fill=tuple(col) + (255,))
    def px(self, x, y, col):
        self.plain(x, y, x, y, col)

def finalize(im, path):
    colors = []
    for c in im.getdata():
        if c[3] > 0 and c[:3] not in colors:
            colors.append(c[:3])
    assert len(colors) <= 15, f"{path}: {len(colors)} couleurs: {colors}"
    pal = [(255, 0, 255)] + colors
    while len(pal) < 16:
        pal.append((0, 0, 0))
    out = Image.new("P", im.size)
    out.putpalette([v for c in pal for v in c])
    po = out.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = im.getpixel((x, y))
            po[x, y] = 0 if a == 0 else pal.index((r, g, b))
    out.save(path)
    import json
    with open(path.replace(".bmp", ".json"), "w") as f:
        json.dump({"type": "sprite", "height": im.height}, f, indent=4)

def sheet(frames, path):
    im = Image.new("RGBA", (frames[0].width, frames[0].height * len(frames)))
    for i, f in enumerate(frames):
        im.paste(f, (0, i * f.height))
    finalize(im, path)

# ================================================================= héros 48x48
def hero48(look):
    """look: hair, skin, torso, pants, boots, emblem (None ok), pattern (short), big."""
    H, S, TO, PA, BO = look["hair"], look["skin"], look["torso"], look["pants"], look["boots"]
    EM = look.get("emblem")
    poses = ["idle1", "idle2", "walk1", "walk2", "walk3", "walk4",
             "punch1", "punch2", "kick", "hurt", "special", "down"]
    frames = []
    for pose in poses:
        p = Pen(48, 48)
        # ---- jambes
        if pose in ("walk1", "walk3"):
            p.block(18, 30, 23, 41, PA); p.block(26, 30, 30, 39, PA)
            p.block(15, 41, 23, 46, BO); p.block(24, 39, 31, 43, BO)
        elif pose == "walk2":
            p.block(19, 30, 24, 44, PA); p.block(26, 30, 29, 40, PA)
            p.block(16, 44, 24, 47, BO); p.block(24, 40, 30, 43, BO)
        elif pose == "walk4":
            p.block(19, 30, 23, 40, PA); p.block(26, 30, 31, 44, PA)
            p.block(17, 40, 24, 43, BO); p.block(25, 44, 33, 47, BO)
        elif pose == "kick":
            p.block(17, 30, 22, 44, PA)
            p.block(23, 27, 37, 30, PA); p.block(35, 24, 42, 28, BO)
        elif pose in ("hurt", "down"):
            p.block(16, 30, 22, 41, PA); p.block(26, 30, 32, 41, PA)
            p.block(12, 41, 22, 46, BO); p.block(26, 41, 36, 46, BO)
        else:
            p.block(18, 30, 23, 44, PA); p.block(26, 30, 31, 44, PA)
            p.block(15, 44, 24, 47, BO); p.block(25, 44, 34, 47, BO)
        if look.get("pattern"):
            p.px(20, 33, (225, 70, 70)); p.px(27, 34, (90, 190, 100))
            p.px(21, 37, (90, 190, 100)); p.px(29, 39, (225, 70, 70))
        # ---- torse
        if look.get("big"):
            p.block(14, 15, 34, 31, TO, use_light=True)
        else:
            p.block(16, 15, 32, 31, TO, use_light=True)
        if EM:
            p.plain(21, 20, 27, 26, EM)
            p.plain(22, 21, 26, 23, light(EM))
            p.plain(23, 24, 26, 26, WHITE)
        # ---- bras
        if pose == "punch1":
            p.block(31, 18, 37, 22, TO); p.plain(36, 18, 42, 21, S)
            p.block(10, 18, 15, 27, TO)
        elif pose == "punch2":
            p.plain(31, 17, 42, 21, S); p.block(31, 17, 36, 20, TO)
            p.block(8, 17, 13, 25, TO); p.plain(6, 14, 10, 18, S)
        elif pose == "kick":
            p.block(10, 17, 15, 27, TO); p.block(32, 17, 37, 26, TO)
            p.plain(9, 25, 13, 29, S)
        elif pose in ("hurt", "down"):
            p.plain(7, 13, 12, 18, S); p.plain(35, 13, 40, 18, S)
        elif pose == "special":
            BAG = look.get("bag", (140, 90, 40))
            p.block(11, 15, 37, 35, BAG)
            p.plain(13, 17, 35, 30, WHITE)
            p.plain(19, 21, 29, 27, dark(BAG))
            p.plain(22, 23, 26, 25, GLOBAL_OUTLINE)
        else:
            p.block(11, 17, 16, 27, TO); p.block(31, 17, 36, 27, TO)
            p.plain(11, 25, 16, 29, S); p.plain(31, 25, 36, 29, S)
        # ---- tête
        p.block(21, 13, 27, 17, S, use_light=False)
        p.block(16, 2, 32, 15, S, use_light=True)
        p.plain(15, 0, 33, 8, H)
        p.plain(15, 8, 17, 12, H); p.plain(30, 8, 33, 11, H)
        p.plain(26, 1, 32, 6, light(H))
        p.px(19, 9, GLOBAL_OUTLINE); p.px(20, 9, GLOBAL_OUTLINE)
        p.px(25, 9, GLOBAL_OUTLINE); p.px(26, 9, GLOBAL_OUTLINE)
        p.plain(22, 12, 26, 13, (150, 95, 80))
        frames.append(p.im)
    return frames

# ================================================================= ennemis 48x48
def enemy48(look):
    H, S, TO, PA, BO = look["hair"], look["skin"], look["torso"], look["pants"], look["boots"]
    SH = look.get("shield", (200, 60, 60))
    poses = ["idle", "walk1", "walk2", "walk3", "attack", "hurt", "guard", "down"]
    frames = []
    for pose in poses:
        p = Pen(48, 48)
        if pose == "walk1":
            p.block(18, 30, 23, 41, PA); p.block(26, 30, 30, 39, PA)
            p.block(15, 41, 23, 46, BO); p.block(24, 39, 31, 43, BO)
        elif pose == "walk2":
            p.block(19, 30, 24, 44, PA); p.block(26, 30, 29, 40, PA)
            p.block(16, 44, 24, 47, BO); p.block(24, 40, 30, 43, BO)
        elif pose == "walk3":
            p.block(19, 30, 23, 40, PA); p.block(26, 30, 31, 44, PA)
            p.block(17, 40, 24, 43, BO); p.block(25, 44, 33, 47, BO)
        elif pose in ("hurt", "down"):
            p.block(16, 30, 22, 41, PA); p.block(26, 30, 32, 41, PA)
            p.block(12, 41, 22, 46, BO); p.block(26, 41, 36, 46, BO)
        else:
            p.block(18, 30, 23, 44, PA); p.block(26, 30, 31, 44, PA)
            p.block(15, 44, 24, 47, BO); p.block(25, 44, 34, 47, BO)
        # torse
        if look.get("big"):
            p.block(14, 15, 34, 31, TO, use_light=True)
        else:
            p.block(16, 15, 32, 31, TO, use_light=True)
        if look.get("emblem"):
            p.plain(22, 20, 28, 25, look["emblem"])
        # bras / pose
        if pose == "attack":
            p.plain(31, 17, 42, 21, S); p.block(31, 17, 36, 20, TO)
            p.block(9, 17, 14, 26, TO)
            if look.get("weapon") == "oar":
                p.plain(37, 6, 40, 18, (150, 110, 70))
                p.plain(34, 3, 43, 8, (185, 145, 95))
            if look.get("weapon") == "can":
                p.plain(41, 15, 44, 20, (205, 45, 45)); p.plain(41, 17, 44, 18, WHITE)
        elif pose == "guard":
            p.block(11, 14, 16, 22, TO); p.block(32, 14, 37, 22, TO)
            p.block(8, 20, 40, 26, SH)
            p.plain(9, 21, 39, 22, light(SH))
        elif pose in ("hurt", "down"):
            p.plain(7, 13, 12, 18, S); p.plain(35, 13, 40, 18, S)
        else:
            p.block(11, 17, 16, 27, TO); p.block(32, 17, 37, 27, TO)
            p.plain(11, 25, 16, 29, S); p.plain(32, 25, 37, 29, S)
        # tête
        p.block(21, 13, 27, 17, S, use_light=False)
        p.block(16, 2, 32, 15, S, use_light=True)
        p.plain(15, 0, 33, 8, H)
        p.plain(15, 8, 17, 12, H); p.plain(30, 8, 33, 11, H)
        if look.get("cap"):
            p.plain(14, 0, 34, 6, look["cap"])
            p.plain(34, 4, 40, 6, look["cap"])
        p.px(19, 9, GLOBAL_OUTLINE); p.px(20, 9, GLOBAL_OUTLINE)
        p.px(25, 9, GLOBAL_OUTLINE); p.px(26, 9, GLOBAL_OUTLINE)
        p.plain(22, 12, 25, 13, (150, 95, 80))
        frames.append(p.im)
    return frames

# ================================================================= boss 64x64
def boss64(look):
    H, S, TO, PA, BO = look["hair"], look["skin"], look["torso"], look["pants"], look["boots"]
    AP = look.get("apron")
    poses = ["idle", "attack", "hurt", "special", "walk1", "walk2"]
    frames = []
    for pose in poses:
        p = Pen(64, 64)
        # jambes
        if pose == "walk1":
            p.block(24, 46, 31, 57, PA); p.block(38, 46, 44, 54, PA)
            p.block(21, 57, 32, 62, BO); p.block(36, 54, 45, 58, BO)
        elif pose == "walk2":
            p.block(25, 46, 32, 61, PA); p.block(38, 46, 43, 55, PA)
            p.block(22, 61, 33, 63, BO); p.block(36, 55, 44, 59, BO)
        else:
            p.block(24, 46, 31, 62, PA); p.block(38, 46, 45, 62, PA)
            p.block(21, 60, 32, 63, BO); p.block(35, 60, 46, 63, BO)
        # torse
        p.block(18, 23, 46, 47, TO, use_light=True)
        if AP:
            p.plain(22, 29, 42, 46, AP)
            p.plain(23, 30, 41, 32, light(AP))
        if look.get("emblem"):
            p.plain(27, 27, 37, 35, look["emblem"])
            p.plain(29, 29, 35, 33, light(look["emblem"]))
        # bras
        if pose == "attack":
            p.plain(44, 24, 60, 29, S); p.block(44, 24, 50, 27, TO)
            p.block(13, 24, 19, 40, TO)
            if look.get("weapon") == "oar":
                p.plain(52, 4, 56, 24, (150, 110, 70))
                p.plain(47, 0, 61, 8, (185, 145, 95))
            if look.get("weapon") == "skewer":
                p.plain(50, 8, 53, 24, (205, 205, 215))
                p.plain(47, 4, 56, 10, (215, 125, 60))
        elif pose == "special":
            p.plain(43, 21, 57, 42, S)
            p.block(12, 24, 18, 40, TO)
            if look.get("weapon") == "whistle":
                p.plain(46, 23, 53, 27, (240, 230, 70))
                p.plain(51, 26, 55, 29, (205, 55, 55))
        elif pose == "hurt":
            p.plain(7, 19, 13, 25, S); p.plain(50, 19, 56, 25, S)
        else:
            p.block(13, 24, 19, 42, TO); p.block(45, 24, 51, 42, TO)
            p.plain(13, 39, 19, 42, S); p.plain(45, 39, 51, 42, S)
        # tête
        p.block(27, 14, 41, 25, S)
        p.plain(25, 9, 43, 17, H)
        if look.get("hat"):
            p.plain(23, 2, 45, 9, look["hat"])
            p.plain(26, 4, 42, 7, WHITE)
        p.plain(29, 18, 32, 21, GLOBAL_OUTLINE); p.plain(36, 18, 39, 21, GLOBAL_OUTLINE)
        p.plain(31, 23, 37, 24, (150, 95, 80))
        frames.append(p.im)
    return frames

if __name__ == "__main__":
    os.makedirs(OUTDIR, exist_ok=True)

    # NEWA : rapide et vif — pull marine, dinosaume vert (photo)
    newa = dict(hair=(125, 88, 55), skin=(246, 206, 166), torso=(38, 48, 84),
                pants=(66, 72, 88), boots=(238, 238, 242), emblem=(72, 172, 82),
                bag=(60, 70, 110))
    sheet(hero48(newa), f"{OUTDIR}/hero1.bmp")

    # OIZE : lent et fort — torse nu, short à motif (photo)
    oize = dict(hair=(98, 66, 42), skin=(240, 198, 152), torso=(240, 198, 152),
                pants=(52, 52, 62), boots=(250, 250, 250), emblem=None,
                pattern=True, big=True, bag=(150, 95, 40))
    sheet(hero48(oize), f"{OUTDIR}/hero2.bmp")

    # gamin en trottinette (fonceur)
    sheet(enemy48(dict(hair=(45, 33, 26), skin=(245, 202, 162), torso=(72, 168, 86),
                       pants=(78, 82, 100), boots=(32, 32, 36), cap=(95, 185, 108))),
           f"{OUTDIR}/enemy_fonceur.bmp")
    # vendeur du marché (defenseur)
    sheet(enemy48(dict(hair=(28, 28, 38), skin=(228, 186, 146), torso=(132, 122, 192),
                       pants=(72, 72, 78), boots=(52, 48, 62), shield=(192, 142, 82))),
           f"{OUTDIR}/enemy_defenseur.bmp")
    # skateur lanceur de canettes
    sheet(enemy48(dict(hair=(152, 96, 46), skin=(226, 182, 142), torso=(226, 176, 76),
                       pants=(62, 78, 62), boots=(48, 38, 28), cap=(212, 212, 72), weapon="can")),
           f"{OUTDIR}/enemy_lanceur.bmp")
    # rugbyman du Linot (costaud)
    sheet(enemy48(dict(hair=(32, 27, 27), skin=(240, 196, 152), torso=(112, 112, 120),
                       pants=(48, 48, 54), boots=(38, 38, 38), emblem=(142, 32, 32), big=True)),
           f"{OUTDIR}/enemy_costaud.bmp")

    # Le Rameur (boss 1, quais)
    sheet(boss64(dict(hair=(62, 46, 36), skin=(240, 198, 152), torso=(182, 62, 62),
                      pants=(42, 47, 57), boots=(246, 246, 246), emblem=(238, 238, 238),
                      weapon="oar")),
           f"{OUTDIR}/boss_delegue.bmp")
    # La Marchande (boss 2, marché)
    sheet(boss64(dict(hair=(162, 102, 52), skin=(236, 188, 148), torso=(162, 72, 142),
                      pants=(122, 57, 107), boots=(240, 240, 240), apron=(238, 238, 232),
                      weapon="whistle")),
           f"{OUTDIR}/boss_cpe.bmp")
    # Le Kebabier (boss 3, rue des commerces)
    sheet(boss64(dict(hair=(62, 62, 62), skin=(228, 186, 142), torso=(236, 240, 240),
                      pants=(98, 98, 108), boots=(48, 48, 48), apron=(216, 122, 62),
                      hat=(246, 246, 246), weapon="skewer")),
           f"{OUTDIR}/boss_chef.bmp")

    # canette (projectile du skateur)
    p = Pen(10, 12)
    p.plain(1, 1, 8, 10, (205, 45, 45))
    p.plain(1, 4, 8, 5, WHITE)
    p.plain(2, 2, 3, 3, light((205, 45, 45)))
    finalize(p.im, f"{OUTDIR}/paper.bmp")
    # galette kebab (projectile du boss 3)
    p = Pen(16, 10)
    p.plain(0, 3, 15, 8, (236, 202, 142))
    p.plain(2, 5, 13, 6, (162, 92, 52))
    p.plain(4, 1, 7, 3, (102, 182, 92))
    p.plain(9, 1, 12, 3, (222, 82, 62))
    finalize(p.im, f"{OUTDIR}/tray.bmp")
    # impact (3 frames)
    frames = []
    for i, (sz, col) in enumerate([(4, (255, 242, 132)), (7, (255, 212, 72)), (5, WHITE)]):
        p = Pen(16, 16)
        p.plain(8 - sz, 7, 8 + sz, 9, col)
        p.plain(7, 8 - sz, 9, 8 + sz, col)
        if i == 2:
            p.plain(2, 2, 4, 4, WHITE); p.plain(11, 10, 13, 13, WHITE)
            p.plain(11, 2, 13, 4, (255, 232, 132)); p.plain(2, 10, 4, 13, (255, 232, 132))
        frames.append(p.im)
    sheet(frames, f"{OUTDIR}/impact.bmp")
    # ombre portée
    p = Pen(24, 8)
    p.plain(4, 2, 19, 5, (38, 34, 50))
    p.plain(6, 3, 17, 4, (50, 46, 64))
    finalize(p.im, f"{OUTDIR}/shadow.bmp")
    # cœur
    p = Pen(8, 8)
    p.plain(1, 1, 3, 2, (232, 52, 62)); p.plain(4, 1, 6, 2, (232, 52, 62))
    p.plain(1, 3, 6, 4, (232, 52, 62)); p.plain(2, 5, 5, 5, (188, 38, 48))
    p.plain(3, 6, 4, 6, (162, 32, 42))
    finalize(p.im, f"{OUTDIR}/heart.bmp")
    # segments de barre
    p = Pen(8, 8)
    p.plain(0, 1, 7, 6, (236, 58, 68)); p.plain(1, 2, 6, 2, (255, 132, 132))
    finalize(p.im, f"{OUTDIR}/hpbar.bmp")
    p = Pen(8, 8)
    p.plain(0, 1, 7, 6, (246, 208, 68)); p.plain(1, 2, 6, 2, (255, 242, 132))
    finalize(p.im, f"{OUTDIR}/hpbar_gold.bmp")
    print("characters v2 OK")
