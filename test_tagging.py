#!/usr/bin/env python3
"""
Verification suite for Quest Tagger v2.

Tests:
  1. Schema v3 rendering, tags.tsv (including module column) and strip.txt
     consistency, longest-first ordering, and descriptive DLC tag formatting
  2. Tag application, idempotency, variant switching (all 5x5 pairs), reclassification
  3. Cleanup of all legacy v1.x and retired hyphenated DLC tags, plus stacked prefixes
  4. Survival of unrelated [...] prefixes and <...> tokens (<Alias=...>,
     <Alias.ShortName=...>, <Global=...>)
  5. Database integrity (quests.json & quests.tsv), tag->module consistency, and
     tag->faction consistency (bos*/inst*/rr*/mm*)
  6. AuditQuests.pas / radiant_rules.json pattern sync, exhaustive Python port of
     the source-plugin + EditorID tag/module resolution rule, and static checks on
     ValidateQuestMarkers.pas / GenerateQuestMarkers.pas
  7. Plugins/ layout (60 folders, zero .gitkeep files), text-only installer
     (no images, no fomod/images folder), package.py exit-code-1 check,
     and --allow-missing -TEST.zip check
  8. FOMOD ModuleConfig.xml parsing, case-exact file/folder checks, flag
     consistency, Custom group choice counts (DLC=5, Faction*=6, others=4) & unique
     labels, and full step-by-step installer simulation across every preset,
     separator option (including Hyphen everywhere DLC installation), all 16 DLC
     master combinations, and every Custom group choice

Run: python test_tagging.py
"""

import itertools
import json
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

_DIR = Path(__file__).resolve().parent
ROOT = _DIR if (_DIR / "Database").exists() else _DIR.parent

ALIASES = json.loads((ROOT / "Database" / "aliases.json").read_text(encoding="utf-8"))
DB = json.loads((ROOT / "Database" / "quests.json").read_text(encoding="utf-8"))
RULES = json.loads((ROOT / "Database" / "radiant_rules.json").read_text(encoding="utf-8"))

VARIANT_ORDER = [
    "compact-hyphen",
    "compact-space",
    "descriptive-space",
    "descriptive-hyphen",
    "full",
]

FAILS = []


def fail(msg):
    FAILS.append(msg)


def check(label, got, want):
    if got != want:
        FAILS.append(f"{label}\n    got  {got!r}\n    want {want!r}")


def render_tag(tag_key, variant_key):
    t = ALIASES["tags"][tag_key]
    v = ALIASES["variants"][variant_key]
    return f"[{t[v['style']].replace('|', v['separator'])}]"


def exact_case_exists(rel_posix):
    """Verify that every path segment exists on disk with exact case."""
    cur = ROOT
    for part in Path(rel_posix).parts:
        if not cur.is_dir():
            return False
        entries = {p.name: p for p in cur.iterdir()}
        if part not in entries:
            return False
        cur = entries[part]
    return True


# ------------------------------------------------------------------ 1. Strip & TSVs

STRIP_PATH = ROOT / "Database" / "strip.txt"
TAGS_TSV_PATH = ROOT / "Database" / "tags.tsv"
QUESTS_TSV_PATH = ROOT / "Database" / "quests.tsv"

for gen_path in (STRIP_PATH, TAGS_TSV_PATH, QUESTS_TSV_PATH):
    if not gen_path.is_file():
        fail(f"missing generated file {gen_path.relative_to(ROOT)} (run package.py first)")

STRIP = [
    line.strip()
    for line in STRIP_PATH.read_text(encoding="utf-8").splitlines()
    if line.strip() and not line.strip().startswith("#")
]


def strip_known(name):
    out = name.strip()
    while True:
        for t in STRIP:
            if out.lower().startswith(t.lower()):
                out = out[len(t):].strip()
                break
        else:
            return out


def apply_tag(name, tag_key, variant_key):
    base = strip_known(name)
    tag = render_tag(tag_key, variant_key)
    return f"{tag} {base}" if base else tag


print(f"Variants: {len(VARIANT_ORDER)} ({', '.join(VARIANT_ORDER)})")
print(f"Tag keys: {len(ALIASES['tags'])}, strip list: {len(STRIP)} tokens")
print(f"Longest-first head: {STRIP[:3]}")

check("variants keys", list(ALIASES["variants"].keys()), VARIANT_ORDER)

# Verify tags.tsv matches rendered tags + module column (7 columns total)
tsv_lines_raw = TAGS_TSV_PATH.read_text(encoding="utf-8").splitlines()
check("tags.tsv header",
      tsv_lines_raw[2],
      "# key|compact-hyphen|compact-space|descriptive-space|descriptive-hyphen|full|module")
