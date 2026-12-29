"""Replace the two opening cards inside their existing MPEG-2 picture spans."""
import json
import re
import subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from aquarion import ISO, SOURCE
from movies import video, packets


def card(name):
    image = Image.new("RGB", (640, 448))
    draw = ImageDraw.Draw(image)
    if name == "AQ_OP":
        for text, size, y in [("Genesis Era, Year 0011", 31, 187),
                              ("Earth After the Great Catastrophe", 39, 248)]:
            font = ImageFont.truetype("C:/Windows/Fonts/times.ttf", size)
            draw.text((320, y), text, font=font, anchor="mm", fill=(235,)*3)
        return image.filter(ImageFilter.GaussianBlur(0.9))
    font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 39)
    for i, (text, color) in enumerate(zip(["M", "E", "R", "G", "E"],
                                         ["#fff294", "#ff75af", "#7cf8a8", "#77d6ff", "#77d6ff"])):
        draw.text((205+i*57, 224), text, font=font, fill=color, anchor="mm")
    return image


def frames(name):
    image = card(name)
    black = Image.new("RGB", image.size)
    for i in range(178 if name == "AQ_OP" else 142):
        if name == "AQ_OP":
            strength = min(1, max(0, (i-3)/40), max(0, (172-i)/28))
        else:
            strength = min(1, max(0, (i-1)/4), max(0, (126-i)/5))
        yield Image.blend(black, image, strength).tobytes()


def pictures(stream):
    positions = [m.start() for m in re.finditer(b"\x00\x00\x01\x00", stream)]
    for pos, end in zip(positions, positions[1:]+[len(stream)]):
        stop = stream.find(b"\x00\x00\x01\xb8", pos, end)
        yield pos, stop if stop >= 0 else end


def encode(name):
    cmd = ["ffmpeg", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "640x448", "-r", "30000/1001", "-i", "pipe:0", "-pix_fmt", "yuv420p",
           "-c:v", "mpeg2video", "-bf", "2", "-g", "18", "-sc_threshold", "1000000000",
           "-q:v", "6", "-f", "mpeg2video", "pipe:1"]
    return subprocess.run(cmd, input=b"".join(frames(name)), capture_output=True, check=True).stdout


def replace(name, data):
    original = b"".join(video(data))
    start = 0 if name == "AQ_OP" else original.index(b"\x00\x00\x01\xb8\x00\x1d\x60\x40")
    encoded = encode(name)
    output = bytearray(original)
    spans = list(pictures(encoded))
    if len(spans) != (178 if name == "AQ_OP" else 142):
        raise ValueError("Unexpected picture count")
    for index, ((pos, end), (new, stop)) in enumerate(zip(pictures(original[start:]), spans)):
        pos += start
        end += start
        if original[pos+4:pos+6] != encoded[new+4:new+6]:
            raise ValueError((name, index, original[pos+4:pos+6].hex(), encoded[new+4:new+6].hex()))
        picture = encoded[new:stop].split(b"\x00\x00\x01\xb3")[0].rstrip(b"\0")
        if len(picture) > end-pos:
            raise ValueError((name, index, len(picture), end-pos))
        output[pos:end] = picture.ljust(end-pos, b"\0")
    result = bytearray(data)
    cursor = 0
    for packet in packets(data):
        length = packet.stop - packet.start
        result[packet] = output[cursor:cursor+length]
        cursor += length
    if cursor != len(output):
        raise ValueError("Packet size mismatch")
    return result


def intertitles():
    updates = {}
    catalog = json.loads((SOURCE / "inventory.json").read_text())
    with ISO.open("rb") as disc:
        for name in ("AQ_OP", "AQ_OP2"):
            entry = next(f for f in catalog["files"] if f["path"] == "MOVIE/" + name + ".PSS")
            offset = entry["lba"]*2048
            disc.seek(offset)
            updates[offset] = replace(name, disc.read(entry["size"]))
    return updates


if __name__ == "__main__":
    for offset, data in intertitles().items():
        print(offset, len(data))
