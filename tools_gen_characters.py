"""Sprites v4 de Street of Porterie — pixel art procédural riche, budget 16 couleurs.

Héros : art 48x48 (16 frames) centré dans frames 64x64 ; ennemis 8 frames, boss 6.
Nouveautés v4 (structure et frames inchangées, indices compatibles world.cpp) :
  - contour global automatique (1 px, vers l'intérieur : silhouette identique) ;
  - ombrage cel automatique, source unique venant du haut (3 tons par matériau) ;
  - membres articulés (épaule-coude-poing, hanche-genou-pied) au lieu de blocs ;
  - séparation des parties (bras avant / tête / arme dessinés en calques avec
    liseré de contour là où ils chevauchent le corps) ;
  - visages expressifs (sourcils, œil + reflet, nez, bouche par expression) ;
  - détails vestimentaires (capuche, casquette, rayures rugby, tablier,
    moustache, barbe, chignon, gants de boxe, poches, semelles).
"""
import base64
import io
import json
import os
from PIL import Image, ImageDraw

OUTDIR = os.environ.get("PORTERIE_GRAPHICS", "/workspace/porterie/graphics")
GLOBAL_OUTLINE = (16, 13, 20)
WHITE = (245, 245, 245)
EYE = (30, 25, 35)
MOUTH = (60, 40, 40)

def light(base, k=55):
    return tuple(min(c + k, 255) for c in base)

def dark(base, k=45):
    return tuple(max(c - k, 0) for c in base)


