"""Rasterize translated mission labels in the original indexed PIM format."""
from PIL import Image, ImageDraw, ImageFont
import json
from aquarion import TRANSLATIONS
from textures import single


def title_bitmap(label, width=512):
    image = Image.new("L", (width, 64))
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype("C:/Windows/Fonts/times.ttf", 36 if width == 512 else 24)
    if font.getlength(label) > width - 10:
        raise ValueError(label)
    left, top, right, bottom = draw.textbbox((0, 0), label, font=font)
    baseline = 62 if width == 512 else 40
    draw.text(((width-right+left)//2-left, baseline-bottom), label, fill=255, font=font)
    if image.getbbox()[1] < (26 if width == 512 else 18):
        raise ValueError(label)
    return image


def insert_titles(archive, assets, *, from_json=False):
    if from_json:
        rows = json.loads((TRANSLATIONS / "elf.en.json").read_text(encoding="utf-8"))
        names = [row["en"] for row in rows if row["id"].startswith("stage.")]
    else:
        names = (TRANSLATIONS / "stage.txt").read_text(encoding="utf-8").splitlines()
    for index in range(24):
        asset = assets[130+index]
        if asset["name"] != f"MIS{index+1:02}TITLE.PIM":
            raise ValueError(asset)
        start = asset["sector"]*2048
        data = archive[start:start+asset["size"]]
        name, width, height, bits, palette, pixels = single(data, asset["name"])
        if (width, height, bits) != (512, 64, 4):
            raise ValueError(name)
        mask = title_bitmap(names[index])
        alpha = palette[3::4]
        lookup = [min(range(16), key=lambda i: abs(alpha[i]*2-value)) for value in range(256)]
        indices = bytes(lookup[c] for c in mask.tobytes())
        packed = bytes(a | b << 4 for a, b in zip(indices[::2], indices[1::2]))
        cut = 26*width//2
        archive[start+80+cut:start+len(data)] = packed[cut:]
        asset = assets[197+index]
        if asset["name"] != f"MS_NAME_{index+1:02}.PIM":
            raise ValueError(asset)
        start = asset["sector"]*2048
        data = archive[start:start+asset["size"]]
        name, width, height, bits, palette, pixels = single(data, asset["name"])
        if (width, height, bits) != (256, 64, 8):
            raise ValueError(name)
        mask = title_bitmap(names[index], width)
        alpha = palette[3::4]
        lookup = [min(range(256), key=lambda i: abs(alpha[i]*2-value)) for value in range(256)]
        indices = bytes(lookup[c] for c in mask.tobytes())
        cut = 18*width
        archive[start+1040+cut:start+len(data)] = indices[cut:]


if __name__ == "__main__":
    labels = (TRANSLATIONS / "stage.txt").read_text(encoding="utf-8").splitlines()
    for i, text in enumerate(labels[:24]):
        print(i+1, text, title_bitmap(text).getbbox(), title_bitmap(text, 256).getbbox())
