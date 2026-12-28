"""Restructure les feuilles BMP aux contraintes matérielles GBA :
frames empilées verticalement, tailles OBJ valides, json height = hauteur de frame.
- héros/ennemis : art 48x48 centré dans des frames 64x64
- boss : 64x64 (déjà), json corrigé
- paper/tray : frames 16x16 ; shadow : 32x8 ; impact : frames 16x16
"""
import json
from PIL import Image

OUT = "/workspace/porterie/graphics"

def load(name):
    return Image.open(f"{OUT}/{name}.bmp")  # mode P

def save(im, name, frame_h):
    im.save(f"{OUT}/{name}.bmp")
    with open(f"{OUT}/{name}.json", "w") as f:
        json.dump({"type": "sprite", "height": frame_h}, f, indent=4)

def regrid_48_to_64(name, n_frames):
    """Feuille 48 x (48*n) -> 64 x (64*n), art centré (offset 8,8)."""
    src = load(name)
    assert src.size == (48, 48 * n_frames), (name, src.size)
    out = Image.new("P", (64, 64 * n_frames))
    out.putpalette(src.getpalette())
    for i in range(n_frames):
        frame = src.crop((0, i * 48, 48, (i + 1) * 48))
        out.paste(frame, (8, 8 + i * 64))
    save(out, name, 64)

def center_in(name, fw, fh):
    """Petit sprite -> frame fw x fh, art centré."""
    src = load(name)
    out = Image.new("P", (fw, fh))
    out.putpalette(src.getpalette())
    out.paste(src, ((fw - src.width) // 2, (fh - src.height) // 2))
    save(out, name, fh)

def set_height(name, h):
    with open(f"{OUT}/{name}.json", "w") as f:
        json.dump({"type": "sprite", "height": h}, f, indent=4)

if __name__ == "__main__":
    regrid_48_to_64("hero1", 12)
    regrid_48_to_64("hero2", 12)
    for e in ("enemy_fonceur", "enemy_defenseur", "enemy_lanceur", "enemy_costaud"):
        regrid_48_to_64(e, 8)
    for b in ("boss_delegue", "boss_cpe", "boss_chef"):
        set_height(b, 64)
    center_in("paper", 16, 16)
    center_in("tray", 16, 16)
    center_in("shadow", 32, 8)
    set_height("impact", 16)
    set_height("heart", 8)
    set_height("hpbar", 8)
    set_height("hpbar_gold", 8)
    print("sheets OK")