tsv_rows = [
    line.strip()
    for line in tsv_lines_raw
    if line.strip() and not line.strip().startswith("#")
]
check("tags.tsv row count", len(tsv_rows), len(ALIASES["tags"]))
TAGS_TSV_MODULES = {}
for row in tsv_rows:
    cols = row.split("|")
    tkey = cols[0]
    want_cols = (
        [tkey]
        + [render_tag(tkey, v) for v in VARIANT_ORDER]
        + [ALIASES["tags"][tkey]["module"]]
    )
    check(f"tags.tsv {tkey}", cols, want_cols)
    TAGS_TSV_MODULES[tkey] = cols[6]

# Check descriptive DLC tags: no "-" next to a space-containing DLC name (and no "|" in DLC descriptive)
SPACE_DLC_NAMES = [name for name in ALIASES["dlcPlugins"].values() if " " in name]
for tkey, tinfo in ALIASES["tags"].items():
    for vkey in ("descriptive-space", "descriptive-hyphen"):
        rendered = render_tag(tkey, vkey)
        for dlc_name in SPACE_DLC_NAMES:
            if f"{dlc_name}-" in rendered or f"-{dlc_name}" in rendered:
                fail(f"descriptive tag {tkey}/{vkey} has hyphen next to space-containing DLC name: {rendered!r}")
    if tinfo["module"] in ("FarHarbor", "NukaWorld", "Automatron", "VaultTec"):
        if "|" in tinfo["descriptive"]:
            fail(f"DLC tag {tkey} descriptive value still contains '|': {tinfo['descriptive']!r}")

# Verify strip.txt has no CI duplicates, is longest-first, and covers all rendered + legacy tags
seen_ci = set()
for idx, tok in enumerate(STRIP):
    low = tok.lower()
    if low in seen_ci:
        fail(f"strip.txt duplicate (case-insensitive): {tok!r}")
    seen_ci.add(low)
    if idx > 0 and len(STRIP[idx - 1]) < len(tok):
        fail(f"strip.txt not sorted longest-first at {STRIP[idx - 1]!r} -> {tok!r}")

for tkey in ALIASES["tags"]:
    for vkey in VARIANT_ORDER:
        rt = render_tag(tkey, vkey)
        if rt.lower() not in seen_ci:
            fail(f"rendered tag {rt!r} ({tkey}/{vkey}) missing from strip.txt")

RETIRED_DLC_HYPHEN_TAGS = [
    "[Far Harbor-Side]",
    "[Far Harbor-Radiant]",
    "[Nuka-World-Side]",
    "[Nuka-World-Radiant]",
    "[Automatron-Side]",
    "[Automatron-Radiant]",
    "[Vault-Tec-Side]",
    "[Vault-Tec-Radiant]",
]
for req_strip in list(ALIASES["legacyTags"]) + RETIRED_DLC_HYPHEN_TAGS:
    if req_strip.lower() not in seen_ci:
        fail(f"strippable tag {req_strip!r} missing from strip.txt")

for i, a in enumerate(STRIP):
    for j, b in enumerate(STRIP):
        if i < j and b.lower().startswith(a.lower()) and a.lower() != b.lower():
            fail(f"prefix shadowing in strip.txt: {a!r} appears before {b!r}")


# ----------------------------------------- 2. Apply, re-apply, switch variants

check("bos_radiant compact-hyphen",
      apply_tag("Cleansing the Commonwealth", "bos_radiant", "compact-hyphen"),
      "[BoS-R] Cleansing the Commonwealth")
check("bos_radiant compact-space",
      apply_tag("Cleansing the Commonwealth", "bos_radiant", "compact-space"),
      "[BoS R] Cleansing the Commonwealth")
check("bos_radiant descriptive-space",
      apply_tag("Cleansing the Commonwealth", "bos_radiant", "descriptive-space"),
      "[BoS Radiant] Cleansing the Commonwealth")
check("bos_radiant descriptive-hyphen",
      apply_tag("Cleansing the Commonwealth", "bos_radiant", "descriptive-hyphen"),
      "[BoS-Radiant] Cleansing the Commonwealth")
check("bos_radiant full",
      apply_tag("Cleansing the Commonwealth", "bos_radiant", "full"),
      "[Brotherhood of Steel Radiant] Cleansing the Commonwealth")

check("farharbor_side descriptive-hyphen",
      apply_tag("Brain Dead", "farharbor_side", "descriptive-hyphen"),
      "[Far Harbor Side] Brain Dead")
check("nukaworld_radiant descriptive-hyphen",
      apply_tag("Cache-ing In", "nukaworld_radiant", "descriptive-hyphen"),
      "[Nuka-World Radiant] Cache-ing In")

