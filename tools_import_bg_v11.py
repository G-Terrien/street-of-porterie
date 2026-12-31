"""Import des décors externes v11 : 3e couche de parallaxe + bandes de sol.

Sources : planche parallaxe (3 panneaux sur fond damier) et planche sols
(3 bandes horizontales). Produit :
  - cour_fg / couloir_fg / cantine_fg : 256x64, silhouettes, transparent ;
  - les couches near (cour/couloir/cantine) reçoivent la bande de sol
    étirée sur la zone de sol (lignes 112-208), requantifiées en 16 couleurs.

Usage : python3 tools_import_bg_v11.py
"""
import json
import numpy as np
from PIL import Image

PARALLAX = "/tmp/agent-files/session-uploads-87176bb1/01a2cd50-a1be-733b-9cd8-e7427ea97723/image_ef796f8a-02de-44c8-b9ba-5bafc092fbd6.jpg"
GROUND = "/tmp/agent-files/session-uploads-87176bb1/01a2cd50-eece-7665-9f3f-cf191e919f95/image_ef906e53-9978-42ff-820b-180633829b3b.jpg"
OUT = "graphics"
LEVELS = ["cour", "couloir", "cantine"]


def quantize_save(img, path, transparent, max_colors=15):
    """BMP indexé 16 couleurs ; transparent => index 0 réservé."""
    im = img.convert("RGBA")
    a = np.array(im)
    alpha = a[:, :, 3] > 0
    ys, xs = np.where(alpha)
    if len(xs) == 0:
        raise SystemExit(f"{path} : vide")
    op = a[alpha][:, :3]
    probe = Image.new("RGB", (len(op), 1))
    probe.putdata([tuple(p) for p in op])
    pal_im = probe.convert("P", palette=Image.ADAPTIVE, colors=max_colors)
    raw = pal_im.getpalette()[: max_colors * 3]
    colors = []
    for i in range(max_colors):
        c = tuple(raw[i * 3:i * 3 + 3])
        if c not in colors:
            colors.append(c)
    lut = {}
    for px in op:
        key = tuple(px)
        if key not in lut:
            lut[key] = min(colors, key=lambda q: sum((int(u) - int(v)) ** 2 for u, v in zip(key, q)))
    if transparent:
        pal = [(255, 0, 255)] + colors
    else:
        pal = colors
    while len(pal) < 16:
        pal.append((0, 0, 0))
    out = Image.new("P", im.size)
    out.putpalette([v for c in pal for v in c])
    po = out.load()
    arr = np.array(im)
    for y in range(im.size[1]):
        for x in range(im.size[0]):
            r, g, b, al = arr[y, x]
            if al == 0:
                po[x, y] = 0
            else:
                near = lut.get((r, g, b))
                if near is None:
                    near = min(colors, key=lambda q: sum((int(u) - int(v)) ** 2 for u, v in zip((r, g, b), q)))
                po[x, y] = (colors.index(near) + 1) if transparent else colors.index(near)
    out.save(path)
    with open(path.replace(".bmp", ".json"), "w") as jf:
        if "_fg" in path:
            json.dump({"type": "sprite", "height": 64}, jf, indent=4)
        else:
            json.dump({"type": "regular_bg", "height": im.size[1]}, jf, indent=4)
    print(f"{path} : {len(colors)} couleurs")


PANEL_X = [(0, 362), (368, 693), (699, 1023)]
ART_ROWS = (0, 219)
# légende résiduelle à effacer (panneau quai : bande centrale)
PANEL_TEXT_CUT = {0: (94, 124)}


def silhouettes(src, path):
    """Extrait un panneau : silhouettes -> feuille sprite 64x320 (4 tranches)."""
    im = Image.open(src).convert("RGBA")
    lv = path.split("/")[-1].replace("_fg.bmp", "")
    idx = LEVELS.index(lv)
    x0, x1 = PANEL_X[idx]
    col = im.crop((x0, ART_ROWS[0], x1, ART_ROWS[1]))
    a = np.array(col)
    lum = a[:, :, :3].astype(int).sum(axis=2)
    mask = lum < 560
    if idx in PANEL_TEXT_CUT:
        y0, y1 = PANEL_TEXT_CUT[idx]
        mask[y0:y1, :] = False
    out = np.zeros((*mask.shape, 4), dtype=np.uint8)
    out[:, :, :3] = a[:, :, :3]
    out[:, :, 3] = mask.astype(np.uint8) * 255
    res = Image.fromarray(out, "RGBA")
    bb = res.split()[3].getbbox()
    if bb is None:
        raise SystemExit("silhouette vide")
    res = res.crop(bb)
    tw = 256
    ratio = tw / res.size[0]
    th = min(64, max(2, round(res.size[1] * ratio)))
    res = res.resize((tw, th), Image.NEAREST)
    canvas = Image.new("RGBA", (256, 64), (0, 0, 0, 0))
    canvas.paste(res, (0, 64 - th))
    # 4 tranches 64x64 empilées verticalement (convention feuilles sprites)
    arr = np.array(canvas)
    sheet = np.zeros((64 * 4, 64, 4), dtype=np.uint8)
    for i in range(4):
        sheet[i * 64:(i + 1) * 64] = arr[:, i * 64:(i + 1) * 64]
    with open(path.replace(".bmp", ".json"), "w") as jf:
        json.dump({"type": "sprite", "height": 64}, jf, indent=4)
    quantize_save(Image.fromarray(sheet, "RGBA"), path, transparent=True)


def ground_band(idx):
    """Extrait la bande de sol idx (0 pavés, 1 dalles, 2 asphalte) en 256x96."""
    im = Image.open(GROUND).convert("RGB")
    w, h = im.size
    y0 = round(h / 3 * idx)
    band = im.crop((0, y0, w, y0 + h // 3))
    return band.resize((256, 96), Image.LANCZOS).convert("RGBA")


def merge_near(level, gband):
    """Colle la bande de sol sur la couche near puis requantifie en 16."""
    src = Image.open(f"{OUT}/{level}_near.bmp").convert("RGB")
    src = src.copy()
    src.paste(gband, (0, 112))
    quantize_save(src, f"{OUT}/{level}_near.bmp", transparent=False, max_colors=16)


if __name__ == "__main__":
    for i, lv in enumerate(LEVELS):
        silhouettes(PARALLAX, f"{OUT}/{lv}_fg.bmp")
    for i, lv in enumerate(LEVELS):
        merge_near(lv, ground_band(i))
    print("import décors v11 OK")
