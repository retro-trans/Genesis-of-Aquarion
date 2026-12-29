"""Read packed dialogue and voice commands from the SFS event scripts."""
import argparse
import hashlib
import json
import re
from collections import Counter
from aquarion import ISO, SOURCE, read_disc, save

SCRIPT = re.compile(r"(BR|MPS)_\d{3}\.BIN")
REFERENCE = re.compile(rb"\x2d\x05(.{3})", re.S)
SFS = 600000 * 2048


def glyphs(elf):
    table = elf[0x3102d0:0x310ea8]
    glyphs = {index: chr(index) for index in range(32, 127)}
    for index in range(0, len(table), 2):
        glyphs[256 + index//2] = table[index:index+2].decode("cp932")
    glyphs[13] = "\n"
    return glyphs


def unpack(data):
    digits = data.hex()
    return [int(digits[i:i+3], 16) for i in range(0, len(digits)-2, 3)]


def pack(codes):
    digits = "".join(f"{code:03x}" for code in codes)
    return bytes.fromhex(digits + "0" * (len(digits) % 2))


def scene(data, name, font):
    references = {}
    for match in REFERENCE.finditer(data):
        if references and match.start() >= min(references):
            break
        target = int.from_bytes(match[1], "big")
        if target:
            references.setdefault(target, []).append(match.start(1))
    offsets = sorted(references)
    if not offsets:
        return
    if max(offsets) >= len(data) or max(map(max, references.values())) >= offsets[0]:
        raise ValueError(name)
    for index, (start, end) in enumerate(zip(offsets, offsets[1:]+[len(data)])):
        raw = data[start:end]
        codes = unpack(raw)
        if pack(codes) != raw[:len(pack(codes))]:
            raise ValueError((name, index, "packing"))
        speaker = ""
        if codes[0] == 3:
            closing = codes.index(4)
            speaker = "".join(font[x] for x in codes[2:closing-1])
        tokens = []
        text = []
        it = iter(codes)
        for code in it:
            if code == 0:
                break
            if code == 45:
                cue = next(it)
                tokens.append(cue)
                text.append(f"{{voice:{cue:03x}}}")
            elif code in (3, 4):
                text.append(f"{{{code}}}")
            elif code in font:
                text.append(font[code])
            else:
                text.append(f"{{{code:03x}}}")
        size = len(pack(codes[:codes.index(0)+1]))
        tail = raw[size:]
        if not any(tail):
            size = len(raw)
        yield dict(id=f"{name[:-4]}.{index:03}", offset=start, size=size,
                   refs=references[start], sha256=hashlib.sha256(raw[:size]).hexdigest(),
                   speaker=speaker, voices=tokens, jp="".join(text),
                   terminated=True, tail=raw[len(pack(codes)):].hex())
        if any(tail):
            sub = start + size
            refs = []
            labels = []
            while any(tail):
                pointer = (end-len(tail)).to_bytes(3, "big")
                matches = [m.start() for m in re.finditer(re.escape(pointer), data[:offsets[0]])
                           if data[m.start()-3] == 7]
                if len(matches) != 1:
                    raise ValueError(f"Missing label pointer {name} at {end-len(tail):#x}")
                refs.extend(matches)
                codes = unpack(tail)
                count = codes.index(0)
                labels.append("".join(font[c] for c in codes[:count]))
                tail = tail[len(pack(codes[:count+1])):]
            yield dict(id=f"{name[:-4]}.label{index:03}", offset=sub, size=end-sub,
                       refs=refs, sha256=hashlib.sha256(data[sub:end]).hexdigest(),
                       speaker="", voices=[], jp="\0".join(labels), terminated=True, tail="")


def scripts(disc, elf):
    font = glyphs(elf)
    catalog = json.loads((SOURCE / "inventory.json").read_text(encoding="utf-8"))
    for asset in catalog["assets"]:
        if SCRIPT.fullmatch(asset["name"]):
            disc.seek(SFS + asset["sector"] * 2048)
            data = disc.read(asset["size"])
            yield asset, data, list(scene(data, asset["name"], font))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--show", default="")
    args = parser.parse_args()
    elf = read_disc()
    rows = []
    with ISO.open("rb") as disc:
        for asset, data, entries in scripts(disc, elf):
            if not entries:
                print("Unresolved", asset["name"])
            rows.extend(entries)
    for row in rows:
        if args.show and row["id"].startswith(args.show):
            print(row["id"], row["jp"].replace("\n", "|"))
    print(len(rows), "script records", Counter(r["speaker"] for r in rows).most_common(15))
    print("Other codes", Counter(re.findall(r"\{[a-f0-9]{3}\}", "".join(r["jp"] for r in rows))))
    if args.write:
        save(SOURCE / "scenes.json", rows)


if __name__ == "__main__":
    main()
