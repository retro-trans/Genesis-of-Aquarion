"""Repack translated scripts in their existing SFS sector allocations."""
import json
import re
import struct
import textwrap
from collections import defaultdict
from aquarion import ISO, SOURCE, TRANSLATIONS
from scenes import SFS, SCRIPT, glyphs, pack, scene, scripts
from titles import insert_titles
from panels import insert_panels

NAMES = {"ジェローム": "Jerome", "不動": "Fudo", "ソフィア": "Sophia",
         "シルヴィア": "Silvia", "シリウス": "Sirius", "アポロ": "Apollo",
         "麗花": "Reika", "リーナ": "Rena", "ピエール": "Pierre", "ジュン": "Jun",
         "つぐみ": "Tsugumi", "クロエ": "Chloe", "クルト": "Kurt",
         "ジュン、つぐみ": "Jun & Tsugumi", "アナウンス": "Announcement",
         "女子寮の女子": "Girl in the dorm"}

LABELS = {"ケルビム兵": "Cherubim Soldier", "ラーフ": "Rahu",
          "アリアドネ": "Ariadne", "収穫獣": "Harvest Beast", "イタクァ": "Ithaqua",
          "コンテナ": "Container", "ヴーニス": "Vunis", "ヤーダス": "Yadas",
          "ムグンディ": "Mugundi", "ヴリトラ": "Vritra", "バロール": "Balor",
          "高次元量子爆弾": "Quantum Bomb", "アクーパーラ": "Akupara",
          "イグ": "Yig", "ボクルグ": "Bokrug", "輸送機": "Transport",
          "ヴァラーハ": "Varaha", "Ｕｎｋｎｏｗｎ": "Unknown",
          "ラフトンティス": "Laftontis", "ヴァルナ": "Varuna",
          "パワークリスタル": "Power Crystal", "強攻型アクエリオン": "Assault Aquarion",
          "ダオロス": "Daoloth"}


def read_translation(name):
    return (TRANSLATIONS / f"{name}.txt").read_text(encoding="utf-8").splitlines()


def translate(rows, compact):
    objectives = defaultdict(list)
    for line in read_translation("objectives"):
        name, content = line.split(" ", 1)
        body, goal, time = content.rsplit("|", 2)
        objectives["MPS_" + name].append(f"●Mission|{body}||●Clear conditions|{goal}||●Time limit|{time}")
    lines = {path.stem: read_translation(path.stem) for path in TRANSLATIONS.glob("*.txt")
             if SCRIPT.fullmatch(path.stem + ".BIN")}
    for name, batch in lines.items():
        if len(batch) != sum(row["id"].startswith(name + ".") and ".label" not in row["id"] for row in rows):
            raise ValueError(f"Wrong number of lines for {name}")
    for row in rows:
        name, index = row["id"].split(".")
        source = row["jp"]
        if index.startswith("label"):
            translated = []
            for label in source.split("\0"):
                heading, sep, term = label.rpartition("\n")
                if heading and heading != "ＣＯＤＥ－ＮＡＭＥ":
                    raise ValueError(heading)
                translated.append(("CODE NAME\n" if sep else "") + LABELS[term])
            yield dict(id=row["id"], sha256=row["sha256"], en="\0".join(translated))
            continue
        if name in lines:
            body = lines[name][int(index)]
            if source.startswith("●") and name in objectives:
                if objectives[name].pop(0) != body:
                    raise ValueError(f"Objective mismatch {row['id']}")
        elif source.startswith("●"):
            body = objectives[name].pop(0)
        elif source in ("誰もいない\n", "誰もいない……\n"):
            body = "Empty" if "…" not in source else "Empty..."
        elif row["id"] == "BR_002.001":
            body = "Gen Fudo monitors the Elements at all times|through cameras installed around the base."
        else:
            continue
        prefix = ""
        if row["speaker"]:
            prefix = "{3}［" + NAMES[row["speaker"]] + "］{4}\n"
        if row["voices"]:
            prefix += f"{{voice:{row['voices'][0]:03x}}}\n"
        body = body.replace("...", "…").replace(".", "．").replace("-", "－")
        if (name == "MPS_002" and 1 <= int(index) <= 4) or (name == "MPS_003" and int(index) <= 4):
            radio_lines = body.split("|")
            if len(radio_lines) > 3 or any(len(line) + line.count("…") > 25 for line in radio_lines):
                raise ValueError(f"Radio panel overflow {row['id']}")
        if source.startswith("●"):
            mission, goal, time = body.split("||")
            fitted = ["●Mission"]
            for section in (mission.removeprefix("●Mission|"),
                            goal.replace("●Clear conditions|", "●Clear: "),
                            time.replace("●Time limit|", "●Time: ")):
                fitted.extend(textwrap.wrap(section.replace("|", " "), 26, break_long_words=False))
            body = "|".join(fitted)
            if len(fitted) > 10:
                raise ValueError(f"Mission panel overflow {row['id']}")
        body = re.sub(r"(\{005\}\{\w+\})", r"\1  ", body)
        if name.startswith("BR_"):
            # Portrait dialogue starts to the right of the speaker. Room and
            # map dialogue can use the full width of the monitor.
            width = 39 if row["id"] in compact else 48
            lines_out = []
            for paragraph in re.split(r"(\{018\}\{voice:\w+\})", body):
                if "{" in paragraph:
                    lines_out.append(paragraph)
                    continue
                line = paragraph.strip("|").replace("|", " ")
                current = ""
                for word in line.split():
                    candidate = f"{current} {word}".strip()
                    if len(candidate) + sum(c in "．…－" for c in candidate) > width:
                        if not current:
                            raise ValueError(row["id"])
                        lines_out.append(current)
                        current = word
                    else:
                        current = candidate
                if current:
                    lines_out.append(current)
            body = "|".join(lines_out)
        target = prefix + body.replace("|", "\n")
        if source.endswith("\n"):
            target += "\n"
        if re.findall(r"\{.*?\}", source) != re.findall(r"\{.*?\}", target):
            raise ValueError(f"Token mismatch {row['id']}")
        if any(len(re.sub(r"\{.*?\}", "", line)) + sum(c in "．，…－" for c in line) > 50
               for line in target.splitlines()):
            raise ValueError(f"Line width {row['id']}")
        yield dict(id=row["id"], sha256=row["sha256"], en=target)
    if any(objectives.values()):
        raise ValueError("Unmatched objectives")


