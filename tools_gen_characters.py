"""Générateur de sprites chunky pour Street of Porterie.
Produit des feuilles BMP verticales (frames empilées), index 0 = transparent.
"""
import os
from PIL import Image, ImageDraw

OUT = "/workspace/porterie/graphics"

# ---------------------------------------------------------------- helpers
def new_canvas(w, h):
    im = Image.new("P", (w, h))
    im.putpalette([255, 0, 255] + [0] * 45)  # index 0 = magenta transparent
    return im

def finalize(im, path):
    """Quantise en 16 couleurs, index 0 réservé transparent."""
    rgba = im.convert("RGB").convert("RGBA")
    px = rgba.load()
    for y in range(rgba.height):
        for x in range(rgba.width):
            if px[x, y] == (255, 0, 255, 255):
                px[x, y] = (255, 0, 255, 0)
    colors = []
    for c in rgba.getdata():
        if c[3] > 0 and c[:3] not in colors:
            colors.append(c[:3])
        if len(colors) >= 15:
            break
    assert len(colors) <= 15, f"too many colors: {len(colors)}"
    pal = [(255, 0, 255)] + colors
    while len(pal) < 16:
        pal.append((0, 0, 0))
    out = Image.new("P", rgba.size)
    out.putpalette([v for c in pal for v in c])
    po = out.load()
    for y in range(rgba.height):
        for x in range(rgba.width):
            r, g, b, a = rgba.getpixel((x, y))
            po[x, y] = 0 if a == 0 else pal.index((r, g, b))
    assert not any(po[x, y] == 0 for y in range(out.height) for x in range(out.width) if rgba.getpixel((x, y))[3] > 0), "index 0 used"
    out.save(path)

