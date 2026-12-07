
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
ICO_PATH = ASSETS_DIR / "calcx.ico"

SIZE = 512

# Create dark gradient background
image = Image.new("RGBA", (SIZE, SIZE))
pixels = image.load()

for y in range(SIZE):
    for x in range(SIZE):
        t = (x + y) / (2 * SIZE)
        r = int(34 - 24 * t)
        g = int(29 - 22 * t)
        b = int(45 - 32 * t)
        pixels[x, y] = (r, g, b, 255)

# Rounded corners
mask = Image.new("L", (SIZE, SIZE), 0)
mask_draw = ImageDraw.Draw(mask)
mask_draw.rounded_rectangle(
    (20, 20, 492, 492),
    radius=108,
    fill=255
)
image.putalpha(mask)

# Decorative border
draw = ImageDraw.Draw(image)
draw.rounded_rectangle(
    (65, 65, 447, 447),
    radius=78,
    outline=(120, 65, 160, 70),
    width=3
)

# Draw glowing mathematical symbol
glow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
glow_draw = ImageDraw.Draw(glow)

check_points = [
    (145, 255),
    (190, 255),
    (218, 330),
    (270, 175)
]

glow_draw.line(
    check_points,
    fill=(168, 85, 247, 180),
    width=34,
    joint="curve"
)

# Draw a large C-shaped curve
c_points = []
for angle in range(55, 306, 4):
    rad = math.radians(angle)
    x = 310 + 90 * math.cos(rad)
    y = 256 + 115 * math.sin(rad)
    c_points.append((int(x), int(y)))

glow_draw.line(
    c_points,
    fill=(168, 85, 247, 180),
    width=27,
    joint="curve"
)

glow = glow.filter(ImageFilter.GaussianBlur(15))
image = Image.alpha_composite(image, glow)

# Sharp foreground symbols
draw = ImageDraw.Draw(image)

draw.line(
    check_points,
    fill=(205, 155, 255, 255),
    width=23,
    joint="curve"
)

draw.line(
    c_points,
    fill=(180, 115, 255, 255),
    width=20,
    joint="curve"
)

# Mathematical accents
try:
    font = ImageFont.truetype(
        "C:/Windows/Fonts/seguisym.ttf", 42
    )
except OSError:
    font = ImageFont.load_default()

draw.text((330, 85), "π", font=font, fill=(216, 180, 254, 255))
draw.text((350, 355), "Σ", font=font, fill=(216, 180, 254, 255))

# Save Windows icon in multiple sizes
image.save(
    ICO_PATH,
    format="ICO",
    sizes=[
        (16, 16),
        (24, 24),
        (32, 32),
        (48, 48),
        (64, 64),
        (128, 128),
        (256, 256)
    ]
)

print("CalcX icon created successfully!")
print(f"Location: {ICO_PATH}")
