# Moving a project to a newer Archicad version and its template attributes

Use when a user wants an older project (e.g. AC26) to live "natively" in a newer version with the
attributes, layers, properties, pens, favorites of that version's (German) template, keeping their
own attributes.

## What the pros do (and what to tell the user)

- There is **no one-click converter** from Graphisoft or the community. Standard practice: open the
  project in the new version, run **"Archicad Bibliotheken migrieren"**, then reconcile attributes
  type by type in the Attribute-Manager (Anhängen / Nach Index / Nach Name + "Löschen und
  Ersetzen"). The alternative "new file from template + merge
  (Dazuladen)/hotlink" is only worth it for a project with few views and layouts: see "Merge or
  convert in place" below.
- Elements reference attributes **by index**, not by name. Never redefine a template attribute
  under its index (all elements and library parts using it change); keep template attributes, append
  own ones in a separate index range (community practice: gap, e.g. ≥ 1000), point favorites at them.
- Graphisoft's automation: **"Attribute durch Datei ersetzen"** (not in the menus — add via
  Arbeitsumgebung; TXT from Attribute-Manager "Sichern als TXT", add a replacement column; NOT
  undoable; replacement attributes must be appended first; ignores pens, pen sets, layer
  combinations, MEP systems, operation profiles).
- Tapir equivalents with `dryRun`: `DeleteAndReplaceAttributes` (rewrites all references incl.
  favorites/tool defaults/override rules; layers move elements), `ReindexAttributes`/`ReindexLayers`
  (own range without losing references), `ImportAttributesFromProject`. All from AC27. Limits: hotlinked
  modules, indices typed in GDL scripts, curtain-wall favorite frame/panel classes.
- Import properties and classifications BEFORE building materials, otherwise material property
  values are lost (AC28 Help, Attribute-Manager import note).
- AC28 Global Library (libpacks) is labelled technology preview for new projects only; legacy
  monolithic and global library cannot be mixed — ask which template before starting.
- An AC26 HKLSE-Modeller network becomes plain GDL objects in AC27+: check that no AC26-only work
  stream is still running on the project before recommending the move.

## Merge or convert in place: decide by counting

Count before choosing, and give the user the numbers:
- **What a merge would lose**: layouts, drawings and views from `GetNavigatorItemTree` (`LayoutBook`,
  `PublicViewMap`). Forum reports: views, details and worksheets do not come along; on the layout book
  they disagree (missing, or drawings linked to the old file). Not tested here, say so.
- **How many used attributes have exactly the template's name.** The Help says merge matches attributes
  by name and appends unknown names (some forum posts say by index). Few matches mean the old→new
  mapping is needed on both paths, so a merge saves nothing.
- Tapir's `MergeFile` places a hotlink and breaks it, so it brings model elements only.

Many layouts or few name matches → convert a copy in place. Forum pages read with `web_extract` start
with long cookie text: grep the saved full text for the topic words instead of reading the excerpt.

## Converting a copy to a "native" file of the new version (in place)

Target state this user wants: as if drawn from scratch in the new version's template. Template lines,
pens, override rules, classification, properties and favorites apply; the old classification system is
converted in place into the template's one and the other old systems are deleted once nothing uses them
(`references/classification-system-migration.md`); own things still needed sit at
**index 1000 and up** (not layers: they keep their index, see step 5) with as many parameters as possible set to template values; unused things are
deleted. Put the copy next to the original, never touch the original, work on a local copy in a hidden
Archicad (several instances are fine) and save each verified stage under its own file name.

1. **Fingerprint** the copy after library migration: element guid → type, 3D bounding boxes, and
   `GetMissingAttributes`. Old projects already have missing references, so only the difference counts.
2. **Purge unused attributes in rounds** until nothing is left, composites and profiles first: deleting
   them frees materials, then surfaces, then fills. `GetUnusedAttributes` has two blind spots: it listed
   every pen table although views use pen sets (keep them), and it ignores MEP systems (their surface
   gets deleted; repair it with the template value). `DeleteAttributes` needs the id nested:
   `{attributeType, attributeId:{attributeId:{guid}}}`.
3. **Compare with the fingerprint** and diff the missing-attribute lists entry by entry, because equal
   counts can hide a change. Then `SaveProject {projectPath}`; the session continues in the new file.
