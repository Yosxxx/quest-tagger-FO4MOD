# Quest Tagger

Prefixes quests in your Fallout 4 Pip-Boy log with clear category and faction tags so you can distinguish main story quests, faction questlines, fixed-length side series, endless radiants, settlement defenses, companion quests, DLC content, and Creation Club quests at a glance.

```text
Out of Time                  ->  [Main] Out of Time
Fire Support                 ->  [BoS Main] Fire Support
The Lost Patrol              ->  [BoS-S] The Lost Patrol
Cleansing the Commonwealth   ->  [BoS-R] Cleansing the Commonwealth
Defend <Alias=ActualLocation> -> [Defend] Defend <Alias=ActualLocation>
```

## What it does

Fallout 4 presents procedural Story Manager quests alongside hand-authored main, side, and companion quests with no visual distinction in the Pip-Boy. Quest Tagger prefixes quest display names according to your chosen style preset so you always know what kind of quest you are looking at and which faction issued it.

## What it does not do

It never removes, disables, blocks, or alters quest behaviour. Scripts, stages, conditions, aliases, `<Alias=...>` and `<Global=...>` text-replacement tokens, and rewards are untouched. The plugins override only `QUST \ FULL - Name` (plus `Objectives[*]\NNAM` on Miscellaneous quests whose `FULL` title is hidden by the Pip-Boy). `ValidateQuestMarkers.pas` verifies every generated plugin against these invariants.

## Requirements

- Fallout 4 PC, runtime `1.11.240` or later.
- Any combination of official DLCs (missing DLC modules are automatically skipped by the installer).
- No F4SE, UI framework, or custom font required.

## Installer options

Install through Vortex or Mod Organizer 2:

Every option shows a few example quests with its tags (text only).

1. **Preset:**
   - **Mixed (Recommended):** Descriptive tags everywhere except Faction Side and Faction Radiant, which stay Compact to save Pip-Boy width.
   - **Compact only:** Short codes across every group (`[M]`, `[BoS-M]`, `[BoS-S]`, `[BoS-R]`, `[DEF]`, `[S]`, `[R]`, `[COMP]`).
   - **Descriptive only:** Abbreviated faction names + full quest tiers (`[BoS Main]`, `[BoS Side]`, `[BoS Radiant]`).
   - **Full only:** Full faction and tier names (`[Brotherhood of Steel Side Quest]`). Note that tags over 20 characters may cause long quest names to truncate in the Pip-Boy.
   - **Custom:** Choose `Off` or an exact variant per quest group.
2. **Separator** *(for Mixed, Compact, Descriptive)*:
   - **Default:** Hyphen in Compact (`[BoS-R]`), space in Descriptive (`[BoS Main]`).
   - **Hyphen everywhere:** `[BoS-R]`, `[BoS-Main]`.
   - **Space everywhere:** `[BoS R]`, `[BoS Main]`.
3. **Custom Categories** *(for Custom)*: Configure `Main`, `FactionMain`, `FactionSide`, `FactionRadiant`, `Defend`, `Other`, `Companion`, `DLC`, and `CreationClub` individually.

## Classification rules

- **Radiant vs. Faction Side:** Quests that repeat indefinitely are tagged radiant (`[BoS-R]`, `[RR-R]`, `[Inst-R]`, `[MM-R]`, `[R]`). Series that terminate after a fixed count (such as Railroad's *Randolph Safehouse*, *To the Mattresses*, *Jackpot*, and *Weathervane*) are tagged faction side (`[RR-S]`).
- **Two-phase Main Story:** Early main story quests before faction questlines branch use `[M]` / `[Main]`; faction main questlines use their faction main tag (`[BoS Main]`, `[Inst Main]`, `[RR Main]`, `[MM Main]`).
- **Settlement Defense vs. Minutemen Radiant:** Active settlement attacks use `[DEF]` / `[Defend]`. Other repeatable Minutemen settlement quests use `[MM-R]` / `[MM Radiant]`.
- **Verified Records Only:** By default, only quests audited and marked `verified` against game records in `QUEST_DATABASE.md` (446 quests) are written into the plugins. `likely` and `unverified` entries remain untagged until confirmed in FO4Edit.

## Known conflicts & localization

Any other mod that edits `QUST \ FULL` on the same quest will conflict on the display name (last loaded plugin wins). Prebuilt plugins use English quest strings; see `COMPATIBILITY.md` for load order guidance and instructions to generate localized plugins with `USE_WINNING_OVERRIDE = True`.

## Credits

Original database, schema, xEdit scripts, FOMOD generator, and documentation built for Quest Tagger. Inspired in concept by quest-categorization mods for Fallout 4, with an independent codebase and audited dataset.
