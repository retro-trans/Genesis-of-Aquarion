# Editing the English tables

Use the [build instructions](../README.md#using-these-tools) to extract the source from your own disc. The two source files in `work/source/` contain Japanese text. Keep them local.

1. Find the entry by ID in [scenes.en.json](../work/translation/en/scenes.en.json) for events or [elf.en.json](../work/translation/en/elf.en.json) for menus, profiles and captions. Use `python -X utf8 tools/debug.py record BR_003.030` to compare both languages.
2. Review the adjacent lines for meaning and speaker intent. Edit the `en` field for natural English and character voice, then proofread the result. Keep IDs, hashes, record order, voice tokens and control codes. In JSON, `\n` marks a line break and `\u0000` separates labels in a shared record.
3. Check the [glossary](../work/glossary/en.json) for established names. The JSON build uses the line breaks you supply. Allow up to 39 character units in portrait briefings and 48 in rooms and on maps. The mission 2 radio alerts fit three lines of 25 characters. Wide punctuation takes an extra unit.
4. Update the build version and run `python -X utf8 tools/build.py --from-json --write` followed by `python -X utf8 tools/verify.py`. Replay affected screens and check the final word of each line, prompt highlights and voice transitions.
5. Run `python -X utf8 tools/strip_jp.py` before committing. It verifies the IDs and source hashes and writes only the English fields and identifiers. Commit the two `*.en.json` files. Keep local working text, disc images, emulator files and saves out of Git.

The original working-file mode in the [debug guide](debug_tools.md) requires a separate local set of `*.txt` files. Use `--from-json` for a fresh checkout.