4. **Write the mapping as data** (one file: replace-by-template-index, own-from-1000, rest takes the
   template attribute of the same index) and check it for unknown indices and missing targets before running.
   Same index does not mean same meaning: compare names and definitions, above all in the upper index range.
5. **Move own attributes to 1000+** with `ReindexAttributes` (`maxPlaceholders` ≥ 1000), all of a type in
   one call. Measured on a 1 GB project: about 40 s per attribute, so run it as a background job with a log.
   A `dryRun` costs about as much per attribute; do not use it to count usage.
   **Success is not completeness:** after every type diff `GetMissingAttributes` against the fingerprint.
   - **`ReindexAttributes` shifts columns whose core anchor is not `Center`** in x/y (seen up to 65 cm, every
     off-centre column that was rewritten; no error). Read all column origins before the first run, move the
     columns back with `MoveElements` after every run (layers must be shown), then compare 3D boxes again.
     Fingerprint after EVERY stage, not only after the purge, and compare 2D fields against a reference copy too.
   - **`DeleteAndReplaceAttributes` on a cover fill used by multi-plane roofs deforms the roofs** (eaves
     overhang reset to 0.8 m, `overhangType` to Manual, material overrides switched on, skylights follow; no
     error). If the index is free in the template, leave such an attribute in place instead of replacing it.
   - Creating and overwriting attributes is safe and exact: new ones take the lowest free index, so create in
     ascending order with placeholder attributes in the gaps, then delete the placeholders. Only operations
     that rewrite elements are risky: gate each one on the 3D-box comparison and save only when it is clean.
   - **Never overwrite zone categories that are in use** (`ImportAttributesFromProject` with `overwriteExisting`):
     every zone of the category gets the template's stamp with default settings, so plan content is lost, no error.
     Import only missing categories and rename the existing ones. Compare the stamp GDL parameters of all zones
     against a reference copy; the 3D box of a zone includes its stamp, so a box change can point to this.
   - **Views with custom layer states** store layer GUIDs, and the API cannot change them. Before `ReindexLayers`,
     turn each state into a named layer combination and assign it. Layers the view does not list are hidden (measured).
     `SetViewSettings` fails with "Failed to set navigator item view settings" when the view names a missing pen set
     or model view option: pass a valid one in the same call.
   - **Layers of a .mod hotlink**: `UpdateHotlinks` keeps the elements on their old layers. Remove the instance
     (`DeleteHotlinkNodes`), renumber the layers, place it again with the same settings: layers are matched by name.
     The module elements get new GUIDs, so check first that no solid element link joins module and project elements.
   - **`ReindexLayers` fails with "N of its elements could not be moved"** when the layer holds labels or section
     markers: it tries to move their sub-objects one by one, which Archicad refuses. This is not a lock. Before the
     call, put the owners (CutPlane, Label, Detail, Drawing ..., in **every** database, not only the floor plan) on
     another visible layer with `SetDetailsOfElements`; the sub-objects follow. Move the owners back afterwards.
     `SetDetailsOfElements` needs the source layer to be visible.
   - **`ReindexLayers` to index 1000+ took about 5 minutes per call** with 866 temporary placeholders. Try filling
     the free indices once with own placeholder layers and deleting only the target index before each batch.
   - **Do NOT renumber or delete layers in a project with annotated sections.** Deleting a layer, even an empty one,
     deletes associative labels and dimensions in sections/elevations (measured: 190 of 235 lost after a full
     `ReindexLayers` run, which deletes the old layers). Rebuilding all sections first does not prevent it. Moving
     the elements alone is harmless. Do this instead: keep the indices, `RenameAttributes` the main layers to the
     template names, `CreateLayers` for the missing template layers (`ImportAttributesFromProject` cannot read
     layers from a closed file), delete nothing. Took 1 minute, lost nothing. Consequence: layer numbers differ from
     the template, so check everything that refers to layers by index (favorites, imported layer combinations).
     Compare labels/dimensions of all windows with the untouched file before every save. The other notes on
     `ReindexLayers` in this list only apply to projects without such annotations.
   - **Pictures cannot change layer** (`SetDetailsOfElements`: "Failed to change element"; `ModifyPictures` has no
     layer) and therefore block `ReindexLayers`. Build a helper .pln with only the pictures on layers of the same
     name, delete them from the project, renumber, then `MergeFile` it: layers match by name, position, size, angle
     and draw index stay the same. Merge while all layers are visible, delete the other elements it brings along,
     ungroup the result (`UngroupElements`) and delete the empty hotlink node. The pictures get new GUIDs.
   - **`GetElementsByType` can miss elements of a section** (33 of 40 dimensions listed at first, all 40 later).
     `ReindexLayers` then reports "still on the old layer"; repeating the call worked. Compare all windows with a
     list from the untouched file before saving, because deleting a layer deletes its elements.
   - **Placeholders**: creating 949 layers once took 65 minutes, afterwards a layer took about 20 to 25 seconds.
     Save the file as a work copy right after that step, so an abort does not cost the hour again.
   - Elements inside hotlinks keep the old index (`hotlinkElements` in the answer is only a count, no error).
     Leave attributes used by IFC/module hotlinks at their original index. `UpdateHotlinks` on an IFC node
     blocks on the dialog "Lage der Bibliothekselemente" and would re-import the file.
   - Building materials inside stair parts cannot be moved (`ACAPI_Element_Change` -2130312313), railing
     parts only partly, also not with `SetGDLParametersOfElements`. The attribute then stays where it is.
   - Monolithic stairs can lose building material and side fill: compare with the reference copy and set them
     again with `ModifyStairs` (`structures[].monolith`, layer shown).
   - Harmless in a field diff: zone `stampAngle` and column `axisRotationAngle` off by multiples of 2π,
     object `lookId`, automatic tread/riser IDs, floor plan polygon rounding.
   - A stale single-material field on composite walls is reported as missing but has no effect.
   - A new attribute lands on the lowest free index, which old dangling references may point to.
