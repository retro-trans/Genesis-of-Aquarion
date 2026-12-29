"""Build the English ELF in the original disc extent. Default mode is a dry run."""
import argparse
import hashlib
import json
import shutil
import struct
import textwrap
from collections import Counter

from aquarion import BASE, ELF, ISO, SOURCE, TRANSLATIONS, WORK, read_disc, records, save

from insert_scenes import prepare
from intertitles import intertitles
from card_layout import patch_summary

VERSION = "0.1.22"
OUTPUT = WORK / "output" / f"Aquarion EN v{VERSION}.iso"
WARNING = ('Accessing the PS2 memory card.|Turning off or resetting the PS2,|or inserting or removing the card|or controller may corrupt your data.')
POOLS = {"profile": (0x30a958, 0x30c0b0), "voice": (0x30c2d0, 0x30d570)}


def translations(rows):
    texts = {}
    for section in ("card", "menu", "stage", "profile", "voice"):
        lines = (TRANSLATIONS / f"{section}.txt").read_text(encoding="utf-8").splitlines()
        for index, line in enumerate(lines):
            if section == "menu":
                index, line = line.split(" ", 1)
                index = int(index)
            key = f"{section}.{index:03}"
            if key in texts:
                raise ValueError(key)
            texts[key] = line
    if texts.keys() != {row["id"] for row in rows}:
        raise ValueError("Mismatched record IDs")
    for row in rows:
        key = row["id"]
        source = row["jp"]
        text = texts[key]
        if key in ("menu.038", "menu.039"):
            text += " "
        if key.startswith("menu") and 10 <= int(key[-3:]) <= 20:
            text = " " * (2 * (len(source) - len(source.lstrip("　")))) + text.lstrip()
        if key == "menu.026":
            # Each row draws nine ASCII glyphs on the left and nine on the right.
            labels = text.split("|")
            if len(labels) != 5 or labels[-1] or any(not 10 <= len(line) <= 18 for line in labels[:-1]):
                raise ValueError("Key configuration label overflow")
        if not source and text == "-":
            text = ""
        if bool(text) != bool(source):
            raise ValueError(key)
        if "ＹＥＳ" in source:
            choice = source[source.rfind("\n"):]
            if key.startswith("card"):
                choice = "ＹＥＳ　　ＮＯ"
                text = text.replace("{choice}", "|" * (source.count("\n") - text.count("|")) + "{choice}")
            if text.count("{choice}") != 1:
                raise ValueError(key)
            text = text.replace("{choice}", choice)
        text = text.replace("{warning}", WARNING)
        if key.startswith("voice"):
            text = textwrap.fill(text, width=32, break_long_words=False)
        if key.startswith("profile") and len(source) >= 15:
            width = 23
            text = "\n".join(textwrap.fill(line, width, break_long_words=False)
                             for line in text.split("|"))
            if "\n\n" not in source and len(text.splitlines()) > 4:
                raise ValueError(f"Skill description overflow {key}")
        text = text.replace("|", "\n")
        for token in ("○", "ＹＥＳ", "ＮＯ"):
            if source.count(token) != text.count(token):
                raise ValueError(f"{key} changed {token}")
        yield dict(id=key, sha256=row["sha256"], en=text)


def encode(row, text):
    if any(ord(c) < 32 and c != "\n" for c in text):
        raise ValueError(row["id"])
    return bytes.fromhex(row["prefix"]) + text.replace("\n", "\r").encode("cp932") + b"\0"


def rebuild(data, rows, english):
    result = bytearray(data)
    cursors = {group: bounds[0] for group, bounds in POOLS.items()}
    shared = {}
    for row, translated in zip(rows, english, strict=True):
        key = row["id"]
        group = key.split(".")[0]
        if (key, row["sha256"]) != (translated["id"], translated["sha256"]):
            raise ValueError(f"Stale source {key}")
        value = encode(row, translated["en"])
        if group in POOLS:
            original = row["offset"]
            if original not in shared:
                offset = cursors[group]
                shared[original] = (offset, value)
                cursors[group] = (offset + len(value) + 1) & ~1
                if cursors[group] > POOLS[group][1]:
                    raise ValueError(f"{key} pool overflow")
            offset, expected = shared[original]
            if expected != value:
                raise ValueError(f"Shared string mismatch {key}")
            struct.pack_into("<I", result, row["pointer"], offset + BASE)
        else:
            offset = row["offset"]
            if offset + len(value) > row["limit"]:
                raise ValueError(f"{key} needs {len(value)} bytes, has {row['limit']-offset}")
            old = encode(row, row["jp"])
            if data[offset:offset+len(old)] != old:
                raise ValueError(key)
            if any(data[offset+len(old):offset+len(value)]):
                raise ValueError(f"{key} would overwrite data")
        result[offset:offset+len(value)] = value
    print("Pool ends", {key: hex(value) for key, value in cursors.items()})
    patch_summary(result)
    return result


def verify(data, rows, english):
    from card_layout import changes
    for address, _, expected in changes():
        offset = address - BASE
        if data[offset:offset+len(expected)] != expected:
            raise ValueError(f"Save summary readback mismatch at {address:#x}")
    actual = list(records(data))
    for original, current, target in zip(rows, actual, english, strict=True):
        for field in ("id", "prefix", "speaker", "voice"):
            if current.get(field) != original.get(field):
                raise ValueError(f"{original['id']} field {field}")
        if current["jp"] != target["en"]:
            raise ValueError(f"Readback mismatch {original['id']}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--from-json", action="store_true", help="Use the checked-in English tables")
    args = parser.parse_args()
    data = read_disc()
    rows = list(records(data))
    if rows != json.loads((SOURCE / "elf.json").read_text(encoding="utf-8")):
        raise ValueError("Re-extract source")
    if args.from_json:
        english = json.loads((TRANSLATIONS / "elf.en.json").read_text(encoding="utf-8"))
    else:
        english = list(translations(rows))
    result = rebuild(data, rows, english)
    updates, scenes = prepare(result, from_json=args.from_json)
    updates.update(intertitles())
    verify(result, rows, english)
    print(Counter(row["id"].split(".")[0] for row in rows))
    for row in english:
        if row["id"] in ("voice.003", "profile.013", "card.018", "menu.000"):
            print(row["id"], row["en"])
    if not args.write:
        return
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    with ISO.open("rb") as source, OUTPUT.open("xb") as output:
        shutil.copyfileobj(source, output, 4*1024*1024)
        output.seek(ELF)
        output.write(result)
        for offset, value in updates.items():
            output.seek(offset)
            output.write(value)
    with OUTPUT.open("rb") as disc:
        disc.seek(ELF)
        verify(disc.read(len(data)), rows, english)
        for offset, value in updates.items():
            disc.seek(offset)
            if disc.read(len(value)) != value:
                raise ValueError(f"Readback failed at {offset:#x}")
        disc.seek(0)
        digest = hashlib.file_digest(disc, "sha256").hexdigest()
        print(OUTPUT, digest)
    if not args.from_json:
        save(TRANSLATIONS / "elf.en.json", english)
        save(TRANSLATIONS / "scenes.en.json", scenes)
    save(WORK / "output" / f"v{VERSION}.json",
         dict(version=VERSION, sha256=digest, executable=len(english), scripts=len(scenes)))


if __name__ == "__main__":
    main()
