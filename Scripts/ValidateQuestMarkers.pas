{
  ValidateQuestMarkers.pas  -  Quest Tagger v2

  Post-build check. Load the generated QuestMarkers_*.esp plugins together with
  their masters and run this.

  For every record in every QuestMarkers_* plugin it checks:
    1. the record is a QUST override, not a new record
    2. recursive comparison across every subrecord and nested container
       (Stages, Aliases, Objectives, VMAD, DNAM, Conditions, etc.): same
       element count, same child Name, and identical leaf GetEditValue,
       allowing differences ONLY in top-level FULL and Objectives[*]\NNAM
    3. changed Objectives[*]\NNAM is allowed ONLY when ALLOW_NNAM_ON_ALL = True
       or on quests Generate treats as Misc (DNAM\Type is 'Miscellaneous' or
       'None', or baseline FULL is empty)
    4. FULL (when non-empty) and any changed NNAM carry exactly one known tag,
       that tag is a current v2 rendered tag in tags.tsv columns 1-5 (legacy v1
       tags from strip.txt still count for stacked-tag detection, and a record
       carrying only a legacy tag FAILS with "legacy tag"), and all tags in a
       QuestMarkers_*.esp belong to a single variant
    5. when quests.tsv is present, each record's tag matches its database tag key
       (matched by sourcePlugin + EditorID)
    6. stripping the tag reproduces the baseline text, and every <...> token
       (<Alias=...>, <Alias.ShortName=...>, <Global=...>, etc.) survives intact
    7. all required masters are present and the plugin is ESL-valid (0 new records)

  Inputs: <xEdit>\Edit Scripts\QuestTagger\{tags.tsv, strip.txt, quests.tsv}
  Output: <xEdit>\Edit Scripts\QuestTagger\output\validation_report.txt
}
unit UserScript;

const
  DB_SUBDIR                   = 'QuestTagger\';

  // ---- configuration -----------------------------------------------------
  ALLOW_NNAM_ON_ALL           = False;  // Must match TAG_OBJECTIVES in GenerateQuestMarkers.pas.
  COMPARE_TO_WINNING_OVERRIDE = False;  // Must match USE_WINNING_OVERRIDE in GenerateQuestMarkers.pas.
                                        // False = compare against Master(rec).
                                        // True  = compare against the previous override in load order
                                        //         (the winning override excluding QuestMarkers_* files).
  // ------------------------------------------------------------------------

var
  slReport, slStrip, slRenderText, slRenderMask, slTagKeys, slTagRows,
  slQuestKey, slQuestTag: TStringList;
  dbDir, outDir: string;
  cPass, cFail, cWarn: integer;

function EnsureDir(const p: string): string;
begin
  if not DirectoryExists(p) then ForceDirectories(p);
  Result := p;
end;

