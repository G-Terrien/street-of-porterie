"""Import d'un sprite sheet généré par IA (onglet Work / Flux) vers le format GBA.
Détecte les personnages sur fond blanc, les recadre, les sépare, quantize en
15 couleurs, aligne les pieds sur la ligne de sol, produit une feuille 64x64.
Usage : python3 tools_flux_import.py <image.png> <sortie.bmp> <n_frames>
"""
import json
import sys
from PIL import Image

OUTDIR = "/workspace/porterie/graphics"


def find_characters(im):
    """Boîtes englobantes des personnages (fond blanc), haut -> bas."""
    g = im.convert("RGB")
    w, h = g.size
    px = g.load()

    def row_has_content(y):
        for x in range(w):
            r, gr, b = px[x, y]
            if r < 235 or gr < 235 or b < 235:
                return True
        return False

    bands = []
    start = None
    gap = 0
    for y in range(h):
        if row_has_content(y):
            if start is None:
                start = y
            gap = 0
        elif start is not None:
            gap += 1
            if gap >= 3:
                bands.append((start, y - gap))
                start = None
    if start is not None:
        bands.append((start, h - 1))
    bands = [(a, b) for a, b in bands if b - a > 40]

    boxes = []
    for y0, y1 in bands:
        xs = []
        for y in range(y0, y1 + 1):
            for x in range(w):
                r, gr, b = px[x, y]
                if r < 235 or gr < 235 or b < 235:
                    xs.append(x)
        boxes.append((min(xs), y0, max(xs), y1))
    return boxes


def crop_clean(im, box, pad=2):
    g = im.convert("RGB").crop(box)
    w, h = g.size
    out = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    src = g.load()
    dst = out.load()
    for y in range(h):
        for x in range(w):
            r, gr, b = src[x, y]
            if r > 240 and gr > 240 and b > 240:
                continue
            dst[x + pad, y + pad] = (r, gr, b, 255)
    return out


def fit48(crop):
    """Redimensionne en 48 px de haut, pieds en bas, largeur <= 56."""
    w, h = crop.size
    nh = 48
    nw = max(4, round(w * nh / h))
    if nw > 56:
        nw = 56
        nh = max(4, round(h * nw / w))
    im = crop.resize((nw, nh), Image.NEAREST)
    out = Image.new("RGBA", (56, 48), (0, 0, 0, 0))
    out.paste(im, ((56 - nw) // 2, 48 - nh))
    return out


def shared_palette(crops, max_n=15):
    # Palette commune par quantization adaptative sur une image composite.
    W = max(c.size[0] for c in crops)
    H = sum(c.size[1] for c in crops)
    comp = Image.new("RGB", (W, H), (255, 255, 255))
    yy = 0
    for c in crops:
        comp.paste(c, (0, yy))
        yy += c.size[1]
    pal_im = comp.convert("P", palette=Image.ADAPTIVE, colors=max_n)
    raw = pal_im.getpalette()
    colors = []
    for i in range(max_n):
        c = (raw[i * 3], raw[i * 3 + 1], raw[i * 3 + 2])
        if c != (255, 255, 255) and c not in colors:
            colors.append(c)
    if not colors:
        colors = [(128, 128, 128)]
    return colors


def build_sheet(frames64, path, frame_h=64):
    im = Image.new("RGBA", (64, 64 * len(frames64)))
    for i, f in enumerate(frames64):
        im.paste(f, (0, i * 64))
    colors = shared_palette(frames64)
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
            else:
                near = min(colors, key=lambda q: sum((u - v) ** 2 for u, v in zip((r, g, b), q)))
                po[x, y] = 1 + colors.index(near)
    out.save(path)
    with open(path.replace(".bmp", ".json"), "w") as f:
        json.dump({"type": "sprite", "height": frame_h}, f, indent=4)


def main():
    src = sys.argv[1]
    dst_name = sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    im = Image.open(src)
    boxes = find_characters(im)
    print(f"{len(boxes)} personnages détectés:", boxes)
    crops = [fit48(crop_clean(im, b)) for b in boxes]
    assert len(crops) >= 2, "pas assez de personnages"
    guard = crops[0]
    walk = crops[1] if len(crops) > 1 else crops[0]
    punch = crops[2] if len(crops) > 2 else walk
    down = crops[-1]
    seq = [guard, walk, guard, walk, punch, punch, walk, down]
    frames64 = []
    for f in seq[:n]:
        g = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        g.paste(f, (4, 8))  # pieds sur la ligne 55
        frames64.append(g)
    build_sheet(frames64, f"{OUTDIR}/{dst_name}.bmp")
    print(f"{OUTDIR}/{dst_name}.bmp : {n} frames OK")


if __name__ == "__main__":
    main()
