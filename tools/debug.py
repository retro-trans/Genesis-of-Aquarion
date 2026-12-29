"""Record lookup, original/English comparison and headless PS2 inspection."""
import argparse
import json
import sys
import tempfile
from pathlib import Path
from aquarion import WORK, SOURCE, TRANSLATIONS, BASE, ISO


def lookup(key):
    for name in ("elf", "scenes"):
        rows = json.loads((SOURCE / f"{name}.json").read_text(encoding="utf-8"))
        for row in rows:
            if row["id"] == key:
                english = json.loads((TRANSLATIONS / f"{name}.en.json").read_text(encoding="utf-8"))
                translation = next((r for r in english if r["id"] == key), None)
                if translation and row["sha256"] != translation["sha256"]:
                    raise ValueError("Stale translation")
                if name == "elf":
                    row["address"] = hex(row["offset"] + BASE)
                row["en"] = translation["en"] if translation else None
                print(json.dumps(row, ensure_ascii=False, indent=2))
                return
    raise ValueError(key)


def play(args):
    root = WORK / "emulator/pcsx2"
    sys.path.insert(0, str(root / "pcsx2-gsrunner"))
    from headless import Session
    tempfile.tempdir = str((WORK / "emulator").resolve())
    runner = root / "out/pcsx2-gsrunner/pcsx2-gsrunner.exe"
    bios = Path.home() / "Documents/PCSX2/bios/scph39001.bin"
    disc = ISO if args.version == "original" else WORK / "output" / f"Aquarion EN v{args.version}.iso"
    output = WORK / "ui" / args.run
    output.mkdir()
    with Session(bios, disc, runner=runner, storage=args.storage) as game:
        print("Disc", game.game)
        for i, action in enumerate(args.actions):
            command, _, parameter = action.partition(":")
            if command == "load":
                game.load_state((WORK / "emulator/states" / (parameter+".p2s")).resolve())
            elif command == "save":
                dest = WORK / "emulator/states" / (parameter+".p2s")
                if dest.exists():
                    raise FileExistsError(dest)
                game.save_state(dest.resolve())
            elif command == "read":
                address, size = parameter.split(",")
                print(game.read_memory(int(address, 0), int(size, 0)).hex())
            elif command == "watch":
                game.set_watchpoint(int(parameter, 0), 1, "read")
            elif command == "break":
                game.set_breakpoint(int(parameter, 0))
            elif command == "clear":
                game.clear_breakpoints()
            elif command == "until":
                print(game.run_until_breakpoint(max_frames=int(parameter)))
                print(game.get_registers())
            elif command == "trace":
                print(game.trace(int(parameter)))
            else:
                image, _, _ = game.step(int(command), parameter or ())
                if image:
                    image.save(output / f"{i:03}.png")
            print(i, action, game.status())


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_subparsers(dest="mode", required=True)
    inspect = modes.add_parser("record")
    inspect.add_argument("id")
    session = modes.add_parser("play")
    session.add_argument("version")
    session.add_argument("run")
    session.add_argument("actions", nargs="+")
    session.add_argument("--storage", type=Path, help="Dedicated virtual memory card directory")
    args = parser.parse_args()
    if args.mode == "record":
        lookup(args.id)
    else:
        play(args)


if __name__ == "__main__":
    main()
