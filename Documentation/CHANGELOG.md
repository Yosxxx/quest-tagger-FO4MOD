# Changelog

All notable changes to this project are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [2.0.0] - unreleased

Upgrading from 1.x: uninstall the old version first. Plugin names, folders and tags all changed.

### Added
- **Presets:** Mixed (recommended), Compact only, Descriptive only, Full only, or Custom (Off or any style per quest group).
- **Separator choice:** default (hyphen in Compact, space in Descriptive), hyphen everywhere, or space everywhere.
- **Faction-aware tags:** faction main, side and radiant tiers for the Brotherhood, Institute, Railroad and Minutemen (`[BoS Main]`, `[BoS-S]`, `[BoS-R]`), plus `[Defend]` for settlement attacks and `[Companion]` for companion quests.
- **DLC tiers:** main, side and radiant tags for Far Harbor, Nuka-World, Automatron and Vault-Tec Workshop.
- **446 tagged quests, up from 262.** A scan of the game files added every quest whose name or objective lines can appear in the Pip-Boy, including Misc lines such as "Follow Pearl to the Cliff's Edge Hotel", "Speak to Harvey" and the Synth Refuge reports, Automatron Eyebot hunts, random encounters and DLC settlement attacks.
- Installer options list example quests with their tags.

### Changed
- Tags now come from one table, `Database/aliases.json` (schema 3). The FO4Edit scripts read generated `tags.tsv` and `strip.txt` instead of hard-coded lists.
- 12 plugins per style (`Main`, `FactionMain`, `FactionSide`, `FactionRadiant`, `Defend`, `Other`, `Companion`, `FarHarbor`, `NukaWorld`, `Automatron`, `VaultTec`, `NextGen`), at most 12 installed. DLC plugins install only when the DLC is active.
- Quests that end after a fixed count are faction or DLC side quests; only endless ones are radiant. Blood Tide, Safe Passage, Hull Breach and Amoral Combat moved from radiant to side.
- Only quests confirmed against the game records are tagged (`ALLOW_LIKELY = False`).
- The installer is text only; mockups live in `design/` and are not shipped.

### Fixed
- *Powering Up* is Institute main, not Railroad.
- Record `RRR09` is *Lost Soul* (Railroad side), not *High Ground*; *High Ground* (`RRR11`) is Railroad radiant.
- *Shattered* was missing and is now tagged as main story.
- Re-applying or switching styles never stacks tags; 1.x tags are cleaned up.

## [1.2.0] - 2026-09-10

### Added / Changed
- Recategorized entire mod classification scheme based on the Fallout 4 Quest Flowchart.
- Implemented comprehensive 11-tag hierarchy across both styles:
  - **MAIN**: `[M]` / `[Main]`
  - **BROTHERHOOD OF STEEL**: `[BOS]` / `[Brotherhood of Steel]`
  - **INSTITUTE**: `[INST]` / `[Institute]`
  - **MINUTEMEN**: `[MM]` / `[Minutemen]`
  - **RAILROAD**: `[RR]` / `[Railroad]`
  - **BROTHERHOOD SIDE QUEST**: `[BOS-S]` / `[Brotherhood Side Quest]`
  - **INSTITUTE SIDE QUEST**: `[INST-S]` / `[Institute Side Quest]`
  - **MINUTEMEN SIDE QUEST**: `[MM-S]` / `[Minutemen Side Quest]`
  - **RAILROAD SIDE QUEST**: `[RR-S]` / `[Railroad Side Quest]`
  - **SIDE QUEST**: `[S]` / `[Side Quest]` (Vault 81 strictly preserved as Side Quest)
  - **RADIANT**: `[R]` / `[Radiant]` (including settlement defense and timed attacks)
- Reassigned Railroad repeatable missions (`Weathervane`, `Jackpot`, `Randolph Safehouse`, `To the Mattresses`, `Butcher's Bill`, `Mercer Safehouse`, `Lost Soul`) to Railroad Side Quests (`[RR-S]`).
- Reassigned Proctor Quinlan / Ingram / Neriah research objectives (`BoSFFMaster`) to Brotherhood Side Quest (`[BOS-S]`).
- Rebuilt plugins to maintain 100% disjoint overrides between modules with zero FormID collisions.
- Resolved all missing vanilla string IDs directly from `Fallout4.esm` string tables.

## [1.1.1] - 2026-09-10

### Fixed
- Restored vanilla `DNAM\Type` categories across all plugins (Railroad, Brotherhood of Steel, Institute, Minutemen, Side). Radiant quests are no longer forced into Pip-Boy `Miscellaneous`.
- Fixed Tinker Tom's MILA quest (`Weathervane` / `RRR05`), Railroad Dead Drops (`Jackpot` / `RRR03`), and other radiant quests being hidden in the Miscellaneous quest group with missing location names.
- Restored dynamic quest location tokens (`<Alias=QuestLocation>`, `<Alias=Dungeon>`, `<Global=DisplayNumber>`) which now display properly in the main Pip-Boy log.
- Updated `Scripts/GenerateQuestMarkers.pas` to set `RADIANTS_TO_MISC = False` and removed forced `DNAM\Type` override logic.

## [1.1.0] - 2026-09-07

### Added
- Streamlined 2-step FOMOD installer (Style Selection -> Module Customization).
- Visual preview cards in installer for Descriptive and Compact modes.
- Descriptive tag polish: `[Main]` for main questline, `[Side Quest]` for side quests, `[Faction - Main]` for faction finales.

## [1.0.0] - unreleased

First build. Framework, database and tooling are complete; the database had not yet been verified
against a real installation.

### Added
- Initial quest database (`Database/quests.json`), rule engine (`Database/radiant_rules.json`), and tag vocabulary (`Database/aliases.json`).
- xEdit scripts: `AuditQuests.pas`, `GenerateQuestMarkers.pas`, `ValidateQuestMarkers.pas`.
- Initial `package.py` build script, FOMOD configuration, and documentation set.
