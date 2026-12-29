"""Inspect indexed PIL textures, including the game's font pages."""
import argparse
import json
import struct
from pathlib import Path
from PIL import Image
from aquarion import ISO, SOURCE, WORK
from scenes import SFS


def pages(data):
    cursor = 16
    for index in range(struct.unpack_from("<I", data)[0]):
        w, h, bits, count = struct.unpack_from("<HHHH", data, cursor)
        name = data[cursor+8:cursor+24].split(b"\0")[0].decode("ascii")
        start = cursor + 32 + count * 4
        end = start + w*h*bits//8
        if bits not in (4, 8) or count != 2**bits or end > len(data):
            raise ValueError((name, cursor))
        yield name, w, h, bits, data[cursor+32:start], data[start:end]
        cursor = end
    if cursor != len(data):
        raise ValueError("Unparsed PIL bytes")


def single(data, name):
    w, h, bits, count, pal, start = struct.unpack_from("<HHHHII", data)
    if count != 2**bits or len(data) != start + w*h*bits//8:
        raise ValueError(name)
    return name, w, h, bits, data[pal:start], data[start:]


def render(page):
    name, w, h, bits, palette, pixels = page
    if bits == 4:
        pixels = bytes(index for byte in pixels for index in (byte & 15, byte >> 4))
    image = Image.frombytes("P", (w, h), pixels)
    palette = [palette[i:i+4] for i in range(0, len(palette), 4)]
    if bits == 8 and not name.endswith(".PIM"):
        palette = [palette[(i & ~24) | ((i & 8)<<1) | ((i & 16)>>1)] for i in range(256)]
    image.putpalette(bytes(c for rgba in palette for c in rgba[:3]))
    return image


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--name", default="")
    args = parser.parse_args()
    catalog = json.loads((SOURCE / "inventory.json").read_text(encoding="utf-8"))
    out = WORK / "ui/textures"
    if args.write:
        out.mkdir(exist_ok=True)
    with ISO.open("rb") as disc:
        for asset in catalog["assets"]:
            if not asset["name"].endswith(".PIL") and not asset["name"].startswith(("MIS", "MS_NAME_")):
                continue
            disc.seek(SFS + asset["sector"]*2048)
            data = disc.read(asset["size"])
            images = pages(data) if asset["name"].endswith(".PIL") else [single(data, asset["name"])]
            for page in images:
                if args.name in page[0]:
                    print(asset["name"], *page[:4])
                    if args.write:
                        render(page).save(out / f"{asset['id']}-{page[0]}.png")


if __name__ == "__main__":
    main()
