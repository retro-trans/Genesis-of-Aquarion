# Changelog

## 0.1.0 - 2026-12-28
- Project initialized from retro-trans/Elminage-II guides: BASE_RULES.md, AGENTS.md, debug_tools_guide.md.
- Identified the Japanese PS2 edition of Sousei no Aquarion [SLPS-25519].
- Verified ISO: SYSTEM.CNF boot line cdrom0:\SLPS_255.19;1, NTSC, VER 1.01; size 2,040,004,608 bytes.
- Recorded hashes: MD5 152a2821a73e428c563672112dcd95ad / SHA1 06f398fbe099732ffdef5b250ce56aed5e283af8 / CRC32 aab838c9.
- ISO and original Redump zip kept in work/output/.

## 0.1.1 - 2026-12-28
- Added English card prompts, menus, mission names, profiles and voice captions. Created the extraction and headless debugging tools.

## 0.1.2 - 2026-12-28
- Inserted the first 255 script translations. Adjusted choice placement and preserved voice and button commands.

## 0.1.3 - 2026-12-28
- Expanded the translation through mission 5 to 539 script records. Reflowed briefing text for the proportional font.

## 0.1.4 - 2026-12-28
- Replaced 24 mission introduction titles and adjusted dialogue and objective wrapping.

## 0.1.5 - 2026-12-28
- Expanded the translation through mission 10 to 961 script records. Checked no-card startup, pilot selection and the first tutorial.

## 0.1.6 - 2026-12-28
- Completed the English records for all 24 numbered missions and the prologue. Rebuilt the archive with 2,185 script records and 360 executable records.
- Updated enemy label pointers and verified the file table against the executable.

## 0.1.7 - 2026-12-28
- Added the second set of 24 mission title images and eleven headings on the mission selection and results screens.

## 0.1.8 - 2026-12-28
- Corrected the indexed palette lookup for the mission panel. Checked Apollo Awakens, the objective, the abandon prompt and return to combat in headless PCSX2.

## 0.1.9 - 2026-12-28
- Translated the opening date card in AQ_OP and the merge cue in AQ_OP2. Preserved the packet layout, frame offsets and non-video packet data.
- Revised Apollo's biography and Silvia's magnetic field attack description. Tested the empty-card Continue prompt and identified a key configuration layout issue.

## 0.1.10 - 2026-12-28
- Fixed key assignment wrapping by placing the right-hand labels at the tenth ASCII character. Checked both nine-character columns in a fresh headless boot.
- Added source fingerprint, voice cue and script reference checks. Verified the xdelta round trip against the rebuilt ISO.

## 0.1.11 - 2026-12-29
- Adjusted the pilot confirmation and launch choice spacing to align with the selection highlights.

## 0.1.12 - 2026-12-29
- Shortened Fudo's merge tutorial line to fit the small battle dialogue panel.
- Shortened two boundary warnings to keep the last word on one line.

## 0.1.13 - 2026-12-29
- Added menu.024 for the results counter. Extended the two heading masks to cover residual Japanese pixels.
- Wrapped pilot descriptions and biographies to 23 columns. Removed the extra blank line ahead of the results and LP choices.

## 0.1.14 - 2026-12-29
- Moved Choose again two spaces left and fitted Grand Compression to four lines. Added a skill description height check.

## 0.1.15 - 2026-12-29
- Translated the LP allocation separator and prompts, plus the save and load completion messages.

## 0.1.16 - 2026-12-29
- Replaced the command room heading in BR_BOARD01. The verifier checks that only the intended pixels changed in BRTEX.PIL.

## 0.1.17 - 2026-12-29
- Fixed corrupted multi-enemy briefing cards by relocating each label pointer independently. The extractor and verifier now track all 39 label references across 26 groups.


## 0.1.18 - 2026-12-29
- Shortened Jerome’s four mission 3 alerts to fit the radio panel. The first civilian warning previously cut off mid-word and split the enemy name.

## 0.1.19 - 2026-12-29
- Shortened all four mission 2 damage alerts and checked the radio panel line limits for missions 2 and 3.
- Centered the team and launch choices, replaced the Japanese lettering in both warning textures and fixed comma spacing in numbers.
- Translated the title credit and tested an English wordmark in the title texture.

## 0.1.20 - 2026-12-29
- Increased the weight of the English title credit. Restored the original wordmark pixels in the menu texture after confirming that the title uses a separate animated model.
- Verified the warning graphics and title credit against the source assets and corrected the executable record count in the verifier.

## 0.1.21 - 2026-12-29
- Used proportional commas and ASCII digits in mission and play-time summaries. Added a space before mission numbers and fitted the brackets to the new digits.
- Widened briefing dialogue and reflowed the mission 2 settlement warnings.

## 0.1.22 - 2026-12-29
- Restored narrower wrapping for portrait dialogue using the original script commands. Retained wider lines in the classroom and map.
- Added a source build using the English JSON tables. A clean checkout reproduced the verified v0.1.22 ISO byte for byte.
- Added the repository guide, noncommercial licenses and social preview using the Japanese PS2 cover from Play-Asia.

## 0.8.0 - 2026-12-29
- Prepared the first English release for SLPS-25519 revision 1.01. The rebuilt ISO matches the verified v0.1.22 image byte for byte.
- Verified 364 executable records, 2,185 event records, 646 archive entries and the opening movie boundaries.
