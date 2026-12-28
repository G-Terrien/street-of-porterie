import random
from PIL import Image, ImageDraw

R = random.Random(20260628)
W, H = 256, 256

# 15 usable colors + index 0 reserved for transparency
PAL = [
    (255, 0, 255),    # 0 transparent (unused)
    (110, 160, 235),  # 1 sky low
    (170, 205, 245),  # 2 sky high
    (235, 245, 255),  # 3 clouds
    (95, 105, 140),   # 4 back buildings
    (85, 95, 130),    # 5 back buildings dark
    (70, 60, 90),     # 6 front building A
    (90, 55, 60),     # 7 front building B
    (55, 70, 95),     # 8 front building C
    (255, 220, 120),  # 9 lit window
    (40, 45, 60),     # 10 dark window
    (165, 165, 175),  # 11 sidewalk
    (90, 90, 100),    # 12 curb
    (60, 62, 70),     # 13 road
    (210, 200, 90),   # 14 lane marking
    (48, 50, 57),     # 15 road speckle
]

SKY, SKY2, CLOUD = 1, 2, 3

im = Image.new("P", (W, H))
im.putpalette([v for c in PAL for v in c])
d = ImageDraw.Draw(im)

def rect(x0, y0, x1, y1, idx):
    d.rectangle((x0, y0, x1, y1), fill=idx)

# sky: two bands + a few clouds
rect(0, 0, W, 74, SKY2)
rect(0, 74, W, 152, SKY)
for _ in range(8):
    x, y = R.randrange(0, 240), R.randrange(3, 28)
    w = R.randint(6, 14)
    rect(x, y, x + w, y + 2, CLOUD)

# back row buildings
bx = 0
while bx < W:
    bw = R.randint(24, 48)
    bh = R.randint(30, 55)
    rect(bx, 148 - bh, bx + bw - 2, 148, R.choice([4, 5]))
    bx += bw

# front row buildings
bx = 0
while bx < W:
    bw = R.randint(28, 56)
    bh = R.randint(60, 105)
    col = R.choice([6, 7, 8])
    rect(bx, 152 - bh, bx + bw - 3, 152, col)
    for wy in range(152 - bh + 8, 144, 12):
        for wx in range(bx + 4, bx + bw - 8, 10):
            if R.random() < 0.72:
                lit = 9 if R.random() < 0.35 else 10
                d.rectangle((wx, wy, wx + 5, wy + 6), fill=lit)
    rect(bx - 1, 152 - bh, bx + bw - 3, 152 - bh + 2, 10)
    bx += bw

# sidewalk + curb
rect(0, 152, W, 178, 11)
rect(0, 178, W, 182, 12)
for sx in range(0, W, 32):
    d.line([(sx, 152), (sx, 178)], fill=12)

# road
rect(0, 182, W, H, 13)
for sx in range(0, W, 32):
    rect(sx + 8, 236, sx + 20, 239, 14)
    rect(sx + 4, 246, sx + 12, 252, 15)

# ensure no pixel uses index 0
px = im.load()
used0 = any(px[x, y] == 0 for y in range(H) for x in range(W))
assert not used0, "index 0 used!"
im.save("/workspace/beatstreets/graphics/street.bmp")
print("street regenerated, 16-color palette")
