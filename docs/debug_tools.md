# Headless PS2 debugging

Install the runner and supply your own BIOS locally. The project uses the headless-emu PCSX2 fork at 07b26a408735526c66f602a071da45635cdcc390. The runner lives in work/emulator/pcsx2/out/pcsx2-gsrunner. It uses a temporary profile, with speaker playback disabled. The BIOS path defaults to Documents/PCSX2/bios/scph39001.bin. Run from the project root with Python 3.11 and Pillow.

```powershell
python -X utf8 tools/aquarion.py
python -X utf8 tools/scenes.py --show MPS_027
python -X utf8 tools/debug.py record MPS_027.001
python -X utf8 tools/debug.py record card.018
python -X utf8 tools/debug.py play 0.1.22 boot-check 600 400 100 6:left 20 6:circle
python -X utf8 tools/debug.py play 0.1.10 info-check load:v110_controls 260 8:circle 240 8:select 80 8:circle 90
python -X utf8 tools/debug.py play 0.1.22 card-check 600 600 180 160 --storage work/emulator/test-card
python -X utf8 tools/debug.py play original trace-check 600 180 watch:0x419af0 until:400 clear
```

Use a new run name for each invocation. The last frame from each step goes under work/ui with a numbered PNG. The player supports save, load, read, watch, break, until, trace and clear commands. The memory read syntax is read:address,size. Address 0x419af0 is card.018. A read watchpoint at boot stopped at EE 0x1ee4b8, an unsigned byte load. The packed decoder at 0x1ee420 alternates the high and low 12-bit values of each byte triplet. The game uses its own ASCII glyphs and proportional advances. Dialogue uses 0x02d followed by the voice ID, so the build uses the full-width hyphen for literal hyphens.

## Local checkpoints

- v110_title and v110_menu are at the title menu. v110_intro is at Reika's first line and v110_controls is at the first tutorial. The persistent card test used work/emulator/card110. The --storage argument creates or uses a virtual card in the specified folder.

- v010_boot, v010_title, v010_route and v010_mission are original disc checkpoints at the card prompt, title, New Game loading and opening battle.
- v012_intro, v012_advance, v012_brief, v012_menu, v012_opt, v012_next, v012_tut and v012_controls follow the opening battle through the first tutorial.
- v013_controls, v014_controls, v015_controls, v016_controls and v017_controls are first mission movement prompts. The corresponding intro states are at Reika's first line. Use matching builds only.

## Rebuild

Run the commands below from the project root. The source ISO stays in work/output. Extraction and build commands default to inspection. Use --write to refresh the local JSON or create a new ISO. Bump the version in tools/build.py before creating a new build. The two opening cards require ffmpeg on PATH and Windows Times New Roman and Arial Bold.

```powershell
python -X utf8 tools/aquarion.py --write
python -X utf8 tools/scenes.py --write
python tools/textures.py --name MS_NAME_ --write
python tools/movies.py AQ_OP --interval 4
python -X utf8 tools/build.py --from-json
python -X utf8 tools/build.py --from-json --write
python -X utf8 tools/verify.py
```

For a local patch round trip, create and apply the patch using xdelta3 on PATH. Use an unused path for the result. The two SHA-256 values should match.

```powershell
xdelta3 -e -s 'work/output/Sousei no Aquarion (Japan).iso' 'work/output/Aquarion EN v0.1.22.iso' 'work/output/Aquarion EN v0.1.22.xdelta'
xdelta3 -d -s 'work/output/Sousei no Aquarion (Japan).iso' 'work/output/Aquarion EN v0.1.22.xdelta' 'work/source/test.iso'
Get-FileHash 'work/source/test.iso','work/output/Aquarion EN v0.1.22.iso'
```

The original working-file mode reads work/translation/en/*.txt when you omit --from-json. A fresh checkout uses the English JSON tables. The vertical bar represents a line break. BR and MPS rows follow source order, with the original speaker and first voice command inserted automatically. Any further voice changes retain their tokens. Source JSON contains Japanese and stays local. The generated English JSON carries record IDs and source hashes. The archive has a second copy of the file extent table in the ELF. Both copies must match.

The patched archive begins at sector 599000 in verified zero padding. Larger scripts are appended within the space before AQUSOUND.SFS. The disc size, executable extent, movie sectors and sound archive offsets stay fixed. The new archive start and changed script lengths require real PS2 testing, especially on hardware with different disc seek timing or memory limits.
