# Changelog — archicad-automation

SemVer; `metadata.version` in the SKILL.md frontmatter mirrors the current version.

## [4.10.0] — 2026-12-29

- Tapir 3.1.0 / 3.2.0: nine new commands, new keys, corrected morph axes, changed listing of
  `GetDetailsOfElements`, live checks on AC26, AC28 and AC30 (GER, INT).
- `Get/SetRenovationStatusOfElements` and `Get3DModelBodiesOfElements` as the recommended way.
- MCP 1.0.0 / multiconn 0.11.4 targets Tapir 3.1.0: the seven 3.2.0 commands go by direct HTTP.
- `project-migration-to-new-template.md`: texture overwrite fixed in 3.2.0.
- Room Heat Load exists in the script marketplace (the old "no such script" note was outdated).

## [4.9.5] — 2026-12-27

- Added general guidance on choosing a visible desktop for user-inspectable design work and a hidden desktop for unattended tests, using a local copy.

## [4.9.4] — 2026-12-24

- `library-elements-instead-of-morphs.md`: floor plan symbols of brick lintel objects, cabinet row ends.

## [4.9.3] — 2026-12-24

- `library-elements-instead-of-morphs.md`: sills as window parameters, base cabinet origin, unreadable window
  parameters, infill walls trimmed by priority.

## [4.9.2] — 2026-12-24

- `library-elements-instead-of-morphs.md`: masonry arches and brick sills with the brick lintel objects,
  compared with window parameters and curved beams; reveal type trap.

## [4.9.1] — 2026-12-24

- `library-elements-instead-of-morphs.md`: cast-iron column as GDL object, multi-segment column limits,
  object angle in radians, opening width lost on library part change.

## [4.9.0] — 2026-12-24

- New mandatory gate before the first use of every element type: Archicad Help, modelling guideline,
  library parameters, community, one probe; one line per type in the build notes, morphs need a reason.
- `ac_lookup.py build-help`: reads the changed Archicad 30 sitemap (`.html`, "undefined" prefix); an
  empty index is refused instead of answering "0 hits" for every query.
- `library-elements-instead-of-morphs.md`: masonry arch and brick sill as window parameters, slit
  glazing, fixed roof glazing, kitchen units.

## [4.8.0] — 2026-12-24

- New references: renovation models, plan sets, photorendering, site context from open geodata, project
  migration, classification system migration (with `dump_attrs.py`, `compare_template_attrs.py`).
- New `references/library-elements-instead-of-morphs.md`: parameters and tools that replace morphs,
  shutters hidden by the model view option, library part changes that reset values, template
  attributes before own ones.
- `renovation-building-model-build-and-check.md`: zone stamps keep one text size in all rooms.

## [4.7.0] — 2026-12-14

Synced to Tapir **3.0.0** (846 commands, 4 new), installed on AC26, AC28, AC30 GER and AC30 INT;
load and new commands verified live (version, loaded module, `ExecuteCommands` with `resultOf`,
`ExecuteAppCommand` Undo with text guard).

- `ac_lookup.py`: reads the split group files of the 3.0.0 index (`commands/<group>-<n>.json`);
  before, 676 of 846 commands showed no schema. Default `--tapir` is 3.0.0. New test
  `tests/test_ac_lookup_index.py`.
- Step 8: `ExecuteCommands` `resultOf` (one undo step for a wall and its doors), batchable list =
  `BatchCommandName` enum, `CreateDoors`/`CreateWindows` batchable (floor plan only).
- Golden rules: Undo through `GetAppCommands`/`ExecuteAppCommand` with text guard; `cancelled: true`
  answers of long reads are incomplete; failed creates now name the missing layer/attribute/part; list
  of traps that 3.0.0 fixed (release notes, to verify by read-back).
- Which channel: MCP 0.7.3 / multiconn 0.11.1 targets Tapir 2.2.0 — the four 3.0.0 commands go by
  direct HTTP.
- `tapir-verified-command-schemas.md`: section "Release 3.0.0" with live checks.

## [4.6.0] — 2026-12-13

