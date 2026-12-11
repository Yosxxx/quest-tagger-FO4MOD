# Quest Tagger for Fallout 4

[![Fallout 4](https://img.shields.io/badge/Fallout%204-1.11.240%2B-blue.svg)](https://bethesda.net/game/fallout-4)
[![Mod Version](https://img.shields.io/badge/Version-2.0.0-brightgreen.svg)](https://www.nexusmods.com/fallout4/mods/108740)
[![Format](https://img.shields.io/badge/Format-ESL--flagged%20ESP-orange.svg)](#)
[![Mod Manager](https://img.shields.io/badge/Installer-FOMOD-purple.svg)](#installation)

Prefixes Fallout 4 quest names in your Pip-Boy log so you can immediately tell main story milestones, faction questlines, fixed-length faction side quests, endless radiants, settlement attacks, companion quests, DLC campaigns, and Creation Club content apart.

```text
[Main] Out of Time
[BoS Main] Fire Support
[BoS-S] The Lost Patrol
[BoS-R] Cleansing the Commonwealth
[Defend] Defend Sanctuary Hills
[Side] Cambridge Polymer Labs
[Companion] Benign Intervention
[Far Harbor] Far From Home
[Creation Club] Echoes of the Past
```

---

## Features

- **Clear Quest Taxonomy:** Separates true endless **radiant** quests (`[BoS-R]`, `[RR-R]`, `[Inst-R]`, `[MM-R]`, `[R]`) from quests that end after a fixed count (`[RR-S]` Weathervane, Jackpot, Randolph Safehouse, To the Mattresses) and from settlement attacks (`[Defend]`).
- **Four Presets + Full Custom Mode:**
  - **Mixed (Recommended):** Spells out short tags (`[Main]`, `[BoS Main]`, `[Defend]`, `[Side]`, `[Companion]`) while keeping faction side and radiant tags compact (`[BoS-S]`, `[BoS-R]`).
  - **Compact only:** Shortest prefixes across every category (`[M]`, `[BoS-M]`, `[BoS-S]`, `[BoS-R]`, `[DEF]`, `[S]`, `[R]`, `[COMP]`).
  - **Descriptive only:** Readable words with short faction names (`[BoS Main]`, `[BoS Side]`, `[BoS Radiant]`).
  - **Full only:** Spells out every faction and tier in full (`[Brotherhood of Steel Side Quest]`). Includes length warnings for tags over 20 characters.
  - **Custom:** Pick `Off` or an exact variant independently for each of the 9 quest groups.
- **Configurable Separator:** Choose the default separator (`-` in Compact, space in Descriptive), hyphen everywhere, or space everywhere.
- **Zero Script Bloat & 100% ESL-Flagged:** Pure `QUST` display-name overrides (`FULL` and Miscellaneous `NNAM` objectives). No scripts, no F4SE requirement, 0 ESP slots used, safe to install, reconfigure, or remove mid-playthrough.

---

## Tag Legend (Default Separators)

| Key / Category | Compact | Descriptive | Full |
| :--- | :--- | :--- | :--- |
| **Main Story (pre-faction)** | `[M]` | `[Main]` | `[Main]` |
| **Brotherhood Main** | `[BoS-M]` | `[BoS Main]` | `[Brotherhood of Steel Main]` |
| **Institute Main** | `[Inst-M]` | `[Inst Main]` | `[Institute Main]` |
| **Railroad Main** | `[RR-M]` | `[RR Main]` | `[Railroad Main]` |
| **Minutemen Main** | `[MM-M]` | `[MM Main]` | `[Minutemen Main]` |
| **Faction Side** | `[BoS-S]`, `[Inst-S]`, `[RR-S]`, `[MM-S]` | `[BoS Side]`, `[Inst Side]`, `[RR Side]`, `[MM Side]` | `[<Faction> Side Quest]` |
| **Faction Radiant** | `[BoS-R]`, `[Inst-R]`, `[RR-R]`, `[MM-R]` | `[BoS Radiant]`, `[Inst Radiant]`, `[RR Radiant]`, `[MM Radiant]` | `[<Faction> Radiant]` |
| **Settlement Defense** | `[DEF]` | `[Defend]` | `[Defend]` |
| **No-Faction Side / Radiant** | `[S]` / `[R]` | `[Side]` / `[Radiant]` | `[Side Quest]` / `[Radiant]` |
| **Companion Affinity** | `[COMP]` | `[Companion]` | `[Companion]` |
| **Far Harbor** | `[FH]`, `[FH-S]`, `[FH-R]` | `[Far Harbor]`, `[Far Harbor Side]`, `[Far Harbor Radiant]` | `[Far Harbor]`, `[Far Harbor Side Quest]`, `[Far Harbor Radiant]` |
| **Nuka-World** | `[NW]`, `[NW-S]`, `[NW-R]` | `[Nuka-World]`, `[Nuka-World Side]`, `[Nuka-World Radiant]` | `[Nuka-World]`, `[Nuka-World Side Quest]`, `[Nuka-World Radiant]` |
| **Automatron** | `[AUT]`, `[AUT-S]`, `[AUT-R]` | `[Automatron]`, `[Automatron Side]`, `[Automatron Radiant]` | `[Automatron]`, `[Automatron Side Quest]`, `[Automatron Radiant]` |
| **Vault-Tec Workshop** | `[VT]`, `[VT-S]`, `[VT-R]` | `[Vault-Tec]`, `[Vault-Tec Side]`, `[Vault-Tec Radiant]` | `[Vault-Tec]`, `[Vault-Tec Side Quest]`, `[Vault-Tec Radiant]` |
| **Creation Club (Next-Gen)** | `[CC]` | `[Creation Club]` | `[Creation Club]` |

---

## Installation

Install with **Vortex** or **Mod Organizer 2**:

1. **Step 1 - Preset:** Choose **Mixed (Recommended)**, **Compact only**, **Descriptive only**, **Full only**, or **Custom**. Each option lists a few example quests with its tags (text only, no images).
2. **Step 2 - Separator** *(shown for Mixed, Compact, Descriptive)*: Choose **Default** (`-` in Compact, space in Descriptive), **Hyphen everywhere** (DLC names keep spaces in Descriptive tags, e.g. `[Far Harbor Side]`), or **Space everywhere**.
3. **Step 3 - Custom Categories** *(shown only for Custom)*: Pick **Off** or your preferred variant for each of the 9 quest groups (`Main`, `FactionMain`, `FactionSide`, `FactionRadiant`, `Defend`, `Other`, `Companion`, `DLC`, `CreationClub`). Separator variants are offered per style only when a group's tags use a separator in that style.

DLC plugins (`FarHarbor`, `NukaWorld`, `Automatron`, `VaultTec`) are automatically installed only when their master `.esm` is active. At most 12 ESL-flagged `.esp` files are installed.

---

## Compatibility

- **Next-Gen Update:** Built for Fallout 4 PC runtime `1.11.240+`.
- **FallUI & DEF_UI:** Plain ASCII bracket tags work cleanly without custom font replacers or icon collisions.
- **Language Note:** Prebuilt plugins contain English quest names. Non-English installations can generate localized overrides from source using `USE_WINNING_OVERRIDE = True` in FO4Edit (see [Documentation/COMPATIBILITY.md](Documentation/COMPATIBILITY.md)).
- **Mid-Playthrough Safe:** Install, switch presets, or uninstall at any time.

---

## Repository Structure

```text
├── Database/
│   ├── aliases.json          # Single source of truth for tags, variants, groups, presets, modules
│   ├── quests.json           # Audited quest database (466 entries, 446 tagged, 20 excluded)
│   ├── radiant_rules.json    # Record-level signals and EditorID patterns for AuditQuests.pas
│   ├── quests.tsv            # Generated quest table for xEdit scripts
│   ├── tags.tsv              # Generated rendered tags across all 5 variants
│   └── strip.txt             # Generated longest-first strip list (all variants + legacy v1.x)
├── Documentation/
│   ├── README.md
│   ├── DESIGN.md
│   ├── IMPLEMENTATION.md
│   ├── COMPATIBILITY.md
│   ├── QUEST_DATABASE.md     # Generated human-readable quest table
│   └── CHANGELOG.md
├── fomod/
│   ├── info.xml              # Generated FOMOD metadata
│   └── ModuleConfig.xml      # Generated 60-pattern FOMOD installer
├── Plugins/                  # 5 variant folders x 12 module folders
│   ├── CompactHyphen/
│   ├── CompactSpace/
│   ├── DescriptiveSpace/
│   ├── DescriptiveHyphen/
│   └── Full/
├── Scripts/                  # FO4Edit / xEdit Pascal scripts
│   ├── AuditQuests.pas
│   ├── GenerateQuestMarkers.pas
│   └── ValidateQuestMarkers.pas
├── design/                   # FigCraft mockups and PNG flowcharts (not shipped in the zip)
├── CLAUDE.md                 # Guide for AI agents working on this repo
├── package.py                # Generator and release packager
└── test_tagging.py           # Tagging, database, and FOMOD simulation test suite
```

---

## Building from Source

Requirements: Python 3.10+ and FO4Edit 4.1.5f+.

1. Generate TSVs, strip list, docs, FOMOD XML, and `Plugins/` folders:
   ```bash
   python package.py --no-zip
   python test_tagging.py
   ```
2. Copy `Scripts/*.pas` to `<FO4Edit>/Edit Scripts/`, and `Database/quests.tsv`, `Database/tags.tsv` and `Database/strip.txt` to `<FO4Edit>/Edit Scripts/QuestTagger/`. FO4Edit only runs these copies, so copy again after every change.
3. Load `Fallout4.esm`, official DLC `.esm`s, and Next-Gen `cc*.esl`s in FO4Edit and wait for "Background Loader: finished". For each of the 5 `VARIANT` values (`compact-hyphen`, `compact-space`, `descriptive-space`, `descriptive-hyphen`, `full`): set `VARIANT` in the copied script, right-click `Fallout4.esm` > **Apply Script** > `GenerateQuestMarkers`, close FO4Edit and save the 12 `QuestMarkers_*.esp` plugins (they land in the game's `Data` folder), then move them into `Plugins/<VariantFolder>/<Module>/` before the next run. Validate with `ValidateQuestMarkers.pas`.
4. Package the release archive:
   ```bash
   python package.py
   ```
   Requires all 60 `.esp` files and writes `dist/QuestTagger-2.0.0.zip` (pass `--allow-missing` to build a `NOT FOR RELEASE` test archive at `dist/QuestTagger-2.0.0-TEST.zip`).

---

## License

MIT License. Quest names and Fallout 4 assets are property of Bethesda Softworks.
