# Makes the outdated-server watermark tile (B442, fn_versionWarning.sqf): a seamless 1024x1024 tile of diagonal rows,
# rising 1 in 2, that alternate between the ACME logo and the word OUTDATED.
# Usage: python make_outdated_tile.py <tile.png> <preview.jpg> <ACME_logo.png> [font.ttf]
# (ACME_logo.png from addons/acm_extended/ui/ACME_logo.paa: python readpaa.py ACME_logo.paa ACME_logo.png)
import math, sys
from PIL import Image, ImageDraw, ImageFont
P = 1024
SLOPE = math.degrees(math.atan2(1, 2))
logo = Image.open(sys.argv[3]).convert('RGBA')
font_path = sys.argv[4] if len(sys.argv) > 4 else 'C:/Windows/Fonts/arialbd.ttf'
font = ImageFont.truetype(font_path, 84)
lg = logo.resize((210, 210), Image.LANCZOS).rotate(SLOPE, resample=Image.BICUBIC, expand=True)
tw = int(font.getlength('OUTDATED'))
tx = Image.new('RGBA', (tw + 16, 120), (0, 0, 0, 0))
ImageDraw.Draw(tx).text((8, 60), 'OUTDATED', font=font, fill=(235, 235, 235, 255), anchor='lm',
                        stroke_width=3, stroke_fill=(40, 40, 40, 255))
tx = tx.rotate(SLOPE, resample=Image.BICUBIC, expand=True)
v1 = (512, -256); v2 = (256, 128)
items = {}
for a in range(-8, 9):
    for b in range(-8, 9):
        x = (a * v1[0] + b * v2[0]) % P; y = (a * v1[1] + b * v2[1]) % P
        items[(x, y)] = lg if b % 2 == 0 else tx
big = Image.new('RGBA', (3 * P, 3 * P), (0, 0, 0, 0))
for (cx, cy), g in items.items():
    for ox in (0, P, 2 * P):
        for oy in (0, P, 2 * P):
            px = cx + ox - g.width // 2; py = cy + oy - g.height // 2
            if px >= 0 and py >= 0 and px + g.width <= 3 * P and py + g.height <= 3 * P:
                big.alpha_composite(g, (px, py))
tile = big.crop((P, P, 2 * P, 2 * P))
tile.putalpha(tile.getchannel('A').point(lambda v: int(v * 0.6)))
tile.save(sys.argv[1])
bg = Image.new('RGBA', (1600, 900), (70, 85, 60, 255))
bg.alpha_composite(Image.new('RGBA', bg.size, (0, 0, 0, int(255 * 0.55))))
t2 = tile.resize((410, 410), Image.LANCZOS)
for x in range(0, 1600, 410):
    for y in range(0, 900, 410):
        bg.alpha_composite(t2, (x, y))
bg.convert('RGB').save(sys.argv[2], quality=92)
print(len(items), 'items per tile')
