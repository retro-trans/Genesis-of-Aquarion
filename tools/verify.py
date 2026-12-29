"""Re-read the built ISO via its directory, SFS table and script references."""
import json
import struct
import hashlib
from aquarion import ELF, ISO, SOURCE, TRANSLATIONS, WORK, records
from build import OUTPUT, VERSION, verify
from scenes import glyphs, scene, SCRIPT
from movies import packets, video
from intertitles import pictures


def json_file(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify_movies(disc, source, files):
    for entry in files:
        if not entry["path"].endswith(".PSS"):
            continue
        for stream in (disc, source):
            stream.seek(entry["lba"] * 2048)
        original = source.read(entry["size"])
        current = disc.read(entry["size"])
        name = entry["path"].split("/")[-1]
        if name not in ("AQ_OP.PSS", "AQ_OP2.PSS"):
            if current != original:
                raise ValueError(name)
            continue
        spans = list(packets(original))
        if spans != list(packets(current)):
            raise ValueError("PSS packet boundaries " + name)
        end = 0
        for span in spans:
            if original[end:span.start] != current[end:span.start]:
                raise ValueError("PSS header or non-video packet " + name)
            end = span.stop
        if original[end:] != current[end:]:
            raise ValueError(name)
        before = b"".join(video(original))
        after = b"".join(video(current))
        if list(pictures(before)) != list(pictures(after)):
            raise ValueError("Picture offsets " + name)
        for pos, _ in pictures(before):
            if before[pos:pos+6] != after[pos:pos+6]:
                raise ValueError("Picture order " + name)
        print("Verified", name, "video boundaries and non-video packets")


def main():
    manifest = json_file(WORK / "output" / f"v{VERSION}.json")
    original = json_file(SOURCE / "elf.json")
    translated = json_file(TRANSLATIONS / "elf.en.json")
    scripts = json_file(SOURCE / "scenes.json")
    expected = json_file(TRANSLATIONS / "scenes.en.json")
    inventory = json_file(SOURCE / "inventory.json")
    targets = {r["id"]: r for r in expected}
    source_rows = {r["id"]: r for r in scripts}
    if len(targets) != len(expected):
        raise ValueError("Duplicate script IDs")
    seen = []
    with OUTPUT.open("rb") as disc, ISO.open("rb") as source:
        if hashlib.file_digest(disc, "sha256").hexdigest() != manifest["sha256"]:
            raise ValueError("Build hash mismatch")
        disc.seek(ELF)
        elf = disc.read(3622832)
        verify(elf, original, translated)
        font = glyphs(elf)
        disc.seek(261*2048+270)
        directory = disc.read(60)
        lba, size = struct.unpack_from("<I4xI", directory, 2)
        if directory[33:46] != b"AQUDATA.SFS;1" or struct.unpack_from(">I", directory, 6)[0] != lba:
            raise ValueError("Bad SFS directory")
        if struct.unpack_from(">I", directory, 14)[0] != size or lba*2048+size > 658003*2048:
            raise ValueError("SFS boundary error")
        disc.seek(lba*2048)
        table = disc.read(12288)
        extents = []
        for asset in inventory["assets"]:
            name = asset["name"]
            index = asset["id"]*16
            extent = table[index:index+16]
            length, sectors, sector, flags = struct.unpack("<4I", extent)
            entry = name.encode().ljust(16, b"\0") + extent
            if elf.find(entry, 0x310000, 0x340000) < 0:
                raise ValueError("Table mismatch " + name)
            if flags or sectors != (length+2047)//2048 or (sector+sectors)*2048 > size:
                raise ValueError("Bad size " + name)
            extents.append((sector, sector+sectors))
            disc.seek((lba+sector)*2048)
            data = disc.read(length)
            if SCRIPT.fullmatch(name):
                for row in scene(data, name, font):
                    target = targets[row["id"]]
                    prior = source_rows[row["id"]]
                    if target["sha256"] != prior["sha256"] or prior["voices"] != row["voices"]:
                        raise ValueError("Source or voice mismatch " + row["id"])
                    if prior["refs"] != row["refs"]:
                        raise ValueError("Reference mismatch " + row["id"])
                    if row["jp"] != target["en"]:
                        raise ValueError("Text mismatch " + row["id"])
                    seen.append(row["id"])
            elif name == "WARNING.IGB":
                from panels import warning_sign
                source.seek((600000+asset["sector"])*2048)
                before = source.read(asset["size"])
                if data == before or data != warning_sign(before):
                    raise ValueError("Unexpected warning texture change")
            elif name == "TTLTEX.PIL":
                from textures import pages
                from panels import title_credit
                source.seek((600000+asset["sector"])*2048)
                before = source.read(asset["size"])
                title = next(p for p in pages(before) if p[0] == "TIT")
                current = next(p for p in pages(data) if p[0] == "TIT")
                if current[5] != title_credit(title[5], title[4]) or current[:5] != title[:5]:
                    raise ValueError("Unexpected title credit change")
            elif name == "BRTEX.PIL":
                from textures import pages
                source.seek((600000+asset["sector"])*2048)
                before = source.read(asset["size"])
                board = next(p for p in pages(before) if p[0] == "BR_BOARD01")[-1]
                replaced = next(p for p in pages(data) if p[0] == "BR_BOARD01")[-1]
                if board == replaced or before.replace(board, replaced, 1) != data:
                    raise ValueError("Unexpected briefing texture change")
            elif not name.startswith(("MIS", "MS_NAME_")) and name not in ("TTLTEX.PIL", "RESTEX.PIL"):
                source.seek((600000+asset["sector"])*2048)
                if source.read(asset["size"]) != data:
                    raise ValueError("Unrelated data changed " + name)
        verify_movies(disc, source, inventory["files"])
        extents.sort()
        if any(end > next_start for (_, end), (next_start, _) in zip(extents, extents[1:])):
            raise ValueError("Overlapping SFS entries")
    if seen != [r["id"] for r in scripts]:
        raise ValueError("Coverage mismatch")
    print(f"Verified {len(original)} ELF records, {len(seen)} script records and {len(extents)} SFS entries.")


if __name__ == "__main__":
    main()
