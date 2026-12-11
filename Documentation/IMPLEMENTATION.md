# Implementation

## Pipeline

```text
Database/aliases.json         single source of truth for tags, variants, groups, modules
Database/quests.json          hand-maintained + audited quest database
        |
        |  python package.py --no-zip
        v
Database/quests.tsv    ---->  AuditQuests.pas, GenerateQuestMarkers.pas, ValidateQuestMarkers.pas
Database/tags.tsv      ---->  AuditQuests.pas (module lookup), GenerateQuestMarkers.pas, ValidateQuestMarkers.pas
Database/strip.txt     ---->  GenerateQuestMarkers.pas, ValidateQuestMarkers.pas
        |
        v
Scripts/AuditQuests.pas            (read-only discovery in FO4Edit -> output/quests.candidate.tsv)
        |
        v
Scripts/GenerateQuestMarkers.pas   (run once per VARIANT -> QuestMarkers_<Module>.esp)
        |
        v
Plugins/<VariantFolder>/<Module>/QuestMarkers_<Module>.esp
        |
        v
Scripts/ValidateQuestMarkers.pas   (recursive subrecord, current-tag, variant & token proof)
        |
        v
python package.py                  (requires all 60 .esp files -> dist/QuestTagger-2.0.0.zip)
```

## Single source of truth (`aliases.json` schema 3)

Tag text is defined solely in `Database/aliases.json`:

- Each entry in `tags` specifies `module`, `compact`, `descriptive`, and `full` without brackets, using `|` to mark where the separator goes (for example `"BoS|R"` / `"BoS|Radiant"` / `"Brotherhood of Steel|Radiant"`). DLC `_side` and `_radiant` descriptive tags use a fixed space (`"Far Harbor Side"`, `"Nuka-World Radiant"`) rather than `|` so hyphen separators never attach to multi-word or hyphenated DLC names.
- `variants` defines the 5 concrete plugin variants:
  - `compact-hyphen` -> `Plugins/CompactHyphen/` (`-`)
  - `compact-space` -> `Plugins/CompactSpace/` (` `)
  - `descriptive-space` -> `Plugins/DescriptiveSpace/` (` `)
  - `descriptive-hyphen` -> `Plugins/DescriptiveHyphen/` (`-`)
  - `full` -> `Plugins/Full/` (` `)
- In the Custom FOMOD step, hyphen/space choices are offered **per style** only if at least one tag in the group contains `|` in that style (giving faction groups 6 options, `DLC` 5 options, and the remaining groups 4 options).
- `package.py` generates:
  - `Database/tags.tsv` (`key|compact-hyphen|compact-space|descriptive-space|descriptive-hyphen|full|module`), where columns `1..5` carry the bracketed tags and column `6` carries the owning module.
  - `Database/strip.txt` (every rendered tag across all 5 variants plus every entry in `legacyTags`, deduplicated ignoring case and sorted longest-first).

## Confidence states & record audit

`Database/quests.json` tracks four confidence states:

- `verified` (446 entries): FormID, EditorID, source plugin, and behaviour confirmed against game files. **Tagged by default.**
- `likely` (0 entries): Strong public evidence, awaiting record confirmation. Skipped by default (`ALLOW_LIKELY = False`).
- `unverified` (0 entries): Listed for completeness. Skipped by default (`ALLOW_UNVERIFIED = False`).
- `excluded` (20 entries): Reviewed and deliberately left untagged (system/controller quests, unused `_OLD` copies, templates, names with no game record).

The database covers every quest whose name or objective text can appear in the Pip-Boy, found by scanning the `QUST` records of `Fallout4.esm`, the DLC `.esm`s and the installed Creation Club `.esl`s (with their `.STRINGS` tables). Misc quests have no visible name, so only their objective lines (`NNAM`) are tagged.

`Scripts/AuditQuests.pas` evaluates Story Manager Quest Node (`SMQN`) references, `DNAM\Flags` (`Run Once`, `Allow repeated stages`, `Repeats conditions`), alias patterns, and EditorID families from `Database/radiant_rules.json`. Source plugin always takes precedence over EditorID patterns (`cc*.esl` -> `nextgen`, DLC `.esm` -> `<dlc>_radiant` unless already in `<dlc>_*`), and the output module is always looked up from column `6` of `Database/tags.tsv`.

## Idempotency, empty-name cleanup & matching options

`StripKnownTags` reads `Database/strip.txt` (longest-first, case-insensitive prefix matching) and loops until no known or legacy tag remains at the start of a name before prepending the target variant's tag:

- Re-running `GenerateQuestMarkers.pas` is idempotent and never stacks tags.
- Switching between any of the 5 variants or upgrading from any v1.x tag rewrites cleanly.
- Unrelated leading brackets (such as `[Prototype] ...`) are left intact because only exact tokens in `strip.txt` are stripped.
- When a quest has an empty `FULL` name and `TagObjectives` modifies `0` objective lines, `GenerateQuestMarkers.pas` removes the unchanged copy from the plugin (`Remove(ovr)`), counts it as `NOCHANGE`, and formats empty quest names as `(no name)` in reports.

Two generator constants have matching counterparts in `ValidateQuestMarkers.pas` that must stay in sync when doing custom personal builds:

| `GenerateQuestMarkers.pas` | `ValidateQuestMarkers.pas` | Default | Purpose |
| --- | --- | --- | --- |
| `TAG_OBJECTIVES` | `ALLOW_NNAM_ON_ALL` | `False` | When `True`, tags/permits `Objectives[*]\NNAM` on non-Misc quests too |
| `USE_WINNING_OVERRIDE` | `COMPARE_TO_WINNING_OVERRIDE` | `False` | When `True`, copies from / validates against the previous winning override in load order (excluding `QuestMarkers_*` files) instead of `Master(rec)` |

