import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

rng = np.random.default_rng(18)


def scene():
    image = Image.new("L", (480, 320), 60)
    draw = ImageDraw.Draw(image)
    draw.rectangle((30, 30, 170, 170), fill=200)
    draw.ellipse((200, 40, 340, 180), fill=140)
    draw.polygon([(360, 170), (410, 40), (460, 170)], fill=230)
    draw.text((30, 210), "SHARPNESS 18", fill=220, font=ImageFont.load_default(48))
    for x in range(30, 450, 12):
        draw.line((x, 275, x, 305), fill=200, width=4)
    return image


def save(name, data):
    Image.fromarray(np.clip(data, 0, 255).astype(np.uint8)).save(f"images/{name}.png")


base = np.array(scene(), float)
blurred = np.array(scene().filter(ImageFilter.GaussianBlur(2.5)), float)
save("01_blurred", blurred)
save("02_blurred_low_contrast", blurred * 0.35 + 80)
salt = base.copy()
salt[rng.random(base.shape) < 0.03] = 255
save("03_salt_noise", salt)
pepper = base.copy()
pepper[rng.random(base.shape) < 0.03] = 0
save("04_pepper_noise", pepper)
yy, xx = np.mgrid[0:320, 0:480]
light = xx / 480 * 140 + yy / 320 * 40 + 20
dots = light.copy()
for y in range(30, 300, 45):
    for x in range(30, 460, 45):
        dots[(yy - y) ** 2 + (xx - x) ** 2 <= 16] += 60
save("05_bright_dots_uneven", dots)
page = Image.new("L", (480, 320), 0)
draw = ImageDraw.Draw(page)
for row in range(6):
    draw.text((20, 20 + row * 48), "Morphology black-hat 18", fill=255, font=ImageFont.load_default(30))
save("06_dark_text_uneven", light + 50 - np.array(page) / 255 * 60)
save("07_shapes_contours", np.where(np.array(scene()) > 100, 255, 0))