sample_quest = "The Battle of Bunker Hill"
for tkey in ALIASES["tags"]:
    for v1 in VARIANT_ORDER:
        tagged = apply_tag(sample_quest, tkey, v1)
        expected_v1 = f"{render_tag(tkey, v1)} {sample_quest}"
        check(f"apply {tkey}/{v1}", tagged, expected_v1)

        reapplied = tagged
        for _ in range(3):
            reapplied = apply_tag(reapplied, tkey, v1)
        check(f"reapply {tkey}/{v1}", reapplied, expected_v1)

        for v2 in VARIANT_ORDER:
            switched = apply_tag(tagged, tkey, v2)
            check(f"switch {tkey}: {v1} -> {v2}",
                  switched,
                  f"{render_tag(tkey, v2)} {sample_quest}")

q = apply_tag("Blood Bank", "bos_side", "full")
q = apply_tag(q, "bos_radiant", "compact-hyphen")
check("reclassify full bos_side -> compact-hyphen bos_radiant",
      q, "[BoS-R] Blood Bank")


# ------------------------- 3. Legacy v1.x cleanup, brackets & <...> tokens

for leg in list(ALIASES["legacyTags"]) + RETIRED_DLC_HYPHEN_TAGS:
    cleaned = strip_known(f"{leg} Quartermastery")
    check(f"legacy cleanup {leg}", cleaned, "Quartermastery")
    switched = apply_tag(f"{leg} Quartermastery", "bos_radiant", "descriptive-space")
    check(f"legacy upgrade {leg}", switched, "[BoS Radiant] Quartermastery")

check("unstack mixed legacy + v2",
      strip_known("[R-BOS] [Minutemen - Settlement Defense] [BoS-Main] Defend Sanctuary"),
      "Defend Sanctuary")
check("case-insensitive strip",
      strip_known("[brotherhood of steel side quest] The Lost Patrol"),
      "The Lost Patrol")

for untouched in (
    "[Prototype] Widget Retrieval",
    "[FO4] Custom Quest",
    "[Z] Not a Known Tag",
    "[Vault 81] Tour",
):
    check(f"preserve unrelated brackets {untouched!r}", strip_known(untouched), untouched)
    tagged_u = apply_tag(untouched, "side", "descriptive-space")
    check(f"tag + strip roundtrip {untouched!r}", strip_known(tagged_u), untouched)

for tok_name, tkey in (
    ("Defend <Alias=ActualLocation>", "defend"),
    ("Speak to <Alias.ShortName=QuestGiver> at <Alias=Workshop>", "mm_radiant"),
    ("<Alias=TroubleName> for <Alias=ActualLocation>", "mm_radiant"),
    ("Randolph Safehouse <Global=RRR06DisplayNumber>", "rr_side"),
    ("Weathervane: <Alias=QuestLocation>", "rr_side"),
    ("Rogue Courser at <Alias=Dungeon>", "mm_radiant"),
):
    for vkey in VARIANT_ORDER:
        out = apply_tag(tok_name, tkey, vkey)
        for token in re.findall(r"<[^<>]+>", tok_name):
            if token not in out:
                fail(f"token {token!r} lost in {out!r}")
        check(f"token roundtrip {tok_name} ({vkey})", strip_known(out), tok_name)


# ------------------------- 4. Database, faction, rules & Pascal static checks

KNOWN_MODULES = set(ALIASES["modules"].keys())
check("module count", len(KNOWN_MODULES), 12)

FACTION_BY_TAG_PREFIX = {
    "bos": "Brotherhood of Steel",
    "inst": "Institute",
    "rr": "Railroad",
    "mm": "Minutemen",
}

by_edid = {q["editorID"]: q for q in DB["quests"] if q["editorID"]}
check("Inst306 tag/mod/fac",
      (by_edid["Inst306"]["tag"], by_edid["Inst306"]["module"], by_edid["Inst306"]["faction"]),
      ("inst", "FactionMain", "Institute"))
check("MQ207 faction", by_edid["MQ207"]["faction"], "Institute")
check("DN121 faction", by_edid["DN121"]["faction"], "Minutemen")
check("InstKickOut category", by_edid["InstKickOut"]["category"], "Main")