## Module layout & archive packaging (no `.gitkeep`)

Every quest belongs to exactly one of the 12 disjoint modules, so FOMOD choices never install two plugins overriding the same `QUST`:

| Group | Module(s) | Plugin(s) | Required Master(s) |
| --- | --- | --- | --- |
| `Main` | `Main` | `QuestMarkers_Main.esp` | `Fallout4.esm` |
| `FactionMain` | `FactionMain` | `QuestMarkers_FactionMain.esp` | `Fallout4.esm` |
| `FactionSide` | `FactionSide` | `QuestMarkers_FactionSide.esp` | `Fallout4.esm` |
| `FactionRadiant` | `FactionRadiant` | `QuestMarkers_FactionRadiant.esp` | `Fallout4.esm` |
| `Defend` | `Defend` | `QuestMarkers_Defend.esp` | `Fallout4.esm` |
| `Other` | `Other` | `QuestMarkers_Other.esp` | `Fallout4.esm` |
| `Companion` | `Companion` | `QuestMarkers_Companion.esp` | `Fallout4.esm` |
| `DLC` | `FarHarbor`, `NukaWorld`, `Automatron`, `VaultTec` | `QuestMarkers_<DLC>.esp` | `Fallout4.esm` + DLC `.esm` |
| `CreationClub` | `NextGen` | `QuestMarkers_NextGen.esp` | `Fallout4.esm` (+ resolved `cc*.esl`) |

`package.py` creates the 60 `Plugins/<VariantFolder>/<Module>/` folders directly without `.gitkeep` placeholder files, and wraps staging/zipping in `try/finally` so `dist/staging` is always cleaned up:

- `python package.py` checks all 60 `Plugins/<VariantFolder>/<Module>/QuestMarkers_<Module>.esp` paths; if any plugin is missing, it prints each missing path with the `VARIANT` needed to build it and exits with code `1` without writing a zip. Only a full 60-plugin build writes `dist/QuestTagger-2.0.0.zip`.
- `python package.py --allow-missing` writes `dist/QuestTagger-2.0.0-TEST.zip` (never the release filename) and prints a `NOT FOR RELEASE` warning.
- `python package.py --no-zip` regenerates all TSVs, `strip.txt`, docs, FOMOD XML, and `Plugins/` folders without building an archive.

All plugins are override-only (`0` new records) and ESL-flagged (`.esp` with ESL header flag so load order conflicts remain visible in xEdit and LOOT).

## Recursive validation (`ValidateQuestMarkers.pas`)

`Scripts/ValidateQuestMarkers.pas` loads `tags.tsv`, `strip.txt`, and (when present) `quests.tsv`, and recursively compares every subrecord and nested container (`Stages`, `Aliases`, `Objectives`, `VMAD`, `DNAM`, conditions, properties) of every `QuestMarkers_*.esp` override against its baseline (`Master(rec)` or the prior non-`QuestMarkers_*` override when `COMPARE_TO_WINNING_OVERRIDE = True`):

1. The record is an override of an existing `QUST`, never a new record (ESL-safe).
2. Element counts, child `Name`s, and leaf `GetEditValue`s match the baseline everywhere outside top-level `FULL` and `Objectives[*]\NNAM`.
3. Modified `Objectives[*]\NNAM` is permitted **only** on Miscellaneous quests (`DNAM\Type` in `Miscellaneous`/`None` or empty baseline `FULL`) unless `ALLOW_NNAM_ON_ALL = True`.
4. `FULL` (when non-empty) and any modified `NNAM` must carry **exactly one** tag:
   - Legacy v1 tags from `strip.txt` still count toward stacked-tag detection, and any record carrying only a legacy tag fails with `"legacy tag"`.
   - The tag must be a current v2 rendered tag in `tags.tsv` columns `1..5`, must match `FULL`'s tag across all modified `NNAM`s on the record, and must match the quest's `quests.tsv` tag key (matched by `sourcePlugin` + `EditorID`).
   - All overrides within one `QuestMarkers_*.esp` must belong to a single consistent variant, which is reported on a `VARIANT | ...` summary line per plugin.
5. Stripping the tag reproduces the baseline string identically, and every `<...>` token (`<Alias=...>`, `<Alias.ShortName=...>`, `<Global=...>`, etc.) survives intact in both `FULL` and `NNAM`.

## Build workflow

```text
1. python package.py --no-zip
2. python test_tagging.py
3. Copy Scripts\*.pas into <FO4Edit>\Edit Scripts\ and
   Database\{quests.tsv,tags.tsv,strip.txt} into <FO4Edit>\Edit Scripts\QuestTagger\
4. Launch FO4Edit with Fallout4.esm + DLC .esm files + cc*.esl
5. For each VARIANT in GenerateQuestMarkers.pas:
     - 'compact-hyphen'     -> save plugins into Plugins\CompactHyphen\<Module>\
     - 'compact-space'      -> save plugins into Plugins\CompactSpace\<Module>\
     - 'descriptive-space'  -> save plugins into Plugins\DescriptiveSpace\<Module>\
     - 'descriptive-hyphen' -> save plugins into Plugins\DescriptiveHyphen\<Module>\
     - 'full'               -> save plugins into Plugins\Full\<Module>\
6. Reload FO4Edit with each variant's plugins and run ValidateQuestMarkers.pas
7. python package.py            # verifies all 60 .esp files and writes dist\QuestTagger-2.0.0.zip
```