6. **Building materials: compare λ, density and priority before taking the template's values.**
   The user's decision when converting a project to a native file: a material that differs only in λ/density
   and intersection priority takes the template's material; one without a real counterpart stays own. Name the
   consequence openly: a template "Vollziegel" can be a modern light brick (λ 0.139 instead of 0.81), which
   falsifies heat checks of an existing building. Offer to correct the values inside the template material.
7. **Merge layers only when their visibility is identical in every layer combination the views use**
   (also check views with custom layer states). Room stamps or dimensions split by building otherwise
   change the plans; keep them separate from 1000 up.
8. Tell the user that taking template surfaces changes 3D colours and textures.
9. **Then the additive types**, in this order. Add only what is missing by name, change no existing item, and
   map every reference by NAME, because GUIDs and indices differ between template and project:
   - **Pen tables**: `ImportAttributesFromProject` with `overwriteExisting:false`.
   - **Layer combinations**: the same import can answer `failed` for all of them. Use
     `CreateLayerCombinations` with the template's states mapped by layer name and own layers hidden.
   - **MEP systems**: `RenameAttributes` the systems that mean the same (keeps their look), keep own ones that
     carry material information (steel, stoneware), `CreateMEPSystems` the rest. `GetMEPSystems` returns
     `domain` as a list, the create command wants the string. The same index can mean another system.
   - **Classification and properties, before the favorites**: properties are often complete already, compare by name.
     A classification system of the same name is NOT proof: it can come from an IFC hotlink and refuse every
     assignment. Test one real assignment, and convert the project's old system in place:
     `references/classification-system-migration.md`.
   - **Override rules, then combinations**: replace fill and surface GUIDs in `style` and `criterionXML` by name;
     class criteria are stored as system name + item id, so the template's rules need no mapping, and the project's
     own rules follow when their system is renamed in place. Rules with
     `fillBackgroundPen: 0` (transparent) are refused on create and modify with a misleading "name must be
     unique". Look for an existing project rule with the same criterion and style and use it in the combination;
     list the others for the user. Compare criterion and style after creating.
   - **Favorites**: open the `.tpl` in an own instance (`OpenProject` takes only pln/pla), `ExportFavorites`
     `format:"xml"` into an existing folder, `ImportFavorites` with `conflictPolicy:"Skip"`. Attributes resolve by
     name, not index. **Classifications can be dropped silently**: count them before and after with
     `GetFavoriteDetails`. Seen when the system named in the XML was a write-protected one from a hotlink: import the
     template's system first. Only if the project stays on its old system, replace system name and
     `EditionVersion` in the XML files with that one; the item ids then resolve. Check the attributes
     by exporting the project's favorites again and comparing the name references per file, new favorites only.
   - **Template check rules query the template's classification system** and report nonsense until the elements are
     moved to it.
   - **Surface textures**: `CreateSurfaces` with `overwriteExisting` can report success and keep the old picture
     (seen on Tapir 3.0.0: the old file location wins over the new name; fixed in 3.2.0 per its release notes, #4463). A newly created surface takes the
     texture. Read `texture.name` back.

**Gate for every stage** (one script, short output, save under a new name only when all pass): element types and
3D boxes against the fingerprint; zone stamps; missing references; solid element operations; schedule rows (publish
to xlsx before and after, an empty schedule raises no error); all 2D elements of
**every** section, elevation, detail and layout with their layer. The floor plan alone looks clean while section
annotations are gone. After a destructive step check at once, not at the end of the run. If something is lost, go
back to the last clean stage and repeat the step in small parts on the unsaved file until the cause is measured.
Probes (test layers, test rules) stay in the open file: reopen the clean stage before the real run.

**Long runs**: save a work copy after each block, write the current item to a file, and restart from the work copy
after a crash; stop when the same item crashes twice. Keep state files that describe what is already done to the
work copy. Wait for a job by process id: `pgrep -f <name>` in a wait loop finds the loop's own command line.

## Procedure (verified)

1. **Inventory, read-only, on local copies** in hidden Archicads (`scripts/hidden_ac_steps.py` with
   step `{"py": "dump_attrs.py"}`, `EXTRA=scripts/dump_attrs.py`). Four runs:
   new-version template (open the `.tpl`: `allowUntitled:true`, `expectName:'"isUntitled": true'`),
   old-version template, the project in its own version, **and the project opened in the new version
   with library migration** (choose "Archicad Bibliotheken migrieren" via `dlg.py` — it is a copy and
   is never saved). Templates open in ~1 min, a 1 GB project in ~3–4 min.
2. **Usage data only from the new-version run:** `GetUnusedAttributes` and `GetAttributeIndexes`
   answer "requires Archicad 27" on AC26 — do not read that as "nothing used". In AC28 it took ~80 s
   on a 1 GB project. Attribute GUIDs stay identical when the project is opened in the newer
   version, so decisions keyed by GUID carry over between copies and the live file.
3. **Compare offline** (Python): normalise names (casefold, NBSP→space, strip office prefixes like
   "MW", "WI |", "Außenwand |", punctuation) then exact match → "gleich", `difflib` ≥ 0.72 →
   "ähnlich (prüfen)", else "ohne Gegenstück"; mark used/unused, index conflicts, and the template
   attributes the project lacks. Name similarity is only a proposal — composites/materials with fire
   or thermal values need the architect's decision. `difflib` alone pairs short names wrongly
   (`Kies 1` → `Kreis 1`): treat anything after prefix stripping as "ähnlich", never "gleich", and
   require a shared word for short names.
4. Deliver an **xlsx per attribute type** with status colour, used flag, indices, proposal, proposed
   action and an empty "Entscheidung" column, plus a short report (counts table, findings, risks).
   Strip control characters before writing (Archicad's own layer is named `\x14`; openpyxl refuses it).
   Script: `scripts/compare_template_attrs.py <project-in-new-version.json> <new-tpl.json>
   [<old-tpl.json>] [--out DIR]` (writes `zuordnung_attribute.xlsx/.csv/.json`, prints a count table).
5. **Decision workbook with drop-downs** (the user decides in Excel, fast): one sheet per type,
   column A "Aktion" (fixed list: template übernehmen / ersetzen durch Ziel / behalten (eigen) /
   löschen / offen), column B "Ziel" listing `AC28: <name>` (template) and `Projekt: <name>` (own, so
   two own attributes can be merged), both pre-filled with the proposal; a properties sheet whose
   target is the property that receives the values; a hidden `GUID` column for feeding the
   decisions back. openpyxl recipe: lists on a hidden sheet `Listen`, one workbook `DefinedName`
   per list, `DataValidation(type="list", formula1="=L_<Type>")`; conditional formatting red for
   "ersetzen" without target and "löschen" on a used attribute, blue for "offen"; an instruction
   sheet (copy-paste keeps the list; filter by status). Formulas newer than Excel 2010 need the
   `_xlfn.` prefix in the file (`=_xlfn.TEXTJOIN(...)`, as ArrayFormula) or Excel/LibreOffice show
   `#NAME?`. Verify headless: `libreoffice --convert-to ods` and grep
   `content-validation`/the sheet's validation names, or convert to csv and read formula results.
6. **Keep the new template's indices (work from the template's side).** Measure first: per type,
   how many template indices are occupied in the project by a *different* name — in a typical
   older project almost all are (layers, materials, surfaces, fills), so "Nach Index" import would
   silently redefine project attributes. Order that preserves template indices: (a) move the
   colliding project attributes up into an own range (`ReindexAttributes`, dryRun; all references
   follow; layers only in projects without annotated sections, otherwise align them by name, see
   "Converting a copy" step 5), (b) bring the template attributes in on their original index
   (Attribute-Manager "Nach Index" for layers/materials/surfaces — Tapir cannot import those three
   from a file), (c) `DeleteAndReplaceAttributes` per the decision table (layers: elements move),
   (d) split layers that map to several template layers by an element criterion (type, composite,
   load-bearing property) and set the layer, (e) rename kept own layers into gaps of the template's
   numbering scheme (e.g. external data, backgrounds) and take over the template's layer
   combinations. Pilot with layers only on a copy, compare element counts before/after.
   Layer mapping sheet: rule table (regex on old name → template layer / own name / note) plus an
   template-centred sheet (one row per template layer, `COUNTIF` + `TEXTJOIN` of the old layers
   chosen for it) so the user reviews from the template's side. Ask the user where the old project
   structures by building part (house A–E) while the template structures by work stage.
7. Then the change script (palette with per-row decision: übernehmen / ersetzen durch / behalten /
   löschen, saved decisions, dryRun preview, `ExecuteCommands` undo steps, `GetMissingAttributes`
   check). Test on a copy before the live file; never save from the script. Before commissioning it,
   do the gap check below and consider requesting it from the Tapir bot (SKILL.md → "Community scripts first").

## Inventory of the project the user has open (live, read-only)

When the user asks for the inventory of the file that is already open (not a copy):

1. Find the instance: on the notebook, per `ARCHICAD*` process list the listening ports in 19723–19743 and
   call `GetProjectInfo`; pick the one whose `projectPath` is the file. Hidden test instances have no port.
2. Run `scripts/dump_attrs.py` against that port with a small wrapper that defines `tapir()/api()/res/save()/L()`
   and `exec`s it (only read commands: `GetAttributesByType`, `GetUnusedAttributes`, `GetAllProperties` …).
   Start the wrapper through a one-off **ScheduledTask** (`LogonType Interactive`, `cmd /c uv run --python 3.12
   --no-project … > log`). A process started with `Start-Process` from the SSH session dies when the session
   ends — the log then just stops with no error. `GetUnusedAttributes` takes ~2 min on the live project.
3. Read progress from the log; delete the task and helper files afterwards. A modal dialog in the user's
   Archicad cannot be seen over SSH (window enumeration returns nothing) — ask the user if a call hangs.
4. Diff against the earlier inventory by attribute **GUID** (new / gone / renamed / index changed per type):
   attributes that were only ported stay identical, new ones are leftovers of other work (e.g. IFC import
   layers/surfaces). MEP systems get new GUIDs on a version change — match them by name.
5. Ask which version is the migration target before re-running comparisons: a user may work in a newer
   version (AC30) while the target stays the one decided earlier (AC28); the earlier decision table then
   stays valid and only the new attributes need rows.

## What Archicad already does vs. the real gap (AC28 Help)

Check this before specifying any migration script — the user will ask "doesn't the manager do that
already?", and a script request that rebuilds built-in features wastes the effort.

| Built in (one attribute at a time) | Missing |
|---|---|
| Attribute-Manager Anhängen / Nach Index / Nach Name (+ "Alle zugewiesenen Attribute einbinden") | side-by-side comparison of project vs. template with used/unused |
| "Löschen und Ersetzen" with missing-attribute warning — only layers (elements move), lines, fills, surfaces, building materials, profiles, zone categories | replace-on-delete for composites, pen sets, layer combinations |
| "Bereinigen" (purge unused, cannot cause missing attributes), "Neu indizieren" | one decision list for hundreds of attributes, resumable, applied in one pass |
| Property/Classification-Manager import/export (XML or project file) | moving property values to another property before deleting; re-assigning elements to new classification items (e.g. AC26 → AC28 classification) — not found in Help, not tested in Archicad |

Marketplace script **Template Alignment** (`marketplace/template-alignment/`, bot-written; check
`listing.json` for the current version and changelog) covers the comparison, per-row decisions (keep /
take template / replace / delete / rename with prefix / import), saved decisions
(`Documents\Tapir\template-alignment\<project>.json`), xlsx export, apply with preview and report,
property value moving and classification re-assignment by item ID. It reads layers, materials and
surfaces only from a second running Archicad with the template open (*Find* → *Template open in*),
runs in its own window (not a hidden run) and leaves out the Global Library switch.
Version 1.1.0 (bot follow-up) adds: optional "keep template indexes, move project attributes in the
way from 1000" (Reindex before and after import; lines, fills, surfaces, materials, zone categories,
layers), office-prefix matching ("similar (without prefix)"), *Read from Excel…* (export now carries
Index / Template index / GUID), UI language from Archicad's `languageCode` with a manual switch, MEP
systems listed. Measured on the real project: German UI and new columns work; prefix matching raised
building-material matches from 0 to 33 but composites stay at 1 of 98 (names differ beyond the prefix
— our decision workbook remains the better mapping source there).