class Pen:
    """Dessin par rectangles dans une image RGBA temporaire."""
    def __init__(self, size):
        self.im = Image.new("RGBA", size, (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
    def rect(self, x0, y0, x1, y1, c):
        if c is None:
            return
        self.d.rectangle((x0, y0, x1, y1), fill=c)
    def px(self, x, y, c):
        self.rect(x, y, x, y, c)

# ---------------------------------------------------------------- humain 32x32
def humanoid32(pose, pal, props=None):
    """Rend un humain chunky 32x32. pal: dict, pose: str."""
    p = Pen((32, 32))
    R = p.rect
    hair, skin, shirt, pants, boots = pal["hair"], pal["skin"], pal["shirt"], pal["pants"], pal["boots"]
    dark = tuple(max(c - 60, 0) for c in shirt[:3]) + (255,)
    props = props or {}

    # jambes / bottes
    if pose in ("walk1", "walk2"):
        s = 1 if pose == "walk1" else -1
        R(11 + s, 24, 14 + s, 30, pants); R(17 - s, 24, 20 - s, 30, pants)
        R(9 + s, 30, 15 + s, 31, boots); R(16 - s, 30, 22 - s, 31, boots)
    elif pose == "kick":
        R(12, 24, 15, 31, pants)
        R(16, 22, 27, 24, pants); R(25, 20, 29, 23, boots)  # jambe tendue
    else:
        R(12, 24, 15, 31, pants); R(17, 24, 20, 31, pants)
        R(11, 30, 16, 31, boots); R(16, 30, 21, 31, boots)

    # torse
    if props.get("bulky"):
        R(9, 13, 22, 24, shirt); R(9, 13, 22, 15, dark)
    else:
        R(11, 14, 20, 24, shirt); R(11, 14, 20, 16, dark)

    # tête
    R(12, 6, 19, 14, skin)
    R(11, 4, 20, 8, hair)
    if props.get("cap"):
        R(10, 3, 21, 6, props["cap"])
        R(props["capdir"] * 6 + 12, 4, props["capdir"] * 6 + 19, 5, props["cap"])
    if props.get("mohawk"):
        R(14, 0, 17, 5, hair)
    if props.get("long_hair"):
        R(10, 4, 11, 12, hair); R(20, 4, 21, 12, hair)
    if props.get("glasses"):
        R(13, 9, 15, 10, (40, 40, 60, 255)); R(16, 9, 18, 10, (40, 40, 60, 255))
        p.px(15, 9, (40, 40, 60, 255))
    else:
        R(17, 9, 19, 11, pal.get("eye", (20, 20, 30, 255)))
    if props.get("whistle"):
        R(18, 13, 21, 15, (240, 240, 60, 255))

    # bras par pose
    if pose == "punch1":
        R(19, 15, 24, 18, shirt); R(23, 15, 28, 17, skin)
        R(9, 15, 12, 22, shirt)
    elif pose == "punch2":
        R(19, 15, 29, 19, skin); R(19, 15, 22, 18, shirt)
        R(8, 15, 12, 21, shirt); R(7, 12, 10, 15, skin)  # 2e bras
    elif pose == "kick":
        R(9, 15, 12, 22, shirt); R(19, 15, 22, 22, shirt)
    elif pose == "attack":
        R(19, 14, 30, 17, skin); R(19, 14, 23, 17, shirt)
        R(9, 15, 12, 22, shirt)
    elif pose == "guard":
        R(8, 13, 12, 21, shirt); R(19, 13, 23, 21, shirt)
        R(7, 20, 13, 22, (200, 60, 60, 255))  # livre/carte qui bloque
    elif pose == "throw":
        R(19, 12, 27, 15, skin); R(10, 15, 13, 22, shirt)
        R(25, 8, 29, 12, (240, 240, 240, 255))  # papier
    elif pose == "special":
        R(8, 13, 23, 23, props.get("bag", (140, 90, 40, 255)))  # cartable tournoyant
        R(10, 15, 21, 21, tuple(max(c - 50, 0) for c in props.get("bag", (140, 90, 40, 255))[:3]) + (255,))
    elif pose == "hurt":
        R(6, 12, 10, 15, skin); R(22, 12, 26, 15, skin)
        R(8, 3, 11, 6, (255, 80, 80, 255)); R(21, 3, 24, 6, (255, 80, 80, 255))
    else:  # idle / walk
        R(9, 15, 12, 22, shirt); R(19, 15, 22, 22, shirt)
        R(9, 20, 12, 23, skin); R(19, 20, 22, 23, skin)
    return p.im

# ---------------------------------------------------------------- boss 64x64
def boss64(pose, pal, props):
    p = Pen((64, 64))
    R = p.rect
    shirt, pants, skin, hair = pal["shirt"], pal["pants"], pal["skin"], pal["hair"]
    dark = tuple(max(c - 60, 0) for c in shirt[:3]) + (255,)
    # jambes
    if pose == "attack" and props.get("charger"):
        R(20, 46, 28, 60, pants); R(34, 46, 42, 60, pants)
        R(16, 60, 30, 63, pal["boots"]); R(32, 60, 46, 63, pal["boots"])
    else:
        R(22, 46, 28, 63, pants); R(34, 46, 40, 63, pants)
        R(20, 60, 30, 63, pal["boots"]); R(32, 60, 42, 63, pal["boots"])
    # torse large
    R(17, 24, 45, 47, shirt); R(17, 24, 45, 28, dark)
    if props.get("badge"):
        R(38, 28, 43, 33, (255, 210, 60, 255))
        R(40, 29, 41, 31, (140, 30, 30, 255))
    # tête
    R(24, 10, 39, 25, skin)
    R(22, 6, 41, 12, hair)
    if props.get("chef_hat"):
        R(20, 0, 43, 7, (245, 245, 245, 255))
        R(22, 2, 41, 5, (255, 255, 255, 255))
    if props.get("glasses"):
        R(26, 15, 31, 18, (40, 40, 60, 255)); R(33, 15, 38, 18, (40, 40, 60, 255))
        R(31, 16, 33, 17, (40, 40, 60, 255))
    if props.get("whistle"):
        R(36, 22, 41, 25, (240, 240, 60, 255)); R(40, 25, 43, 27, (200, 60, 60, 255))
    if props.get("cap"):
        R(21, 4, 42, 8, props["cap"])
    # bras
    if pose == "attack":
        R(44, 25, 62, 31, skin); R(44, 25, 50, 28, shirt)
        R(15, 25, 20, 40, shirt)
        if props.get("tray"):
            R(54, 20, 63, 24, (200, 200, 210, 255))  # plateau lancé
    elif pose == "special":
        R(44, 24, 60, 44, skin)  # bras écarté sifflet
        R(12, 25, 18, 40, shirt)
    elif pose == "hurt":
        R(8, 20, 14, 26, skin); R(48, 20, 54, 26, skin)
        R(20, 4, 26, 9, (255, 80, 80, 255)); R(38, 4, 44, 9, (255, 80, 80, 255))
    else:
        R(13, 25, 19, 42, shirt); R(43, 25, 49, 42, shirt)
        R(13, 38, 19, 41, skin); R(43, 38, 49, 41, skin)
    return p.im

def sheet(frames, w, path):
    im = Image.new("RGBA", (w, frames[0].height * len(frames)))
    for i, f in enumerate(frames):
        im.paste(f, (0, i * f.height))
    finalize(im, path)
    with open(path.replace(".bmp", ".json"), "w") as f:
        f.write('{\n    "type": "sprite",\n    "height": %d\n}\n' % frames[0].height)

def write_json(name, t, height, w=None):
    j = {"type": t, "height": height}
    with open(f"{OUT}/{name}.json", "w") as f:
        import json
        json.dump(j, f, indent=4)

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)

    # ---- héros 1 : rapide (Léa, casquette, blouson bleu)
    p1 = dict(hair=(90, 50, 30, 255), skin=(245, 200, 160, 255), shirt=(50, 90, 220, 255),
              pants=(60, 60, 90, 255), boots=(30, 25, 20, 255))
    pr1 = dict(cap=(220, 60, 60, 255), capdir=1, bag=(140, 90, 40, 255))
    poses = ["idle", "walk1", "walk2", "punch1", "punch2", "kick", "hurt", "special"]
    sheet([humanoid32(ps, p1, pr1) for ps in poses], 32, f"{OUT}/hero1.bmp")

    # ---- héros 2 : costaud (Marc, blouson rouge, grand)
    p2 = dict(hair=(30, 30, 35, 255), skin=(235, 185, 145, 255), shirt=(200, 60, 50, 255),
              pants=(50, 55, 60, 255), boots=(40, 35, 30, 255))
    pr2 = dict(bulky=True, bag=(90, 60, 30, 255))
    sheet([humanoid32(ps, p2, pr2) for ps in poses], 32, f"{OUT}/hero2.bmp")

    # ---- ennemis
    e_poses = ["idle", "walk1", "walk2", "attack", "hurt", "guard"]
    # fonceur (6e survolté, casquette verte)
    pf = dict(hair=(40, 30, 25, 255), skin=(245, 200, 160, 255), shirt=(60, 160, 80, 255),
              pants=(70, 70, 90, 255), boots=(25, 25, 25, 255))
    sheet([humanoid32(ps, pf, dict(cap=(60, 160, 80, 255), capdir=1)) for ps in e_poses], 32, f"{OUT}/enemy_fonceur.bmp")
    # défenseur (pion stylo, lunettes, livre)
    pd = dict(hair=(20, 20, 30, 255), skin=(230, 190, 155, 255), shirt=(120, 110, 190, 255),
              pants=(60, 60, 60, 255), boots=(35, 35, 45, 255))
    sheet([humanoid32(ps, pd, dict(glasses=True)) for ps in e_poses], 32, f"{OUT}/enemy_defenseur.bmp")
    # lanceur (déboutonné, papier)
    pl = dict(hair=(150, 90, 40, 255), skin=(225, 180, 140, 255), shirt=(220, 170, 70, 255),
              pants=(55, 70, 55, 255), boots=(40, 30, 20, 255))
    sheet([humanoid32(ps, pl, dict(cap=(200, 200, 60, 255), capdir=-1)) for ps in e_poses], 32, f"{OUT}/enemy_lanceur.bmp")
    # costaud (pion de permanence, balaise)
    pc = dict(hair=(25, 20, 20, 255), skin=(240, 195, 150, 255), shirt=(100, 100, 105, 255),
              pants=(45, 45, 50, 255), boots=(30, 30, 30, 255))
    sheet([humanoid32(ps, pc, dict(bulky=True)) for ps in e_poses], 32, f"{OUT}/enemy_costaud.bmp")

    # ---- boss 64x64
    b_poses = ["idle", "attack", "hurt", "special"]
    # Délégué (costume, badge, lunettes)
    bpal1 = dict(shirt=(60, 60, 100, 255), pants=(50, 50, 55, 255), skin=(240, 195, 155, 255),
                 hair=(60, 40, 30, 255), boots=(30, 30, 35, 255))
    sheet([boss64(ps, bpal1, dict(badge=True, glasses=True)) for ps in b_poses], 64, f"{OUT}/boss_delegue.bmp")
    # CPE (survêtement, sifflet)
    bpal2 = dict(shirt=(160, 60, 140, 255), pants=(120, 45, 105, 255), skin=(235, 185, 145, 255),
                 hair=(150, 90, 40, 255), boots=(240, 240, 240, 255))
    sheet([boss64(ps, bpal2, dict(whistle=True, charger=True)) for ps in b_poses], 64, f"{OUT}/boss_cpe.bmp")
    # Chef de cantine (toque, plateau)
    bpal3 = dict(shirt=(245, 245, 245, 255), pants=(90, 90, 100, 255), skin=(225, 180, 140, 255),
                 hair=(60, 60, 60, 255), boots=(40, 40, 40, 255))
    sheet([boss64(ps, bpal3, dict(chef_hat=True, tray=True)) for ps in b_poses], 64, f"{OUT}/boss_chef.bmp")

    # ---- projectiles / fx
    # boule de papier 8x8
    p = Pen((8, 8))
    R = p.rect
    R(1, 1, 6, 6, (240, 240, 240, 255)); R(2, 2, 4, 3, (210, 210, 215, 255))
    R(4, 5, 6, 6, (200, 200, 205, 255))
    finalize(p.im, f"{OUT}/paper.bmp")
    write_json("paper", "sprite", 8)
    # plateau 16x8
    p = Pen((16, 8)); R = p.rect
    R(0, 2, 15, 5, (200, 200, 210, 255)); R(2, 0, 5, 2, (230, 120, 90, 255))
    R(8, 0, 12, 2, (120, 200, 120, 255)); R(3, 6, 12, 7, (170, 170, 180, 255))
    finalize(p.im, f"{OUT}/tray.bmp")
    write_json("tray", "sprite", 8)
    # impact 16x16 (3 frames : petite, grosse, étoiles)
    frames = []
    for i, (sz, col) in enumerate([(4, (255, 240, 120, 255)), (7, (255, 200, 60, 255)), (5, (255, 255, 255, 255))]):
        p = Pen((16, 16)); R = p.rect
        c = 8
        R(c - sz, c - 1, c + sz, c + 1, col); R(c - 1, c - sz, c + 1, c + sz, col)
        if i == 2:
            R(2, 2, 4, 4, (255, 255, 255, 255)); R(11, 10, 13, 13, (255, 255, 255, 255))
            R(11, 2, 13, 4, (255, 230, 130, 255)); R(2, 10, 4, 13, (255, 230, 130, 255))
        frames.append(p.im)
    sheet(frames, 16, f"{OUT}/impact.bmp")
    # cœur 8x8
    p = Pen((8, 8)); R = p.rect
    R(1, 1, 3, 2, (230, 50, 60, 255)); R(4, 1, 6, 2, (230, 50, 60, 255))
    R(1, 3, 6, 4, (230, 50, 60, 255)); R(2, 5, 5, 5, (200, 40, 50, 255)); R(3, 6, 4, 6, (170, 30, 40, 255))
    finalize(p.im, f"{OUT}/heart.bmp")
    write_json("heart", "sprite", 8)
    # barre HP (segments 8x8 pour héros/boss)
    p = Pen((8, 8)); R = p.rect
    R(0, 1, 7, 6, (230, 50, 60, 255)); R(0, 1, 7, 2, (255, 120, 120, 255)); R(0, 6, 7, 6, (170, 30, 40, 255))
    finalize(p.im, f"{OUT}/hpbar.bmp")
    write_json("hpbar", "sprite", 8)
    p = Pen((8, 8)); R = p.rect
    R(0, 1, 7, 6, (240, 200, 60, 255)); R(0, 1, 7, 2, (255, 240, 120, 255)); R(0, 6, 7, 6, (180, 140, 30, 255))
    finalize(p.im, f"{OUT}/hpbar_gold.bmp")
    write_json("hpbar_gold", "sprite", 8)

    print("characters OK")
