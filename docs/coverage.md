# Genesis of Aquarion English patch v0.1.10

The target is the Japanese PS2 release of Sousei no Aquarion, SLPS-25519, revision 1.01. The original ISO is 2,040,004,608 bytes. Its SHA-1 is `06f398fbe099732ffdef5b250ce56aed5e283af8`.

## Translation coverage

| Resource | English records | Disc readback |
| --- | ---: | ---: |
| BR_001–024 briefings, optional conversations and enemy labels | 1,448 | 1,448 |
| MPS_001–024 and MPS_027 prologue, combat, tutorials, objectives, branches and ending | 737 | 737 |
| Memory card and controller messages | 36 | 36 |
| Menu prompts, controls and results | 31 | 31 |
| Stage names | 25 | 25 |
| Pilot profiles, skills, attacks and descriptions | 120 | 120 |
| Voice captions | 132 | 132 |
| Empty profile slots retained | 16 | 16 |
| **Total** | **2,545** | **2,545** |

The 2,185 script records include 26 label groups and 1,988 voiced records with 2,086 voice cues. The two mission title image sets contain 24 images each. Eleven headings were replaced on the mission selection and results screens. The opening date card in AQ_OP.PSS and merge cue in AQ_OP2.PSS have English artwork. The original voices play with English captions.

The local source tables in work/source and the English tables in work/translation/en pair each record ID with a source fingerprint. The build checks control tokens, speaker tags, glyphs, text lengths and storage bounds. The verifier follows the actual pointers on disc, checks all 646 archive entries and compares the two file tables. It also checks the video picture offsets, packet headers and non-video payloads.

## Review and wording

The translation used adjacent dialogue and speaker identities for accuracy, followed by edits for natural speech and character voice, then proofreading and layout checks. The disc readback counts measure insertion coverage. A separate line-by-line review log is unavailable. The glossary in work/glossary/en.json records names and terms. Vunis, Yadas, Mugundi and Laftontis are provisional romanizations. The opening date uses “Genesis Era” and the key configuration screen uses “SuperMove” to fit nine characters.

The game already provides proportional ASCII glyphs. Briefings use a 37-character wrap target with extra space for wide punctuation. Mission panels use 26-character lines and up to ten lines. The battle dialogue limit is 50 character units including extra width for full-width punctuation. Profile and voice text use 28–29 and 32 characters per line respectively. These are build limits based on sampled screens. The UI coordinate map in work/ui/v110.json uses 597 × 448 captures.

## Remaining Japanese and unverified resources

- The title logo, copyright line and Japanese staff credits in MOVIE/AQ_STF.PSS retain their original artwork. The credits include Japanese role labels. The video inspection used sampled frames. AQ_START.PSS showed the launch sequence.
- BR_000.BIN and MPS_000.BIN appear to be old development resources. Neither is listed in the numbered mission routing table. BR_000 has 51 candidate references in a different format. MPS_000 contains four candidate strings at 0x840, 0x869, 0x8a5 and 0x8e4. The current glyph map cannot decode these reliably. Both files remain in Japanese. A matching older font table or evidence of an active route would help resolve them.
- MPS_027.011 is a translated template objective in the source. Its display during normal play is unconfirmed.
- AQUDATA2.SFS contains a repeated 32 MiB pattern. Its purpose is unconfirmed. No additional script table was identified there.

## Playtesting

All emulator checks used headless PCSX2 with speaker playback disabled. A fresh v0.1.10 boot with a dedicated virtual card reached Options, Key Config, New Game, the prologue, the briefing, the first tutorial and the mission panel. Selecting No returned to combat. See v110-keys.png, v110-mission.png, v110-brief9.png, v110-info.png and v110-return.png in work/ui.

The v0.1.8 no-card test showed the English startup prompt. The v0.1.9 card test showed the English empty-card Continue message. The first English video card appeared in PCSX2. Both English cards were also decoded with FFmpeg. Ordinary save creation and loading an existing save still need testing.

Four mission 24 records were previewed in the prologue dialogue renderer using temporary memory changes. The preview images show the prologue's character portraits. These checks cover text fit only. To reproduce, load v110_intro, check the second dialogue pointer at 0xf52fdd for 000413, place the packed record in unused space at 0xf53630 and redirect that pointer to 000790. Advance 220 frames, press Circle for eight and capture after 94 more frames. The preview files are v110-preview-MPS_024.021, .025, .026 and .037.

The normal routes through missions 2–24, alternate outcomes, results, mission selection, level-up menus and ending progression remain untested. A campaign save near the final mission would allow direct checks of the ending and clear-data menus.

## Disc and hardware

The rebuild moved AQUDATA.SFS from sector 600000 to 599000 within verified empty space. Enlarged scripts fit before the sound archive. The disc length, executable extent and movie file positions are fixed. The opening card edits preserve the original MPEG-2 picture lengths using zero padding.

Real PS2 testing remains outstanding. The archive relocation, increased script lengths and modified MPEG-2 pictures could affect disc streaming, runtime buffers or the hardware decoder. The headless test covers the initial boot and first mission only.

The v0.1.10 xdelta applied to the original disc produced a byte-identical ISO with SHA-256 `a76ab40ad69a81bd554b79e05b82c2be3a438efcddd0a4a10127fa2f373648d7`. See debug_tools.md for extraction, rebuilding, inspection and patch commands.

## Playtest update through v0.1.18

The earlier sections describe v0.1.10. The headless playtest cleared missions 1–3 across v0.1.13, v0.1.16 and v0.1.17, then reached the next intermission. The v0.1.18 replay checked the mission 1 tutorial and boundary warnings and all four mission 3 civilian warnings. The local playtest report and gallery document 12 defects and their retests.

The v0.1.18 build contains 38 card records, 33 menu records and 2,549 records overall. Profile wrapping now targets 23 columns. The disc verifier passed and the xdelta round trip matched SHA-256 `f94b9cb3c216703be9433504f3be09668140322e3f49454c5295a2b330457efc`. Real hardware and later missions remain untested.

## Screenshot review through v0.1.20

The title credit and both warning sign textures now use English. The animated Japanese title logo and staff roll remain. The mission 2 damage alerts, launch prompts and numeric separators were checked in headless PCSX2. The v0.1.20 xdelta reproduced the verified ISO with SHA-256 `c044e7bdc0f9b6c3a00dafbdb921d60dcd35a4e30818b7c3c628e802a9697ae3`. The local playtest gallery contains 380 captures.

## Dialogue and card layout through v0.1.22

The game uses proportional commas in event scripts and proportional numbers in card summaries. Room and map text uses up to 48 character units and portrait dialogue uses 39. The tested mission 2 radio alerts fit within 25 characters per line. The card formatter uses a 60-byte gap between executable functions and writes into the existing stack buffer. The headless tests covered loading and overwriting. Real PS2 testing remains outstanding.