**Before judging an Apply run, read the saved-decisions JSON** (`template`, `keepTemplateIndexes`,
`indexStart`, the decisions): it shows which file was used as template and which options were on.
If `template` points at the project itself, the run imported from the project into itself and
changes nothing — re-pick the `.tpl`. An Apply that left every index and name unchanged is not
evidence that reindexing is broken until this is ruled out.

Measured on a real AC26 → AC28 GER project (compare, export, apply on line types):
- *Used* matched `GetUnusedAttributes` exactly; compare of ~1,660 rows ran through.
- Its name matching ignores office prefixes ("MW ", "Decke | ", "Holz, "): composites got no match
  at all, materials far fewer than a prefix-stripping comparison. Use our decision workbook for the
  mapping and the script for applying, or request prefix handling.
- Imported template attributes land on the **next free index** (template index 2 → 59), not their
  original one: it does not reindex — use step 6 above when the template's indices matter.
- *Take template* on a *similar* name imported the template attribute but left the old one in place
  (no replace) — check the old attribute after Apply.
- Verify Apply by reading `GetAttributesByType` of the affected type and diffing names/indices
  against the inventory JSON; the script's own report is not enough.

Measured with version 1.1.0 (report sheet of the export after Apply):
- **Delete works** (unused lines, fills, surfaces, composites, profiles all removed); **reindex works**
  for attributes no element blocks (project attribute moved to 1000, template one onto its index).