def encode(text, reverse):
    if "\0" in text:
        return b"".join(encode(part, reverse) for part in text.split("\0"))
    codes = []
    for part in re.split(r"(\{[^}]+\})", text):
        if part.startswith("{voice:"):
            codes.extend([45, int(part[7:-1], 16)])
        elif part.startswith("{"):
            codes.append(int(part[1:-1], 16))
        else:
            codes.extend(reverse[c] for c in part)
    return pack(codes + [0])


def prepare(elf, *, from_json=False):
    font = glyphs(elf)
    reverse = {value: key for key, value in font.items()}
    rows = json.loads((SOURCE / "scenes.json").read_text(encoding="utf-8"))
    updates = {}
    archive_size = 118790144
    reserve = 1000 * 2048
    base = SFS - reserve
    cursor = archive_size
    with ISO.open("rb") as disc:
        disc.seek(base)
        if any(disc.read(reserve)):
            raise ValueError("Expected empty sectors before AQUDATA.SFS")
        archive = bytearray(disc.read(archive_size))
        assets = json.loads((SOURCE / "inventory.json").read_text())["assets"]
        insert_titles(archive, assets, from_json=from_json)
        insert_panels(archive, assets)
        disc.seek(261 * 2048 + 270)
        entry = disc.read(60)
        if entry[33:46] != b"AQUDATA.SFS;1":
            raise ValueError("Wrong directory entry")
        batches = list(scripts(disc, elf))
        compact = set()
        for asset, data, entries in batches:
            if asset["name"].startswith("BR_"):
                for row in entries:
                    ref = row["refs"][0]
                    command = data[ref-6:ref-2]
                    if command in (b"\x04\x04\x00\x08", b"\x04\x04\x00\x10") and data[ref-8] != 0x1c:
                        compact.add(row["id"])
        if from_json:
            english = json.loads((TRANSLATIONS / "scenes.en.json").read_text(encoding="utf-8"))
            if [(r["id"], r["sha256"]) for r in english] != [(r["id"], r["sha256"]) for r in rows]:
                raise ValueError("English scene IDs or source fingerprints do not match")
            for row, target in zip(rows, english, strict=True):
                if re.findall(r"\{.*?\}", row["jp"]) != re.findall(r"\{.*?\}", target["en"]):
                    raise ValueError(f"Token mismatch {row['id']}")
        else:
            english = translate(rows, compact)
        targets = {row["id"]: row for row in english}
        for asset, data, entries in batches:
            if not entries:
                continue
            result = bytearray(data[:entries[0]["offset"]])
            expected = []
            for row in entries:
                target = targets.get(row["id"])
                start = row["offset"]
                raw = data[start:start+row["size"]]
                if ".label" in row["id"]:
                    labels = target["en"].split("\0")
                    for ref, label in zip(row["refs"], labels, strict=True):
                        result[ref:ref+3] = len(result).to_bytes(3, "big")
                        result.extend(encode(label, reverse))
                    expected.append(target["en"])
                    continue
                for ref in row["refs"]:
                    result[ref:ref+3] = len(result).to_bytes(3, "big")
                if target:
                    if target["sha256"] != row["sha256"]:
                        raise ValueError(row["id"])
                    result.extend(encode(target["en"], reverse))
                    expected.append(target["en"])
                else:
                    result.extend(raw)
                    expected.append(row["jp"])
            if result == data:
                continue
            decoded = list(scene(result, asset["name"], font))
            if [r["jp"] for r in decoded] != expected:
                raise ValueError(f"Script readback mismatch {asset['name']}")
            sector = asset["sector"]
            if len(result) > (len(data)+2047)//2048*2048:
                sector = cursor // 2048
                cursor += (len(result)+2047)//2048*2048
                if cursor > archive_size + reserve:
                    raise ValueError("Insufficient disc space")
                archive.extend(bytes(cursor-len(archive)))
            offset = sector * 2048
            archive[offset:offset+len(result)] = result
            old = struct.pack("<4I", len(data), (len(data)+2047)//2048, asset["sector"], 0)
            location = elf.index(old, 0x310000, 0x340000)
            if elf[location-16:location].rstrip(b"\0").decode() != asset["name"]:
                raise ValueError(asset["name"])
            extent = struct.pack("<4I", len(result), (len(result)+2047)//2048, sector, 0)
            elf[location:location+16] = extent
            archive[16*asset["id"]:16*asset["id"]+16] = extent
            print(asset["name"], len(data), "->", len(result))
    updates[base] = archive
    updates[261 * 2048 + 272] = struct.pack("<I", base//2048) + struct.pack(">I", base//2048)
    updates[261 * 2048 + 280] = struct.pack("<I", cursor) + struct.pack(">I", cursor)
    print(len(targets), "translated script records")
    return updates, list(targets.values())