for q in DB["quests"]:
    qname = q["originalName"]
    conf = q["confidence"]
    tkey = q["tag"]
    mod = q["module"]

    if conf not in ("verified", "likely", "unverified", "excluded"):
        fail(f"{qname}: invalid confidence {conf!r}")
    if "|" in qname:
        fail(f"{qname}: pipe character in originalName breaks TSV")

    if conf == "excluded":
        if tkey is not None or mod is not None:
            fail(f"{qname}: excluded quest should have null tag and module, got tag={tkey!r}, module={mod!r}")
    else:
        if not tkey or tkey not in ALIASES["tags"]:
            fail(f"{qname}: unknown or missing tag {tkey!r}")
        else:
            expected_mod = ALIASES["tags"][tkey]["module"]
            if mod != expected_mod:
                fail(f"{qname} ({q['editorID']}): module {mod!r} != tag {tkey!r} module {expected_mod!r}")
            for pfx, want_fac in FACTION_BY_TAG_PREFIX.items():
                if tkey == pfx or tkey.startswith(pfx + "_"):
                    if q["faction"] != want_fac:
                        fail(f"{qname} ({q['editorID']}): tag {tkey!r} requires faction {want_fac!r}, got {q['faction']!r}")
        if mod not in KNOWN_MODULES:
            fail(f"{qname}: unknown module {mod!r}")

q_tsv_rows = [
    line for line in QUESTS_TSV_PATH.read_text(encoding="utf-8").splitlines()
    if line.strip() and not line.startswith("#")
]
check("quests.tsv row count", len(q_tsv_rows), len(DB["quests"]))

rules_patterns = [
    (p["match"], p["mode"], p["tag"], p["faction"], p["module"] or "")
    for p in RULES["radiantEditorIDPatterns"]["patterns"]
]
for match, mode, rtag, rfac, rmod in rules_patterns:
    if rtag not in ALIASES["tags"]:
        fail(f"radiant_rules.json pattern {match!r} uses unknown tag {rtag!r}")
    if rmod and rmod not in KNOWN_MODULES:
        fail(f"radiant_rules.json pattern {match!r} uses unknown module {rmod!r}")
    if rmod and ALIASES["tags"][rtag]["module"] != rmod:
        fail(f"radiant_rules.json pattern {match!r}: tag {rtag!r} belongs to {ALIASES['tags'][rtag]['module']!r}, not {rmod!r}")

audit_src = (ROOT / "Scripts" / "AuditQuests.pas").read_text(encoding="utf-8")
gen_src = (ROOT / "Scripts" / "GenerateQuestMarkers.pas").read_text(encoding="utf-8")
val_src = (ROOT / "Scripts" / "ValidateQuestMarkers.pas").read_text(encoding="utf-8")

pas_patterns = [
    tuple(m.split("|"))
    for m in re.findall(r"slPatterns\.Add\('([^']+)'\);", audit_src)
]
check("AuditQuests.pas patterns match radiant_rules.json", pas_patterns, rules_patterns)
if "SMQNRefCount(nil)" in audit_src:
    fail("AuditQuests.pas still calls SMQNRefCount(nil)")

# Static checks on ValidateQuestMarkers.pas & GenerateQuestMarkers.pas
check("ValidateQuestMarkers.pas loads tags.tsv", "'tags.tsv'" in val_src, True)
check("ValidateQuestMarkers.pas has ALLOW_NNAM_ON_ALL",
      bool(re.search(r"\bALLOW_NNAM_ON_ALL\s*=\s*False\s*;", val_src)), True)
check("ValidateQuestMarkers.pas has COMPARE_TO_WINNING_OVERRIDE",
      bool(re.search(r"\bCOMPARE_TO_WINNING_OVERRIDE\s*=\s*False\s*;", val_src)), True)
check("ValidateQuestMarkers.pas has no ElementToString", "ElementToString" in val_src, False)
check("GenerateQuestMarkers.pas removes unchanged empty-FULL copies",
      "Remove(ovr);" in gen_src, True)


def audit_resolve_tag_and_module(src, pat_tag, full_name):
    res = pat_tag
    if src.lower().startswith("cc"):
        res = "nextgen"
    elif src == "DLCRobot.esm":
        if not res.lower().startswith("automatron_"):
            res = "automatron_radiant"
    elif src == "DLCCoast.esm":
        if not res.lower().startswith("farharbor_"):
            res = "farharbor_radiant"
    elif src == "DLCNukaWorld.esm":
        if not res.lower().startswith("nukaworld_"):
            res = "nukaworld_radiant"
    elif src == "DLCworkshop03.esm":
        if not res.lower().startswith("vaulttec_"):
            res = "vaulttec_radiant"
    else:
        if (
            res.lower().startswith(("automatron_", "farharbor_", "nukaworld_", "vaulttec_"))
            or res == "nextgen"
        ):
            res = "radiant"
        if res == "mm_radiant" and full_name.lower().startswith(("defend ", "help defend")):
            res = "defend"
        if not res:
            res = "radiant"
    return res, TAGS_TSV_MODULES.get(res, "")


