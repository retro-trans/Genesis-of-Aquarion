"""Rasterize the menu headings into the game's 8-bit indexed label areas."""
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from textures import pages

HEADINGS = {
    "MSSEL": [(99, 88, 172, 109, "Title"), (307, 88, 361, 109, "Time"),
              (394, 88, 470, 109, "Rank")],
    "RESULT": [(33, 136, 153, 155, "Mission Status"), (100, 176, 154, 197, "Time"),
               (100, 216, 154, 235, "Kills"), (97, 255, 156, 277, "HP Left"),
               (47, 296, 154, 317, "Special Bonus"), (86, 377, 148, 399, "LP Earned"),
               (300, 363, 360, 383, "Total LP"), (368, 114, 440, 133, "Rank")]
}


def palette_index(i):
    return (i & ~24) | ((i & 8) << 1) | ((i & 16) >> 1)


def warning_sign(data):
    """Replace the lower legend in both bottom-up indexed WARNING.IGB frames."""
    if len(data) != 328675 or data[56999:57007] != bytes.fromhex("00000000000000ff"):
        raise ValueError("Unexpected warning texture layout")
    result = bytearray(data)
    mask = Image.new("L", (114, 58))
    font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 33)
    ImageDraw.Draw(mask).text((57, 29), "ALERT", font=font, anchor="mm", fill=255)
    for start in (66531, 197603):
        # The animated frame has a darkened sign beneath a red WARNING overlay.
        for y in range(mask.height):
            row = start + (255 - 149 - y) * 512 + 199
            for x in range(mask.width):
                index = data[row+x]
                if start == 66531 and y < 44 and (index >= 135 or 69 <= index <= 78):
                    continue
                if mask.getpixel((x, y)) >= 128:
                    result[row+x] = 1
                elif start == 197603 or y >= 43:
                    result[row+x] = 107
                else:
                    result[row+x] = 54
    return result


def title_credit(original, palette):
    image = Image.frombytes("P", (512, 512), original)
    colors = [palette[4*palette_index(i):4*palette_index(i)+4] for i in range(256)]
    edge = min(range(256), key=lambda i: sum((a-b)**2 for a, b in zip(colors[i], (4, 16, 46, 128))))
    ink = max(range(256), key=lambda i: sum(colors[i][:3]) * colors[i][3])
    # The first credit line shares its texture with the Bandai copyright.
    font = ImageFont.truetype("C:/Windows/Fonts/timesbd.ttf", 16)
    label = "©2004 Shoji Kawamori / Satelight / Project AQUARION"
    credit = Image.new("L", (int(font.getlength(label)) + 6, 24))
    ImageDraw.Draw(credit).text((credit.width // 2, 12), label, fill=255, font=font, anchor="mm")
    credit = credit.resize((376, 24), Image.Resampling.LANCZOS)
    image.paste(0, (74, 453, 450, 479))
    image.paste(edge, (74, 453, 450, 477), credit.filter(ImageFilter.MaxFilter(3)))
    image.paste(ink, (74, 453, 450, 477), credit)
    return image.tobytes()


def rasterize(pixels, palette, rect):
    x, y, right, bottom, text = rect
    w, h = right-x, bottom-y
    mask = Image.new("L", (w, h))
    draw = ImageDraw.Draw(mask)
    for size in range(16, 9, -1):
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", size)
        l, t, r, b = draw.textbbox((0, 0), text, font=font)
        if r-l <= w-2 and b-t <= h-2:
            break
    draw.text(((w-r+l)//2-l, (h-b+t)//2-t), text, font=font, fill=255)
    colors = [palette[i*4:i*4+3] for i in range(256)]
    shade = [sum(colors[palette_index(i)]) for i in range(256)]
    white = [min(range(256), key=lambda i: abs(shade[i]-3*value)) for value in range(256)]
    for j in range(h):
        row = (y+j)*512+x
        samples = pixels[row:row+w]
        dark = [value for value in samples if shade[value] < 285]
        background = sorted(dark, key=lambda i: shade[i])[len(dark)//2] if dark else 0
        for i in range(w):
            pixels[row+i] = background
            value = mask.getpixel((i, j))
            if value:
                pixels[row+i] = white[(value*255 + (255-value)*shade[background]//3)//255]


def insert_panels(archive, assets):
    asset = assets[32]
    start = asset["sector"]*2048
    end = start + asset["size"]
    archive[start:end] = warning_sign(archive[start:end])
    asset = assets[40]
    start = asset["sector"]*2048
    data = archive[start:start+asset["size"]]
    _, w, h, bits, palette, original = next(p for p in pages(data) if p[0] == "BR_BOARD01")
    if (w, h, bits) != (256, 128, 4):
        raise ValueError("BR_BOARD01")
    mask = Image.new("L", (w, h))
    draw = ImageDraw.Draw(mask)
    font = ImageFont.truetype("C:/Windows/Fonts/timesbd.ttf", 23)
    draw.text((128, 27), "Fudo's Command Room", font=font, anchor="mm", fill=255)
    if mask.getbbox()[3] > 50 or font.getlength("Fudo's Command Room") > 252:
        raise ValueError("Command room heading overflow")
    indices = bytes(round(value * 15 / 255) for value in mask.tobytes())
    packed = bytes(a | b << 4 for a, b in zip(indices[::2], indices[1::2]))
    offset = start + data.index(original)
    archive[offset:offset+len(packed)] = packed
    for asset_id, name in [(29, "MSSEL"), (613, "RESULT")]:
        asset = assets[asset_id]
        start = asset["sector"]*2048
        data = archive[start:start+asset["size"]]
        if asset_id == 29:
            _, _, _, _, palette, original = next(p for p in pages(data) if p[0] == "TIT")
            offset = start + data.index(original)
            archive[offset:offset+len(original)] = title_credit(original, palette)
        page = next(page for page in pages(data) if page[0] == name)
        _, w, h, bits, palette, original = page
        if (w,h,bits) != (512,512,8):
            raise ValueError(name)
        pixels = bytearray(original)
        for rect in HEADINGS[name]:
            rasterize(pixels, palette, rect)
        offset = start + data.index(original)
        archive[offset:offset+len(pixels)] = pixels
