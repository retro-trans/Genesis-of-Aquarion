"""SLPS-25519 revision 1.01. Run from the project directory."""
import argparse
import hashlib
import json
import re
import struct
from pathlib import Path

WORK = Path("work")
ISO = WORK / "output/Sousei no Aquarion (Japan).iso"
SHA1 = "06f398fbe099732ffdef5b250ce56aed5e283af8"
BASE = 0xfff80
ELF = 295 * 2048
SOURCE = WORK / "source"
TRANSLATIONS = WORK / "translation/en"


def read_disc():
    with ISO.open("rb") as disc:
        if hashlib.file_digest(disc, "sha1").hexdigest() != SHA1:
            raise ValueError("Unexpected source disc")
        disc.seek(ELF)
        return disc.read(3622832)


def records(data):
    for group, start, count, stride in [
        ("profile", 0x30c0b0, 136, 4), ("voice", 0x30d570, 132, 8)
    ]:
        for index in range(count):
            slot = start + index * stride
            if group == "voice":
                speaker, voice = struct.unpack_from("<HH", data, slot)
                if voice != (0 if index == 59 else 269 + index):
                    raise ValueError("Invalid voice index")
                slot += 4
            offset = struct.unpack_from("<I", data, slot)[0] - BASE
            raw = data[offset:data.index(0, offset)]
            prefix = b""
            if group == "profile":
                prefix = raw[:2]
                if prefix != b"\x10\x06" or not 0x30a958 <= offset < start:
                    raise ValueError("Invalid profile")
            elif not 0x30c2d0 <= offset < start:
                raise ValueError("Invalid voice pointer")
            row = dict(id=f"{group}.{index:03}", pointer=slot, offset=offset,
                       prefix=prefix.hex(), jp=raw[len(prefix):].decode("cp932").replace("\r", "\n"),
                       sha256=hashlib.sha256(raw).hexdigest())
            if group == "voice":
                row.update(speaker=speaker, voice=voice)
            yield row
    for section, positions in {
        "card": "319120 319150 319220 319330 319440 319510 3195a0 319640 3196b0 319720 319740 319770 3197c0 319840 3198e0 319970 319a50 319b10 319b70 319c40 319d10 319da0 319e10 319e40 319e70 319ea0 319ed0 319f10 319f50 319f90 319fe0 31a000 31a060 31a0e0 31a120 31a140 31a180",
        "stage": "31a1d8 31a1e8 31a1f8 31a208 31a218 31a228 31a240 31a258 31a268 31a278 31a288 31a2a0 31a2b8 31a2d0 31a2e8 31a2f8 31a308 31a318 31a328 31a338 31a348 31a358 31a368 31a378 31a388 31a3a0",
        "menu": "3076a0 307750 307770 3077c0 3089c0 308a00 30a8c0 30a900 30a940 30a958 30f020 30f038 30f048 30f060 30f080 30f090 30f0a0 30f0b8 30f0c8 30f0e0 30f108 30f120 30f3d8 30f3e0 30f3e8 30f3f0 30f650 30f6d0 30f6f0 30f760 30f7d0 30ff20 30ff80 30ffe0 310000 310018 310058 310068 31a410 31a438 31a448 31a450 31a458 31a470 31a490",
    }.items():
        offsets = [int(value, 16) for value in positions.split()]
        for index, (offset, limit) in enumerate(zip(offsets, offsets[1:])):
            if offset == 0x30f7d0:
                offset = 0x30ff78
                limit = 0x30ff80
            if offset in (0x307750, 0x308a00, 0x30a958, 0x30f120, 0x30f3f0, 0x30f6d0, 0x310018, 0x310068, 0x31a448, 0x31a450):
                continue
            if offset == 0x3077c0:
                continue
            if offset == 0x319120:
                limit = 0x319140
            if offset == 0x30ff20:
                limit = 0x30ff78
            if offset == 0x307770:
                limit = 0x3077b0
            if offset == 0x3089c0:
                limit = 0x3089f0
            start = offset + 2 if data[offset] == 16 else offset
            raw = data[offset:data.index(0, start)]
            prefix = raw[:start-offset]
            if offset == 0x3076a0:
                prefix = raw[:raw.index(4)+1]
            yield dict(id=f"{section}.{index:03}", offset=offset, limit=limit,
                       prefix=prefix.hex(), jp=raw[len(prefix):].decode("cp932").replace("\r", "\n"),
                       sha256=hashlib.sha256(raw).hexdigest())


    for index, offset in enumerate((0x319a10, 0x319a30), 36):
        raw = data[offset:data.index(0, offset)]
        yield dict(id=f"card.{index:03}", offset=offset, limit=offset+32, prefix="",
                   jp=raw.decode("cp932").replace("\r", "\n"),
                   sha256=hashlib.sha256(raw).hexdigest())


def inventory(data):
    with ISO.open("rb") as disc:
        def read(lba, length):
            disc.seek(lba * 2048)
            return disc.read(length)

        def directory(lba, length, path=""):
            block = read(lba, length)
            pos = 0
            while pos < len(block):
                size = block[pos]
                if not size:
                    pos += 2048 - pos % 2048
                    continue
                entry = block[pos:pos+size]
                pos += size
                name = entry[33:33+entry[32]]
                if name in (b"\0", b"\1"):
                    continue
                name = path + name.decode().split(";")[0]
                sector, length_bytes = struct.unpack_from("<I4xI", entry, 2)
                if entry[25] & 2:
                    yield from directory(sector, length_bytes, name + "/")
                else:
                    yield dict(path=name, lba=sector, size=length_bytes)

        root = struct.unpack_from("<I4xI", read(16, 2048), 158)
        files = list(directory(*root))
        archive = next(entry for entry in files if entry["path"] == "AQUDATA.SFS")
        table = read(archive["lba"], 12288)
        names = {}
        for position in range(0x310000, 0x340000, 32):
            name = data[position:position+16].rstrip(b"\0")
            if re.fullmatch(rb"[\w.]+", name):
                names[data[position+16:position+32]] = name.decode()
        assets = []
        end = 6
        for index in range(0, len(table), 16):
            entry = table[index:index+16]
            if entry == bytes(16):
                break
            size, sectors, sector, flags = struct.unpack("<4I", entry)
            if sector != end or sectors != (size+2047)//2048 or flags:
                raise ValueError(f"Invalid extent at {index}")
            end += sectors
            assets.append(dict(id=index//16, name=names[entry], size=size, sector=sector))
        if end * 2048 != archive["size"] or any(table[index:]):
            raise ValueError("Archive coverage mismatch")
        return dict(sha1=SHA1, files=files, assets=assets)


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--show", default="")
    args = parser.parse_args()
    data = read_disc()
    assets = inventory(data)
    rows = list(records(data))
    for row in rows:
        if args.show and row["id"].startswith(args.show):
            print(row["id"], row.get("speaker", ""), row["jp"].replace("\n", "|"))
        raw = bytes.fromhex(row["prefix"]) + row["jp"].replace("\n", "\r").encode("cp932")
        if hashlib.sha256(raw).hexdigest() != row["sha256"]:
            raise ValueError(row["id"])
    print(len(assets["files"]), "disc files,", len(assets["assets"]), "assets,", len(rows), "records")
    if args.write:
        save(SOURCE / "inventory.json", assets)
        save(SOURCE / "elf.json", rows)


if __name__ == "__main__":
    main()