archicad-api.com as the source of truth, and practice notes gathered since 4.5.0 (several sessions;
collected here because they were not committed one by one).

- New head section: archicad-api.com pages (`/archicad-addon/`, `/api-coverage/`, `/field-coverage/`,
  `/limits/`, …) decide whether a command exists and which parameters it takes; this skill keeps no
  own command list. `references/tapir-full-command-catalog.md` is frozen at 2.1.0.
- Operating sequence: step 0 (read the planning documents of a tool planned earlier); Archicad terms
  shown to the user come from the installed UI resources of the user's version and language.
- `ExecuteCommands` (Tapir 2.2.0): one undo step, dryRun, test the value batch for new properties on
  a project copy in a second hidden Archicad.
- Hidden work on real projects: recovery dialog, migration assistant, read-only copy, `UpdateZones`
  on AC26 unusable from the API, zone neighbours via `GetRelationsOfElements`, property value format,
  renovation status, building materials, opening positions.
- New references: `heat-load-from-model.md`, `mep-network-from-ifc.md` (AC26 HKLSE parts vs. AC27+
  MEP routes), `script-ui-palettes.md`; new `scripts/printwindow_capture.ps1` (capture a palette or
  dialog window).
- `tapir-verified-command-schemas.md`: field notes Tapir 2.2.0 on AC26 (missing commands,
  classification ids as objects, terrain meshes and their elevations).

## [4.5.0] — 2026-12-04

Findings of archicad-api.com/ai/ and the Tapir MCP server repository (0.7.2) worked in.

- Operating sequence step 4: resolve names from the user's words with `ResolveNames` (since 2.0.0)
  before using them; found / closeMatches (ask) / notFound ("project has no X"); an empty result is
  no answer before names are resolved.
- Step 7 and safety rules: `"dryRun": true` first for the 31 commands that take it (listed); many
  deletes have none (favorites, graphic overrides, design options, …) — read and ask instead.
- Safety rule: a lost response to a changing command is not a failure; check `archicad_get_job()` /
  re-read before repeating.
- New `references/tapir-mcp-server.md`: install lines per client (Claude Desktop/Store bundle, Claude
  Code, Codex, VS Code, Open WebUI, …), the five tools, jobs, pagination, `elements_query`, HTTP
  transport and options, logs, local models, Tapir's `llms.txt`/`commands.md`.
- Which channel: MCP 0.7.1 is on PyPI now (was "GitHub only"); MCP names checked against the 0.7.2
  registry (`project_resolve_names`).

## [4.4.0] — 2026-12-03

Synced to Tapir **2.1.0** (836 commands, none new), installed on AC26, AC28 and AC30 (GER);
load verified live (version, loaded module, `GetZoneStampOfDefaults` on all three); full catalog on AC28/AC30: 2.0.2 crash checks pass, one new failure (`ChangeWindow` with navigator item + window type).

