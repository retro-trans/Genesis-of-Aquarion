"""Inspect the video stream of a PSS without decoding game audio."""
import argparse
import json
import subprocess
from aquarion import ISO, SOURCE, WORK


def packets(data):
    pos = 0
    while pos < len(data):
        if data[pos:pos+4] == b"\x00\x00\x01\xba":
            pos += 14 + (data[pos+13] & 7)
        elif data[pos:pos+4] == b"\x00\x00\x01\xb9":
            break
        elif data[pos:pos+3] == b"\x00\x00\x01":
            end = pos + 6 + int.from_bytes(data[pos+4:pos+6], "big")
            if data[pos+3] == 0xe0:
                yield slice(pos+9+data[pos+8], end)
            pos = end
        else:
            raise ValueError(f"Unexpected packet at {pos:#x}")


def video(data):
    for packet in packets(data):
        yield data[packet]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("--interval", type=int, default=2)
    args = parser.parse_args()
    catalog = json.loads((SOURCE / "inventory.json").read_text())
    entry = next(f for f in catalog["files"] if f["path"] == "MOVIE/" + args.name + ".PSS")
    with ISO.open("rb") as disc:
        disc.seek(entry["lba"]*2048)
        stream = b"".join(video(disc.read(entry["size"])))
    dest = WORK / "ui" / args.name
    dest.mkdir(exist_ok=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-n", "-f", "mpegvideo", "-i", "pipe:0",
                    "-vf", f"fps=1/{args.interval},scale=320:224", "-an", str(dest / "%03d.png")],
                   input=stream, check=True)


if __name__ == "__main__":
    main()