- **Replace/move fails as soon as doors/windows use the attribute**: "N of the elements that use it could
  not be changed", `ACAPI_Element_Change -2130313112 (fields and memo)` for thousands of elements; a GUID
  from the message resolved to a window library part. Then the template attribute cannot take its index
  either ("'X' occupies this index and could not be moved"). Seen in AC28; in AC30 with migrated libraries `ReindexAttributes` also moved
  attributes used by doors/windows, so test one such attribute on the copy before planning around it.
- Surfaces, building materials, layers and MEP systems are correctly *skipped* for import ("Archicad
  cannot import ... from a file") — they must come in via the Attribute-Manager first.

Global Library switch: library swap and re-pointing placed parts are scriptable (`SetLibraries`,
`ReloadLibraries`, `ChangeLibraryPartOfElements`); Library Localization and Mapping-Value-Table
import are not (`ac_lookup.py limits library`) — name them as manual steps.

## Host dialogs seen on this path

- Opening an older project in the newer version: "Migrationsassistent" — read-only inventory of the
  target state: "Archicad Bibliotheken migrieren"; pure reads that must reproduce the old state:
  "Bibliothekenmigration abbrechen".
- Quitting AC28/AC30: "Überprüfen und reparieren" (broken stair favorites) → "Später", otherwise the
  process stays alive. Report the favorite count to the user as a cleanup item.
- Restart after a crash of the own work instance: "Archicad Projektwiederherstellung" → "Abbrechen" opens the
  requested file and deletes nothing. Never "Alle löschen" or "… andere löschen": the list can hold the user's own
  projects. Then "Öffnen mit exklusivem Zugriff" only when the dialog names the own work copy. Close the
  bug reporter without sending.
