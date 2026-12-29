# Genesis of Aquarion — translation project

An English fan translation of *Sousei no Aquarion* for PlayStation 2. The tools support the Japanese NTSC release **SLPS-25519, revision 1.01**.

## Contribute

We welcome proofreading and playtesting, especially in later missions and alternate pilot combinations. Please share the mission, character, build number and a screenshot of the problem in the [Retro Trans Discord](https://discord.gg/nZBZfTDfCP).

## Play it

The first English patch, v0.8.0, covers mission dialogue, briefings, menus, pilot profiles, objectives and battle captions. The animated title logo and staff roll remain in Japanese. See [Releases](https://github.com/retro-trans/Genesis-of-Aquarion/releases) for patch availability.

### Apply

You need an unmodified ISO from your own Japanese disc. The build checks the SHA-1 before extracting data.

| Disc | Size | SHA-1 |
| --- | ---: | --- |
| SLPS-25519 rev 1.01 | 2,040,004,608 bytes | `06f398fbe099732ffdef5b250ce56aed5e283af8` |

Use [Retro Trans](https://github.com/retro-trans/retro-trans-tools) **Automatic** with the original ISO and **Latest** when the game appears in the catalog. For manual installation, download `Aquarion-English-v0.8.0.xdelta` from the release and run this command in the folder containing both files.

```powershell
xdelta3 -d -s "Sousei no Aquarion (Japan).iso" "Aquarion-English-v0.8.0.xdelta" "Aquarion EN v0.8.0.iso"
```

The original ISO has SHA-256 `c14f6403d949a489a46fe59796ed3ab06719f16072d8981244c9de2523528e4f`. The English ISO has SHA-256 `876918d8a13ced3cba547269df04d4dcebc5c39b79006150f315456df65f6b2a`.

The source build reads `work/output/Sousei no Aquarion (Japan).iso` and creates `work/output/Aquarion EN v0.8.0.iso`. See [Using these tools](#using-these-tools) for the commands.

## Check the translation

Use the record ID to compare the Japanese source from your disc with the English text. After extraction, run `python -X utf8 tools/debug.py record BR_003.030` to inspect Sophia's history lesson, its voice cues and source fingerprint. The [coverage notes](docs/coverage.md) describe the tested screens and remaining gaps.

## Translate it

Follow the [editing guide](docs/translation.md). Extract the two local source tables, edit the `en` fields in the English JSON files, build with `--from-json` and verify the result. Keep the original IDs, fingerprints and control tokens intact.

## What is here

| Path | Purpose |
| --- | --- |
| [English tables](work/translation/en/) | Executable text and event scripts |
| [Glossary](work/glossary/en.json) | Names, terminology and character notes |
| [Tools](tools/) | Disc extraction, script insertion, graphics and verification |
| [Debug guide](docs/debug_tools.md) | Local headless PCSX2 workflow |
| [Changelog](docs/CHANGELOG.md) | Build history |

## Using these tools

Use Windows, Python 3.11 with Pillow, FFmpeg on PATH, and the Windows Arial Bold and Times New Roman fonts. Run these commands in PowerShell from the repository root. Place the ISO at the path above before extracting.

```powershell
python -m pip install Pillow
New-Item -ItemType Directory -Force work/source,work/output
python -X utf8 tools/aquarion.py --write
python -X utf8 tools/scenes.py --write
python -X utf8 tools/build.py --from-json --write
python -X utf8 tools/verify.py
```

The build requires an unused output filename. For a new build, update `VERSION` in [build.py](tools/build.py). The verifier reads the disc tables, text pointers and movie boundaries back from the ISO.

## Do not sell this

Players supply their own game. Noncommercial forks and further translations are welcome with credit. See the [license](LICENSE.md) for the separate terms covering tools and translated material.

## Credits

| Role | Credit |
| --- | --- |
| Project lead | pow |
| Translation and development assistance | OpenAI Codex |
| Graphics and text rendering | Pillow, Arial Bold and Times New Roman |
| Video processing | FFmpeg |
| Playtesting | Headless PCSX2 |

## Status

The v0.8.0 verifier checked 364 executable records, 2,185 event records and 646 archive entries. Headless playtesting cleared missions 1–3 across development builds and checked save, load and overwrite prompts. Later missions, the ending and real PS2 hardware still need testing. Human proofreading totals are unavailable. See the [changelog](docs/CHANGELOG.md).