AUDIT_TEST_SOURCES = ["Fallout4.esm"] + list(ALIASES["dlcPlugins"].keys()) + ["ccTest.esl"]
AUDIT_PATTERN_TAGS = [""] + [p[2] for p in rules_patterns] + ["farharbor_side", "nukaworld_main"]
for src in AUDIT_TEST_SOURCES:
    for ptag in AUDIT_PATTERN_TAGS:
        for sample_full in ("Clear the Raiders", "Defend Sanctuary"):
            r_tag, r_mod = audit_resolve_tag_and_module(src, ptag, sample_full)
            if r_tag not in ALIASES["tags"]:
                fail(f"audit rule ({src}, {ptag!r}, {sample_full!r}) produced unknown tag {r_tag!r}")
            else:
                check(
                    f"audit module ({src}, {ptag!r}, {sample_full!r})",
                    r_mod,
                    ALIASES["tags"][r_tag]["module"],
                )
            if src == "ccTest.esl":
                check(f"cc source forces nextgen ({ptag!r})", (r_tag, r_mod), ("nextgen", "NextGen"))
            elif src == "DLCRobot.esm":
                check(f"DLCRobot forces Automatron ({ptag!r})", r_mod, "Automatron")
            elif src == "DLCCoast.esm":
                check(f"DLCCoast forces FarHarbor ({ptag!r})", r_mod, "FarHarbor")
            elif src == "DLCNukaWorld.esm":
                check(f"DLCNukaWorld forces NukaWorld ({ptag!r})", r_mod, "NukaWorld")
            elif src == "DLCworkshop03.esm":
                check(f"DLCworkshop03 forces VaultTec ({ptag!r})", r_mod, "VaultTec")
            elif src == "Fallout4.esm":
                if r_mod in ("Automatron", "FarHarbor", "NukaWorld", "VaultTec", "NextGen"):
                    fail(f"Fallout4.esm resolved to DLC/CC module {r_mod!r} for pattern tag {ptag!r}")


# -------- 5. Plugins tree, git staged image hashes, package.py exit & -TEST zip

MODCFG_PATH = ROOT / "fomod" / "ModuleConfig.xml"
INFO_PATH = ROOT / "fomod" / "info.xml"
info_root = ET.parse(INFO_PATH).getroot()
check("info.xml Name", info_root.findtext("Name"), "Quest Tagger")
check("info.xml Author", info_root.findtext("Author"), "z6k")
check("info.xml Version", info_root.findtext("Version"), "2.0.0")
check("info.xml Website", info_root.findtext("Website"), "https://www.nexusmods.com/fallout4/mods/108740")

cfg = ET.parse(MODCFG_PATH).getroot()
check("ModuleConfig moduleName", cfg.findtext("moduleName"), "Quest Tagger")

gitkeeps = list((ROOT / "Plugins").rglob(".gitkeep"))
check("no .gitkeep under Plugins/", gitkeeps, [])

for old_dir in ("Plugins/Compact", "Plugins/Descriptive"):
    if (ROOT / old_dir).exists():
        fail(f"legacy folder {old_dir} still exists")

expected_60_folders = {
    f"Plugins/{ALIASES['variants'][v]['folder']}/{m}"
    for v in VARIANT_ORDER
    for m in ALIASES["modules"]
}
check("expected folder count", len(expected_60_folders), 60)
for fld in sorted(expected_60_folders):
    if not exact_case_exists(fld):
        fail(f"missing or wrong-case plugin directory: {fld}")

# The installer is text only: no option may point at an image.
referenced_images = [el.attrib["path"] for el in cfg.findall(".//image")]
check("installer references no images", referenced_images, [])
check("no fomod/images folder", (ROOT / "fomod" / "images").exists(), False)

# Check package.py without --allow-missing (exit 1, no zip) AND with --allow-missing (-TEST.zip only)
dist_dir = ROOT / "dist"
rel_zip = dist_dir / "QuestTagger-2.0.0.zip"
test_zip = dist_dir / "QuestTagger-2.0.0-TEST.zip"
if dist_dir.exists():
    shutil.rmtree(dist_dir)