- Golden rule: the 2.0.2 crash on malformed items is fixed in 2.1.0 (#3211); the schema
  regressions of #3223 remain in 2.1.0 (fix #3224 after the release).
- Full catalog regenerated from the 2.1.0 tag; `ac_lookup.py` defaults to 2.1.0.
- New optional keys of 2.1.0 listed in `tapir-verified-command-schemas.md` (not exercised live).

## [4.3.0] — 2026-12-01

- Catalog AC26/AC28 against 2.0.1: crash confirmed on AC26/AC28, four schema regressions
  (`SetGDLDate`, `ModifyRoofs`/`ModifyShells` trimming body, module data, AC26 `GetModelExtent`).

Synced to Tapir **2.0.2** (836 commands, 5 new), installed on AC26, AC28 and AC30 (GER); load
and availability of the new commands verified live, `GetZoneStampOfDefaults` called on all three.

- Golden rule: 2.0.2 can crash Archicad on a malformed item for six input schemas (#3202/#3210,
  fixed by #3211 after the release).
- New section "New since release 2.0.2": `DuplicateAttributes`, `Get/SetZoneStampOfDefaults`,
  `ModifyRadialDimensions`, `GetPolygonVertexIdsOfElements`, `SetDetailsOfElements.keepPosition`,
  `GetDetailsOfElements.readFromOtherDatabases`, `CreateLabels` default content, staggered sections.
- Full catalog regenerated from the 2.0.2 tag; `ac_lookup.py` default `--tapir 2.0.2`.
- Which channel: MCP 0.7.1 / multiconn 0.10.1 (Tapir 2.0.1, 843 commands; GitHub only), tool
  names in snake_case with group prefix.

## [4.2.1] — 2026-11-29

- Element fields verified live on AC30 GER with Tapir 2.0.1: `SetElementFields` can answer
  `success:false` although other fields of the same call were changed — verify by read-back.

## [4.2.0] — 2026-11-29

- `ac_lookup.py fields <type> [path-regex] [--status]` reads the field-coverage checklist
  (archicad-api.com/field-coverage): which settings a command writes by name and which only the
  generic `Get/SetElementFields` reach. New look-up step 3 in SKILL.md, test `test_ac_lookup_fields.py`.

## [4.1.0] — 2026-11-23

Synced to Tapir **2.0.1** (831 commands, 42 new), installed and live-probed on AC26 and AC28 (GER).

- Full catalog regenerated from the 2.0.1 tag; new section "New since release 2.0.1" in
  `references/tapir-verified-command-schemas.md`.
- **Multi-line texts work** (verified AC26 + AC28): `CreateTexts`/`ModifyTexts` with several line
  breaks succeed; read-back is `\n` with the new `rawText` and `lines` fields. The SKILL.md
  workaround now applies to releases up to 2.0.0 only.
- **`ac_lookup.py` fixed for 2.0.1**: `docs/commands.json` became an index, the schemas moved to
  `docs/commands/<group>.json` — `cmd` showed "input: (none)" for every command. The script now
  follows the index and expands caches fetched in the old way. Default `--tapir` is 2.0.1.
- `ac_lookup.py` no longer aborts on a Windows (cp1252) console when a verified note contains
  arrows or dashes; stdout is UTF-8 now.
- Which channel: MCP 0.7.0 / multiconn 0.10.0 (801 commands, keyword search, `elements_query`).

## [4.0.1] — 2026-11-14

Notes from a working session (AC28 GER, Tapir 1.8.1 dev build), each observed once and marked as
such; the `UpdateZones.zones` and multi-line text statements are checked against the Tapir source.

- Golden rule: `UpdateZones` without `zones` updates every zone; `zones` since 2.0.0.
- Recipe for recreating a single zone (custom properties are lost silently).
- Recipe "place a drawing on a layout": default layer, title, scale in autotext, numbering, `MoveElements`.
- Multi-line texts fail up to 2.0.0 (#2461, fixed by #2462 after the release); `\r` vs `\n`.
- Hidden layer: `SetDetailsOfElements` now reports the failure.
- Graphic override rules vs. renovation display, pen 0, `gs_back_pen`; `CreatePolylines` line type;
  `ModifyDoors` width shifts the door.
- New reference `schedule-scheme-xml.md`.

## [4.0.0] — 2026-11-10

Synced to Tapir **2.0.0** (789 commands, 148 new) and a new look-up step before writing.
Every changed statement below was verified live on AC26 and AC28 (GER) with Tapir 2.0.0 in an
empty project; probe elements were deleted afterwards.

- **New `scripts/ac_lookup.py`** (standard library only): `cmd`/`find` read the command schemas of
  the exact Tapir release from its own `docs/commands.json` and add the verified notes; `limits`
  searches Tapir's "API limits" page; `help` searches a local full-text index of the official
  Graphisoft Archicad Help of a given version and language (`build-help --ac 28 --lang GER`). The
  data cache lives outside the skill (`~/.cache/archicad-lookup/`); the copyrighted Help text is
  never part of the skill.
- **Operating sequence step 5 is now "Look up before you write"**: command schema → API limits →
  for new or domain-heavy workflows the Archicad Help of the version in use → verified gotchas.
- **Corrected "not possible" statements** (breaking for agents that relied on the old advice):
  - Source Detail markers: `CreateDetailMarkers` (also inside a section window, creates the
    viewpoint) and `CreateWorksheetMarkers`; `ModifyDetailMarkers` except the boundary `penIndex`
    (#2470).
  - Sections/elevations: `Get/SetSectionsAndElevationsDetails` set horizontal and vertical range;
    `CreateElevations`.
  - `ModifyStairs` exists (fields directly on the item, no `details` wrapper).
  - `CreateRailings` exists (since 1.8.0).
  - `GetPublisherSets` and `GetSchedules` list sets and schedules; adding to a set and reading
    schedule rows remain impossible in the Archicad API.
- Full command catalog regenerated for 2.0.0.

## [3.8.0] — 2026-11-03

Synced to Tapir **1.8.0** (both instances updated; live-probed on AC26 and AC28 with the community
test runner's checks).

- Full command catalog regenerated: 641 commands.
- New section "New since release 1.8.0": the `DeleteElements` nonexistent-guid fix, `MeasureTexts`
  font requirement and `GetElementAtCoordinate` misses verified; `z` must be at or above a slab's
  top surface. Warnings for what is still open: `CreateStairs.treadDepth` (fix after 1.8.0) and the
  `GetElementsInDrawOrder` crash.

## [3.7.0] — 2026-10-26

Synced to Tapir **1.7.3** (both instances updated through Tapir's own update; live-probed on AC26
and AC28 with the community test runner's checks).

- Full command catalog regenerated: 426 commands (106 new in 1.7.3). The generator now labels each
  command with the first release that really contains it, from the release tags: 40 of the new
  commands carry "1.7.2" in Tapir's own reference although 1.7.2 does not have them.
- New section "New since release 1.7.3": settable Element ID, `FilterElements` by type/layer/story,
  static dimension witness points, `MeasureTexts` (needs `fontIndex` or a listed `fontName`),
  `GetCurrentWindowDrawingScale`, readable stair details - all verified; the rest of the release
  notes marked as not verified.

## [3.6.0] — 2026-10-23

- Documentation: sheet sets for trades; drawings on layouts with clipped drawing windows, removing
  drawing titles, copying library objects (north arrow) between layouts.
- Static dimension chains and height marks in sections/elevations (the Level Dimension tool is not
  available there).
- Protocol: port hijack — if `127.0.0.1:<port>` times out while Archicad is idle, another program
  may hold that loopback port; Archicad binds `0.0.0.0`, so `127.0.0.2:<port>` still reaches it.
  With several instances, identify yours by `GetProjectInfo`, not by port.

## [3.5.1] — 2026-10-20

- Protocol: which channel to use. Prefer the Tapir MCP server's tools when the session has them
  (discovery first - a fresh server rejects calls until then); direct HTTP is the fallback; a
  sandboxed agent shell cannot reach the host's ports and should get the MCP server instead of
  HTTP scripts run through a desktop-automation shell.
- Visual checks through `SaveCurrentWindowAsImage` instead of desktop screenshots (verified AC28,
  1.7.2: 0.1 s, foreground unchanged); GUI automation only for what Tapir cannot do, with consent.

## [3.5.0] — 2026-10-20

- New section "Documentation views: sections, details, drawings", from a live documentation
  session (AC26, Tapir 1.7.1): the recommended Detail-tool workflow (details marked in an existing
  1:50 section, 2D drafting in the Detail window, no separate section per detail), what the API can
  do there (2D drafting in a detail database, hatches without a closing point, section markers not
  readable), drawings and layouts (no `clipPolygon` on model-section drawings, default drawing
  titles, refreshing by recreating, layout texts, sheet numbering), dimensions in sections
  (`CreateAssociativeDimensionsOnSection` presets instead of ghost section witnesses, beam witness
  indices, dimension layers) and modelling details that affect documentation (locked layers,
  `zCoordinate` as bottom offset, building-material priority in sections).
- Level dimensions in that section updated: `CreateLevelDimensions` exists since 1.7.2.
- The description names sections, details and drawings on layouts.

## [3.4.1] — 2026-10-20

- New gotcha and golden rule: element queries work in the **active window's** database.
  `GetElementsByType` without `databases` lists the elements of the active view, so with a
  section open a floor-plan element is not found (verified AC28, Tapir 1.7.2).
- New section "Detail and Worksheet markers": read, move, rotate, change layer and delete work;
  placing a marker and changing its name, ID or clip polygon do not (requested upstream as
  #1377). `SetDetailsOfElements` reports `success:true` for `detailName`/`detailIdStr` and
  changes nothing. `RotateElements` takes absolute begin and end points.

## [3.4.0] — 2026-10-19

Synced to Tapir **1.7.2** (both instances updated through Tapir's own auto-update; live-probed on
AC26 and AC28 with the community test runner's checks).

- **The full command catalog is complete again.** It still listed Tapir 1.5.3 (about 180
  commands); it is now regenerated from Tapir 1.7.2's own command reference (314 commands, with
  group, introducing version and schemas) by the new `tools/generate_tapir_catalog.py`, which
  carries the hand-written notes over. Cross-cutting notes from the old trailing sections moved
  into one section at the top.
- New section "New since release 1.7.2": text content and size change on AC25–AC27 again (#886);
  `MoveElements`/`RotateElements` report elements they cannot edit (#861); verified examples for
  `GetQuantitiesOfElements`, `Get3DGeometryOfElements`, `CreateCurtainWalls`,
  `CreateLevelDimensions`, `CreateGridElements`/`GetGridElements`. Release-note items that were
  not probed are marked as such, among them the now required `parentNavigatorItemId` of
  `CloneProjectMapItemToViewMap`/`CreateViewsInViewMap` (#776).
- The text-modification warning applies to 1.7.0/1.7.1 only; the stale `ChangeWindow` note in the
  catalog is corrected.

## [3.3.0] — 2026-10-16

Synced to Tapir **1.7.1** (both instances updated through Tapir's own auto-update; live-probed).

- New section "New since release 1.7.1": `CreateSlabs` accepts structure, composite and building
  material at create; `CreateWalls` keeps a favorite's composite; `thickness` documented as
  Basic-only. Older notes marked as applying to releases <= 1.7.0.
- **Correction of 3.2.1:** the text-modification failure is not session state and not AC28. It is
  deterministic on AC25–AC27 for texts with two or more characters (AC26 verified across two
  sessions; one-character texts change fine; AC28 unaffected). The October 5 probes identified
  instances by port, and the ports had swapped. Workaround: delete and recreate.
- New golden rule: identify each Archicad by `API.GetProductInfo`, never by its port.

## [3.2.1] — 2026-10-05

- **Correction:** the "AC28 text modification regression in 1.7.0" is not a regression. It
  appeared in the first Archicad session after installing 1.7.0 and was gone after a restart;
  the same calls and the whole earlier probe sequence passed in the fresh session. Now documented
  as a session-state failure with "restart Archicad first" as the remedy (upstream #759).

## [3.2.0] — 2026-10-05

Synced to Tapir **1.7.0** (installed and live-probed on AC26 and AC28).

- New section "New since release 1.7.0": `ChangeWindow.storyIndex` works (#752), `SetStories`
  converges with any active story and restores it (#753), AC25-AC27 text content complete (#735),
  batch reads fast (#586); **regression on AC28: every text modification fails** (workaround:
  delete and recreate); #749/#751 and #425/#750 still unreleased.
- SetStories/ChangeWindow sections: the 1.6.0 workarounds are now marked as applying to
  releases <= 1.6.0 only.
- `build_from_model.py`: stories are activated via the navigator item and, if that is refused
  (AC25/AC26) or has no effect, via `ChangeWindow.storyIndex` (works since 1.7.0); each attempt is
  confirmed via `actStory`. Two new tests (137 total).

## [3.1.1] — 2026-10-02

- **Correction — roof `thickness` is not ignored** (live on 1.6.0, AC26 and AC28, both roof
  classes): a composite roof tool default makes the new roof `structureType:"Composite"`, and the
  composite defines the thickness. With `structureType:"Basic"` the sent thickness applies exactly.
  The earlier "single-plane branch bypasses thickness" note was a misreading; corrected in
  `tapir-verified-command-schemas.md` and SKILL.md (new golden rule: a tool default can override a
  sent value). `GetDetailsOfElements` returns roof details on 1.6.0.
- `build_from_model.py`: roofs without a resolvable composite are now sent as
  `structureType:"Basic"`, so the planned thickness applies; new test (135 total).

## [3.1.0] — 2026-10-02

Synced to Tapir **1.6.0** (installed and live-probed on AC26 and AC28).

- New section "New since release 1.6.0" in `references/tapir-verified-command-schemas.md`:
  - `DeleteElements` now answers `executionResults[]` per element (breaking); deletes on hidden or
    locked layers are reported honestly; a nonexistent guid is reported as deleted, and after a
    real element it stops that element's deletion.
  - Text size is set via `details.typeSpecificDetails.height` (top-level `details.height` → 4002);
    on AC25–AC27 text content is truncated to the first character (upstream #735 open).
  - Release-note items not yet probed (SaveProject from any window, non-ASCII story names,
    top-story height, new commands/fields).
  - `CreateStairs.treadDepth` still ignored (#425, re-verified).
- SetStories: the "#574 ineffective on AC28" status is replaced by the isolated cause — one-call
  level changes converge only while the active story is at or below the lowest changed story;
  recipe (activate via navigator first) plus two-pass fallback.
- `ChangeWindow.storyIndex` confirmed as a no-op on 1.6.0 (AC26 and AC28); the navigator path is
  AC27+, so AC25/AC26 cannot activate a story through Tapir.
- Hidden-layer gotcha narrowed: deletes are honest since 1.6.0, SetDetails/MoveElements not re-tested.
- `archicad-host-ui-state-and-publisher-recovery.md`: SaveProject 3D-window failure marked as
  releases <= 1.5.9 (fix listed in 1.6.0, not yet verified).
- SKILL.md: golden rules for the new DeleteElements shape and the AC-version traps.

## [3.0.0] — 2026-09-29

Single-source consolidation: this repository is now the one and only version of the skill — the
former private (German) and public (English) lineages are merged. The installed `.skill` package
is built directly from this tree.

### Merged from the private lineage
- Live findings 2026-09-29 (AC28 GER / Tapir 1.5.9) into `references/tapir-verified-command-schemas.md`:
  wall body side depends on the mirror state (`flipped`), `oSide` is drawing-direction-relative,
  enum properties need non-localised values through the official API, story switching only works via
  navigator items, `ApplyFavoritesToElements` is not geometry-neutral, fixed beam segment lengths.
- The corrected `oSide` semantics in `references/opening-side-triad-oside-reflected-refside.md`.
- New references: `source-and-office-standard-checklist.md`, `repair-vs-rebuild-decision.md`.
- SKILL.md: office-standard section, north-arrow rule, sandbox/host transport note, publish-ambiguity
  and helper-geometry golden rules, Teamwork safety item, pipeline output note.

### Deliberately not carried over
- Legacy references tied to a personal MCP-wrapper setup (case log, wrapper gap analysis, runtime
  recovery, training workspaces, transport probes, 1.5.0 validation notes). Their durable technical
  content had already been distilled into the remaining references.

## [2026-09-29] build_from_model (previously tracked privately as 2.13.0)

- `scripts/build_from_model.py`: builds a validated intermediate model in one run under a fixed
  modelling-rule catalog, with a pure plan phase, `--dry-run`/`--confirm`/`--check`, and read-back
  of every rule. `scripts/modeling_rules.py` holds the role table and an example office profile;
  `references/modeling-rule-catalog.md` documents every rule (that file is CC BY-NC-SA 4.0,
  derived from Graphisoft Germany's "BIM-Modellierungsrichtlinien Archicad 29").
- `tests/`: 134 unittest cases with a fake Archicad mirroring live-measured behavior.
- Live-verified 2026-09-29: 73 elements, all 26 rule groups passed.

## Earlier history

Maintained privately (German) until 2026-09-29; archived outside this repository.