function ResolveDbDir: string;
begin
  if DirectoryExists(ScriptsPath + DB_SUBDIR) then
    Result := ScriptsPath + DB_SUBDIR
  else if DirectoryExists(ScriptsPath + 'RadiantQuestMarker\') then
    Result := ScriptsPath + 'RadiantQuestMarker\'
  else
    Result := ScriptsPath;
end;

function StartsCI(const s, p: string): boolean;
begin
  Result := Pos(LowerCase(p), LowerCase(s)) = 1;
end;

function PathValue(e: IInterface; const path: string): string;
var
  sub: IInterface;
begin
  Result := '';
  sub := ElementByPath(e, path);
  if Assigned(sub) then
    Result := GetEditValue(sub);
end;

function Field(const row: string; idx: integer): string;
var f: TStringList;
begin
  Result := '';
  f := TStringList.Create;
  try
    f.Delimiter := '|';
    f.StrictDelimiter := True;
    f.DelimitedText := row;
    if idx < f.Count then Result := Trim(f[idx]);
  finally
    f.Free;
  end;
end;

function VariantBit(colIdx: integer): integer;
begin
  if      colIdx = 1 then Result := 1   // compact-hyphen
  else if colIdx = 2 then Result := 2   // compact-space
  else if colIdx = 3 then Result := 4   // descriptive-space
  else if colIdx = 4 then Result := 8   // descriptive-hyphen
  else if colIdx = 5 then Result := 16  // full
  else Result := 0;
end;

function AppendVariantName(const cur: string; mask, bit: integer; const nm: string): string;
begin
  Result := cur;
  if (mask and bit) <> 0 then begin
    if Result <> '' then Result := Result + ' / ';
    Result := Result + nm;
  end;
end;

function MaskToVariants(mask: integer): string;
begin
  Result := '';
  Result := AppendVariantName(Result, mask, 1,  'compact-hyphen');
  Result := AppendVariantName(Result, mask, 2,  'compact-space');
  Result := AppendVariantName(Result, mask, 4,  'descriptive-space');
  Result := AppendVariantName(Result, mask, 8,  'descriptive-hyphen');
  Result := AppendVariantName(Result, mask, 16, 'full');
  if Result = '' then Result := 'none';
end;

// Adds or ORs variant bit into parallel slRenderText / slRenderMask tables (exact case).
procedure AddRenderedTagBit(const rendered: string; bit: integer);
var
  i, cur: integer;
begin
  for i := 0 to Pred(slRenderText.Count) do begin
    if slRenderText[i] = rendered then begin
      cur := StrToIntDef(slRenderMask[i], 0);
      slRenderMask[i] := IntToStr(cur or bit);
      Exit;
    end;
  end;
  slRenderText.Add(rendered);
  slRenderMask.Add(IntToStr(bit));
end;

// Returns the 5-bit variant mask for a rendered tag in tags.tsv (0 if legacy/unknown).
function CurrentTagMask(const rendered: string): integer;
var
  i: integer;
begin
  Result := 0;
  for i := 0 to Pred(slRenderText.Count) do
    if slRenderText[i] = rendered then begin
      Result := StrToIntDef(slRenderMask[i], 0);
      Exit;
    end;
end;

// Returns the 5-bit variant mask where row tagKey in tags.tsv renders to rendered.
function TagKeyVariantMask(const tagKey, rendered: string): integer;
var
  i, c: integer;
  row: string;
begin
  Result := 0;
  for i := 0 to Pred(slTagKeys.Count) do
    if slTagKeys[i] = tagKey then begin
      row := slTagRows[i];
      for c := 1 to 5 do
        if Field(row, c) = rendered then
          Result := Result or VariantBit(c);
      Exit;
    end;
end;

function LoadTables(const dir: string): boolean;
var
  tagsPath, stripPath, questsPath, row, k, t, edid, qtag, srcPat, lookupKey: string;
  raw: TStringList;
  i, c: integer;
begin
  Result := False;
  slStrip      := TStringList.Create;
  slRenderText := TStringList.Create;
  slRenderMask := TStringList.Create;
  slTagKeys    := TStringList.Create;
  slTagRows    := TStringList.Create;
  slQuestKey   := TStringList.Create;
  slQuestTag   := TStringList.Create;

  tagsPath   := dir + 'tags.tsv';
  stripPath  := dir + 'strip.txt';
  questsPath := dir + 'quests.tsv';

  if not FileExists(tagsPath) then begin
    AddMessage('ERROR: tags.tsv not found at ' + tagsPath);
    AddMessage('Run python package.py --no-zip to generate tags.tsv from Database\aliases.json.');
    Exit;
  end;
  if not FileExists(stripPath) then begin
    AddMessage('ERROR: strip.txt not found at ' + stripPath);
    AddMessage('Run python package.py --no-zip to generate strip.txt from Database\aliases.json.');
    Exit;
  end;

  raw := TStringList.Create;
  try
    raw.LoadFromFile(tagsPath);
    for i := 0 to Pred(raw.Count) do begin
      row := Trim(raw[i]);
      if (row = '') or (Copy(row, 1, 1) = '#') then Continue;
      k := Field(row, 0);
      if k = '' then Continue;
      slTagKeys.Add(k);
      slTagRows.Add(row);
      for c := 1 to 5 do begin
        t := Field(row, c);
        if t <> '' then
          AddRenderedTagBit(t, VariantBit(c));
      end;
    end;

    raw.Clear;
    raw.LoadFromFile(stripPath);
    for i := 0 to Pred(raw.Count) do begin
      row := Trim(raw[i]);
      if (row = '') or (Copy(row, 1, 1) = '#') then Continue;
      slStrip.Add(row);
    end;

    if FileExists(questsPath) then begin
      raw.Clear;
      raw.LoadFromFile(questsPath);
      for i := 0 to Pred(raw.Count) do begin
        row := Trim(raw[i]);
        if (row = '') or (Copy(row, 1, 1) = '#') then Continue;
        edid   := Field(row, 1);
        qtag   := Field(row, 3);
        srcPat := Field(row, 10);
        if (edid = '') or (qtag = '') then Continue;
        if Pos('*', srcPat) > 0 then
          lookupKey := 'cc*|' + LowerCase(edid)
        else
          lookupKey := LowerCase(srcPat) + '|' + LowerCase(edid);
        slQuestKey.Add(lookupKey);
        slQuestTag.Add(qtag);
      end;
    end;
  finally
    raw.Free;
  end;

  Result := (slRenderText.Count > 0) and (slStrip.Count > 0);
end;

function ExpectedDbTagKey(const srcFile, edid: string): string;
var
  i: integer;
  exactKey, ccKey: string;
begin
  Result := '';
  if (edid = '') or (slQuestKey.Count = 0) then Exit;
  exactKey := LowerCase(srcFile) + '|' + LowerCase(edid);
  ccKey    := 'cc*|' + LowerCase(edid);
  for i := 0 to Pred(slQuestKey.Count) do begin
    if slQuestKey[i] = exactKey then begin
      Result := slQuestTag[i];
      Exit;
    end;
    if StartsCI(srcFile, 'cc') and (slQuestKey[i] = ccKey) then begin
      Result := slQuestTag[i];
      Exit;
    end;
  end;
end;

// Returns the previous override in load order (winning override excluding QuestMarkers_*),
// falling back to mst itself.
function PriorWinningRecord(mst: IInterface): IInterface;
var
  k: integer;
  ov: IInterface;
begin
  Result := mst;
  for k := 0 to Pred(OverrideCount(mst)) do begin
    ov := OverrideByIndex(mst, k);
    if not StartsCI(GetFileName(GetFile(ov)), 'QuestMarkers_') then
      Result := ov;
  end;
end;

// Returns how many known/legacy tags sit at the front, the first matched tag, and the remaining base text.
function ExtractLeadingTags(const s: string; var firstTag, baseName: string): integer;
var
  i, tLen: integer;
  hit: boolean;
begin
  Result := 0;
  firstTag := '';
  baseName := Trim(s);
  repeat
    hit := False;
    for i := 0 to Pred(slStrip.Count) do
      if StartsCI(baseName, slStrip[i]) then begin
        tLen := Length(slStrip[i]);
        if Result = 0 then
          firstTag := Copy(baseName, 1, tLen);
        baseName := Trim(Copy(baseName, tLen + 1, Length(baseName)));
        Inc(Result);
        hit := True;
        Break;
      end;
  until not hit;
end;

// Extracts every <...> token in order of appearance.
procedure ExtractAngleTokens(const s: string; outList: TStringList);
var
  p, len, closePos, innerLt: integer;
  rest, inner, tok: string;
begin
  outList.Clear;
  p := 1;
  len := Length(s);
  while p <= len do begin
    if Copy(s, p, 1) = '<' then begin
      rest := Copy(s, p, len - p + 1);
      closePos := Pos('>', rest);
      if closePos > 1 then begin
        inner := Copy(rest, 2, closePos - 2);
        innerLt := Pos('<', inner);
        if innerLt > 0 then begin
          p := p + innerLt;
          Continue;
        end;
        tok := Copy(rest, 1, closePos);
        outList.Add(tok);
        p := p + closePos;
        Continue;
      end;
    end;
    Inc(p);
  end;
end;

// Checks that every <...> token from masterStr survives intact in overStr.
function TokensSurvive(const masterStr, overStr: string; var detail: string): boolean;
var
  mToks, oToks: TStringList;
  i: integer;
begin
  Result := True;
  detail := '';
  mToks := TStringList.Create;
  oToks := TStringList.Create;
  try
    ExtractAngleTokens(masterStr, mToks);
    ExtractAngleTokens(overStr, oToks);
    if mToks.Count <> oToks.Count then begin
      Result := False;
      detail := 'expected ' + IntToStr(mToks.Count) + ' <...> token(s), found ' + IntToStr(oToks.Count);
      Exit;
    end;
    for i := 0 to Pred(mToks.Count) do begin
      if mToks[i] <> oToks[i] then begin
        Result := False;
        detail := 'token "' + mToks[i] + '" became "' + oToks[i] + '"';
        Exit;
      end;
    end;
  finally
    mToks.Free;
    oToks.Free;
  end;
end;

function ValidateChangedNnam(
  const ovrVal, mstVal, path: string;
  allowNnam: boolean;
  var expectedTag, offender: string
): boolean;
var
  nTags, tMask: integer;
  nnamTag, baseVal, tokDetail: string;
begin
  Result := True;
  offender := '';

  if not allowNnam then begin
    Result := False;
    offender := path + ' (NNAM changed on non-Misc quest while ALLOW_NNAM_ON_ALL = False)';
    Exit;
  end;

  nTags := ExtractLeadingTags(ovrVal, nnamTag, baseVal);
  if nTags = 0 then begin
    Result := False;
    offender := path + ' (modified without known tag)';
    Exit;
  end;
  if nTags > 1 then begin
    Result := False;
    offender := path + ' (' + IntToStr(nTags) + ' stacked tags)';
    Exit;
  end;

  tMask := CurrentTagMask(nnamTag);
  if tMask = 0 then begin
    Result := False;
    offender := path + ' (legacy tag: ' + nnamTag + ')';
    Exit;
  end;

  if (expectedTag <> '') and (nnamTag <> expectedTag) then begin
    Result := False;
    offender := path + ' (tag ' + nnamTag + ' does not match quest tag ' + expectedTag + ')';
    Exit;
  end;
  if expectedTag = '' then
    expectedTag := nnamTag;

  if not TokensSurvive(mstVal, ovrVal, tokDetail) then begin
    Result := False;
    offender := path + ' (token lost: ' + tokDetail + ')';
    Exit;
  end;
  if Trim(baseVal) <> mstVal then begin
    Result := False;
    offender := path + ' (base text drift: "' + baseVal + '" vs "' + mstVal + '")';
    Exit;
  end;
end;

// Recursively compares ovrEl against mstEl: element counts, child Names, and leaf GetEditValue.
function CompareRecursive(
  ovrEl, mstEl: IInterface;
  const path: string;
  isObjectives, isObjectiveItem, allowNnam: boolean;
  var expectedTag, offender: string
): boolean;
var
  ovrCount, mstCount, i: integer;
  cOvr, cMst: IInterface;
  cName, cPath, ovrVal, mstVal: string;
begin
  Result := True;
  offender := '';

  ovrCount := ElementCount(ovrEl);
  mstCount := ElementCount(mstEl);
  if ovrCount <> mstCount then begin
    Result := False;
    offender := path + ' (element count ' + IntToStr(ovrCount) + ' vs baseline ' + IntToStr(mstCount) + ')';
    Exit;
  end;

  if ovrCount = 0 then begin
    if GetEditValue(ovrEl) <> GetEditValue(mstEl) then begin
      Result := False;
      offender := path;
    end;
    Exit;
  end;

  for i := 0 to Pred(ovrCount) do begin
    cOvr  := ElementByIndex(ovrEl, i);
    cMst  := ElementByIndex(mstEl, i);
    cName := Name(cOvr);
    if isObjectives then
      cPath := path + '[' + IntToStr(i) + ']'
    else
      cPath := path + '\' + cName;

    if cName <> Name(cMst) then begin
      Result := False;
      offender := cPath + ' (child name "' + cName + '" vs baseline "' + Name(cMst) + '")';
      Exit;
    end;

    if isObjectiveItem and (Signature(cOvr) = 'NNAM') then begin
      ovrVal := Trim(GetEditValue(cOvr));
      mstVal := Trim(GetEditValue(cMst));
      if ovrVal <> mstVal then begin
        if not ValidateChangedNnam(ovrVal, mstVal, cPath, allowNnam, expectedTag, offender) then begin
          Result := False;
          Exit;
        end;
      end;
      Continue;
    end;

    if not CompareRecursive(
      cOvr, cMst, cPath,
      False, isObjectives, allowNnam,
      expectedTag, offender
    ) then begin
      Result := False;
      Exit;
    end;
  end;
end;

// Compares every top-level element of QUST except Record Header and FULL.
function OnlyAllowedFieldsDiffer(
  ovr, baseRec: IInterface;
  allowNnam: boolean;
  var expectedTag, offender: string
): boolean;
var
  ovrCount, mstCount, i: integer;
  el, mel: IInterface;
  nm: string;
begin
  Result := True;
  offender := '';

  ovrCount := ElementCount(ovr);
  mstCount := ElementCount(baseRec);
  if ovrCount <> mstCount then begin
    Result := False;
    offender := 'QUST (top-level element count ' + IntToStr(ovrCount) + ' vs baseline ' + IntToStr(mstCount) + ')';
    Exit;
  end;

  for i := 0 to Pred(ovrCount) do begin
    el  := ElementByIndex(ovr, i);
    mel := ElementByIndex(baseRec, i);
    nm  := Name(el);

    if nm <> Name(mel) then begin
      Result := False;
      offender := nm + ' (expected "' + Name(mel) + '")';
      Exit;
    end;

    if Pos('Record Header', nm) = 1 then Continue;
    if Signature(el) = 'FULL' then Continue;

    if not CompareRecursive(
      el, mel, nm,
      (nm = 'Objectives'), False, allowNnam,
      expectedTag, offender
    ) then begin
      Result := False;
      Exit;
    end;
  end;
end;

function Initialize: integer;
var
  fi, gi, mi: integer;
  f, grp, rec, mst, baseRec: IInterface;
  fname, full, dispFull, baseName, mstName, mstType, expectedTag, dbTagKey,
  offender, tokDetail: string;
  nTags, newRecs, tagMask, keyMask, pluginVarMask, pluginChecked: integer;
  allowNnam: boolean;
begin
  Result := 0;
  cPass := 0; cFail := 0; cWarn := 0;
  dbDir  := ResolveDbDir;
  outDir := EnsureDir(dbDir + 'output\');
  if not LoadTables(dbDir) then begin
    Result := 1;
    Exit;
  end;

  slReport := TStringList.Create;
  slReport.Add('=== Quest Tagger :: Validation ===');
  slReport.Add('Loaded ' + IntToStr(slRenderText.Count) + ' current rendered tags from tags.tsv');
  slReport.Add('Loaded ' + IntToStr(slStrip.Count) + ' total strip tokens from strip.txt');
  if slQuestKey.Count > 0 then
    slReport.Add('Loaded ' + IntToStr(slQuestKey.Count) + ' quest tag mappings from quests.tsv');
  slReport.Add('');

  for fi := 0 to Pred(FileCount) do begin
    f := FileByIndex(fi);
    fname := GetFileName(f);
    if not StartsCI(fname, 'QuestMarkers_') then Continue;

    slReport.Add('--- ' + fname + ' ---');

    for mi := 0 to Pred(MasterCount(f)) do
      slReport.Add('  master: ' + GetFileName(MasterByIndex(f, mi)));

    newRecs       := 0;
    pluginVarMask := 31;  // all 5 variant bits initially eligible
    pluginChecked := 0;

    grp := GroupBySignature(f, 'QUST');
    if not Assigned(grp) then begin
      slReport.Add('  WARNING | no QUST group - empty plugin');
      Inc(cWarn);
      Continue;
    end;

    for gi := 0 to Pred(ElementCount(grp)) do begin
      rec := ElementByIndex(grp, gi);
      if Signature(rec) <> 'QUST' then Continue;

      mst := Master(rec);
      if not Assigned(mst) then begin
        Inc(newRecs);
        Inc(cFail);
        slReport.Add('  FAIL    | ' + EditorID(rec) + ' | new record, not an override');
        Continue;
      end;

      if COMPARE_TO_WINNING_OVERRIDE then
        baseRec := PriorWinningRecord(mst)
      else
        baseRec := mst;

      full        := PathValue(rec, 'FULL');
      mstName     := PathValue(baseRec, 'FULL');
      mstType     := PathValue(baseRec, 'DNAM\Type');
      allowNnam   := ALLOW_NNAM_ON_ALL or (mstType = 'Miscellaneous') or (mstType = 'None') or (Trim(mstName) = '');
      expectedTag := '';

      if Trim(mstName) <> '' then begin
        nTags := ExtractLeadingTags(full, expectedTag, baseName);
        if nTags = 0 then begin
          Inc(cFail);
          slReport.Add('  FAIL    | ' + EditorID(rec) + ' | override carries no tag: ' + full);
          Continue;
        end;
        if nTags > 1 then begin
          Inc(cFail);
          slReport.Add('  FAIL    | ' + EditorID(rec) + ' | ' + IntToStr(nTags) + ' stacked tags: ' + full);
          Continue;
        end;
        if CurrentTagMask(expectedTag) = 0 then begin
          Inc(cFail);
          slReport.Add('  FAIL    | ' + EditorID(rec) + ' | legacy tag: ' + expectedTag + ' in "' + full + '"');
          Continue;
        end;
        if not TokensSurvive(mstName, full, tokDetail) then begin
          Inc(cFail);
          slReport.Add('  FAIL    | ' + EditorID(rec) + ' | token lost in FULL (' + tokDetail + '): ' + full);
          Continue;
        end;
        if Trim(baseName) <> Trim(mstName) then begin
          Inc(cFail);
          slReport.Add('  FAIL    | ' + EditorID(rec) + ' | base name drift: "' + baseName + '" vs baseline "' + mstName + '"');
          Continue;
        end;
      end else if Trim(full) <> '' then begin
        Inc(cFail);
        slReport.Add('  FAIL    | ' + EditorID(rec) + ' | baseline FULL was empty, override wrote: ' + full);
        Continue;
      end;

      if not OnlyAllowedFieldsDiffer(rec, baseRec, allowNnam, expectedTag, offender) then begin
        Inc(cFail);
        slReport.Add('  FAIL    | ' + EditorID(rec) + ' | invalid difference outside FULL/NNAM: ' + offender);
        Continue;
      end;

      if expectedTag = '' then begin
        Inc(cFail);
        slReport.Add('  FAIL    | ' + EditorID(rec) + ' | override carries no tag in FULL or Objectives[*]\NNAM');
        Continue;
      end;

      tagMask := CurrentTagMask(expectedTag);
      if tagMask = 0 then begin
        Inc(cFail);
        slReport.Add('  FAIL    | ' + EditorID(rec) + ' | legacy tag: ' + expectedTag);
        Continue;
      end;

      dbTagKey := ExpectedDbTagKey(GetFileName(GetFile(mst)), EditorID(mst));
      if dbTagKey <> '' then begin
        keyMask := TagKeyVariantMask(dbTagKey, expectedTag);
        if keyMask = 0 then begin
          Inc(cFail);
          slReport.Add('  FAIL    | ' + EditorID(rec) + ' | tag ' + expectedTag + ' does not match quests.tsv tag key "' + dbTagKey + '"');
          Continue;
        end;
        tagMask := tagMask and keyMask;
      end;

      if (pluginVarMask and tagMask) = 0 then begin
        Inc(cFail);
        slReport.Add('  FAIL    | ' + EditorID(rec) + ' | mixed variants in plugin: ' + expectedTag +
                     ' (' + MaskToVariants(tagMask) + ') conflicts with ' + MaskToVariants(pluginVarMask));
        Continue;
      end;
      pluginVarMask := pluginVarMask and tagMask;
      Inc(pluginChecked);

      if Trim(full) = '' then
        dispFull := '(no name) [' + expectedTag + ' on objectives]'
      else
        dispFull := full;

      Inc(cPass);
      slReport.Add('  PASS    | ' + GetFileName(GetFile(baseRec)) + ' | ' + IntToHex(FixedFormID(mst), 8) +
                   ' | ' + EditorID(rec) + ' | ' + dispFull);
    end;

    if pluginChecked > 0 then
      slReport.Add('  VARIANT | ' + MaskToVariants(pluginVarMask));

    if newRecs = 0 then
      slReport.Add('  ESL     | valid - override-only plugin, 0 new records')
    else
      slReport.Add('  ESL     | INVALID - ' + IntToStr(newRecs) + ' new records present');
    slReport.Add('');
  end;

  slReport.Add('=== Summary ===');
  slReport.Add('PASS     : ' + IntToStr(cPass));
  slReport.Add('FAIL     : ' + IntToStr(cFail));
  slReport.Add('WARNING  : ' + IntToStr(cWarn));
  slReport.SaveToFile(outDir + 'validation_report.txt');

  AddMessage('Validation: ' + IntToStr(cPass) + ' pass, ' + IntToStr(cFail) + ' fail, ' + IntToStr(cWarn) + ' warn.');
  AddMessage('Report: ' + outDir + 'validation_report.txt');
end;

function Process(e: IInterface): integer;
begin
  Result := 0;
end;

function Finalize: integer;
begin
  if Assigned(slReport)     then slReport.Free;
  if Assigned(slStrip)      then slStrip.Free;
  if Assigned(slRenderText) then slRenderText.Free;
  if Assigned(slRenderMask) then slRenderMask.Free;
  if Assigned(slTagKeys)    then slTagKeys.Free;
  if Assigned(slTagRows)    then slTagRows.Free;
  if Assigned(slQuestKey)   then slQuestKey.Free;
  if Assigned(slQuestTag)   then slQuestTag.Free;
  Result := 0;
end;

end.
