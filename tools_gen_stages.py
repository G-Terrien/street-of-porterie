"""Décors parallaxe de Street of Porterie : 3 niveaux x 2 couches (far/near).
BMP indexés 16 couleurs ; couche 'near' : index 0 = transparent (laisse voir 'far')."""
import random
from PIL import Image, ImageDraw

OUT = "/workspace/porterie/graphics"
W = H = 256

def make(pal):
    im = Image.new("P", (W, H))
    im.putpalette([v for c in pal for v in c])
    return im, ImageDraw.Draw(im)

def save(im, name, transparent_ok):
    px = im.load()
    if not transparent_ok:
        assert not any(px[x, y] == 0 for y in range(H) for x in range(W)), f"{name}: index 0 utilisé"
    im.save(f"{OUT}/{name}.bmp")
    import json
    with open(f"{OUT}/{name}.json", "w") as f:
        json.dump({"type": "regular_bg", "height": H}, f, indent=4)

# ------------------------------------------------------------------ niveau 1 : la cour
def stage_cour():
    # far : ciel + préau/immeubles (opaque)
    pal = [(255, 0, 255), (120, 180, 240), (170, 210, 250), (245, 250, 255),
           (200, 130, 90), (170, 105, 70), (90, 130, 170), (60, 80, 120),
           (150, 160, 175), (100, 150, 90), (70, 110, 60), (240, 220, 120),
           (80, 130, 190), (215, 200, 170), (130, 140, 150), (50, 60, 70)]
    SKY, SKY2, CLOUD, WOOD, WOOD2, ROOF, WIN, WIN2, STONE, GRASS, GRASS2, SUN, DOOR, SAND, BAR, DARK = range(16)
    im, d = make(pal)
    R = d.rectangle
    rng = random.Random(11)
    R((0, 0, W, 96), fill=SKY)
    R((0, 0, W, 40), fill=SKY2)
    for _ in range(7):
        x, y = rng.randrange(4, 220), rng.randrange(4, 26)
        R((x, y, x + rng.randint(10, 20), y + 3), fill=CLOUD)
    R((206, 14, 224, 32), fill=SUN); R((210, 18, 220, 28), fill=(255, 255, 230))
    # bâtiment du lycée (fond)
    R((0, 40, W, 140), fill=STONE)
    R((0, 34, 255, 44), fill=ROOF)
    R((0, 136, 255, 140), fill=BAR)
    for wy in range(52, 128, 18):
        for wx in range(16, 240, 24):
            R((wx, wy, wx + 12, wy + 10), fill=WIN)
            R((wx + 2, wy + 2, wx + 4, wy + 4), fill=WIN2)
    R((112, 96, 144, 140), fill=DOOR)  # porche
    R((108, 92, 148, 100), fill=WOOD)
    # herbe au pied
    R((0, 140, W, 256), fill=GRASS)
    for gx in range(0, W, 9):
        R((gx, 140 + (gx // 9) % 3, gx + 3, 143 + (gx // 9) % 3), fill=GRASS2)
    save(im, "cour_far", False)

    # near : bitume de la cour, marelle, bancs (transparent au-dessus)
    pal2 = [(255, 0, 255), (130, 130, 140), (150, 150, 160), (95, 95, 105),
            (240, 230, 240), (200, 120, 60), (160, 160, 170), (70, 70, 80),
            (255, 200, 60), (120, 120, 130), (180, 90, 200), (60, 60, 70),
            (210, 200, 190), (100, 100, 110), (250, 250, 250), (160, 60, 50)]
    ASPH, ASPH2, EDG, CHALK, WOODB, GRAV, DARK, YELL, SPECK, MAUV, TILE, SAND, GREY, WHITE, RED = range(1, 16)
    im, d = make(pal2)
    R = d.rectangle
    rng = random.Random(21)
    # sol : bitume de la cour (le combat se déroule ici)
    R((0, 150, W, 256), fill=ASPH)
    R((0, 150, W, 154), fill=ASPH2)
    R((0, 246, W, 250), fill=EDG)
    for i in range(0, 240, 40):  # marelle à la craie
        R((i + 6, 208, i + 20, 222), outline=CHALK, width=1)
    for _ in range(90):  # granulés du bitume
        x, y = rng.randrange(0, 254), rng.randrange(156, 244)
        R((x, y, x + 1, y + 1), fill=SPECK if rng.random() < 0.8 else GRAV)
    # bancs en fond de cour
    for bx in (18, 122, 205):
        R((bx, 138, bx + 34, 144), fill=WOODB)      # assise
        R((bx + 2, 144, bx + 5, 152), fill=DARK)    # pieds
        R((bx + 29, 144, bx + 32, 152), fill=DARK)
    # plot + panier
    R((60, 128, 66, 152), fill=GREY)
    R((52, 118, 74, 128), fill=DARK)
    R((76, 130, 92, 140), fill=RED)  # corbeille
    save(im, "cour_near", True)

# ------------------------------------------------------------------ niveau 2 : les couloirs
def stage_couloir():
    pal = [(255, 0, 255), (205, 200, 190), (180, 175, 165), (95, 160, 200),
           (240, 240, 235), (235, 180, 120), (120, 150, 180), (70, 80, 95),
           (150, 90, 90), (220, 230, 240), (170, 120, 90), (250, 240, 200),
           (90, 90, 100), (240, 250, 255), (255, 200, 60), (140, 100, 60)]
    WALL, WALL2, WIND, WALL3, WOOD, DOOR, DARK, POSTER, POSTER2, NOTICE, GREY, TILE, LAMP, FRAME = range(1, 15)
    im, d = make(pal)
    R = d.rectangle
    rng = random.Random(5)
    R((0, 0, W, 256), fill=WALL)
    R((0, 60, W, 64), fill=WALL2)       # plinthe haute
    R((0, 130, W, 134), fill=WALL2)     # plinthe basse
    R((0, 0, W, 30), fill=WALL3)        # plafond
    for lx in range(24, W, 48):         # néons
        R((lx, 8, lx + 26, 12), fill=LAMP)
        R((lx + 4, 9, lx + 22, 11), fill=WHITE if False else TILE)
    for wx in range(8, 240, 56):        # fenêtres de couloir
        R((wx, 66, wx + 26, 100), fill=WIND)
        R((wx + 12, 66, wx + 14, 100), fill=WALL3)
        R((wx, 66, wx + 26, 68), fill=NOTICE)
    for px in range(16, 250, 60):       # affichages
        wdt = rng.randint(14, 20)
        R((px, 76, px + wdt, 94), fill=POSTER if rng.random() < 0.5 else POSTER2)
        R((px, 76, px + wdt, 78), fill=DARK)
    for dx in (40, 140, 216):           # portes de salles
        R((dx, 74, dx + 22, 128), fill=DOOR)
        R((dx + 17, 100, dx + 19, 104), fill=DARK)
    save(im, "couloir_far", False)

    pal2 = [(255, 0, 255), (190, 180, 160), (170, 160, 140), (150, 190, 150),
            (210, 200, 180), (120, 110, 100), (80, 80, 90), (95, 140, 90),
            (240, 230, 210), (130, 120, 110), (200, 90, 80), (160, 150, 130),
            (220, 210, 190), (110, 100, 90), (250, 245, 235), (100, 160, 120)]
    LIN, LIN2, LIN3, CAS, CAS2, CAS3, EDGE, PLANT, VITR, RAIL, RAIL2, TROU, SKIR, SKIR2 = range(1, 15)
    im, d = make(pal2)
    R = d.rectangle
    rng = random.Random(7)
    R((0, 150, W, 256), fill=LIN)         # lino
    for y in range(150, 256, 12):
        R((0, y, W, y + 1), fill=LIN2)
    R((0, 146, W, 150), fill=SKIR)        # plinthe basse
    R((0, 146, W, 147), fill=SKIR2)
    for cx in range(4, 250, 42):          # dalles délimitées
        for y in range(150, 256, 12):
            R((cx, y, cx, y + 11), fill=LIN3)
    # rangée de casiers en haut du sol
    for kx in range(6, 250, 24):
        col = CAS if (kx // 24) % 2 == 0 else CAS2
        R((kx, 118, kx + 20, 148), fill=col)
        R((kx + 1, 119, kx + 19, 121), fill=CAS3)
        R((kx + 8, 132, kx + 11, 136), fill=TROU)
    for sx in (96, 196):                  # plantes
        R((sx, 108, sx + 12, 122), fill=PLANT)
        R((sx + 2, 104, sx + 10, 110), fill=PLANT)
        R((sx + 4, 122, sx + 8, 132), fill=TROU)
    save(im, "couloir_near", True)

# ------------------------------------------------------------------ niveau 3 : la cantine
def stage_cantine():
    pal = [(255, 0, 255), (235, 235, 240), (210, 210, 220), (120, 160, 200),
           (250, 210, 160), (180, 90, 80), (240, 240, 245), (90, 110, 130),
           (160, 120, 80), (220, 150, 90), (130, 180, 130), (250, 240, 220),
           (100, 100, 110), (250, 170, 120), (255, 230, 90), (140, 100, 60)]
    WALL, TILE2, TILE3, HOOD, LIGHT, STEEL, WALL2, DARK, WOOD, FOOD, FOOD2, WINDOW, EQUIP, YELL, FRAME = range(1, 16)
    im, d = make(pal)
    R = d.rectangle
    rng = random.Random(31)
    R((0, 0, W, 256), fill=WALL)
    for ty in range(0, 256, 16):          # carrelage mural
        for tx in range(0, 256, 16):
            if (tx + ty) % 32 == 0:
                R((tx, ty, tx + 15, ty + 15), fill=TILE2)
    R((0, 40, W, 44), fill=TILE3)
    for hx in range(8, 250, 64):          # hottes + lampes
        R((hx, 8, hx + 26, 22), fill=HOOD)
        R((hx + 8, 22, hx + 18, 26), fill=LIGHT)
    for gx in (30, 130, 220):             # comptoirs de service au fond
        R((gx, 92, gx + 56, 122), fill=STEEL)
        R((gx, 92, gx + 56, 96), fill=WALL2)
        R((gx + 6, 78, gx + 12, 92), fill=DARK)
        R((gx + 20, 74, gx + 40, 80), fill=FOOD)     # plats
        R((gx + 46, 76, gx + 52, 80), fill=FOOD2)
    for fx in (90, 180):                 # casseroles suspendues
        R((fx, 30, fx + 14, 42), fill=EQUIP)
        R((fx + 3, 42, fx + 10, 44), fill=DARK)
    save(im, "cantine_far", False)

    pal2 = [(255, 0, 255), (200, 200, 205), (180, 180, 188), (150, 150, 158),
            (240, 200, 120), (120, 120, 130), (230, 120, 80), (170, 170, 180),
            (250, 245, 235), (100, 100, 110), (210, 160, 90), (90, 90, 100),
            (250, 220, 90), (255, 160, 120), (160, 160, 170), (130, 130, 140)]
    FLOOR, FLOOR2, FLOOR3, TABLE, LEG, TRIM, STEEL2, PLATE, DARK, WOODT, GRATE, LEMON, JUICE, PIPE, PIPE2 = range(1, 16)
    im, d = make(pal2)
    R = d.rectangle
    rng = random.Random(41)
    R((0, 150, W, 256), fill=FLOOR)      # carrelage au sol
    for y in range(150, 256, 10):
        R((0, y, W, y + 1), fill=FLOOR2)
    for x in range(0, 256, 20):
        R((x, 150, x, 256), fill=FLOOR3)
    # grille d'égout, flaques
    R((40, 236, 60, 244), fill=GRATE)
    for gy in range(238, 242, 2):
        R((42, gy, 58, gy), fill=DARK)
    # tables de cantine sur les côtés
    for tx in (10, 92, 172, 226):
        R((tx, 132, tx + 30, 138), fill=TABLE)
        R((tx, 138, tx + 30, 140), fill=TRIM)
        R((tx + 2, 140, tx + 4, 150), fill=LEG)
        R((tx + 26, 140, tx + 28, 150), fill=LEG)
        # assiettes
        R((tx + 8, 127, tx + 15, 133), fill=PLATE)
        R((tx + 19, 128, tx + 24, 132), fill=LEMON)
        R((tx + 9, 128, tx + 14, 132), fill=JUICE)
    save(im, "cantine_near", True)

if __name__ == "__main__":
    stage_cour()
    stage_couloir()
    stage_cantine()
    print("stages OK")