all_plugins_built = all(
    (ROOT / "Plugins" / ALIASES["variants"][v]["folder"] / m / mi["plugin"]).is_file()
    for v in ALIASES["variants"] for m, mi in ALIASES["modules"].items()
)
try:
    pkg_run = subprocess.run(
        [sys.executable, str(ROOT / "package.py")],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    if all_plugins_built:
        # Release case: every plugin exists, so package.py must build the real zip.
        check("package.py with all 60 plugins exits 0", pkg_run.returncode, 0)
        check("package.py writes the release zip", rel_zip.exists(), True)
        check("package.py writes no test zip", test_zip.exists(), False)
        if "60/60" not in pkg_run.stdout:
            fail(f"package.py output lacked the 60/60 plugin count:\n{pkg_run.stdout}")
    else:
        # Work-in-progress case: missing plugins must block the release zip.
        check("package.py without --allow-missing exits 1", pkg_run.returncode, 1)
        check("package.py writes no release zip when missing", rel_zip.exists(), False)
        check("package.py writes no test zip without --allow-missing", test_zip.exists(), False)
        if "/60" not in pkg_run.stdout or "VARIANT =" not in pkg_run.stdout:
            fail(f"package.py missing-plugin output lacked count or VARIANT hint:\n{pkg_run.stdout}")
        if rel_zip.exists():
            rel_zip.unlink()

        pkg_test = subprocess.run(
            [sys.executable, str(ROOT / "package.py"), "--allow-missing"],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        check("package.py --allow-missing exits 0", pkg_test.returncode, 0)
        check("package.py --allow-missing writes -TEST.zip", test_zip.exists(), True)
        check("package.py --allow-missing writes NO release zip", rel_zip.exists(), False)
        if "NOT FOR RELEASE" not in pkg_test.stdout:
            fail(f"package.py --allow-missing lacked NOT FOR RELEASE warning:\n{pkg_test.stdout}")
    check("package.py cleans up staging", (dist_dir / "staging").exists(), False)
finally:
    if dist_dir.exists():
        shutil.rmtree(dist_dir)


# ----------------------------------------- 6. FOMOD XML & full simulation

for fld_el in cfg.findall("./requiredInstallFiles/folder"):
    if not exact_case_exists(fld_el.attrib["source"]):
        fail(f"missing requiredInstallFiles source: {fld_el.attrib['source']}")

pattern_els = cfg.findall("./conditionalFileInstalls/patterns/pattern")
check("conditionalFileInstalls pattern count", len(pattern_els), 60)
pattern_folders = [
    el.attrib["source"]
    for el in cfg.findall("./conditionalFileInstalls/patterns/pattern/files/folder")
]
check("conditionalFileInstalls covers exact 60 folders",
      set(pattern_folders), expected_60_folders)

settable_flags = set()
set_flag_names = set()
for flg in cfg.findall(".//conditionFlags/flag"):
    fname = flg.attrib["name"]
    set_flag_names.add(fname)
    settable_flags.add((fname, (flg.text or "").strip()))

used_flag_names = set()
for fdep in cfg.findall(".//flagDependency"):
    used_flag_names.add(fdep.attrib["flag"])
    pair = (fdep.attrib["flag"], fdep.attrib["value"])
    if pair not in settable_flags:
        fail(f"flagDependency {pair} is never set by any plugin in ModuleConfig.xml")

check("no unused conditionFlags in ModuleConfig.xml", set_flag_names - used_flag_names, set())

# Check "Hyphen everywhere" description mentions DLC spaces note
hyphen_opt = [
    p for p in cfg.findall("./installSteps/installStep[@name='Separator']//plugin")
    if p.attrib["name"] == "Hyphen everywhere"
][0]
hyphen_desc = hyphen_opt.findtext("description") or ""
if "DLC names keep spaces in Descriptive tags" not in hyphen_desc:
    fail(f"Hyphen everywhere description missing DLC note: {hyphen_desc!r}")


def eval_deps(dep_el, flags, active_files):
    if dep_el is None:
        return True
    op = dep_el.attrib.get("operator", "And")
    results = []
    for child in dep_el:
        tag = child.tag
        if tag == "flagDependency":
            results.append(flags.get(child.attrib["flag"], "") == child.attrib["value"])
        elif tag == "fileDependency":
            fname = child.attrib["file"]
            state = child.attrib["state"]
            is_active = fname in active_files
            if state == "Active":
                results.append(is_active)
            elif state == "Missing":
                results.append(not is_active)
            else:
                raise ValueError(f"Unsupported fileDependency state {state!r}")
        elif tag == "dependencies":
            results.append(eval_deps(child, flags, active_files))
        else:
            raise ValueError(f"Unsupported dependency element {tag!r}")
    if not results:
        return True
    return all(results) if op == "And" else any(results)


def simulate_fomod(choices_by_step, active_files):
    flags = {}
    visible_steps = []

    for step_el in cfg.findall("./installSteps/installStep"):
        sname = step_el.attrib["name"]
        vis_el = step_el.find("visible")
        if vis_el is not None and not eval_deps(vis_el, flags, active_files):
            continue
        visible_steps.append(sname)
        step_choices = choices_by_step.get(sname, {})

        for grp_el in step_el.findall("./optionalFileGroups/group"):
            gname = grp_el.attrib["name"]
            gtype = grp_el.attrib["type"]
            plugins = grp_el.findall("./plugins/plugin")

            if gname in step_choices:
                sel = step_choices[gname]
                if isinstance(sel, int):
                    chosen = [plugins[sel]]
                else:
                    matches = [p for p in plugins if p.attrib["name"] == sel]
                    if len(matches) != 1:
                        raise KeyError(f"Plugin {sel!r} not found in {sname}/{gname}")
                    chosen = matches
            else:
                rec = [
                    p for p in plugins
                    if p.find("./typeDescriptor/type") is not None
                    and p.find("./typeDescriptor/type").attrib.get("name") == "Recommended"
                ]
                if gtype == "SelectExactlyOne":
                    chosen = [rec[0] if rec else plugins[0]]
                else:
                    chosen = rec

            for p_el in chosen:
                for flg in p_el.findall("./conditionFlags/flag"):
                    flags[flg.attrib["name"]] = (flg.text or "").strip()

    installed = []
    for pat_el in cfg.findall("./conditionalFileInstalls/patterns/pattern"):
        deps_el = pat_el.find("dependencies")
        if eval_deps(deps_el, flags, active_files):
            for fld_el in pat_el.findall("./files/folder"):
                installed.append(fld_el.attrib["source"])

    return visible_steps, flags, installed


ALL_MASTERS = {"Fallout4.esm"} | set(ALIASES["dlcPlugins"].keys())
STEP1_GROUP = "Choose your tag style"
STEP2_GROUP = "Choose separator between faction and quest type"

full_plugin_el = [
    p for p in cfg.findall("./installSteps/installStep[@name='Preset']//plugin")
    if p.attrib["name"] == "Full only"
][0]
full_desc = full_plugin_el.findtext("description") or ""
if str(ALIASES["lengthWarning"]) not in full_desc:
    fail(f"Full only description lacks lengthWarning ({ALIASES['lengthWarning']}): {full_desc!r}")

PRESET_STEP1_NAMES = {
    "mixed": "Mixed (Recommended)",
    "compact": "Compact only",
    "descriptive": "Descriptive only",
}
SEP_STEP2_NAMES = {
    "default": "Default (Recommended)",
    "hyphen": "Hyphen everywhere",
    "space": "Space everywhere",
}


def expected_variant_for(style, sep_choice):
    if style == "full":
        return "full"
    if sep_choice == "default":
        sep_char = ALIASES["defaultSeparator"][style]
    elif sep_choice == "hyphen":
        sep_char = "-"
    else:
        sep_char = " "
    for vk in VARIANT_ORDER:
        vi = ALIASES["variants"][vk]
        if vi["style"] == style and vi["separator"] == sep_char:
            return vk
    raise AssertionError(f"No variant for {style}/{sep_choice}")


MODULE_TO_GROUP = {
    mod: gkey
    for gkey, ginfo in ALIASES["groups"].items()
    for mod in ginfo["modules"]
}

DLC_MODULE_MASTERS = {
    "FarHarbor": "DLCCoast.esm",
    "NukaWorld": "DLCNukaWorld.esm",
    "Automatron": "DLCRobot.esm",
    "VaultTec": "DLCworkshop03.esm",
}
QUEST_DLC_ESMS = list(DLC_MODULE_MASTERS.values())

# Simulate all presets x separators across ALL 16 DLC on/off master combinations
for dlc_bits in itertools.product([False, True], repeat=4):
    active = {"Fallout4.esm"} | {
        esm for esm, on in zip(QUEST_DLC_ESMS, dlc_bits) if on
    }
    expected_mod_count = 8 + sum(dlc_bits)

    for pkey, ptitle in PRESET_STEP1_NAMES.items():
        preset_cfg = ALIASES["presets"][pkey]
        for skey, stitle in SEP_STEP2_NAMES.items():
            vis, _, inst = simulate_fomod(
                {
                    "Preset": {STEP1_GROUP: ptitle},
                    "Separator": {STEP2_GROUP: stitle},
                },
                active,
            )
            check(f"visible steps ({pkey}+{skey})", vis, ["Preset", "Separator"])
            check(f"count ({pkey}+{skey}, dlc={dlc_bits})", len(inst), expected_mod_count)

            want_folders = []
            for mod in ALIASES["modules"]:
                req_dlc = DLC_MODULE_MASTERS.get(mod)
                if req_dlc and req_dlc not in active:
                    continue
                gkey = MODULE_TO_GROUP[mod]
                style = preset_cfg["overrides"].get(gkey, preset_cfg["default"])
                vk = expected_variant_for(style, skey)
                want_folders.append(f"Plugins/{ALIASES['variants'][vk]['folder']}/{mod}")
            check(f"exact variants ({pkey}+{skey}, dlc={dlc_bits})", sorted(inst), sorted(want_folders))

            inst_mods = {Path(f).name for f in inst}
            check(f"unique modules ({pkey}+{skey}, dlc={dlc_bits})", len(inst_mods), len(inst))
            if all(dlc_bits):
                check(
                    f"all 4 DLC modules installed ({pkey}+{skey})",
                    set(DLC_MODULE_MASTERS.keys()).issubset(inst_mods),
                    True,
                )

    vis, _, inst_full = simulate_fomod({"Preset": {STEP1_GROUP: "Full only"}}, active)
    check("visible steps (full)", vis, ["Preset"])
    want_full = [
        f"Plugins/Full/{mod}"
        for mod in ALIASES["modules"]
        if DLC_MODULE_MASTERS.get(mod) is None or DLC_MODULE_MASTERS[mod] in active
    ]
    check(f"exact variants (full, dlc={dlc_bits})", sorted(inst_full), sorted(want_full))

_, _, inst_def = simulate_fomod({}, ALL_MASTERS)
_, _, inst_mix = simulate_fomod(
    {"Preset": {STEP1_GROUP: "Mixed (Recommended)"}, "Separator": {STEP2_GROUP: "Default (Recommended)"}},
    ALL_MASTERS,
)
check("default install matches Mixed + Default", inst_def, inst_mix)

# Custom mode: step visibility, exact choice counts (DLC=5, Faction*=6, others=4), unique labels, Off & options
vis_cust, _, inst_cust_default = simulate_fomod(
    {"Preset": {STEP1_GROUP: "Custom"}}, ALL_MASTERS
)
check("visible steps (custom)", vis_cust, ["Preset", "Custom Categories"])
check("Custom defaults match Mixed + Default", sorted(inst_cust_default), sorted(inst_mix))

custom_groups = cfg.findall("./installSteps/installStep[@name='Custom Categories']/optionalFileGroups/group")
check("Custom group count", len(custom_groups), len(ALIASES["groups"]))

EXPECTED_CUSTOM_COUNTS = {
    "Main": 4,
    "FactionMain": 6,
    "FactionSide": 6,
    "FactionRadiant": 6,
    "Defend": 4,
    "Other": 4,
    "Companion": 4,
    "DLC": 5,
    "CreationClub": 4,
}
for gkey, ginfo in ALIASES["groups"].items():
    label = ginfo["label"]
    grp_el = [g for g in custom_groups if g.attrib["name"] == label][0]
    opts = grp_el.findall("./plugins/plugin")
    opt_labels = [o.attrib["name"] for o in opts]
    check(f"Custom option count for {gkey}", len(opts), EXPECTED_CUSTOM_COUNTS[gkey])
    check(f"Custom unique option labels for {gkey}", len(set(opt_labels)), len(opt_labels))

    for idx, opt_el in enumerate(opts):
        _, _, inst_c = simulate_fomod(
            {
                "Preset": {STEP1_GROUP: "Custom"},
                "Custom Categories": {label: idx},
            },
            ALL_MASTERS,
        )
        gmods = set(ginfo["modules"])
        hit_for_group = [f for f in inst_c if Path(f).name in gmods]
        if idx == 0:
            check(f"Custom {gkey}=Off installs 0 group modules", hit_for_group, [])
            check(f"Custom {gkey}=Off installs remaining modules",
                  len(inst_c), 12 - len(gmods))
        else:
            check(f"Custom {gkey} option #{idx} ({opt_el.attrib['name']}) installs 1 per group module",
                  len(hit_for_group), len(gmods))
            check(f"Custom {gkey} option #{idx} total modules", len(inst_c), 12)

        # Also test across all 16 DLC master combinations when testing the DLC group
        if gkey == "DLC":
            for dlc_bits in itertools.product([False, True], repeat=4):
                active = {"Fallout4.esm"} | {
                    esm for esm, on in zip(QUEST_DLC_ESMS, dlc_bits) if on
                }
                _, _, inst_dlc = simulate_fomod(
                    {
                        "Preset": {STEP1_GROUP: "Custom"},
                        "Custom Categories": {label: idx},
                    },
                    active,
                )
                dlc_hits = [f for f in inst_dlc if Path(f).name in gmods]
                want_dlc_hits = 0 if idx == 0 else sum(dlc_bits)
                check(f"Custom DLC opt #{idx} with dlc={dlc_bits}", len(dlc_hits), want_dlc_hits)

all_off = {ginfo["label"]: "Off" for ginfo in ALIASES["groups"].values()}
_, _, inst_all_off = simulate_fomod(
    {"Preset": {STEP1_GROUP: "Custom"}, "Custom Categories": all_off},
    ALL_MASTERS,
)
check("Custom all Off -> 0 modules", inst_all_off, [])

print(f"Database entries checked: {len(DB['quests'])}")
print("Simulated all presets, separators, all 16 DLC master states, and all Custom group options.")
print()

if FAILS:
    print(f"FAIL ({len(FAILS)})")
    for f in FAILS:
        print("  -", f)
    sys.exit(1)

print("All checks passed.")
