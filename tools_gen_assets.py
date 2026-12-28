import random
from PIL import Image, ImageDraw

R = random.Random(20260628)

def px(draw, rect, color):
    draw.rectangle(rect, fill=color)

def make_fighter(pal, pose):
    """32x32 chunky fighter, pal = dict of colors."""
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    hair, skin, shirt, pants, boots, eye = (pal[k] for k in ("hair", "skin", "shirt", "pants", "boots", "eye"))
    dark = tuple(max(c - 60, 0) for c in shirt[:3]) + (255,)
    # legs
    if pose == "walk":
        d.rectangle((11, 24, 14, 29), fill=pants); d.rectangle((17, 24, 20, 28), fill=pants)
        d.rectangle((9, 29, 15, 31), fill=boots);  d.rectangle((16, 28, 22, 31), fill=boots)
    elif pose == "hurt":
        d.rectangle((12, 24, 15, 29), fill=pants); d.rectangle((16, 24, 19, 29), fill=pants)
        d.rectangle((10, 29, 16, 31), fill=boots);  d.rectangle((15, 29, 21, 31), fill=boots)
    else:
        d.rectangle((12, 24, 15, 31), fill=pants); d.rectangle((17, 24, 20, 31), fill=pants)
        d.rectangle((11, 29, 16, 31), fill=boots);  d.rectangle((16, 29, 21, 31), fill=boots)
    # torso
    d.rectangle((11, 14, 20, 24), fill=shirt)
    d.rectangle((11, 14, 20, 16), fill=dark)
    # head
    d.rectangle((12, 6, 19, 14), fill=skin)
    d.rectangle((11, 4, 20, 8), fill=hair)
    if pal.get("mohawk"):
        d.rectangle((14, 0, 17, 5), fill=hair)
    d.rectangle((17, 9, 19, 11), fill=eye)
    # arms
    if pose == "punch":
        d.rectangle((19, 15, 29, 18), fill=skin)
        d.rectangle((19, 15, 22, 18), fill=shirt)
        d.rectangle((10, 15, 13, 22), fill=shirt)
    elif pose == "hurt":
        d.rectangle((6, 12, 11, 15), fill=skin)
        d.rectangle((21, 12, 26, 15), fill=skin)
    else:
        d.rectangle((9, 15, 12, 22), fill=shirt)
        d.rectangle((19, 15, 22, 22), fill=shirt)
        d.rectangle((9, 20, 12, 23), fill=skin)
        d.rectangle((19, 20, 22, 23), fill=skin)
    if pose == "hurt":
        d.rectangle((8, 4, 11, 7), fill=(255, 60, 60, 255))
        d.rectangle((22, 4, 25, 7), fill=(255, 60, 60, 255))
    return im

hero_pal = dict(hair=(40, 30, 25, 255), skin=(245, 200, 160, 255), shirt=(50, 90, 220, 255),
                pants=(60, 60, 90, 255), boots=(30, 25, 20, 255), eye=(20, 20, 30, 255))
enemy_pal = dict(hair=(220, 40, 120, 255), skin=(220, 170, 130, 255), shirt=(160, 40, 40, 255),
                 pants=(40, 110, 60, 255), boots=(25, 25, 25, 255), eye=(255, 255, 255, 255), mohawk=True)

poses = ["idle", "walk", "punch", "hurt"]
def to_bmp_sheet(frames, path):
    sheet = Image.new("P", (32, 32 * len(frames)))
    pal = [(255, 0, 255)]
    for f in frames:
        for c in f.getdata():
            if c[3] > 0 and c[:3] not in pal:
                pal.append(c[:3])
            if len(pal) >= 16:
                break
        if len(pal) >= 16:
            break
    while len(pal) < 16:
        pal.append((0, 0, 0))
    sheet.putpalette([v for c in pal for v in c])
    px = sheet.load()
    for i, f in enumerate(frames):
        for y in range(32):
            for x in range(32):
                r, g, b, a = f.getpixel((x, y))
                px[x, i * 32 + y] = 0 if a == 0 else pal.index((r, g, b))
    sheet.save(path)

for name, pal in (("hero", hero_pal), ("enemy", enemy_pal)):
    frames = [make_fighter(pal, p) for p in poses]
    to_bmp_sheet(frames, f"/workspace/beatstreets/graphics/{name}.bmp")
    with open(f"/workspace/beatstreets/graphics/{name}.json", "w") as f:
        f.write('{\n    "type": "sprite",\n    "height": 32\n}\n')

# --- SFX wavs ---
import wave, struct, math

def write_wav(path, samples):
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
        w.writeframes(b"".join(struct.pack("<h", max(-32767, min(32767, int(s * 32767)))) for s in samples))

def punch():
    out = []
    n = int(16000 * 0.09)
    for i in range(n):
        t = i / 16000
        env = math.exp(-t * 45)
        f = 320 * math.exp(-t * 20) + 60
        out.append((math.sin(2 * math.pi * f * t) * 0.4 + (R.random() * 2 - 1) * 0.6) * env * 0.8)
    return out

def ko():
    out = []
    n = int(16000 * 0.35)
    for i in range(n):
        t = i / 16000
        env = math.exp(-t * 9)
        f = 500 * math.exp(-t * 6) + 40
        out.append((math.sin(2 * math.pi * f * t) + (R.random() * 2 - 1) * 0.25) * env * 0.5)
    return out

def hurt():
    out = []
    n = int(16000 * 0.2)
    for i in range(n):
        t = i / 16000
        env = math.exp(-t * 16)
        f = 220 * math.exp(-t * 8) + 90
        out.append(math.sin(2 * math.pi * f * t) * env * 0.7)
    return out

def wave_sfx():
    out = []
    n = int(16000 * 0.4)
    for i in range(n):
        t = i / 16000
        env = min(t * 40, 1) * math.exp(-t * 6)
        f = 440 + 55 * math.sin(t * 60)
        out.append(math.sin(2 * math.pi * f * t) * env * 0.5)
    return out

write_wav("/workspace/beatstreets/audio/sfx_punch.wav", punch())
write_wav("/workspace/beatstreets/audio/sfx_ko.wav", ko())
write_wav("/workspace/beatstreets/audio/sfx_hurt.wav", hurt())
write_wav("/workspace/beatstreets/audio/sfx_wave.wav", wave_sfx())
print("assets OK")