class Pen:
    """Peintre pixel : formes, membres épais, calques, contour et cel automatiques."""

    def __init__(self, w, h):
        self.im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
        self.mats = set()          # couleurs « matériaux » éligibles au cel

    # ------------------------------------------------ primitives de base
    def px(self, x, y, col):
        self.d.rectangle((x, y, x, y), fill=tuple(col) + (255,))

    def plain(self, x0, y0, x1, y1, col):
        if x1 < x0:
            x0, x1 = x1, x0
        if y1 < y0:
            y0, y1 = y1, y0
        self.d.rectangle((x0, y0, x1, y1), fill=tuple(col) + (255,))

    def rect(self, x0, y0, x1, y1, col):
        """Rectangle « matériau » : enregistre la couleur pour le cel."""
        self.mats.add(tuple(col))
        self.plain(x0, y0, x1, y1, col)

    def rrect(self, x0, y0, x1, y1, col, r=1):
        """Rectangle aux coins arrondis (r pixels coupés en escalier)."""
        self.rect(x0, y0, x1, y1, col)
        for i in range(r):
            k = r - i
            self.clear(x0 + i, y0 + i)
            self.clear(x1 - i, y0 + i)
            self.clear(x0 + i, y1 - i)
            self.clear(x1 - i, y1 - i)

    def clear(self, x, y):
        self.d.rectangle((x, y, x, y), fill=(0, 0, 0, 0))

    def dither(self, x0, y0, x1, y1, col, step=2):
        c = tuple(col) + (255,)
        for y in range(y0, y1 + 1):
            for x in range(x0 + (y % step), x1 + 1, step):
                self.d.rectangle((x, y, x, y), fill=c)

    def limb(self, pts, w, col):
        """Membre épais : pinceau à coins arrondis suivant une polyligne
        de jointures (extrémités bombées, style référence)."""
        c = tuple(col)
        self.mats.add(c)
        h = max(w // 2, 0)
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = max(abs(x1 - x0), abs(y1 - y0)) * 2 + 1
            for i in range(n + 1):
                t = i / n
                x = int(round(x0 + (x1 - x0) * t))
                y = int(round(y0 + (y1 - y0) * t))
                self.plain(x - h, y - h, x - h + w - 1, y - h + w - 1, c)
                if w >= 4:                      # coins arrondis sans trouer dessous
                    for cx, cy in ((x - h, y - h), (x - h + w - 1, y - h),
                                   (x - h, y - h + w - 1), (x - h + w - 1, y - h + w - 1)):
                        if self.im.getpixel((cx, cy))[:3] == c:
                            self.clear(cx, cy)

    def smear(self, x0, y0, x1, y1):
        """Traits de vitesse blancs derrière un coup."""
        for y in range(y0, y1 + 1, 3):
            self.d.rectangle((x0, y, x1, y + 1), fill=WHITE + (255,))

    # ------------------------------------------------ calque avec liseré
    def part(self, draw_fn):
        """Dessine une pièce (bras avant, tête, arme) sur un calque, ajoute un
        liseré de contour là où elle chevauche le corps déjà dessiné."""
        layer = Pen(self.im.width, self.im.height)
        draw_fn(layer)
        layer.finish()
        lp = layer.im.load()
        bp = self.im.load()
        W, H = self.im.size
        for y in range(H):
            for x in range(W):
                if lp[x, y][3] != 0:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < W and 0 <= ny < H and lp[nx, ny][3] > 0:
                        if bp[x, y][3] > 0:
                            bp[x, y] = GLOBAL_OUTLINE + (255,)
                        break
        self.im.alpha_composite(layer.im)

    # --------------------------------------- contour global + cel (finition)
    def finish(self):
        W, H = self.im.size
        px = self.im.load()
        solid = [[px[x, y][3] > 0 for x in range(W)] for y in range(H)]
        # contour intérieur : tout pixel opaque voisin du vide
        for y in range(H):
            for x in range(W):
                if solid[y][x] and px[x, y][:3] != GLOBAL_OUTLINE:
                    if ((x == 0 or not solid[y][x - 1]) or
                            (x == W - 1 or not solid[y][x + 1]) or
                            (y == 0 or not solid[y - 1][x]) or
                            (y == H - 1 or not solid[y + 1][x])):
                        px[x, y] = GLOBAL_OUTLINE + (255,)
        # cel : soleil en haut à gauche — éclairci les bords haut/gauche,
        # assombri les bords bas/droite, coins en ton de base (3 tons max)
        lmap = {c: light(c, 55) for c in self.mats}
        dmap = {c: dark(c, 45) for c in self.mats}
        for y in range(H):
            for x in range(W):
                r, g, b, a = px[x, y]
                if a == 0 or (r, g, b) == GLOBAL_OUTLINE or (r, g, b) not in self.mats:
                    continue
                up_edge = y == 0 or not solid[y - 1][x] or px[x, y - 1][:3] == GLOBAL_OUTLINE
                dn_edge = y == H - 1 or not solid[y + 1][x] or px[x, y + 1][:3] == GLOBAL_OUTLINE
                lf_edge = x == 0 or not solid[y][x - 1] or px[x, y - 1][:3] == GLOBAL_OUTLINE
                rt_edge = x == W - 1 or not solid[y][x + 1] or px[x, y + 1][:3] == GLOBAL_OUTLINE
                lit = up_edge or lf_edge
                shade = dn_edge or rt_edge
                if lit and not shade:
                    px[x, y] = lmap[(r, g, b)] + (255,)
                elif shade and not lit:
                    px[x, y] = dmap[(r, g, b)] + (255,)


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
    for c in im.getdata():
        if c[3] > 0 and c[:3] not in colors:
            colors.append(c[:3])
    if len(colors) > 15:
        colors = _merge_colors(colors, 15)
    assert len(colors) <= 15, f"{path}: {len(colors)} couleurs (> 15)"
    assert (255, 0, 255) not in colors, f"{path}: magenta opaque interdit"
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
def draw_face(p, cx, cy, look, expr="neutral", facing=1):
    """Tête référence : visage 13x11, grands yeux brillants à pupille blanche,
    sourcil, nez, bouche expressive, coiffe détaillée. cy = sommet du visage."""
    hair, skin = look["hair"], look["skin"]
    sh = dark(skin)

    # capuche baissée / capuche / chignon dessinés SOUS le visage
    if look.get("hood_down"):                     # capuche baissée (Newa)
        p.rrect(cx - 8, cy + 8, cx + 8, cy + 15, look["torso"], r=2)
        p.plain(cx - 8, cy + 14, cx + 8, cy + 15, dark(look["torso"]))
    if look.get("hood"):
        p.rrect(cx - 8, cy - 4, cx + 7, cy + 5, look["torso"], r=2)
        p.plain(cx - 8, cy + 5, cx + 7, cy + 6, dark(look["torso"]))
    if look.get("bun"):
        p.rrect(cx - 3, cy - 7, cx + 4, cy - 3, hair, r=2)
        p.rrect(cx - 7, cy - 4, cx + 7, cy + 2, hair, r=2)
        p.plain(cx - 7, cy + 2, cx - 6, cy + 8, hair)
        p.plain(cx + 6, cy + 2, cx + 7, cy + 6, hair)

    # visage 13x11
    p.rrect(cx - 6, cy, cx + 6, cy + 10, skin, r=2)
    p.px(cx + 6, cy + 6, sh)                     # nez
    p.px(cx - 5, cy + 6, sh)                     # oreille
    p.plain(cx - 4, cy + 10, cx + 4, cy + 10, sh)  # ombre du menton

    # sourcil
    if expr in ("angry", "focus"):
        p.px(cx + 1, cy + 3, EYE)
        p.plain(cx + 2, cy + 2, cx + 5, cy + 2, EYE)
    elif expr == "hurt":
        p.plain(cx + 1, cy + 3, cx + 2, cy + 2, EYE)
        p.px(cx + 4, cy + 3, EYE)
    else:
        p.plain(cx + 1, cy + 2, cx + 4, cy + 2, EYE)

    # grand œil brillant (pupille blanche, style référence)
    if expr == "effort":
        p.plain(cx + 2, cy + 5, cx + 4, cy + 5, EYE)   # œil fermé
    else:
        p.plain(cx + 2, cy + 4, cx + 4, cy + 6, EYE)
        p.px(cx + 3, cy + 5, WHITE)
        p.px(cx + 4, cy + 4, WHITE)

    # bouche
    if expr in ("shout", "effort"):
        p.plain(cx + 2, cy + 8, cx + 5, cy + 10, MOUTH)
        p.px(cx + 3, cy + 8, WHITE)
    elif expr == "hurt":
        p.plain(cx + 2, cy + 9, cx + 4, cy + 9, MOUTH)
        p.px(cx + 5, cy + 8, MOUTH)
    elif expr == "grin":
        p.plain(cx + 2, cy + 8, cx + 5, cy + 9, MOUTH)
        p.px(cx + 4, cy + 8, WHITE)
    else:
        p.plain(cx + 3, cy + 9, cx + 5, cy + 9, sh)

    # moustache / barbe
    if look.get("mustache"):
        p.plain(cx + 1, cy + 7, cx + 5, cy + 8, dark(hair))
    if look.get("beard"):
        p.plain(cx - 4, cy + 7, cx + 6, cy + 10, hair)
        p.plain(cx + 3, cy + 9, cx + 5, cy + 9, sh)

    # coiffe
    if look.get("toque"):                                 # toque (Kebabier)
        p.rrect(cx - 6, cy - 9, cx + 5, cy - 2, WHITE, r=1)
        p.plain(cx - 6, cy - 2, cx + 5, cy - 1, (215, 215, 220))
        p.plain(cx - 5, cy - 8, cx + 4, cy - 7, (215, 215, 220))
    elif look.get("hat"):                                   # bonnet
        col = look["hat"]
        p.rrect(cx - 7, cy - 3, cx + 7, cy + 2, col, r=2)
        p.plain(cx - 7, cy + 1, cx + 7, cy + 2, dark(col))
        p.px(cx, cy - 4, WHITE)
    elif look.get("cap"):                                   # casquette
        col = look["cap"]
        p.rrect(cx - 7, cy - 3, cx + 6, cy + 2, col, r=2)
        p.plain(cx + 3, cy + 1, cx + 9, cy + 2, col)        # visière
        p.plain(cx + 3, cy + 1, cx + 9, cy + 1, light(col))
        p.px(cx - 1, cy - 3, light(col))
    elif look.get("hood"):
        col = look["torso"]
        p.rrect(cx - 7, cy - 3, cx + 6, cy + 2, col, r=1)  # capuche posée
        p.plain(cx - 7, cy + 2, cx + 6, cy + 3, dark(col))
        p.px(cx - 2, cy + 9, WHITE)                         # cordons
        p.px(cx + 1, cy + 9, WHITE)
    elif not look.get("bun"):
        p.rrect(cx - 7, cy - 3, cx + 7, cy + 2, hair, r=2)  # cheveux
        p.plain(cx - 7, cy + 2, cx - 6, cy + 4, hair)       # patte
        if look.get("spiky"):
            for i, sx in enumerate(range(cx - 5, cx + 7, 3)):
                ty = max(cy - 5 + (i % 2), 0)
                p.plain(sx, ty, sx, cy - 4, hair)
                p.px(sx, ty, light(hair))

    if look.get("hood_down"):                     # cordons rouges (Newa)
        p.px(cx - 2, cy + 9, (198, 42, 46))
        p.px(cx + 1, cy + 9, (198, 42, 46))
    p.plain(cx - 2, cy + 11, cx + 2, cy + 12, skin)          # cou
    p.plain(cx - 2, cy + 12, cx + 2, cy + 12, sh)


def draw_arm(p, sh, elb, hnd, look, fist=True, big=False):
    """Bras fuselé : deltoïde bombé, biceps, avant-bras plus fin, poing lisible."""
    sleeve = look["skin"] if look.get("skin_top") else look["torso"]
    fore = look["skin"] if look.get("skin_top") else sleeve
    fi = look.get("glove", look["skin"])
    p.limb([sh, sh], 6, sleeve)                         # bombé du deltoïde
    p.limb([sh, elb], 5, sleeve)                        # bras (biceps)
    p.limb([elb, hnd], 4, fore)                          # avant-bras plus fin
    p.px(elb[0], elb[1] + 1, dark(sleeve))              # pli du coude
    bx = (sh[0] + elb[0]) // 2
    by = min(sh[1], elb[1]) - 1
    p.px(bx, by, light(sleeve))                         # reflet du biceps
    if fist:
        r = 3 if big else 2
        p.rrect(hnd[0] - r, hnd[1] - r, hnd[0] + r, hnd[1] + r, fi, r=1)
        p.plain(hnd[0] - r + 1, hnd[1] - r, hnd[0] + r - 1, hnd[1] - r, light(fi))
        p.px(hnd[0] + r - 1, hnd[1] - r + 1, dark(fi))  # phalange
        if look.get("glove_pad"):                     # bande des gants de boxe
            p.plain(hnd[0] - r, hnd[1] + r - 1, hnd[0] + r, hnd[1] + r, look["glove_pad"])
            p.plain(hnd[0] - r, hnd[1] - r + 1, hnd[0] - r + 1, hnd[1] + r - 2,
                    look["glove_pad"])                 # pouce du gant


def draw_leg(p, hip, knee, ank, look, boot_h=4):
    """Jambe fuselée : cuisse large, mollet fin, pied détaillé.
    Le bas du pied = ank.y + boot_h (ligne de base inchangée).
    look["shorts"] : short + mollets nus ; look["barefoot"] : pieds nus orteils."""
    PA = look["pants"]
    p.limb([hip, knee], 6, PA)                          # cuisse
    if look.get("shorts"):
        mid = (knee[0], (knee[1] + ank[1]) // 2)
        p.limb([knee, mid], 4, look["skin"])            # mollet nu
        p.limb([mid, ank], 4, look["skin"])
        fold = dark(look["skin"])
        foot = look["skin"]
    else:
        p.limb([knee, ank], 4, PA)
        fold = dark(PA)
        foot = look["boots"]
    p.px(knee[0], knee[1] + 1, fold)                    # pli du genou
    ax, ay = ank
    if look.get("barefoot"):                            # pied nu + orteils
        p.rrect(ax - 3, ay, ax + 4, ay + boot_h, foot, r=1)
        p.plain(ax + 1, ay + boot_h, ax + 4, ay + boot_h, dark(foot))
        p.px(ax + 3, ay + boot_h - 1, dark(foot))        # orteils
        p.px(ax + 1, ay + boot_h - 1, dark(foot))
        p.px(ax - 3, ay + 1, dark(foot))                 # talon
    else:                                               # bottine : nez + semelle
        p.rrect(ax - 3, ay, ax + 4, ay + boot_h, foot, r=1)
        p.plain(ax + 1, ay, ax + 4, ay + 1, light(foot))
        p.plain(ax - 3, ay + boot_h, ax + 4, ay + boot_h, dark(foot))


# ============================================================ torse
def draw_torso(p, cx, top, bot, w, look):
    """Torse trapézoïdal : épaules larges, taille resserrée (style référence)."""
    skin = look["skin"]
    skin_top = look.get("skin_top", False)
    col = skin if skin_top else look["torso"]
    hw = w // 2
    ww = max(hw - 3, 3)                            # taille bien resserrée
    p.rect(cx - hw, top, cx + hw, top + 5, col)    # carrure (épaules)
    p.rect(cx - hw + 1, top + 6, cx + hw - 1, bot - 4, col)
    p.rect(cx - ww, bot - 3, cx + ww, bot, col)    # taille
    p.px(cx - hw, top, dark(col))                 # épaules tombées
    p.px(cx + hw, top, dark(col))
    p.clear(cx - hw, top + 6)                     # échancrure de taille
    p.clear(cx + hw, top + 6)
    if look.get("camo"):                           # taches de camouflage (Oize)
        for ox, oy in ((cx - 4, bot - 6), (cx + 1, bot - 8), (cx - 1, bot - 3),
                       (cx + 3, bot - 4), (cx - 5, bot - 2)):
            p.px(ox, oy, (35, 70, 40))
            p.px(ox + 1, oy, (120, 150, 80))
    if skin_top:                                   # torse nu (Oize)
        p.plain(cx - hw + 2, top + 2, cx - 1, top + 2, light(skin))   # pecs
        p.plain(cx + 1, top + 2, cx + hw - 2, top + 2, light(skin))
        p.plain(cx - hw + 2, top + 3, cx + hw - 2, top + 3, dark(skin))
        p.plain(cx - hw + 3, top + 4, cx + hw - 3, top + 4, dark(skin))
        p.plain(cx, top + 6, cx, bot - 2, dark(skin))      # ligne des abdos
        for ay2 in range(top + 7, bot - 2, 3):            # carrés d'abdos
            p.px(cx - 2, ay2, dark(skin))
            p.px(cx + 2, ay2 + 1, dark(skin))
        p.px(cx - hw + 2, top + 6, light(skin))            # reflet oblique
    else:
        p.dither(cx - hw + 2, top + 5, cx + hw - 2, bot - 3, light(col), step=3)
        p.plain(cx - hw + 1, top, cx + hw - 1, top + 1, dark(col))   # col
        if look.get("shirt"):                        # tee-shirt sous la veste
            p.plain(cx - 3, top + 1, cx + 3, top + 3, look["shirt"])
        EM = look.get("emblem")
        if EM and look.get("dino"):                # T-rex + crâne (Newa)
            p.plain(cx - 3, top + 3, cx + 2, top + 5, WHITE)
            p.px(cx - 1, top + 4, EM)
            p.px(cx + 1, top + 4, EYE)
            p.plain(cx - 4, top + 7, cx + 2, top + 10, EM)
            p.plain(cx - 3, top + 7, cx, top + 9, light(EM))
            p.px(cx + 3, top + 10, EM)             # queue
            p.plain(cx - 4, top + 11, cx - 2, top + 11, (208, 48, 52))
        elif EM:                                   # emblème simple
            p.plain(cx - 3, top + 4, cx + 3, top + 7, EM)
            p.plain(cx - 2, top + 5, cx - 1, top + 7, light(EM))
        if look.get("stripes"):                    # maillot rugby à bandes
            p.plain(cx - hw + 1, top + 3, cx + hw - 1, top + 4, WHITE)
            p.plain(cx - hw + 1, top + 8, cx + hw - 1, top + 9, WHITE)
        if look.get("vest"):                      # gilet ouvert
            p.plain(cx - hw, top, cx - hw + 2, bot, dark(col))
            p.plain(cx + hw - 2, top, cx + hw, bot, dark(col))
        if look.get("apron"):                     # tablier (à pois pour la Marchande)
            p.plain(cx - 4, top + 4, cx + 4, bot, look["apron"])
            p.plain(cx - 4, top + 4, cx + 4, top + 5, light(look["apron"]))
            p.plain(cx - 4, bot - 1, cx + 4, bot, dark(look["apron"]))
            if look.get("apron_dots"):
                for dx, dy in ((-3, 7), (1, 8), (-1, 11), (2, 6), (-2, 13)):
                    p.px(cx + dx, top + dy, look["apron_dots"])
        if look.get("hem"):                       # liseré à pois (Newa)
            p.plain(cx - hw + 1, bot - 2, cx + hw - 1, bot, (198, 42, 46))
            for hx in range(cx - hw + 2, cx + hw - 2, 4):
                p.px(hx, bot - 1, WHITE)
    p.plain(cx - ww, bot, cx + ww, bot, dark(look["pants"]))  # ceinture


# ============================================================ héros 48x48
HERO_POSES = ["idle1", "idle2", "walk1", "walk2", "walk3", "walk4",
              "p_windup", "p_impact", "p_recover", "p2_impact",
              "finisher", "k_windup", "k_impact", "hurt", "special", "down"]

# jambes : (hanche, genou, cheville) avant / arrière — sol : cheville y=43
LEGS = {
    "stand":  (((28, 30), (28, 37), (28, 43)), ((20, 30), (20, 37), (20, 43))),
    "wide":   (((29, 30), (30, 37), (31, 43)), ((19, 30), (18, 37), (17, 43))),
    "step1":  (((28, 30), (31, 36), (33, 43)), ((20, 30), (17, 36), (15, 43))),
    "step2":  (((27, 30), (28, 37), (29, 43)), ((21, 30), (21, 36), (20, 43))),
    "step3":  (((20, 30), (17, 36), (15, 43)), ((28, 30), (31, 36), (33, 43))),
    "step4":  (((21, 30), (21, 36), (20, 43)), ((27, 30), (28, 37), (29, 43))),
    "lunge":  (((28, 30), (32, 35), (34, 43)), ((20, 30), (16, 36), (12, 43))),
    "passk":  (((22, 30), (21, 37), (21, 43)), ((27, 30), (30, 33), (31, 38))),
}
# bras : (épaule, coude, main) avant / arrière — épaule y=16
ARMS = {
    "guard":  (((29, 16), (31, 21), (30, 17)), ((19, 16), (17, 21), (18, 17))),
    "walkA":  (((29, 16), (31, 21), (30, 26)), ((19, 16), (17, 20), (16, 24))),
    "walkB":  (((29, 16), (27, 21), (26, 25)), ((19, 16), (21, 20), (22, 24))),
    "windup": (((29, 16), (25, 18), (27, 13)), ((19, 16), (21, 21), (22, 25))),
    "up":     (((29, 16), (31, 12), (30, 8)),  ((19, 16), (17, 12), (18, 8))),
    "side":   (((29, 16), (36, 15), (42, 15)), ((19, 16), (12, 15), (6, 15))),
    "low":    (((29, 16), (32, 20), (31, 24)), ((19, 16), (24, 20), (27, 23))),
}


def hero48(look):
    frames = []
    for pose in HERO_POSES:
        p = Pen(48, 48)
        cx, bob, lean = 24, 0, 0
        legs, arm_f, arm_b = "stand", "guard", "guard"
        expr, fist_big, reach, smear = "focus", False, 0, False
        kick = False

        if pose == "idle2":
            bob = 1
        elif pose == "walk1":
            legs, arm_f, arm_b, bob, lean = "step1", "walkB", "walkA", 1, 1
        elif pose == "walk2":
            legs, arm_f, arm_b = "step2", "walkA", "walkB"
        elif pose == "walk3":
            legs, arm_f, arm_b, bob, lean = "step3", "walkA", "walkB", 1, 1
        elif pose == "walk4":
            legs, arm_f, arm_b = "step4", "walkB", "walkA"
        elif pose == "p_windup":
            legs, lean, arm_f, expr = "wide", -2, "windup", "angry"
        elif pose == "p_impact":
            legs, lean, reach, smear, expr = "lunge", 3, 12, True, "effort"
        elif pose == "p_recover":
            legs, lean, reach = "lunge", 1, 10
        elif pose == "p2_impact":
            legs, lean, reach, smear, expr, arm_b = "lunge", 3, 12, True, "effort", "low"
        elif pose == "finisher":
            legs, lean, reach, smear, expr, fist_big = "lunge", 4, 12, True, "effort", True
        elif pose == "k_windup":
            legs, lean, arm_f, arm_b, expr = "passk", -2, "walkB", "walkA", "grin"
        elif pose == "k_impact":
            kick, lean, arm_f, arm_b, expr = True, 2, "walkB", "walkA", "effort"
        elif pose == "hurt":
            legs, lean, arm_f, arm_b, expr = "passk", -3, "up", "up", "hurt"
        elif pose == "special":
            legs, arm_f, arm_b, expr = "wide", "side", "side", "shout"
        elif pose == "down":
            pass

        top = 14 + bob
        cxh = cx + lean

        if pose == "down":                          # à terre, de profil
            skin = look["skin"]
            col = skin if look.get("skin_top") else look["torso"]
            p.rrect(15, 39, 34, 46, col, r=2)                       # torse
            p.limb([(33, 43), (39, 42), (44, 41)], 5, look["pants"])  # jambes
            p.rrect(43, 38, 47, 43, look["boots"], r=1)
            p.limb([(15, 42), (9, 40), (5, 38)], 4, col)             # bras
            p.rrect(3, 36, 7, 40, skin, r=1)                         # main
            p.part(lambda lp: _head_lying(lp, look))
            p.finish()
            frames.append(p.im)
            continue

        # ---- jambes
        if kick:
            draw_leg(p, (22, 30), (21, 37), (21, 43), look)          # appui
            kl = [(27, 30), (33, 27), (38, 24)]                      # jambe tendue
            if look.get("shorts"):
                p.limb([kl[0], kl[1]], 5, look["pants"])
                p.limb([kl[1], kl[2]], 5, look["skin"])
            else:
                p.limb(kl, 5, look["pants"])
            p.rrect(37, 21, 43, 26, look["boots"], r=1)               # pied
            p.plain(37, 25, 43, 26, dark(look["boots"]))
        else:
            front, back = LEGS[legs]
            draw_leg(p, *back, look=look)
            draw_leg(p, *front, look=look)

        # ---- torse
        tw = 22 if look.get("big") else 16
        draw_torso(p, cxh, top, 30, tw, look)

        # ---- bras
        sh_f = (cxh + 5, top + 2)
        sh_b = (cxh - 5, top + 2)
        if pose == "special":
            for s in (-1, 1):
                draw_arm(p, (cxh + s * 5, top + 2),
                         (cxh + s * 13, top + 1), (cxh + s * 19, top + 1), look)
            p.smear(4, top, 8, top + 8)
            p.smear(40, top, 44, top + 8)
        elif reach:
            draw_arm(p, sh_b, (cxh - 8, top + 6), (cxh - 9, top + 10), look)
            p.part(lambda lp: draw_arm(
                lp, sh_f, (cxh + 5 + reach // 2, top + 3),
                (cxh + 5 + reach, top + 3), look, big=fist_big))
            if smear:
                p.smear(cxh + 14, top - 3, cxh + 17, top + 9)
        else:
            f, b = ARMS[arm_f][0], ARMS[arm_b][1]
            draw_arm(p, (sh_b[0], b[0][1] + bob), (b[1][0] + lean, b[1][1] + bob),
                     (b[2][0] + lean, b[2][1] + bob), look)
            p.part(lambda lp: draw_arm(
                lp, (sh_f[0], f[0][1] + bob), (f[1][0] + lean, f[1][1] + bob),
                (f[2][0] + lean, f[2][1] + bob), look))

        # ---- tête
        p.part(lambda lp: draw_face(lp, cxh, top - 11, look, expr))

        p.finish()
        frames.append(p.im)
    return frames


def _head_lying(p, look):
    """Tête de profil pour la pose « à terre »."""
    hair, skin = look["hair"], look["skin"]
    p.rrect(5, 36, 14, 45, skin, r=2)
    p.plain(2, 37, 5, 45, hair)                     # cheveux derrière
    p.rrect(3, 34, 12, 38, hair, r=2)
    p.px(12, 40, EYE)
    p.px(13, 39, WHITE)
    p.plain(12, 43, 14, 43, dark(skin))
    if look.get("hat"):
        p.rrect(2, 33, 12, 37, look["hat"], r=2)
    elif look.get("hood"):
        p.rrect(1, 33, 12, 38, look["torso"], r=2)


# ============================================================ ennemis 48x48
ENEMY_POSES = ["idle", "walk1", "walk2", "walk3", "atk_windup", "atk_impact", "hurt", "down"]

SCOOT_METAL = (95, 95, 105)
CRATE_WOOD = (150, 110, 70)


def _gamin_scooter(p, pose, look, cxh, top, bob):
    """Gamin turbulent sur sa trottinette (ref. histoire du quartier).
    Roues au sol à y=47 : ligne de base inchangée."""
    M = SCOOT_METAL
    # plateau + roues
    p.plain(cxh - 9, 44, cxh + 9, 45, M)
    p.plain(cxh + 8, 41, cxh + 10, 44, M)
    p.rrect(cxh - 7, 45, cxh - 4, 47, GLOBAL_OUTLINE, r=1)
    p.rrect(cxh + 5, 45, cxh + 8, 47, GLOBAL_OUTLINE, r=1)
    p.px(cxh - 6, 46, light(M))
    p.px(cxh + 6, 46, light(M))
    # colonne + guidon
    p.limb([(cxh + 9, 43), (cxh + 8, 20)], 2, M)
    p.plain(cxh + 3, 19, cxh + 12, 20, M)
    p.plain(cxh + 3, 19, cxh + 4, 20, dark(M))
    p.plain(cxh + 11, 19, cxh + 12, 20, dark(M))

    # jambes : sur le plateau (pieds à y=44), coup de pied au sol en poussée
    if pose in ("walk1", "walk3"):
        draw_leg(p, (21, 30), (16, 36), (13, 42), look)      # jambe qui pousse
        draw_leg(p, (26, 30), (28, 34), (26, 40), look)      # pied sur le plateau
    elif pose == "hurt":
        draw_leg(p, (20, 30), (17, 36), (15, 43), look)
        draw_leg(p, (27, 30), (29, 35), (31, 40), look)
    else:
        draw_leg(p, (21, 30), (19, 34), (22, 40), look)
        draw_leg(p, (26, 30), (28, 34), (26, 40), look)

    draw_torso(p, cxh, top, 30, 14, look)

    # bras : mains au guidon, sauf attaque / douleur
    sh_f, sh_b = (cxh + 5, top + 2), (cxh - 5, top + 2)
    if pose == "atk_windup":
        draw_arm(p, sh_b, (cxh + 8, top + 6), (cxh + 6, 21), look)
        p.part(lambda lp: draw_arm(lp, sh_f, (cxh + 1, top + 4),
                                   (cxh + 4, top - 1), look))
    elif pose == "atk_impact":
        draw_arm(p, sh_b, (cxh + 8, top + 6), (cxh + 6, 21), look)
        p.part(lambda lp: draw_arm(lp, sh_f, (cxh + 11, top + 3),
                                   (cxh + 17, top + 3), look))
        p.smear(cxh + 19, top - 1, cxh + 22, top + 8)
    elif pose == "hurt":
        draw_arm(p, sh_b, (cxh - 8, top - 2), (cxh - 9, top - 6), look)
        draw_arm(p, sh_f, (cxh + 8, top - 2), (cxh + 9, top - 6), look)
    else:
        draw_arm(p, sh_b, (cxh - 1, top + 6), (cxh + 5, 21), look)
        p.part(lambda lp: draw_arm(lp, sh_f, (cxh + 9, top + 5),
                                   (cxh + 8, 21), look))


def _vendeur_crate(p, pose, look, cxh, top, bob):
    """Vendeur massif et lent : caisse en bouclier (défenseur)."""
    W = CRATE_WOOD
    sh_f, sh_b = (cxh + 5, top + 2), (cxh - 5, top + 2)
    if pose == "atk_windup":                      # caisse levée au-dessus de la tête
        draw_arm(p, sh_b, (cxh - 3, top - 2), (cxh - 1, top - 5), look)
        draw_arm(p, sh_f, (cxh + 3, top - 2), (cxh + 1, top - 5), look)
        p.part(lambda lp: _crate(lp, cxh - 5, top - 9))
    elif pose == "atk_impact":                    # caisse projetée en avant
        draw_arm(p, sh_b, (cxh - 8, top + 6), (cxh - 9, top + 10), look)
        p.part(lambda lp: (draw_arm(lp, sh_f, (cxh + 10, top + 4),
                                    (cxh + 15, top + 4), look, fist=False),
                           _crate(lp, cxh + 13, top)))
        p.smear(cxh + 24, top + 1, cxh + 27, top + 10)
    elif pose == "hurt":                         # bras levés, caisse au sol
        draw_arm(p, sh_b, (cxh - 8, top - 2), (cxh - 9, top - 6), look)
        draw_arm(p, sh_f, (cxh + 8, top - 2), (cxh + 9, top - 6), look)
        p.part(lambda lp: _crate(lp, cxh + 8, 40))
    else:                                        # garde : caisse tenue devant
        draw_arm(p, sh_b, (cxh - 1, top + 6), (cxh + 1, 26), look)
        draw_arm(p, sh_f, (cxh + 9, top + 5), (cxh + 11, 26), look)
        p.part(lambda lp: _crate(lp, cxh + 1, 23))


def _crate(p, x, y):
    """Caisse en bois 10x8 en (x, y) (coin haut-gauche)."""
    W = CRATE_WOOD
    p.rrect(x, y, x + 9, y + 7, W, r=1)
    p.plain(x + 1, y + 2, x + 8, y + 2, dark(W))
    p.plain(x + 1, y + 5, x + 8, y + 5, dark(W))
    p.px(x + 1, y + 1, light(W))

def enemy48(look):
    frames = []
    for pose in ENEMY_POSES:
        p = Pen(48, 48)
        cx, bob, lean = 24, 0, 0
        legs, arm_f, arm_b = "stand", "guard", "guard"
        expr, reach, smear = "focus", 0, False

        if look.get("leany"):                     # skateur : posture penchée
            lean = -2 if pose == "idle" else (-1 if pose in ("walk1", "walk3") else 1)
        if pose == "walk1":
            legs, arm_f, arm_b, bob = "step1", "walkB", "walkA", 1
        elif pose == "walk2":
            legs, arm_f, arm_b = "step2", "walkA", "walkB"
        elif pose == "walk3":
            legs, arm_f, arm_b, bob = "step3", "walkA", "walkB", 1
        elif pose == "atk_windup":
            legs, lean, arm_f, expr = "wide", -2, "windup", "angry"
        elif pose == "atk_impact":
            legs, lean, reach, smear, expr = "lunge", 3, 13, True, "effort"
        elif pose == "hurt":
            legs, lean, arm_f, arm_b, expr = "passk", -3, "up", "up", "hurt"
        elif pose == "down":
            pass

        top = 14 + bob
        cxh = cx + lean

        if pose == "down":
            skin = look["skin"]
            col = skin if look.get("skin_top") else look["torso"]
            p.rrect(15, 39, 34, 46, col, r=2)
            p.limb([(33, 43), (39, 42), (44, 41)], 5, look["pants"])
            p.rrect(43, 38, 47, 43, look["boots"], r=1)
            p.limb([(15, 42), (9, 40), (5, 38)], 4, col)
            p.rrect(3, 36, 7, 40, skin, r=1)
            if look.get("scooter"):              # trottinette tombée à côté
                p.plain(8, 46, 20, 47, (90, 90, 100))
                p.rrect(6, 44, 9, 47, (40, 40, 48), r=1)
                p.rrect(19, 44, 22, 47, (40, 40, 48), r=1)
                p.plain(8, 43, 22, 44, (90, 90, 100))
            if look.get("crate"):                 # caisse tombée
                p.rrect(36, 40, 46, 46, (150, 110, 70), r=1)
                p.plain(36, 43, 46, 43, dark((150, 110, 70)))
            p.part(lambda lp: _head_lying(lp, look))
            p.finish()
            frames.append(p.im)
            continue

        if look.get("scooter"):                  # gamin : à terre ? non — sur sa trottinette
            _gamin_scooter(p, pose, look, cxh, top, bob)
            p.part(lambda lp: draw_face(lp, cxh, top - 11, look,
                                       {"idle": "focus", "atk_windup": "angry",
                                        "atk_impact": "effort", "hurt": "hurt"}.get(pose, "focus")))
            p.finish()
            frames.append(p.im)
            continue

        front, back = LEGS[legs]
        draw_leg(p, *back, look=look)
        draw_leg(p, *front, look=look)

        tw = 20 if look.get("big") else 14
        draw_torso(p, cxh, top, 30, tw, look)

        sh_f = (cxh + 5, top + 2)
        sh_b = (cxh - 5, top + 2)
        if look.get("crate") and pose != "down":
            _vendeur_crate(p, pose, look, cxh, top, bob)
        elif reach:
            draw_arm(p, sh_b, (cxh - 8, top + 6), (cxh - 9, top + 10), look)
            if look.get("weapon"):                  # batte / caisse
                def _w(lp):
                    draw_arm(lp, sh_f, (cxh + 4 + reach // 2, top + 3),
                             (cxh + 4 + reach, top + 3), look, fist=False)
                    lp.limb([(cxh + 4 + reach, top + 3), (cxh + 9 + reach, top)],
                            3, dark(look.get("emblem", look["torso"])))
                p.part(_w)
            else:
                p.part(lambda lp: draw_arm(
                    lp, sh_f, (cxh + 5 + reach // 2, top + 3),
                    (cxh + 5 + reach, top + 3), look))
            if smear:
                p.smear(cxh + 14, top - 3, cxh + 17, top + 9)
        else:
            f, b = ARMS[arm_f][0], ARMS[arm_b][1]
            draw_arm(p, (sh_b[0], b[0][1] + bob), (b[1][0] + lean, b[1][1] + bob),
                     (b[2][0] + lean, b[2][1] + bob), look)
            if pose == "atk_windup" and look.get("thrower"):
                def _t(lp):                          # boule de papier levée
                    draw_arm(lp, (sh_f[0], f[0][1] + bob),
                             (f[1][0] + lean, f[1][1] + bob),
                             (f[2][0] + lean, f[2][1] + bob), look, fist=False)
                    hx, hy = f[2][0] + lean, f[2][1] + bob
                    lp.rrect(hx - 2, hy - 2, hx + 2, hy + 2, WHITE, r=1)
                    lp.px(hx - 1, hy - 1, (200, 200, 210))
                p.part(_t)
            else:
                p.part(lambda lp: draw_arm(
                    lp, (sh_f[0], f[0][1] + bob), (f[1][0] + lean, f[1][1] + bob),
                    (f[2][0] + lean, f[2][1] + bob), look))

        p.part(lambda lp: draw_face(lp, cxh, top - 11, look, expr))
        p.finish()
        frames.append(p.im)
    return frames


# ============================================================ boss 64x64
BOSS_POSES = ["idle", "walk1", "hurt", "attack", "special", "walk2"]

B_LEGS = {
    "stand": (((36, 40), (36, 49), (36, 57)), ((28, 40), (28, 49), (28, 57))),
    "step1": (((36, 40), (39, 47), (41, 57)), ((28, 40), (25, 47), (23, 57))),
    "step2": (((35, 40), (36, 49), (37, 57)), ((29, 40), (27, 47), (26, 57))),
    "wide":  (((37, 40), (39, 49), (40, 57)), ((27, 40), (25, 49), (24, 57))),
}

def boss64(look):
    frames = []
    for pose in BOSS_POSES:
        p = Pen(64, 64)
        cx, bob, lean = 32, 0, 0
        legs = "stand"
        expr = "angry"
        top = 20 + bob

        if pose == "walk1":
            legs, bob = "step1", 1
        elif pose == "walk2":
            legs = "step2"
        elif pose == "hurt":
            lean, legs, expr = -4, "wide", "hurt"
        elif pose == "attack":
            lean, legs, expr = 4, "wide", "effort"
        elif pose == "special":
            lean, legs, expr = 2, "wide", "shout"
        top = 20 + bob
        cxh = cx + lean

        front, back = B_LEGS[legs]
        for hip, knee, ank in (back, front):
            p.limb([hip, knee], 7, look["pants"])
            p.limb([knee, ank], 6, look["pants"])
            p.rrect(ank[0] - 4, ank[1], ank[0] + 4, ank[1] + 5, look["boots"], r=1)
            p.plain(ank[0] - 4, ank[1] + 5, ank[0] + 4, ank[1] + 5, dark(look["boots"]))

        draw_torso(p, cxh, top, 40, 21, look)

        sh_f = (cxh + 9, top + 3)
        sh_b = (cxh - 9, top + 3)
        if pose == "attack":
            draw_arm(p, sh_b, (cxh - 13, top + 9), (cxh - 12, top + 14), look)
            if look.get("weapon"):
                def _w(lp):
                    draw_arm(lp, sh_f, (cxh + 14, top + 4), (cxh + 19, top + 4), look, fist=False)
                    if look.get("oar"):              # rame : manche + pale
                        lp.limb([(cxh + 17, top + 4), (cxh + 26, top + 2)], 3, (120, 80, 40))
                        lp.rrect(cxh + 24, top - 4, cxh + 27, top + 6, (150, 100, 50), r=1)
                    else:                            # broche : pique + viande en rotation
                        lp.limb([(cxh + 19, top + 4), (cxh + 19, top - 10)], 2, (150, 100, 50))
                        lp.rrect(cxh + 16, top - 10, cxh + 22, top + 2, (170, 100, 60), r=1)
                        lp.plain(cxh + 17, top - 7, cxh + 21, top - 6, (140, 60, 40))
                        lp.plain(cxh + 17, top - 3, cxh + 21, top - 2, (140, 60, 40))
                        lp.px(cxh + 18, top - 8, (220, 160, 90))
                        lp.px(cxh + 19, top, (220, 160, 90))
                p.part(_w)
            else:
                p.part(lambda lp: draw_arm(
                    lp, sh_f, (cxh + 14, top + 4), (cxh + 19, top + 4), look))
            p.smear(cxh + 21, top - 2, cxh + 26, top + 10)
        elif pose == "special":
            for s in (-1, 1):
                draw_arm(p, (cxh + s * 9, top + 3), (cxh + s * 16, top + 2),
                         (cxh + s * 22, top + 2), look)
            p.smear(4, top, 9, top + 10)
            p.smear(54, top, 59, top + 10)
            for ex, ey in ((cxh - 15, top - 5), (cxh + 15, top - 5),
                           (cxh - 16, 44), (cxh + 16, 44)):
                p.plain(ex, ey, ex + 1, ey + 1, WHITE)      # éclat radial
        elif pose == "hurt":
            draw_arm(p, sh_b, (cxh - 13, top - 4), (cxh - 12, top - 8), look)
            draw_arm(p, sh_f, (cxh + 13, top - 4), (cxh + 12, top - 8), look)
        else:
            draw_arm(p, sh_b, (cxh - 13, top + 6), (cxh - 12, top + 12), look)
            p.part(lambda lp: draw_arm(
                lp, sh_f, (cxh + 13, top + 6), (cxh + 12, top + 12), look))

        p.rect(cxh - 2, top - 4, cxh + 2, top - 1, look["skin"])   # cou
        if look.get("whistle"):                  # sifflet de la Marchande
            p.px(cxh - 1, top, dark((240, 230, 180)))
            p.px(cxh - 1, top + 1, dark((240, 230, 180)))
            p.px(cxh, top + 2, (240, 200, 60))
            p.px(cxh, top + 3, (200, 160, 40))
        p.part(lambda lp: draw_face(lp, cxh, top - 14, look, expr))
        p.finish()
        frames.append(p.im)
    return frames


# ============================================================ petits objets
def burger16():
    p = Pen(16, 16)
    bun = (225, 160, 80)
    p.rrect(2, 2, 13, 6, bun, r=2)                       # pain haut
    p.dither(3, 2, 12, 5, light(bun), step=2)
    for sx in (4, 7, 10):                               # sésame
        p.px(sx, 3, (240, 210, 140))
    p.plain(3, 7, 12, 7, (240, 200, 60))                 # fromage
    p.px(4, 8, (240, 200, 60)); p.px(11, 8, (240, 200, 60))
    p.rrect(2, 8, 13, 10, (150, 80, 50), r=1)            # steak
    p.plain(3, 11, 12, 11, (110, 190, 90))               # salade
    p.px(5, 12, (110, 190, 90)); p.px(9, 12, (110, 190, 90))
    p.rrect(2, 12, 13, 14, bun, r=1)                     # pain bas
    p.plain(3, 14, 12, 14, dark(bun))
    p.finish()
    return p.im


def shadow32():
    p = Pen(32, 8)
    for x in range(4, 28):
        for y in range(1, 7):
            dx, dy = x - 16, y - 4
            if (dx * dx) / 144 + (dy * dy) / 9 <= 1:
                p.px(x, y, (35, 30, 40))
    for x in range(4, 28, 2):                            # bord adouci
        for y in (1, 6):
            dx, dy = x - 16, y - 4
            if (dx * dx) / 144 + (dy * dy) / 9 <= 1.6:
                p.px(x, y, (35, 30, 40))
    return p.im


def impact16x3():
    import math
    frames = []
    for i in range(3):
        p = Pen(16, 16)
        r = 3 + i * 2
        for a in range(0, 360, 45 if i < 2 else 22):
            x = 8 + int((r + 1) * math.cos(math.radians(a)))
            y = 8 + int((r + 1) * math.sin(math.radians(a)))
            p.px(x, y, WHITE)
            p.px(8 + int(r * math.cos(math.radians(a)) * 0.5),
                 8 + int(r * math.sin(math.radians(a)) * 0.5),
                 (255, 230, 120))
        if i == 2:
            p.rrect(6, 6, 9, 9, WHITE, r=1)
            p.px(7, 7, (255, 230, 120))
        p.finish()
        frames.append(p.im)
    return frames


def heart8():
    p = Pen(8, 8)
    rows = [".OO..OO.",
            "ORLOOLRO",
            "ORRRRRRO",
            "ORRRRRRO",
            ".ORRRRO.",
            "..ORRO..",
            "...OO..."]
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c == "O":
                p.px(x, y, GLOBAL_OUTLINE)
            elif c == "R":
                p.px(x, y, (210, 40, 50))
            elif c == "L":
                p.px(x, y, (255, 120, 120))
    return p.im


def hpbar8(gold=False):
    p = Pen(8, 8)
    fill = (240, 180, 40) if gold else (210, 40, 50)
    p.rrect(0, 1, 7, 6, fill, r=1)
    p.plain(1, 2, 6, 2, light(fill, 40))
    p.plain(1, 5, 6, 5, dark(fill, 40))
    p.px(6, 2, dark(fill, 60))
    return p.im


def paper16():
    p = Pen(16, 16)
    p.rrect(2, 2, 13, 13, (235, 235, 240), r=1)
    p.plain(2, 2, 12, 2, (250, 250, 252))               # bord plié
    p.plain(12, 2, 13, 4, (200, 200, 210))               # coin replié
    for y in (5, 8, 11):                                # lignes
        p.plain(4, y, 11, y, (170, 175, 190))
    p.plain(2, 13, 13, 13, (190, 190, 200))
    p.finish()
    return p.im


def tray16():
    p = Pen(16, 16)
    tray_col = (150, 160, 175)
    p.rrect(1, 3, 14, 13, tray_col, r=1)
    p.plain(2, 3, 13, 4, light(tray_col, 30))
    p.rrect(3, 6, 7, 8, dark(tray_col, 30), r=1)        # compartiment
    p.rrect(9, 6, 13, 11, dark(tray_col, 30), r=1)
    p.rrect(3, 10, 7, 12, dark(tray_col, 30), r=1)
    p.px(5, 7, light(tray_col, 60))
    p.finish()
    return p.im


# ============================================================ sources IA
# Pipeline validé : une génération IA par pose, convertie en art 48x48
# (pieds sur la ligne 47, palette partagée de 15 couleurs), embarquée en
# base64. Le script reste autonome et textuel ; finalize() applique les
# mêmes contrôles (<= 15 couleurs, index 0 transparent).
AI_FRAMES = {
    "hero2": [
        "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"
        "AElFTkSuQmCC",
        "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"
        "dXgFJAAAAABJRU5ErkJggg==",
        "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"
        "RU5ErkJggg==",
        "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"
        "Qgue/wFrMLPCf1TdWQAAAABJRU5ErkJggg==",
        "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"
        "RU5ErkJggg==",
        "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"
        "WnQAAAAASUVORK5CYII=",
        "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"
        "vULApRIAAAAASUVORK5CYII=",
        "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"
        "TkSuQmCC",
        "iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAYAAABXAvmHAAAEsklEQVR42u2WX2hbZRiHn9MN53osJQdcw0gLbTE2TZGRdYQx"
        "u6Fz0HTQMubGbKeM0d0MRBC80DFGL+zFNtnmhaINY2xLqsFSW1kjlkzoH3A0q0XSJB6JwaaWdIWE2p2wCu7zIjvHpN3EiFAv"
        "znOVnO+c872/9/2973fAxMTExMTExMTExMTExMTExMTExMTExKREpFIf0DRNDN3qJzIURLJX0dp2jJZde6WNErC5lJuX1AnR"
        "e/EdAoPDrKbhwVcZhLq4oRUoScClnkvcDN1hixW2WOG404Nkr9pQAWX/9MbxqTFxM3QHgNU0nNhUwdlDNQh1kTM9p4WmaeJ/"
        "XYFUUuVBLkNlncJqGq79sYInPMfZQzXEwnNMR+/+qwA0TRPT0bukkirVtfaS+0kqpQJv9p5iIZTi6XKFq688h2JTcDTXADD4"
        "0AlAda2dhsoynrW/KD0pYFmWpfGpMfH1yGd0V/5urCXCCe61d9F5tFsqWYCeCZ3HZULTNLHnuIuFUIrKOoXPW91k5jPciaUB"
        "8BxoxGK1GIHoYgDiyw9JJVUAIkNBRnKRvPB9LVhtFaTnVwDIprPEXZ4nVmN8akwUXpcKF9ZaRs/o2v8nT3VyYlMFbocVxaYA"
        "YLFa1gUSHI2iNTQykougJTWOON1G4DoX5e3UN9eTCCeob64vesf8njeKRIxPjYnVK+eKqrRZX3A17iT36/dc7vcj1EUkexWB"
        "wWGOON2cPVSDbWGFRDjBWCzNNydajY2stgruv3CYZ34YID2/QjadxWK1GNYCkEfL+CQNI7WRdRbQq3evvQuGfVhtO8ims/nn"
        "J6/jD3hFda2dVFLFNnmdREFSjQro2W/ZtVfyB7xiNjYNQN8H16isU/i4Ke/34GgUz4FGHM01pOdX8N+YBDAqkZnPUN9cb1TA"
        "0Zxv8JM/FgeuW1CulVkIpfICfstJ/oBXRIaCvCxlAIrepVvztlDo9Q1IS+qEGJ2J/2Uhf8ArAGZj0zgdrqINZ2PTCHWRV6sx"
        "Mjv55YyRPV2EvmGhDfqmsutss5a28iaaOjwAdBx8Db3JU0mVbcM+w6ZfpKDXNyABvNd1WMjxaHEF1o4y/SUA24Z9RRkJjkYB"
        "ePvdVkOQvlFhT+z2jaAlNeRaef1EenT96vNNRdf1JtZj2jbsA2DLWz00VJZxf+SaEYNUGHzn0W5jvN2aCdFW3mTMed0OwdEo"
        "boeVe+1dzMamKR/+FrfDWuRnAK2hETke5cpPvxh2WRu4zuC+FhLhBIpNwWK1rBOqW6epw8Puhe+w2iqIhecY2FqF5A94RWHg"
        "Ql2kqcPD+f4L68Zc31QWyV6F0+EypkBhldaeAf6AV5zvv4CW1Fj+Oe/ryjrF+L19fzVaUgPgiNONHI/S+foerLaKx1otFp4z"
        "BHqXn+L9cx9Jmwvnvj/gFRE1aGRpNQ195VnkG5Pk2l/izKfXkWW5aDb/3cmpi9SbcyQX4eCO/QDcmgkZwi57P6TzaLfkD3hF"
        "31AQ+cakUVUAxaYwsLWK8kfVV2wKTle+Z6QzPaeF/klcOIEAWtuO4WrcmR+FawL/L1hSJ0R8+eG6JBSeSa7GnUV768NGb3Zp"
        "SZ0Ql/v9RUFv5Pd9qfwJjklePcOa9X4AAAAASUVORK5CYII=",
    ],
    "hero1": [
        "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"
        "qwAAAABJRU5ErkJggg==",
        "iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAYAAABXAvmHAAAIr0lEQVR4nMWZX0yU2RnGf4dhQJns"
        "4AhdxC6wS4MYUOjAhBUBGQoTujemwU1T4zZZtyFG017Ysupmm6oXNtWaeGFiQ8iubrOuN5U0e2MM"
        "GoYKCyGjE1BYwIgFUukQYWRa/jOcXgzncwYGmT9on4TwzTfnfN/7nvO873veZwQbACH0UsoFkZ9X"
        "LL1j/1xznO7td+kZ2cSiu1l8nGySX43/FykXRFTvjmYyrDbesjj7yvEJ5izaXDq6utujfjdATDST"
        "hdBLgJUrn2DOeuU887M+rDarzM8rlkLo5TFbkYzUhqgcAJByQaykzbTzccBn5VCCOUv77l1nlzZ/"
        "5fhwEBvxzDXgiN20ikb/eDgCsZtA/V+Gzm9OpNhwB3pcz+kBclOSAUjenc0+pskozQVgqLUHgDaX"
        "DlNKvDYnUkQcSLGmCilnhikrS+P5w37t/r7daWSU5nLqzNccrTJz+UItg3cddLb30+bxOVJjiCOr"
        "rv7/G8SL7mbhnX0i7E12kbw7W7t/vNpMjSGOo1VmjlebAcistJD1m4P0kkCNIY5Lt50ARBO8CmFT"
        "yD9tjk7qWHjxjN6BRRZmNvPDzTM0Ts1TY4jjeLWZzEqLNq8wMYYLnx/EDWRMzRPrMMgSo+RKlA6E"
        "tQMqbXqdDXJ4yMWERw/AuGsUz5ygx/Wc7y//nc72/qDzCxNjKEz0vVLODPOL3x/SnvlGHABWVU79"
        "lu0kpaQiNqezxZiGrTyfomIfpQbvOlbNH7zr4JubfXhnn4jKE9ejrsRhOaDbUorX2SBTf/YV+i3b"
        "2Wpc0HZhq3GB/8RkcNyxSOPUPJmVFjrb+7n47Xfcn1zSntE4NU/3QwePLx6RQMAOCKGXVptVHrMV"
        "yVB3JmTvFfetNqvs6hzGMycwxkv0W7ZrY5QzAKUWSUN1NpduO7nR+Zz8onQA7t0b4Y+f7ePk6asi"
        "2PNDtSdiB/LziuWjgTEAklJSg46d8OjZGd/Hvt1p9JKgpdm+uZ3kps3S1d0u3s4olTk7fDnE3mQX"
        "6h3lVSXkMM1f7jhDoldYWUgIvSxJ8TI8JPHMCSY8erYaF4KOHYv/EdPOHlq9P2ZnPFgWZ+kDekY2"
        "YbVZZUN1Nm5LAc0tHbTcaZNHq8xasasxxJFRmsvJ01fXtSnkGFCrcaWpU1sVOTMcQJtQ8NbSEA3V"
        "2WRWWihMjKHGEMcP0t8H4J3up7zT/VRzIhSEnYWE0MsXnpFXjtlqXGDhxTMActNmUYVOzgyTnpES"
        "UB8AUhO9vvNSBAi7kEm5IPwzhJwZZoL0oFRyxG5ibFLH6OQivYZckgzQM6Jn8K6DzEqLdsQYndQx"
        "MbcT8D1WHTtCQVhRrwJZCL2MiU8P/G5zoBP+6dUfKsCTd2fTO7CoxdGER89bS0McLPIdAuvvjeOd"
        "fbKufRvmQDAnVmLcNRp0rLqflJLKhEfPors5ZLvCioHyqhIt1QWDnBlm3DW6KrAnPHrGXaMY4wNr"
        "07hrNMD4saFW8dVPZFiHvIh2wJSYKT1z4dUcY7zEPTko8vOK5fCQCzXfGC9Jz0ihq7tdi61wClrY"
        "hWzXtlT5/YuEV45VBW7Coyc3zdedqZOre3JQUySOVpm1tPzGKvGubanyXzObWWsHFI/BF8Cq2vYO"
        "LPLhjvlVFTaSVfdHyGlUBe+jf48KU2JmUI4mpaSSmuglNdG73C6+NN4fAWn4TelCK/WfYDRSmSU1"
        "0avdU3xXQRopVdZCyFlIZR5TSjy/PPpTjpQlUVaWpmWWpblhLQs9GhjT/jxzgiNlSfzuE5+08qcz"
        "H22U7UAYFPqg9D3sTXZy8FXIjNJcMpbv++NW61PtOmdZjago3wOAKbFFnjx9VVhtVqlOoNFiQ2SV"
        "ivI9WqtYt38v9yeXaG7poMYQh9tSAPjayVO/LefUmRF598IhYgvaNoRKUTmgVrYwMUbrukyOBzRP"
        "zQNoxivU7d8LgM5cKx5fPCKz6uqjeT0QYgxYbVZ58vRVkZ9XLP3P7Ar+LaPbUsBQaw9DrT00t3Ss"
        "GlNRvofzZw/LrLp6cf2ANWpZJayjhCklXlPWVDOiqKNw7dwX2vVKJ8C3WxXlezhmK5KHbtrF+bOH"
        "X68qIYRe2pvswmqzyhw/idDkeKBRSBm2Hu5PLgXs1kZg3beq9Ol2zWn3Ksr3rOI3+JzqJYFeXtaI"
        "odYerp37QtuJ5pYOTI4H2kKouHhtDmjGLQuxihb+1FBB3Dg1j9s1h73JLvydUPMeX75BjSGOzEqL"
        "1jpGi3UdaLnTxsfJplU8VUGsaNHc0qHFh+J1m0tHm0tHLwmUGBMoKs7W2knVcQUTvzbUAYDPT/2c"
        "ljttAJQYfSvrTyGT44F23dXdLm61PsXeZBdd3e2iq7td5DAdYDyg0az2dnAZMlSsWwcG/vwJOz79"
        "MkBtLgI6L9/Q5HKAb2728WhgXAt61ZT4DA3sb+9PLgXE1Gt1IKuuXuTnFcsSoy8GAhSF9n4OrVDY"
        "FK40dWpHBndesSxp79fmmhwPGB5yAWg7GylColBJincVBdyWAho8vutjtqKgembLnTa8zgZNyfPH"
        "C8+Ipo9Gg4h/4Ghu6cDe5CtEV5o6xZWmTrHybKM+e2efCH+ZpHFqHikXRGalha9rSoimmK1LoesH"
        "rHKlRnPx2+84efqq6LTXy/crfh3yy5QeVGOI45bNKnXmWp/DN+0Rt5TrOnDopi8gFX2Uvg9w4tyN"
        "V3ZU588eljpzrbDarPJ49cufoTIrLVywFNBc+p4cau2hlwTsTfaImp11Hdi1LVWq7AO+7e/qbhde"
        "Z8PLFVwD/r2BMlzl/cJKC4X79zK4XE8uMS39A3/DHPisJHvN79ZbMbWqAB/+tZuS5R/3ALjt1GoK"
        "vKwLOUxjX9/u0HH9gFV6nQ0BfyrovM6GqLNItAipoVlZ7msMcXD2sMz/4A88vnhE7vj0y3XVhZVq"
        "2+ULtQHf/8p2gmvP3RuvC6ljdDD8bSCOS5ZYPmpsi1oeiRT/A9rGTZ0yc1MLAAAAAElFTkSuQmCC",
        "iVBORw0KGgoAAAANSUhEUgAAADAAAAAwCAYAAABXAvmHAAAKFUlEQVR4nL1af0yT6R3/PJRaAS1U"
        "GhAnVLkgCAJX1zRyrVKmjZ5L3AWWZZsycQkxmFwyDBG2WwIuMSIz8w8XL84s6gZZctm53CUbu1RH"
        "OemVa3o2wOGsRLiWaa8MKNSzUNry7I/X56W/aGlh903e0Pd5v+/zfD/fX8/3+b4QbBARIqSU+ggA"
        "5MjUNMf7LCb/84U0vEyRwe/qIw1SCb0z7SJJrZvMSxGTECEFAEGWGiWiJ1D4F9f8rmVHCYaGjUmD"
        "SE30hdWIUh8pET2hCv8itNWVMLg98FjGVuXXVldyP/qHINFq6B2dngRbca20bguwRfdtz6Phmk+X"
        "F0ElTgcAGNwe/reufyhiHsuOEgyPmAFwyljr+htmAQAwp24OcR+PZQy6oOe6IL5wEoATfN/2PPrl"
        "1441r7mhAIDowjEadU6jLFcKADhUno9PRyYx6pwGAFTk7EpqvZSk3kqQRp3TUPgX0XREjkPl+fx4"
        "fdMxlOVKkSXOhyRXxPMmQusCQIiQVh9RwaS/ScOfKfyLvLCns7fgj7ouXO9qRPNROaTlxZCpy1BT"
        "fQDPF9LQdr4aep2eAIn5/7oAsODV6/REqTkbseh7bT+CSpyOQ+X52PvuO/x44WEF3lbv5u/dXoLW"
        "9ttEo9VEKGFNciT10mvhA5Zb9PCFHgDA9Ig1hOdvLSdChF6Nrn78GTp/1w/X/HhSaTRhC7BNq7Ki"
        "iua9cxdDJjsePpyM8N1LnR/AZLRGnSOYdg5PoECWi4DlVsLCA0lkoeojKuh1eiLJFVHHvB8AsOy1"
        "43T2FpiD+O7OfAME5ftgK3wxvwyJ+REAbn8YGjaR8QcV344LscAdMtnh9hKQtAJsE/sQXPuwdMnc"
        "yGS0QllVHOFKVz/+DG0d3fA/uoHU/ecSDuCEATAf1Wg1dMhkx8sUGbYu2/AyRYZtYl8E/w/3LEEl"
        "ToeyqhgmoxW6/iGky4sgU5cBAO/731oxFw7A7SXIzs2Lyjvj5HZTklaAsvxFXCgS4bLByscK03Yy"
        "gbsuACmiAiwZ2yDVXOYB5GUGeB7HvAB5mQE45gXwzb2A28stUb9lFgDwkU8CAKhUFmCXZQh3Z75J"
        "ynUSBkCIkAqy1PC7+khlRRV1zAv4Z+EAgscc8wIcfzWKj3wSuL0E9Vtm8Y8MzoWmbAMkVVJD/a6+"
        "pAEklEb9rj6SI1NTJiC7gin8npEwawcOHswPGZNkFlK/q4+w1JwMxQVAiJASIqSf9/2ey/2v3QNY"
        "0TYjx7wgZMwxL0DpnlSky4tQuofL2OnyIv75nHuS31eSBREXgCBLDUp95OgPrkQIF/53xunggzcc"
        "HCOPZQy+uRcAgIpyBSj1EXY1SCU0YLlFx66epfu259G1gIrpe8zv1QqKhw8n+YCNJtyM04Flrx0p"
        "ogI+8zAgx1+N4it5JR4/9eP4q1EAQHfgTWwT+5CXGcDwiBlluVJ8+bVjY/cBluIkmYVUmLUDQGhw"
        "BmcZRsFplYEt3ZMKl9PLgzGnbsYTb0nE3pHjfYb6pmMAgD+//0/UNx1Da/vtmDLGdaHwKjFY+0x4"
        "klYAABCLVlgZ0LzMAB4/9fPptTvwJv49lx7BN+sW4peqYtRmbEJtxqaQYjAWxayFXufnEADhWYak"
        "FYAu2JGdm4dZtxDbsKLVaEG+ddkGNwjogh2zKIi6LisCbW4PNFoNZWeFaBTTAoQIadd7P4HbS0KC"
        "kwkmFlHQBTsAToPbxD7MuoWxpgRzRQCgC3Y+8Nk8rORg5HJ6Y84X1wJVx7ro3iwPpkRv8MJtXbYB"
        "WHEhzu85zYeDCN/kfHMvsDdrAc8X0vg5xCKKOfckDO5svnPBaGjYmHwMBCy36NmD2Rjq/Q0M75bh"
        "0i92Qa3gPKrtfHVUn2cggolZjQET5OyCa36ctJ2vxrLXzivrD+YMNJu5Et3g9uAxQsFEo7hZ6Olv"
        "fx5RBh++0MOdCTILKbOCWERD3CNaeQEAvrkXKJDlYnjEHFIDJVvUxbRARbkCJqMV4w/MIeNvq3dD"
        "kllIv5O2wI+xOJlxOuCbewG7zclfs24hZpwO/Nf+OYAVt2C7PBOeECG9cvEMbZBK6NjVs+vfyNiZ"
        "txQeNB+V8+P3Xi2hraMb1UdU/JjL6YXd5oQwawcf8AB4FwG401wpPHj/vgVM4PVUokCcIOZPSVoN"
        "vfaJJSpPKThfVeUGoMqVQqYuArBS7/QOTPB8MvVu1FQfgEw9iF9d/pQuGduQuv/cukDEzUINUgm9"
        "o9MTfdiz4I4EJxzX51mNbAOjqM3YBBeAlhNvAQAE8kZy5eIZ2tbRnTSIuDvxnWkXYT4JAD11Gnrl"
        "4hm6qaqT54kmvMT8CH39g+gdmEDvwARk6jK4FPsBcIf6muoDOKdV0tb226Sz41Qysq8NAANR1HKT"
        "AMCpewa0tt8me7M8KIVn1Xdciv2wDYzy/SLbwCj6+gdDeGTqMkgyC2lr+21y5eKZ/085HU7+RzcA"
        "ANLyYgBYNVf39Q/iMdJ5vnArsbZK2/lqaLQaWpuxKakzQUIACBFSgbyR91Um/Gq+73J6eSv1Dkzw"
        "FujrH8S9V0sAOMu4nF4UtdwkwVltwwE0SCWUUh8RbH6D9tRpaKMYaBRzAdzXP8hrlAnYOzABu80Z"
        "YaG+/kHsHJ7gq04A+GldCQCg/75h4wE0SCVUo9XQO9MukiqpoX/6fj6UVcX8xWqXe6+WQnx8esQK"
        "1/w4mR6xohQeuJxetHV0Y+fwREiTSyVO51Pthltg7OpZemfaRfQ6PUmV1NC736NQVhWH8CiruBp+"
        "5zCXbS5c+gt6ByYgLS8GIUJa33QMBqeAP3UFU+FhBX7865P8fayksBrF3AeKWm7yHYNowjMyGa0w"
        "uD1wOQUR1WNr++3gW8oED6ZGMaAHcL2rETfkpo0DcE6rpM1H5XxvczXB//p0E6ZsJgKsnOD67xtC"
        "um+ns7fgrnMaQDHGH5hDQPynYjcqx7x8dyL4PSD2R4+YLiRTl0Xt7ZuMVlz7xILT/yK4oTORKdsA"
        "aZBKKCFCqtfpiV6nJ8GLUuoj6fIiUOojXWPeiLY7y2ICeSNpOiKHRquh57RKyroVsWSM+bCnTkPD"
        "NW8yWvGzv08isPiMMJ5T9wxrag+y42FlRRW9UCQK8X/WqQ4vsZkCVpszpgWiacvg9iCw+Iz01Gko"
        "IUJ68kN9XC0x0uv0pKdOQ4eGjaRrzBtSpreceAudHadwTqukGq2GNkgltLtWhXhlRtyFWRwwMhmt"
        "aDb7wdwm0bY4OySpro/imiI16neDL+aX8d3MFIw/MMNktOLkh6sf6mMGcbStXVlVjGuwwrBHyQXd"
        "fUvClWRRy02yb3seBaJnNSb8pc4PYn53BuIA6K5VoWvMC9XrLBTsTipxOprN/qQPJqOvM1Kw9pnG"
        "AeCywYqpjDJM2QaSD2ImWI5MTfMyAwhMfRXyXFpeHJIu10os8JuOyEP+lyL4yz2bM56b/g8nLzrR"
        "Lvn4dgAAAABJRU5ErkJggg==",
        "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"
        "AAAAAElFTkSuQmCC",
        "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"
        "gg==",
        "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"
        "/wt0C4kNh6+bdQAAAABJRU5ErkJggg==",
        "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"
        "sIIyQgAAAABJRU5ErkJggg==",
    ],
}


def sheet_ai_mixed(name, proc_frames, path, frame_h=64):
    """Feuille mixte : frames IA disponibles, repli procédural pour les autres."""
    ai = AI_FRAMES.get(name, [])
    frames = []
    for i, f in enumerate(proc_frames):
        if i < len(ai):
            im = Image.open(io.BytesIO(base64.b64decode(ai[i]))).convert("RGBA")
            assert im.size == (48, 48), f"{name}: frame {im.size} != 48x48"
            frames.append(im)
        else:
            frames.append(f)
    sheet(pad64(frames), path, frame_h)


def sheet_ai(name, path, frame_h=64):
    """Feuille verticale construite depuis les frames IA embarquées."""
    frames = []
    for b in AI_FRAMES[name]:
        im = Image.open(io.BytesIO(base64.b64decode(b))).convert("RGBA")
        assert im.size == (48, 48), f"{name}: frame {im.size} != 48x48"
        frames.append(im)
    sheet(pad64(frames), path, frame_h)


# ============================================================ looks
if __name__ == "__main__":
    os.makedirs(OUTDIR, exist_ok=True)

    # Newa : veste marine à dinosaure (motif vert/rouge), tee-shirt vert,
    #         short beige, pieds nus, bonnet rouge (hero1, ref. planche 30373)
    newa = dict(hair=(139, 90, 43), skin=(244, 205, 168), torso=(30, 42, 74),
                pants=(224, 208, 164), boots=(244, 205, 168), emblem=(72, 176, 82),
                dino=True, hem=True, shorts=True, barefoot=True,
                hood_down=True, shirt=(45, 90, 60))
    # Oize : torse nu, short camo, gants de boxe blancs à bande noire (hero2, ref. 30374)
    oize = dict(hair=(55, 38, 28), skin=(245, 195, 155), torso=(245, 195, 155),
                pants=(70, 115, 65), boots=(245, 195, 155), skin_top=True,
                spiky=True, big=True, camo=True, barefoot=True,
                glove=(240, 238, 230), glove_pad=(40, 40, 45))

    if "hero1" in AI_FRAMES:                       # Newa : 12 poses IA + repli
        sheet_ai_mixed("hero1", hero48(newa), f"{OUTDIR}/hero1.bmp", 64)
    else:
        sheet(pad64(hero48(newa)), f"{OUTDIR}/hero1.bmp", 64)
    if "hero2" in AI_FRAMES:
        sheet_ai("hero2", f"{OUTDIR}/hero2.bmp", 64)
    else:
        sheet(pad64(hero48(oize)), f"{OUTDIR}/hero2.bmp", 64)

    # Ennemis : gamin trottinette / vendeur (caisse) / skateur / rugbyman
    gamin = dict(hair=(60, 45, 35), skin=(240, 200, 160), torso=(230, 120, 60),
                 pants=(70, 90, 160), boots=(240, 240, 240), hood=True, scooter=True)
    vendeur = dict(hair=(120, 90, 60), skin=(220, 170, 130), torso=(160, 120, 90),
                   pants=(80, 70, 65), boots=(60, 50, 45), vest=True, big=True,
                   mustache=True, apron=(205, 200, 185), crate=True)
    skateur = dict(hair=(40, 40, 45), skin=(230, 185, 145), torso=(150, 60, 130),
                   pants=(50, 50, 60), boots=(230, 80, 60), cap=(150, 60, 130),
                   thrower=True, leany=True)
    rugbyman = dict(hair=(200, 160, 60), skin=(200, 150, 110), torso=(120, 130, 140),
                    pants=(20, 20, 30), boots=(20, 20, 30), big=True, spiky=True,
                    stripes=True)

    for look, name in ((gamin, "enemy_fonceur"), (vendeur, "enemy_defenseur"),
                       (skateur, "enemy_lanceur"), (rugbyman, "enemy_costaud")):
        sheet(pad64(enemy48(look)), f"{OUTDIR}/{name}.bmp", 64)

    # Boss : Le Rameur / La Marchande / Le Kebabier
    rameur = dict(hair=(50, 40, 35), skin=(220, 170, 125), torso=(180, 130, 60),
                  pants=(60, 55, 50), boots=(40, 35, 30), weapon=True, oar=True,
                  beard=True, emblem=(150, 100, 50))
    marchande = dict(hair=(140, 100, 70), skin=(235, 190, 150), torso=(200, 80, 90),
                    pants=(90, 60, 70), boots=(60, 45, 40), bun=True, whistle=True,
                    apron=(240, 230, 180), apron_dots=(200, 80, 90),
                    emblem=(240, 230, 180))
    kebabier = dict(hair=(35, 30, 30), skin=(210, 160, 115), torso=(70, 70, 80),
                    pants=(50, 45, 40), boots=(50, 45, 40), weapon=True, toque=True,
                    mustache=True, apron=(230, 225, 215), emblem=(190, 70, 60))

    for look, name in ((rameur, "boss_delegue"), (marchande, "boss_cpe"),
                       (kebabier, "boss_chef")):
        sheet(boss64(look), f"{OUTDIR}/{name}.bmp", 64)

    sheet([burger16()], f"{OUTDIR}/burger.bmp", 16)
    sheet([shadow32()], f"{OUTDIR}/shadow.bmp", 8)
    sheet(impact16x3(), f"{OUTDIR}/impact.bmp", 16)
    sheet([heart8()], f"{OUTDIR}/heart.bmp", 8)
    sheet([hpbar8()], f"{OUTDIR}/hpbar.bmp", 8)
    sheet([hpbar8(gold=True)], f"{OUTDIR}/hpbar_gold.bmp", 8)
    sheet([paper16()], f"{OUTDIR}/paper.bmp", 16)
    sheet([tray16()], f"{OUTDIR}/tray.bmp", 16)
    print("sprites v4 OK")
