# Quest Tagger v2: Design

## Schema (`aliases.json` v3)
- `tags[key]` = `{module, compact, descriptive, full}`. Values have **no brackets**. `|` marks the separator slot.
- Render: replace `|` with the variant's separator, then wrap in `[ ]`.
- `variants`: `compact-hyphen`, `compact-space`, `descriptive-space`, `descriptive-hyphen`, `full`, each with `style`, `separator`, `folder`.
- Also: `defaultSeparator`, `groups` (group to modules), `presets` (`default` style plus `overrides` per group), `lengthWarning` (20), `legacyTags` (every v1.x and retired tag), `modules` (`plugin`, `masters`), `dlcPlugins`.

## Settled design

### Tags (shown with default separators)

| Key | Compact | Descriptive | Full |
|---|---|---|---|
| `main` | `[M]` | `[Main]` | `[Main]` |
| `bos` | `[BoS-M]` | `[BoS Main]` | `[Brotherhood of Steel Main]` |
| `inst` | `[Inst-M]` | `[Inst Main]` | `[Institute Main]` |
| `rr` | `[RR-M]` | `[RR Main]` | `[Railroad Main]` |
| `mm` | `[MM-M]` | `[MM Main]` | `[Minutemen Main]` |
| `<faction>_side` | `[BoS-S]` | `[BoS Side]` | `[Brotherhood of Steel Side Quest]` |
| `<faction>_radiant` | `[BoS-R]` | `[BoS Radiant]` | `[Brotherhood of Steel Radiant]` |
| `defend` | `[DEF]` | `[Defend]` | `[Defend]` |
| `radiant` / `side` | `[R]` / `[S]` | `[Radiant]` / `[Side]` | `[Radiant]` / `[Side Quest]` |
| `companion` | `[COMP]` | `[Companion]` | `[Companion]` |
| `farharbor_main` / `_side` / `_radiant` | `[FH]` `[FH-S]` `[FH-R]` | `[Far Harbor]` `[Far Harbor Side]` `[Far Harbor Radiant]` (always space) | `[Far Harbor]` `[Far Harbor Side Quest]` `[Far Harbor Radiant]` |
| `nukaworld_*`, `automatron_*`, `vaulttec_*` | `[NW]`, `[AUT]`, `[VT]` (`-` or space) | `[Nuka-World Side]`, `[Automatron Radiant]`, `[Vault-Tec Side]` (always space) | `[Nuka-World Side Quest]`, `[Automatron Radiant]`, `[Vault-Tec Side Quest]` |
| `nextgen` | `[CC]` | `[Creation Club]` | `[Creation Club]` |

### Rules
- A quest that never ends is **radiant**. One that ends after a fixed count is a **faction side** quest (Randolph Safehouse 6, To the Mattresses 6, Jackpot 3, Weathervane 11, Lost Soul 16). DLC quests that end after fixed steps (Blood Tide, Safe Passage, Hull Breach 1-3, Amoral Combat) are DLC side.
- Radiants show their faction. No faction: `[R]` / `[Radiant]`.
- Blood Bank, Getting Technical and Reactor Coolant are BoS radiant, even though the community flowchart lists them as side. In the game they are objective lines of the Misc quest `BoSFFMaster`, which is tagged `bos_radiant`.
- Random encounters (checkpoint fights, treasure hunts) are `radiant`; Automatron Eyebot resource hunts and Rogue Robot are `automatron_radiant`.
- Main story has two phases: `main` before factions, the faction main tag once a faction questline begins.
- Settlement attacks are `defend`. Other Minutemen-issued repeatables are `mm_radiant`.
- Faction first, then tier. Compact and Descriptive allow hyphen or space (default: hyphen in Compact, space in Descriptive), except Descriptive DLC `_side`/`_radiant` tags which always use a plain space (`[Far Harbor Side]`, never `[Far Harbor-Side]`). Full always uses spaces.
- Misc quest objectives are tagged on every line.
- No hard length cap. The installer warns about tags over 20 characters.
- Only `verified` quests are tagged by default (`ALLOW_LIKELY = False`, `ALLOW_UNVERIFIED = False`). `likely`, `unverified` and `excluded` are not.
- `aliases.json` is the only place tags are written.
- Languages and Anniversary Edition Creations are later phases. The 7 existing Creation Club quests keep `[CC]` / `[Creation Club]`.

### Installer (FOMOD)
1. **Preset** (pick one): Mixed (recommended), Compact only, Descriptive only, Full only, Custom. Text only: each option lists example quests with its tags (no images). Full's description carries the length warning.
2. **Separator** (only for Mixed, Compact, Descriptive): Default, Hyphen everywhere, Space everywhere.
3. **Custom only:** one choice per group: Off or a variant. Groups whose tags have no `|` need only Off, Compact, Descriptive, Full.

- Mixed = Faction side and Faction radiant compact, everything else descriptive.
- Presets install every group.
- Groups: Main, FactionMain, FactionSide, FactionRadiant, Defend, Other, Companion, DLC (4 plugins), CreationClub.
- 12 modules x 5 variants = 60 plugin files in the zip. A player installs at most 12.
- DLC modules are gated on their master being active.
- Plugin folders: `Plugins/<variant folder>/<Module>/`.
- FOMOD uses standard step/group pages and text descriptions with example quests; no images, custom layouts or live previews. Mockups live only in `design/`.

## Verification
- `python package.py --no-zip` regenerates TSVs, `strip.txt`, `QUEST_DATABASE.md`, `fomod/ModuleConfig.xml`, `fomod/info.xml`, and `Plugins/` folders cleanly.
- `python test_tagging.py` verifies tag rendering, variant switching, legacy v1.x cleanup, token survival, database/rule consistency, and simulates every installer choice against `ModuleConfig.xml`.
- FO4Edit is required to run `GenerateQuestMarkers.pas` and `ValidateQuestMarkers.pas` and build the 60 `.esp` files; Vortex or Mod Organizer 2 is required to test the live FOMOD UI.

## Open items (need FO4Edit, the game, or a decision)
- **Named quests with no objective text** were not added by the record scan, apart from Shattered. A few may still be player-facing (for example `MQ201` "The Enemy of My Enemy", `DN034` "East Boston Preparatory School"); check them in game before adding.
- Repeat counts for Butcher's Bill, Butcher's Bill 2 and Political Leanings are unknown.
- Confirm the fixed Railroad counts, check overlap with the Unofficial Patch (UFO4P), measure the Pip-Boy name width.
- Players on other languages currently see English quest names. Note this on the Nexus page. A Russian translation is being made by a community member (gesh3).
- The Nexus page showed v1.0 while the repo was at v1.2.0. Check what is published.
- A Pip-Boy sort option (A–Z or by category) would need a UI or F4SE add-on; parked until after 2.0.0.
