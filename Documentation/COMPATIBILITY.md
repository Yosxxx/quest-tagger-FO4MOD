# Compatibility

## Display-name overrides

Quest Tagger modifies `QUST \ FULL - Name` (and `Objectives[*]\NNAM` on Miscellaneous quests). Any other mod that edits the same string on the same quest will conflict on that string, with the later-loading plugin winning.

| Mod category | Interaction |
| --- | --- |
| Other quest-tagging / sorting mods | Direct conflict on `FULL`; last loaded wins |
| Quest overhauls | Their quest title or ours wins depending on load order; quest logic merges cleanly |
| Translations / localisations | Prebuilt plugins contain English strings; see "Translations" below |
| Quest-disabling mods | Loading our override after a mod that disables/removes a quest may re-enable its `FULL` record |

Scripts, stages, conditions, aliases, rewards, and quest flags are untouched, so gameplay and bugfix mods (such as UFO4P) do not lose their logic fixes when Quest Tagger loads after them.

## Load order

Place `QuestMarkers_*.esp` **after** general patches if you want tagged quest names to win. Because the files are ESL-flagged `.esp` plugins rather than `.esl` masters, they can be ordered freely in your regular plugin list.

To combine another mod's renamed quests with Quest Tagger's prefixes on your own setup, generate personal plugins in FO4Edit with `USE_WINNING_OVERRIDE = True` in `Scripts/GenerateQuestMarkers.pas`.

## Translations

The prebuilt plugins use English quest names, so players on non-English installs will see English titles for tagged quests unless localized overrides are built.

To build localized plugins from source:
1. Optionally translate the tag words in `Database/aliases.json` (keep `legacyTags` intact so old tags still strip cleanly) and run `python package.py --no-zip` to regenerate `Database/tags.tsv` and `Database/strip.txt`.
2. Load your localized game files in FO4Edit, set `USE_WINNING_OVERRIDE = True` in `GenerateQuestMarkers.pas`, and generate the variant plugins you use.

## Save games

Safe to install, switch presets/variants, or uninstall mid-playthrough. Quest display names are read from loaded plugins at runtime rather than baked into save files, and no Papyrus scripts are added.

## Missing DLC & Creation Club

- **Official DLC:** Each DLC has its own module (`FarHarbor`, `NukaWorld`, `Automatron`, `VaultTec`), gated in the FOMOD installer on its `.esm` master being active (`DLCCoast.esm`, `DLCNukaWorld.esm`, `DLCRobot.esm`, `DLCworkshop03.esm`).
- **Creation Club (Next-Gen):** The `NextGen` module resolves `cc*.esl` filenames by pattern at build time in FO4Edit.

## Known limitations

1. **Long tags in Full style:** Tags over 20 characters (such as `[Brotherhood of Steel Side Quest]`) combined with long settlement `<Alias=...>` names may truncate at the right edge of the Pip-Boy list. The **Mixed** (recommended) and **Compact** presets avoid this.
2. **Duplicate display names:** Some display names (e.g., *Rogue Robot*, *Gunners*, *Help defend Raider Attack*) are shared by several `QUST` records. `quests.json` keys audited records by `editorID` and `formID` so each record is matched unambiguously.
