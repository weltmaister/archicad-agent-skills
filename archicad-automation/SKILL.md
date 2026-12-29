---
name: archicad-automation
description: "Operates Archicad through the Tapir add-on's JSON API (HTTP ports 19723-19743): inspect projects, create/modify elements, dimensions, layers, attributes, sections, details, layouts, publishing. Use when Archicad or Tapir is to be driven; pair with abstracting-building-models for drawings or scans."
license: MIT
metadata:
  version: 4.10.0
  author: weltmaister
---

# Archicad Automation via the Tapir JSON API

Drive Archicad itself through the [Tapir add-on](https://github.com/ENZYME-APD/tapir-archicad-automation)'s
HTTP interface: inspect an open project, create/modify BIM elements, set properties and
classifications, build documentation views and layouts, and verify model state.

**Core principle: never infer success from a return value.** Every mutation is confirmed by an
independent read-back (`GetElementsByType` count, `GetDetailsOfElements`, `Get3DBoundingBoxes`).
Commands can return `succeeded: true` with per-item `error` objects, and in known cases even a
GUID for an element that was never created. What works reliably is anything with an answer that
can be checked by arithmetic — dimension closure, counts, bounding boxes; what needs human eyes
is design intent and visual quality.

**Source of truth for what Tapir can do: the Tapir website [archicad-api.com](https://archicad-api.com/)**
(maintained with every weekly release). Before using a command or promising a Tapir capability,
check there whether the command exists, which parameters it takes and where its limits are:

| Page | Answers |
|---|---|
| [/archicad-addon/](https://archicad-api.com/archicad-addon/) | every JSON command with parameters, response, example and "since" version |
| [/api-coverage/](https://archicad-api.com/api-coverage/) | which parts of the Archicad C++ API Tapir covers |
| [/field-coverage/](https://archicad-api.com/field-coverage/) | which element settings a command writes by name, reads, or reaches only via `Get/SetElementFields` |
| [/limits/](https://archicad-api.com/limits/) | what Graphisoft's API cannot do, with the workaround |
| [/dev/](https://archicad-api.com/dev/) | how the add-on is built, how a command is added |
| [/scripts/](https://archicad-api.com/scripts/), [/mcp/](https://archicad-api.com/mcp/), [/start/](https://archicad-api.com/start/), [/roadmap/](https://archicad-api.com/roadmap/) | community scripts and palette, MCP server, installation, planned work |

The website describes the **newest** release; the connected Archicad may run an older one (the
author's test machine runs Tapir 3.2.0 on AC26, AC28 and AC30 as of 2026-12-29). Always compare with `GetAddOnVersion` and
the "since" version of the command, and use `ac_lookup.py cmd <Command> --tapir <version>` for the
exact schema of the installed release. This skill keeps **no own command list** — only practice
knowledge (traps, measured values, version-specific behaviour) belongs here and in
`references/tapir-verified-command-schemas.md`.

## When to use

- Direct Archicad operations: "create these walls", "place windows in wall X", "publish the floor plan".
- Documentation: sections at 1:50, details via the Detail tool, drawings on layouts, sheet sets for
  trades (see "Documentation views" below).
- Executing a source-derived building model produced by `abstracting-building-models`
  (use that skill FIRST when the task starts from scans, PDFs, photos, or vague references).

## Gate before the first use of an element type (mandatory)

Applies to every element type and every library part the first time a task creates it — walls and
windows included, not only "special" workflows. No create call before all five points are done:

1. **Archicad Help** of the version and language in use: `ac_lookup.py help "<element + feature>"
   --ac <version> --lang <GER|INT|…> --full`. Read how Archicad itself builds the part and which
   settings the tool offers. An answer of "0 hits" for a common word such as "Morph" means the local
   index is broken, not that the Help is silent: rebuild it with `build-help`.
2. **Modelling guideline**: `references/bim-element-modeling-rules.md` — tool choice, classification,
   structural function, position, story, reference line. This decides the tool BEFORE drawing; the check
   before the handover only confirms it.
3. **Library and parameters**: list matching parts (`GetAvailableLibraryParts`) in the project language
   and read ALL parameters of the candidate and of the element already in place
   (`GetGDLParametersOfLibraryParts`). Look for the part as a setting of its host first: masonry arches,
   brick sills, muntins, shutters and trims are window parameters.
4. **Community** (community.graphisoft.com) when the Help names no clear way or a morph seems necessary.
5. **One probe** outside the model: create, read back, look at it in 3D, delete.

Write one line per element type into the build notes: `type | Help page | guideline rule | part or tool
chosen | probe result`. Without that line the type counts as not researched. **A morph needs a written
reason** naming the alternatives that were tried; "faster to script" is not a reason.

## Building a whole model: `scripts/build_from_model.py`

When a validated intermediate model exists (the JSON of `abstracting-building-models`), build it with
`scripts/build_from_model.py` instead of composing create calls one by one. The script applies fixed
modelling rules (catalog: `references/modeling-rule-catalog.md`; rules as data: `scripts/modeling_rules.py`):
classification, load-bearing function, position and layer for every part, core-outside reference lines for
exterior walls, raw-slab-to-raw-slab wall heights linked to the story above, slab edges on the wall core
faces, floor build-ups and associative zones per room, openings, columns, beams, footings, parapets,
two-part pitched roofs, optional DIN 277 bodies — and **reads every rule back** after building.

Workflow: `--dry-run --port N` first (reads the office catalog read-only and completes the plan), show the
plan summary, then repeat with `--confirm`; `--check report.json --port N` re-verifies a finished build
without changing anything. Office-specific names (layers, favorites) come from `--office-profile
profile.json`; the built-in default is an example profile from a German Archicad 28 template. Situational
decisions (datum, load-bearing interior walls, finishes) come from the model fields listed in the script
header. Stairs are not built by the script — create them separately. `tests/` carries a 134-test suite with
a fake Archicad that mirrors live-measured behavior (`python -m unittest discover -s tests`).

## Operating sequence

0. **Continuing a tool or project that was planned earlier: read its planning documents first**
   (description/spec, implementation plan, progress ledger — e.g. the `plan-path` file in the
   repo's `.superpowers/sdd/` folder) and ask the architect assistant what it knows, BEFORE
   proposing designs. Re-inventing decisions that were already made with the user (where results
   are stored, help texts, look) costs trust; the user expects the agreed plan to be followed.
1. **Discover the port**: scan 19723–19743 on the Archicad host; the first responding port is
   the active instance. The JSON server only listens while a project is open, and it listens on
   localhost only — if your agent runtime cannot reach the Archicad host's localhost (e.g. a
   Linux sandbox next to a Windows host), run the HTTP calls host-side and keep the scripts on
   the host; sandbox↔host mount sync is unreliable for freshly written files, so hand data over
   via stdout when in doubt. If TCP on a port is open but HTTP requests are closed immediately
   (`RemoteDisconnected`), see the localhost-only/port-proxy note in
   `references/tapir-http-direct-protocol.md`.
   **Port hijack:** if `127.0.0.1:<port>` suddenly times out while Archicad is idle, check
   `Get-NetTCPConnection -LocalPort <port>` — another program can bind `127.0.0.1` on the same port
   (seen: VS Code remote-SSH automatic port forwarding). Archicad binds `0.0.0.0`, so
   `http://127.0.0.2:<port>` still reaches it. Several Archicad instances may run at once — identify
   yours by `GetProjectInfo` (project path), not by port.
2. **Verify connectivity**: `GetProjectInfo`.
3. **Probe version and capabilities**: `GetAddOnVersion`, an `API.IsAddOnCommandAvailable` scan
   over your working command list, and field probes for version-sensitive fields. Different
   machines run different Tapir builds — never assume the documented catalog matches the
   connected instance. See `references/tapir-verified-command-schemas.md` → "Version variance".
4. **Inspect before you mutate**: stories, layers, attributes, favorites, existing elements.
   **Resolve the user's words before using them as parameters** (`ResolveNames`, Tapir ≥ 2.0.0,
   read-only): every story, property, classification, layer, building material, composite, surface,
   zone category or element type named in the request goes through it first, with its kind when
   known. `found` → use the returned ids (story index, attribute id, `elementType`, `propertyId`,
   classification ids); `closeMatches` → ask the user which one is meant, never pick one yourself;
   `notFound` → say "this project has no X". A guessed name still returns an answer, only a wrong
   one ("FireRating" vs. "Feuerwiderstand", "level 2" vs. story "02 First Floor" → no values found →
   "no door has a fire rating"): **an empty result is never the answer before the names are
   resolved.** Scripts do the same: `ResolveNames` first, stop with a message on `notFound`.
5. **Look up before you write** (`scripts/ac_lookup.py`, standard library only; its data cache lives
   outside the skill in `~/.cache/archicad-lookup/`, override with `AC_LOOKUP_DATA`):
   1. `ac_lookup.py cmd <Command> --tapir <connected version>` — the command's schema from Tapir's
      own `commands.json` of exactly that release, the version it was added in, and our verified
      notes from `references/tapir-verified-command-schemas.md`. `find <words>` when the name is
      unknown. Never guess field names. Cross-check on [archicad-api.com/archicad-addon](https://archicad-api.com/archicad-addon/)
      (newest release; compare the "since" version with the connected one).
   2. `ac_lookup.py limits <words>` — whether the Archicad API can do it at all (Tapir's "API
      limits" page, checked against the DevKits AC25–AC30). If not, say so and offer the
      workaround the page names instead of improvising.
   3. `ac_lookup.py fields <type> [path-regex]` — **when a setting has no obvious key** in any
      command (a roof's edge trim angle, a wall's surface indices, a dimension's note font): the
      field-coverage checklist ([archicad-api.com/field-coverage](https://archicad-api.com/field-coverage/))
      says per API struct field whether a Tapir command writes it by name, only reads it, or reaches
      it only through the generic field commands. For "generic only" / "key, read" fields use
      `GetElementFieldDefinitions` → `GetElementFields` → `SetElementFields` (tool defaults:
      `Get/SetFieldsOfElementDefaults`; Tapir ≥ 2.0.1, Archicad 29/30 per the page) instead of
      declaring the setting impossible. The checklist is a static code estimate: "written" does not
      prove a command takes the field as input — verify by read-back. `success:false` from
      `SetElementFields` can still mean the other fields WERE changed (verified AC30). Verified behaviour of the field
      commands: `references/tapir-verified-command-schemas.md` → "Element fields".
   4. **For every element type at its first use (see the gate above) and for every workflow that is new
      or domain-heavy** (details, sections/elevations, layouts and
      publishing, stairs and railings, zones, IFC, renovation, design options):
      `ac_lookup.py help "<words>" --ac <Archicad version> --lang <GER|INT|…>` — the matching pages
      of the official Graphisoft Archicad Help **of the version and language in use**, with link and
      excerpt (`--full` for the page text). Follow how Archicad itself models the task; Help terms
      are the user's menu names. Build the index once per version: `build-help --ac 28 --lang GER`.
      **Every Archicad term shown to the user (texts, tooltips, reports) must be the wording of the
      user's version and language — never guessed or taken from another version's Help.** The
      authoritative source is the installed UI resources: `<Archicad>\de-DE\Archicad.dlg.mui`
      (UTF-8 JSON-like `"ArchicadDialog.…": "text"` pairs; read as UTF-8, not UTF-16; search them
      with Python on the host, PowerShell mangles umlauts). Verified German AC26 terms:
      "Projekt-Info" (Ablage > Info > Projekt-Info…), dialog "Projektlage", "Lage-Einstellungen…",
      tool "Raum" (the zone tool; "Raumstempel", "Raumkategorie"), "Klassifizierung und
      Eigenschaften", "Eigenschaften-Manager…", "Klassifizierungs-Manager…", "Infofenster",
      "Vermessungspunkt", fields "Grundstück Komplette Adresse", "PLZ". A menu path you could not
      confirm is left out rather than invented.
   5. Then the verified gotchas below and in the references. Repeated calls for a type that already has
      its line in the build notes need only steps 1 and 5.

   The Graphisoft Help text is copyrighted: keep the index local, quote only short excerpts with
   their link, never commit it.
6. Classify missing parameters: discoverable from the file / inferable / genuinely user-required.
   Ask concise questions only for the last group.
7. Present non-trivial mutation plans before executing. **Commands that delete or replace run
   with `"dryRun": true` first** when their schema has it (`ac_lookup.py cmd <Command>` shows
   `?dryRun`; 41 commands in Tapir 3.2.0): `DeleteElements`, `DeleteSelectedElements`,
   `DeleteStory`/`SetStories`, `DeleteAttributes`, `DeleteAndReplaceAttributes`,
   `ReindexLayers`/`ReindexAttributes`, `ImportAttributesFromProject`, the property/classification
   delete commands, `SetElementFields`, `SetPropertyValuesOfElements`, `SetClassificationsOfElements`,
   `SetGDLParametersOfElements`, `SetCategoryValuesOf…`. **Many deletes have no `dryRun`** (favorites,
   graphic overrides, design options, keynotes, hotlinks, MEP, analytical loads, project info
   fields): for those, list what will go with a read call and get explicit approval. With `dryRun`
   nothing changes and no undo step is
   created; show the user what the response says would change (`wouldDelete…`, counts), then
   repeat without `dryRun` after approval. Name the elements a change may touch ("the selected
   walls only").
8. Execute minimal HTTP calls; batch where safe (see the batching gotchas in the references).
   **Several changing commands that belong together go into ONE undo step with `ExecuteCommands`**
   (Tapir ≥ 2.2.0, from AC26): `{undoName, commands:[{command, parameters}], dryRun?}`; the batch
   stops at the first failure and Archicad rolls back everything, so there is no half-written
   state. Only the commands in the schema's `BatchCommandName` enum are batchable (element
   create/modify/move/delete, layers, property groups/definitions/values, classifications — not
   `SetProjectInfoField`, `SetGeoLocation`, module data; no top-level `databaseId`);
   `CreateDoors`/`CreateWindows` since 3.0.0, only while the floor plan is the current database.
   **Since Tapir 3.0.0 a later command can use an earlier answer**: any parameter value may be
   `{"resultOf": {"commandIndex": <n>, "path": "elements[0].elementId"}}` (index from 0, dotted path,
   list items in brackets) — a wall and its doors become one undo step. Parameters with `resultOf`
   are schema-checked only when that command runs; a bad path rolls the whole batch back. On 2.2.0
   there is no `resultOf`: creating items and then using their ids needs two batches (two undo
   steps). Creating new property definitions and writing their values still needs two batches when
   the value command needs the new `propertyId` and `resultOf` cannot reach it. A `dryRun` batch
   runs everything and rolls back with no undo step — use it to probe a write plan on the real
   project; but properties created in a dry run do not exist afterwards, so the value batch for
   NEW properties cannot be dry-run — test that step on a copy of the project, opened in a second
   hidden Archicad of the same version (recipe in `references/heat-load-from-model.md`), so the
   user's open project is never switched or touched. Also check before
   the first write that the target zones carry a classification for which the new properties are
   made available (otherwise values silently stay undefined) — query with the classification
   system ids, see "Never report a model defect from an empty probe". Fall back to single commands when `ExecuteCommands` is not registered (error 4010).
9. **Verify with read-only calls and report evidence.**

For deliverables meant for human reading/publishing, establish orientation early: verify project
north / view rotation and place a north arrow from the office favorite library near the beginning
of the documentation workflow, not as a late cosmetic afterthought. If north is unknown, say so
instead of guessing from page appearance. Copying a library object (north arrow) from another
layout: `CreateObjects` with the same `libraryPartName`, then copy its GDL parameters
(`GetGDLParametersOfElements` → `SetGDLParametersOfElements`) — dimensions alone do not give the
same symbol size.

**Working next to the user:** API calls need neither mouse nor keyboard and `ChangeWindow` does not
steal the foreground focus (verified AC26) — the user can keep working in other programs, but not in
the same Archicad project. UI automation cannot run "on a separate virtual desktop" in parallel:
all Windows virtual desktops share one mouse and keyboard, simulated input goes to the visible one.

**Where to run Archicad:** use the visible desktop for design work the user needs to follow or inspect;
use a hidden desktop for unattended tests and inventories. Work on a local copy, and copy results back
only if the original file is unchanged.

**Long jobs:** if the shell tool has a short timeout, run scripts detached (`Start-Process … 
-RedirectStandardOutput log`) and poll the log; a killed client can leave half-done steps (e.g. a
duplicate drawing) — re-list and clean up. Batched `SetDetailsOfElements` on ~30 elements took
>60 s once; batch by 5.

## Office standard

The office standard is inferred from the **currently open Archicad file**, not invented
externally. Before modelling, inspect the existing resources through Tapir: favorites by element
type, pen tables, layers and layer combinations, line types, fills, surfaces, building materials,
composites, profiles, properties, classifications, zone categories, model view options, graphic
overrides, renovation filters, and layout-book/master-layout conventions. Do not create new
office conventions when suitable resources already exist in the file; if external guidance
conflicts with the open file, report the mismatch and ask instead of silently overwriting
attributes or favorites.

**Standing modelling rules:**
- Library elements and their parameters before Morphs (`references/library-elements-instead-of-morphs.md`).
- The template's materials, surfaces, lines and fills before own ones; name every new one in the report.
- Zone stamps have one text size throughout.
- Apply `references/bim-element-modeling-rules.md` before drawing (gate above) and check against it again
  before the handover; state deviations unasked.

The full checklist (source hierarchy, discovery questions, when to ask
vs. discover) is `references/source-and-office-standard-checklist.md`.

## Protocol

**Which channel.** Prefer the **Tapir MCP server** when the session has its tools
(`discovery_list_active_archicads`, `archicad_list_commands`, `archicad_get_command_schema`,
`archicad_call_tool`): it checks parameters against the schema, logs every request and runs long
commands as background jobs. Call `discovery_list_active_archicads` first — a freshly started
server rejects `archicad_call_tool` until discovery has run. Direct HTTP (below) is the fallback.
**The MCP server knows only the commands of the `multiconn_archicad` release it was built with**,
which lags behind Tapir: `archicad_list_commands`/`archicad_get_command_schema` answer "not found"
for newer commands and `archicad_call_tool` cannot send them (seen: MCP 0.6.8 / multiconn 0.9.7
lacks the Tapir 2.0.0 commands `CreateDetailMarkers`, `ModifyStairs`, `GetPublisherSets`,
`Get/SetSectionsAndElevationsDetails`; MCP 0.7.0 / multiconn 0.10.0 lists 801 commands;
MCP 0.7.1 / multiconn 0.10.1 targets Tapir 2.0.1 with 843 commands, so Tapir 2.0.2's five new
commands — `DuplicateAttributes`, `GetPolygonVertexIdsOfElements`, `Get/SetZoneStampOfDefaults`,
`ModifyRadialDimensions` — are still missing there; verified 2026-12-01; MCP 0.7.2 / multiconn
0.10.2 on PyPI targets 2.0.2 with 848 commands and adds them — per its release notes, not verified
live. Tapir 2.1.0 adds no command; MCP 0.7.3 / multiconn 0.11.1 (PyPI 2026-12-08, `TAPIR_VERSION =
"2.2.0"` in the wheel) knows `ExecuteCommands` but not the four 3.0.0 commands `GetAppCommands`,
`ExecuteAppCommand`, `ShowScriptProgress`, `TestProgressRing` — send those by direct HTTP; MCP 1.0.0 /
multiconn 0.11.4 (`SUPPORTED_TAPIR_VERSION = "3.1.0"` in the wheel, not run live) has the 3.0.0 and 3.1.0
commands but not the seven of 3.2.0). MCP tool names are
snake_case with a group prefix (`elements_get_element_fields`), not the Tapir names; search with
`archicad_list_commands` first (e.g. `project_resolve_names`, `elements_delete_elements`; the
848-command registry of 0.7.2 was checked 2026-12-04). MCP 0.7.1+ returns compact JSON; all
releases 0.6.8–0.7.2 are on PyPI (`tapir-archicad-mcp`). Setup, the fifth tool `archicad_get_job`
(long commands, lost responses), pagination, HTTP transport and logs:
`references/tapir-mcp-server.md`. MCP 0.7.0 adds keyword search to
`archicad_list_commands` and an `elements_query` command (type, property, layer and
classification filters; needs Tapir 2.0.0 or newer). Division of labour: the MCP for commands it lists (schema
validation, logging, jobs); `ac_lookup.py` for the schema of the connected Tapir release, the API
limits and the Archicad Help; direct HTTP for commands the MCP does not list yet.
An agent whose shell runs in a sandbox (a VM, a container) cannot reach the host's Archicad ports
at all; give it the MCP server instead of routing HTTP scripts through a desktop-automation shell.

**Visual checks without the GUI.** `SaveCurrentWindowAsImage {imageFilePath, format:"png"}`
(since 1.7.1) saves what the current Archicad window shows and returns its zoom — verified on
AC28 with 1.7.2: 0.1 s, no change of the foreground window. Prefer it over desktop screenshots.
On AC26/1.7.1 it worked for layout windows only (floor plan and section windows failed: "cannot
be saved as a picture") — check views through their drawing on a layout (`FitInWindow` on the
drawing, then save the layout image). Keep GUI automation for what Tapir cannot do — check
`ac_lookup.py limits <words>` first — and only with the user's consent.
**Check your own work visually**, not only by API read-back: the user expects screenshots of what
Archicad shows after a change. Tapir's image commands cover model and layout windows only; for
Tapir palettes and dialogs capture the window with `scripts/printwindow_capture.ps1` (Windows
host; run it in the user's interactive session, e.g. as a scheduled task with an Interactive
principal — not in an SSH session 0, which has no desktop).

Every Tapir command goes through the official envelope — the bare
`{"command": "TapirCommand.X"}` form is rejected with error 2002:

```json
{
  "command": "API.ExecuteAddOnCommand",
  "parameters": {
    "addOnCommandId": {"commandNamespace": "TapirCommand", "commandName": "<CommandName>"},
    "addOnCommandParameters": { }
  }
}
```

```python
import urllib.request, json

def tapir_call(host, port, command, parameters):
    payload = json.dumps({
        "command": "API.ExecuteAddOnCommand",
        "parameters": {
            "addOnCommandId": {"commandNamespace": "TapirCommand", "commandName": command},
            "addOnCommandParameters": parameters,
        },
    })
    req = urllib.request.Request(f"http://{host}:{port}", data=payload.encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    return json.loads(urllib.request.urlopen(req, timeout=10).read().decode())
```

Success: `{"succeeded": true, "result": {"addOnCommandResponse": {...}}}`.
Schema violation: `{"succeeded": false, "error": {"code": 4002, ...}}` naming the offending JSON
path — that usually means a wrong or missing **field name**, not a missing feature. Look the
command up in the references before retrying. Batch commands report per-item results: always
check each item for an `elementId` vs. an `error` object.

## References (load on demand)

| File | Use for |
|---|---|
| `scripts/ac_lookup.py` | **Look-up tool** (step 5 above): command schemas per Tapir release, API limits, field coverage (which settings need `Get/SetElementFields`), the official Archicad Help per version/language. |
| `references/tapir-verified-command-schemas.md` | **Read first.** Hand-verified field names, gotchas, and version gates for the most-used commands. The authority when unsure about a payload. |
| `references/tapir-full-command-catalog.md` | **Frozen, no longer maintained** (Tapir 2.1.0, 836 commands). Emergency offline fallback only; current list: [archicad-api.com/archicad-addon](https://archicad-api.com/archicad-addon/) or `ac_lookup.py cmd`. |
| `references/tapir-http-direct-protocol.md` | Protocol details, error semantics, command family overview. |
| `references/tapir-mcp-server.md` | Tapir MCP server: install lines per client, its five tools, jobs and lost responses, pagination, `elements_query`, HTTP transport, logs, local models; Tapir's `llms.txt`/`commands.md` for script-writing agents. |
| `references/modeling-rule-catalog.md` + `scripts/modeling_rules.py` | Fixed modelling rules for `build_from_model.py`: rule IDs with source/implementation/check, role table, situational defaults, live-proven API limits. |
| `references/wall-reference-lines-and-opening-placement.md` | Wall reference-line direction rules, clean junctions, opening placement. |
| `references/bim-element-modeling-rules.md` | Office-grade BIM semantics: mandatory classification triple, tool-choice matrix, per-storey walls, slab vs. build-up, roofs, openings/IfcOpenings, junction gates, zone QA. |
| `references/opening-side-triad-oside-reflected-refside.md` | Door/window side and handing control (`oSide`, `reflected`, `refSide`). |
| `references/opening-witness-point-derivation.md` + `scripts/opening_witness_points.py` | Deriving global opening edge coordinates from owner-wall geometry. |
| `references/publish-and-dimension-verification.md` | Verifying dimensions and published output after model edits. |
| `references/dimension-first-measured-plan-control-grids.md` | Dimension-chain-first reconstruction of measured plans. |
| `references/measured-plan-proof-and-handoff.md` | Proof routines and parameter handoff from dimension chains. |
| `references/full-scan-to-bim-rebuild-pattern.md` | Full delete/recreate/publish/read-back rehearsal workflow. |
| `references/rebuild-session-host-defaults-and-fallbacks.md` | Fresh-session failures: library defaults, publisher state. |
| `references/archicad-host-ui-state-and-publisher-recovery.md` | Modal-dialog blocks, dead navigator IDs, publish recovery. |
| `references/overlay-*.md` + `scripts/calibrated_plan_overlay.py`, `scripts/proof_plan_layers.py` | Calibrated source-vs-model overlay proofs. |
| `references/object-triage-and-opening-handing-notes.md` | Separating model objects from annotation libparts. |
| `references/repair-vs-rebuild-decision.md` | When to keep patching vs. delete/recreate a group vs. rebuild. |
| `references/schedule-scheme-xml.md` | Interactive schedule schemes: no API; writing the exported XML so Archicad imports it. |
| `references/script-ui-palettes.md` | ShowScriptUI palettes: single-slot `SubmitResult` (sequence numbers), close/stop lifecycle, persisting decisions in model properties with a save button, minimized-Archicad trap, relaunching for live checks, Archicad-dialog style values, CEF DPI scaling fix per monitor (`GetDpiForWindow` of the palette, not the system DPI), tooltips for non-specialists (own `#tip` element), selection lists instead of typed keys, open/confirmed bands with multi-select, keeping fold state and scroll across redraws, precise required-field messages + rejection log, progress display during long reads, testing the page JS in node and full click round trips in headless Chromium via Playwright, live capture via `scripts/printwindow_capture.ps1` and chunked transfer. |
| `references/mep-network-from-ifc.md` | Rebuilding an MEP engineer's pipe network from IFC: merge vs. rebuild per Archicad version, offline IFC census and ifcopenshell extraction, radiator matching in world coordinates, model radiators as source of truth, story assignment, topology from geometry (tolerances), AC26 copy-and-reshape + port read-back placement for HKLSE parts, valve/pump placeholders, joint-gap verification, properties. |
| `references/heat-load-from-model.md` | Heat load from the model: external-dimension rule of DIN/TS 12831-1 6.1, calculating one building via the rooms selected in Archicad, neighbour-zone search above, where results/assumptions live (properties, IFC Psets), testing the save on a copy in a second hidden Archicad, writing the site location safely. |
| `references/renovation-building-model-build-and-check.md` | **Load for every existing/demolished/new building model:** order of work with ledger and probes, measured height/side/swing conventions, door threshold cuts, roof valleys, cut height per view, renovation colours with DIN pens, zones in sections, checking renders by numbers, final report. |
| `references/plan-set-with-title-block.md` | **Load for every sheet set from a model** (plans, roof plan, sections, elevations with title block): order of work, view settings, chains, stamps, collisions, PDF checks, copying back. |
| `references/photorendering-perspective-on-layout.md` | **Load for every rendering**, exterior or interior: scenes and render times, sun, materials, variant comparison, camera, lamps, image development, presentation sheet. |
| `references/library-elements-instead-of-morphs.md` | Windows, doors, shutters, battens, claddings, glass walls: which parameter or tool replaces a morph, model view option trap for shutters, template attributes first |
| `references/site-context-model-from-open-geodata.md` | Umgebungsmodell from state open data (LoD2 CityGML → Morphs, DGM → Mesh with sublines, DOP → base64 Picture, ALKIS parcel, bDOM − DGM → tree objects, winter ALS → leafless trees, forest backdrop fill), local origin and `SetGeoLocation` with meridian convergence, draw order, numeric verification. Trees (incl. leafless and forest fill) belong in every context model. |
| `references/project-migration-to-new-template.md` + `scripts/dump_attrs.py`, `scripts/compare_template_attrs.py` | Moving a project to a newer version's template attributes: merge (Dazuladen) vs. converting in place, converting a copy to a "native" file (template indices, own attributes from 1000, purge, verification), how pros do it (Attribute-Manager, "Attribute durch Datei ersetzen", Tapir replace/reindex), layers aligned by name without deleting any (deleting a layer deletes section annotations), pens/combinations/MEP systems/override rules/favorites from the template, gate per stage, what Archicad's managers already do vs. the real gap, four-run read-only inventory in hidden Archicads, offline name comparison to an xlsx decision table, drop-down decision workbook (openpyxl data validation, `_xlfn.` formulas), keeping the template's indices (reindex own attributes first, then import by index, replace, split layers), layer mapping from the template's side, the marketplace Template Alignment script and its gaps, Global Library switch limits, migration dialogs. |
| `references/classification-system-migration.md` | **Load before any change of classification system.** Converting the old system in place so schedules, rules and favorites keep working, property availability, building material classes, schedule comparison, write-protected look-alike system from an IFC hotlink, deleting old systems. |
| `references/source-and-office-standard-checklist.md` | Source hierarchy, discovery questions, ask-vs-discover rules. |
| `templates/` | Rebuild-plan and overlay-report templates. |

**Community scripts first:** before writing a new Tapir script, search the marketplace
(`https://archicad-api.com/scripts/`, source `ENZYME-APD/tapir-archicad-automation/tree/main/marketplace`;
sparse `git clone` + grep is cheaper than the JS page). A room heat-load script (*Room Heat Load*,
EN 12831-1) is in the marketplace since Tapir 3.1.0 — check its result against a hand calculation; as of 2026-12-14 none names walls/slabs/roofs by zone name + compass direction either (nearest:
`door-window-numbering-by-zone`; outside Tapir the SomeStuff add-on writes `Sync_from{Coord:north_dir_str}`,
8-point direction per wall from begC/endC/flipped + project north, no zone link); `RoomFinishesFromZones` shows the `GetZoneBoundaries` pattern. Write new scripts in the
marketplace header format (`# /// tapir` block) so they run from the Tapir palette. Code
documentation (comments, docstrings, commit messages) is written in English; only user-facing
texts (palette, report) follow the user's language.
Community posts (templates, UI conventions) live in the Tapir Discord (linked from archicad-api.com);
read it, post only with the user's approval. Attachments are plain CDN URLs (curl).
When the user mentions a discussion "before" a post, `search` for its keywords across channels —
the earlier thread is often in another channel.

**Working on a real project without disturbing the user:** start Archicad on the runner's hidden
desktop (`runner_windows.start_hidden([exe, pln])`, community-test-runner on the Windows host) and
open a **local copy** of a cloud-synced `.pln` read-only — never save into the sync folder from a
hidden session (sync conflicts, invisible dialogs). The `ReparsePoint` attribute alone does not
prove a cloud placeholder (a fully synced file carries it too); copying forces any download.
A real project can open into **"Projektwiederherstellung"** (recovery data of an earlier crash):
never answer it yourself — the data may be the user's unsaved work; show the hidden desktop to the
user or quit without choosing.

**Opening a real project hidden:** Archicad may stop at the dialog "Archicad Projektwiederherstellung" (autosave data from an earlier unclean session). Never answer it from a script, because declining can discard the user's unsaved work. Detect it with `runner_windows.dialogs({pid})`, stop, and ask the user. Either they look at it via `tapir_test_runner.py show`, or they open the project normally and decide, then restart.
- When the user has approved it, a small dialog helper running in the user's session (scheduled task) can list and click the dialog's buttons on the runner's hidden desktop.
- AC26 gave the warning "Temporäre Dateien können nicht gesichert werden" after recovery and then closed. Older projects open in AC30 instead. AC30 then shows the dialog "Migrationsassistent"; choose "Bibliothekenmigration abbrechen", because the run only reads and must change nothing. A 1 GB AC26 project in AC30 opens in about 2 minutes.
- Element counts and attributes for the whole project come back in one run of about 30 seconds.
- After a crashed hidden run, the copy is locked by its owner. On opening, Archicad shows the dialog "Kommentar" ("Dieses Projekt wird von … bearbeitet"); choose "Nur lesen".
- When quitting, AC30 can stop at the dialog "Überprüfen und reparieren" (broken stair favourites). Choose "Später". Otherwise `QuitArchicad` hangs and the process keeps running.
- `GetZoneBoundaries` (Tapir 2.0.2 and 2.0.1, AC30 3001; also AC28) closed Archicad at once on a large survey-based AC26 project (opened in a newer version with the library migration cancelled). On AC26 the command answers "only supported in ArchiCAD 28 or later". The same file opened in its own version AC26 reads GDL parameters fine, while AC28/AC30 return "Failed to get parameters". Read library-part parameters in the project's own version. For the elements that bound a room, use `GetRelationsOfElements` (API_RoomRelation, available from AC26). It lists walls, slabs, roofs, windows and doors per zone, plus `wallParts`, and handled 36 zones in 17 s on AC26. Only the newer `GetZoneBoundaries` (ZoneBoundaryQuery API) needs AC28+. To limit a check to a layer combination: use `GetLayerCombinations` (layers[].isHidden by guid) with `API.GetLayerAttributes` to get names, then `GetElementsByType` with filter `IsVisibleByLayer`. That filter uses the layer state of the CURRENT window, so the combination must be active there. Zone relations (`GetRelationsOfElements`) still return elements on hidden layers. Drop them yourself against the visible set. GetDetailsOfElements returns `elementId` nested (`{elementId:{elementId:{guid}}}`); pass the inner one back to the commands. On a Windows host reached over SSH, call Python with `-X utf8` (umlauts in Archicad names), and note that PowerShell 5 does not know `&&`. Archicad Energy Evaluation (VIP-Core hourly simulation) gives annual energy demand. It does not give a room-by-room design heat load to EN 12831. Its "design loads" cover the whole building and the help says they are not for sizing (AC30 help, Energiebewertung p.31). Compute room heat loads yourself from the model data, or in a heat-load program. The property "Lage"/"Position" (built-in category, Innen/Außen) is exported to IFC `IsExternal`. In the `wallParts` of `GetRelationsOfElements`, `begDistance`/`endDistance` are measured along the wall's reference line (from `begCoordinate`). They are not measured along the room polygon edge, and `roomEdgeIndex` does not map to the polygon edges one to one. Place probe points on the wall line. both as a batch and for a single Haus-B zone. The process ends with no error and no dialog (2026-12-01). For large migrated projects, compute the room envelope offline from zone polygons, wall lines and thickness, slab outlines and composites instead.
- On the same file, `GetGDLParametersOfElements` returned "Failed to get parameters" for every radiator and zone. That run had the library migration cancelled and the copy outside its project folder (the project's own library folder was loaded). Library-part parameters are therefore not dependable there.
- An AC26 restart after a recovery shows the dialog "Fortsetzen" and then opens only an untitled project. That is useless for reading.
- A loop that waits for the log must delete the old log first. Otherwise it finds the end marker of the previous run and stops at once.
- `GetDetailsOfElements` rejects `additionalFields: []` with "minItems". Leave the key out when it would be empty.
- Most Zones in a survey-based model can be land parcels and building outlines from ALKIS, not rooms. In one project, 10 981 of 11 278 Zones sat on ALKIS layers. Filter by layer before using Zones as rooms.

## Golden rules (the short list)

- **Element IDs are nested objects**: every command that takes element IDs wants
  `{"elementId": {"guid": "..."}}` (or `{"guid": ...}` inside named fields like `ownerWallId`).
  A bare GUID string fails validation — and `DeleteElements` with the wrong shape returns
  `succeeded: true` while deleting **nothing**. Since 1.6.0 `DeleteElements` answers
  `executionResults[]` per element, but reports a nonexistent guid as deleted — always re-count.
- **`UpdateZones` without `zones` updates the selection — or, with nothing selected, EVERY zone**
  Field note AC26 / Tapir 2.0.2: `UpdateZones {zones:[34 zones], keepStampPosition:true}` sent while the active window was the 3D model blocked the HTTP call for over 180 s. Archicad recovered without a crash, but the zones were evidently not recalculated: their relations still pointed to walls already set to `zoneRel:None`. Before UpdateZones, activate the floor plan, or let the user run Design → Update Zones there. Afterwards verify with `GetRelationsOfElements`. Second attempt (AC26, Tapir 2.0.2, FloorPlan active, a single zone): 90 s timeout, and the relations were still unchanged afterwards. Treat `UpdateZones` on AC26 as unusable and hand it to the user. Zone adjacency (heat load): a reliable neighbour is a wall that appears in the `wallParts` of two zones in `GetRelationsOfElements` (a shared Boundary wall). Walls set to zoneRel None, ReduceArea or SubtractFromZone never appear in `wallParts` and do not stop the zone (Help AC22 "Relation to Zones"), so zones can run into or through them. Detect those by sampling several points along the wall's part (not just the midpoint) on both sides and taking the majority, and skip wall ends whose length equals the thickness. A single midpoint can land in a wall junction and report "no neighbour" falsely. A missing neighbour alone is not evidence that the wall faces outside. Property "Lage"/Position = IFC IsExternal = "faces the outside of the building", NOT the thermal envelope.
`SetPropertyValuesOfElements` (Tapir 2.0.2): `propertyValue` is `{value: "<string>"}`. A JSON number fails with "value is missing from propertyValue". Always dryRun first. `GetPropertyValuesOfElements.elements` needs `[{elementId:{guid}}]`; a bare `{guid}` gives "elementId is missing". A custom property that is not available for an element's classification (e.g. U-Wert on Skylights in one AC26 project) silently stays <Undefined>, so read it back. Wall cladding with referenceLine Inside that sits on the bearing wall face still appears in a zone's wallParts even with zoneRel None, but the zone outline is unchanged. Check the polygon before blaming the cladding.
`SaveProject {}` (Tapir 2.0.2, AC26) saves in place and returns success. Verify it through the .pln LastWriteTime over SSH. Only call it when the user explicitly asks you to save. A standing save approval for one task covers later small property edits in the same task: write (dryRun first, old values logged), then save and check LastWriteTime again.
Opening position in plan: `GetDetailsOfElements` of a Window/Door gives `ownerElementId` and `centerOffset` (along the owner wall's reference line from `begCoordinate`); Skylights carry `anchorPosition` instead. An opening in a wall whose "Lage"/Position is not Außen/External is an interior opening, so drop it from envelope or U-value lists.
Renovation status is a built-in category property "Umbau-Status" (DynamicBuiltIn, guid 9CF14061-6E9C-45BE-BD8F-D3BCF59D218E in one AC26 project). Read it via `GetPropertyValuesOfElements` and filter on display value "Bestand"/"Neubau"/"Abbruch". The layer-visibility filter alone does not do it. Building materials: `CreateBuildingMaterials` with `overwriteExisting:true` and the full record read via `GetBuildingMaterials` (minus `index`) overwrites λ/density in place (verified readback AC26). `ModifyWalls` on a hidden layer returns "Failed to modify wall" honestly. Show the layer briefly with `CreateLayers overwriteExisting`, then restore it.
  (observed: 26 zones on one story changed at once, stair cores with clearly wrong areas; only
  closing without saving undid it). Since Tapir 2.0.0 pass `zones` (list of element IDs): every
  zone is checked first, hidden/locked ones fail the whole call, and Archicad applies the update
  right after the command returns — read the new geometry with a later call. On releases <= 1.8.x
  there is no `zones` parameter: recalculating one zone means back up, delete, `CreateZones`
  (see "Recreating a single zone" in `references/tapir-verified-command-schemas.md`).
- **Never report a model defect from an empty or failed probe.** Re-run the probe with the full
  required parameters and counter-check one element whose state is known before telling the user
  "X has no Y". Example: `GetClassificationsOfElements` needs `classificationSystemIds` (ids from
  `API.GetAllClassificationSystems`); an entry with only `classificationSystemId` and no
  `classificationItemId` means "not classified in THAT system", not "unclassified" — a project
  usually carries several systems (e.g. Klassifizierung 21/22/26) and only one is used.
  The ids go in as objects: `classificationSystemIds:[{"classificationSystemId":{"guid":…}}]` —
  bare GUIDs fail (re-confirmed Tapir 2.2.0, AC26). Item names and ids of a system: official
  `API.GetAllClassificationsInSystem`, walked recursively through `children` (Tapir 2.2.0 has no
  `GetDetailsOfClassificationItems`).
- **Undo a step through the API (Tapir ≥ 3.0.0):** `GetAppCommands {text:"Undo"}` (menu texts are
  in Archicad's language: "Rückgängig" in GER) lists menu commands with `appCommandId`, current
  `text`, `isEnabled`, `opensDialog`; `ExecuteAppCommand {appCommandId, text}` runs one. Always pass
  the `text` read just before (e.g. "Undo Create Morph"): the command is then refused if another
  script or the user made a step in between, so an Undo never takes back someone else's work.
  Commands that open a dialog, Save, Quit, Close Project, New & Reset and anything while a dialog
  is open are refused by design. Prefer `ExecuteCommands` (one undo step) over undoing afterwards.
- **Long reads can be cancelled (Tapir ≥ 3.0.0):** `GetDetailsOfElements`,
  `GetPropertyValuesOfElements`, `SetPropertyValuesOfElements` and other long commands can be
  stopped by the user (Esc or the Tapir Palette's Stop button). A stopped read answers with
  `cancelled: true` and **shorter lists than the input** — never treat such an answer as complete;
  a stopped change is undone. Check for `cancelled` in every long read.
- **Since 3.0.0 failed creates say why:** when the tool default's layer, attribute or library part
  is missing, Create commands name it and where it came from (tool default / favorite / request)
  instead of a bare "Failed to create new …"; pass `layerIndex` explicitly. `CreateWindows`/
  `CreateDoors` keep the opening on its wall's layer and now report a `layerIndex` they did not apply.
- **Identify each Archicad by `API.GetProductInfo` / `GetProjectInfo`, never by its port** — ports
  follow the start order and swap between sessions.
- **Tapir 2.0.2 can crash Archicad on a malformed input item** (#3202, #3210; seen on AC30 Win and
  Mac): six input schemas got bare `$ref` alternatives in a `oneOf`, and Archicad's own schema
  validator crashes on an item that matches neither — before Tapir's code runs, so no error is
  returned. Affected: `GetLibraryPartScripts`, `Get/SetLinkedPropertyObjectsOfElements`,
  `GetClassificationItemVisibility`, `GetHotlinkDesignOptionTables`, `CreateAnalyticalLoads`.
  On 2.0.2 send these only with items copied exactly from the schema (`ac_lookup.py cmd`), save
  the project first. Confirmed on AC26 and AC28 too (2026-12-01): the catalog checks
  `classifications_of_attributes`/`_elements` close Archicad on 2.0.2 and pass on 2.0.1.
  **Fixed in 2.1.0** (#3211 writes the alternatives out inline again; the three crashing checks pass on AC28 and AC30, 2026-12-03)
  — on an older install check `GetAddOnVersion` first.
- **Tapir 3.0.0 (2026-12-14) fixed several "accepted and silently ignored" traps listed in this
  skill** — on 3.0.0 they now work or answer an error; on older installs the old warnings still apply:
  `CreateObjects`/`CreateLamps` keep the given `z` (were left at level 0); `CreateDrawings` of a
  clipped view with stored zoom lands at the given position at any scale; `DeleteElements` deletes
  elements hidden by the renovation filter, and no longer crashes Archicad when it deletes a
  section/elevation/detail/worksheet marker whose own window is in front;
  `CreateAssociativeDimensionsOnSection` returns an error instead of the id of a dimension Archicad
  removed again; `ModifyShells isFlipped` really flips; `ModifyWalls` changes a polygonal wall's
  outline; `ChangeFavorite`/`CreateFavorite` with `OverwriteExisting` really overwrite;
  `GetModelExtent` works from the floor plan in AC28/AC30; `ImportFavorites` works in AC30; Modify
  commands report "element is locked" (Edit > Lock) instead of blaming the layer; stair, mesh,
  zone, label, railing and curtain-wall modifies put the element back when Archicad drops a value.
  Source: 3.0.0 release notes — verify by read-back before relying on one of them.
- **Tapir 3.1.0 / 3.2.0 (2026-12-21 / 2026-12-28) — what changes for existing scripts:**
  - **Morph axes were inverted before 3.2.0.** `CreateMorphs`/`ModifyMorphs` now turn a morph the way
    `xAxis`/`yAxis`/`zAxis` say, and `GetDetailsOfElements` reads them the same way (measured AC26 + AC28:
    box 4×1×1 with `xAxis` = +Y runs 4 m along y). A script that sent the inverse rotation as a
    workaround must send the real one now; gate it on `GetAddOnVersion`.
  - `GetDetailsOfElements` **without** `elements` leaves out zone stamps and the parts of stairs and
    railings; `filters:["IncludeSubElemObjects"]` brings them back (release notes) — re-check counts taken
    with older releases before comparing. `elementId` comes only when `fields` lists it or no `elements`
    are given, and per the release notes no longer double-nested.
  - **Renovation status:** `Get/SetRenovationStatusOfElements` (≥ 3.1.0; `Existing|New|Demolished`, any UI
    language, every element type, `dryRun`) replaces the detour over category values. Read-back verified on
    AC26, AC28, AC30. A door or window in a New or Demolished wall keeps the wall's status (reported as failure).
  - **Why is an element missing in 3D?** `Get3DModelBodiesOfElements` (≥ 3.2.0) reads the current 3D model
    without rebuilding it and names the reason. In a session whose 3D window was never opened everything is
    `absent` / `unknown` — `ChangeWindow {windowType:"3DModel"}` first (measured AC26 + AC28).
  - `Recreate*` commands have `dryRun` (which labels, dimensions, group would be lost);
    `SetGDLParametersOfElements {readBack:true}` lists asked/kept per parameter;
    `CreateWallEnds`, `SetProfileValuesOfElements`, `MoveClassificationItems`, `ShowQuickPick` are new.
  - Details, fixes that lift older warnings, live checks: `references/tapir-verified-command-schemas.md`
    → "Releases 3.1.0 and 3.2.0".
- **Since 2.0.2 some invalid inputs pass the schema check — still so in 2.1.0** (#3223, fix #3224
  merged after the release): `SetGDLDate` (bare integer, date without seconds, month out of
  range are written), `ModifyRoofs`/`ModifyShells` `cutBodyType`, module data without content.
  Validate these inputs yourself and read the result back.
- **Queries act on the active window** — `GetElementsByType` without `databases` lists the active
  view's elements (a section, say), not the floor plan. Check `GetCurrentWindowType`; pass
  `databases` or `ChangeWindow` first.
- **Archicad-version traps:** on AC25–AC27 with Tapir 1.7.0/1.7.1 (not 1.7.2), changing the content
  or size of a text with two or more characters fails with `-2130312713` — delete and recreate it
  instead (AC28 unaffected). On releases <= 1.6.0, AC25–AC27 truncated text content and
  `ChangeWindow.storyIndex` was a no-op — both fixed in 1.7.0; probe the connected version.
- **Top-level array keys differ between create and modify**: `wallsData` vs `wallsWithDetails`,
  `doorsWithDetails`, `elementsWithDetails` (for `SetDetailsOfElements`). Wrong key = whole call
  rejected, which can masquerade as "feature missing".
- **Read-back is asymmetric**: an element's layer is read top-level
  (`detailsOfElements[i].layerIndex`) but written via `details.layerIndex`.
- **Send full payloads on modify** for doors/windows — omitted size fields can reset to defaults.
- **Sanitize geometry before batching**: zero-length walls crash older releases outright; keep
  batch inputs clean rather than relying on guards.
- **Version-gate everything**: many fields exist only from a specific Tapir release. The
  verified-schemas file carries the gates; probe the connected instance at session start.
- **The most expensive failure class is "accepted and silently ignored"**: `succeeded:true`,
  no item error, model unchanged or partially changed — verified live for slab holes in wrong
  formats, stair step parameters, attribute deletes, `ac_*` GDL parameters, `pos` on unclipped
  drawings, `floorIndex` on texts and `SetLayoutSettings.layoutName` (AC26). Read the RAW
  response JSON (not the expected path), and never let an empty result stand without
  counter-checking one element whose target value is known.
- **A tool default can override a sent value**: a roof `thickness` looked ignored for weeks —
  the roof tool default was a composite, which defines the thickness itself. Before calling a
  parameter "ignored", read back the element's `structureType`/composite and send the structure
  type explicitly (`structureType:"Basic"` + `thickness`).
- **When a create parameter seems ignored, calibrate instead of guessing**: place two
  throwaway elements far outside the model with two DIFFERENT values of the suspect
  parameter, measure both bounding boxes, back-compute what actually applied, delete the
  probes. Never run format probes on real project elements.
- **Session entry probe**: time one 1-element and one 10-element read at session start; if
  the batch is not clearly faster per element, loop single reads (a 10-element read has hung
  >9 minutes while 30 single reads took 576 ms).
- **Blockade diagnosis on timeouts**: send a command the HTTP server answers without
  Archicad (an unknown command name returns "not found" instantly). If that returns but
  element commands hang, Archicad itself is busy — open modal dialog (the error names it),
  active tool, a user working in the model, or a locked Windows screen. If nothing answers at
  all, check who listens on the port (see "Port hijack").
- **Check the active window before interpreting element counts** — a section window in front
  makes every count read 0 (`GetCurrentWindowType` first).
- **An empty `{}` publish response is ambiguous**: verify the target file's rewrite timestamp and
  a fresh page render, never a stale image (see the publish-verification reference).
- **`SaveProject` right after a save can fail** ("Failed to save the project") on cloud-synced
  folders — wait ~20 s and retry, then check the file timestamp.
- **Carrier/helper geometry is diagnostic only** — probe elements and helper linework never stay
  in the final publish state; delete them once measured, and check every delete result.

## Documentation views: sections, details, drawings

### Recommended workflow for details

Details are **not** separate sections. The workflow is the Archicad Detail tool:

1. Every cut exists **once** as a model section at 1:50 (e.g. the cross-section through a shaft),
   created from a section marker in the floor plan and kept up to date from the model.
2. A detail is marked **inside that 1:50 section window** with the Detail tool: a *source* Detail
   marker with an area-based geometry method (rectangle, rotated rectangle, polygon) and
   "Create new detail viewpoint". Archicad creates a Detail viewpoint (Project Map, own Detail
   window) that is a **2D copy** of the marked part of the section.
3. Everything the model does not show (flashings, sealing layers, profiles, battens, screws,
   leader markers, hatches, notes, detail dimensions) is drafted with **2D elements in the Detail
   window**, on the project's drafting/annotation layers.
4. Linked Detail markers (no model source) are only references to an existing detail/drawing.
5. "Rebuild from source view" regenerates the model-derived 2D part of a detail. Community reports
   say manually edited exploded elements can be lost while newly drafted elements usually survive —
   keep drafting on its own layer and check the detail after every rebuild.
6. Never create one model section per detail just to get a 1:5 drawing: it multiplies views,
   section markers and vertical ranges, and puts the 2D drafting into section databases where a
   model rebuild changes the context under it.

Sources: Graphisoft Help "About Details" and "Create a Detail Drawing Viewpoint with Model Source".

### What the API can and cannot do here (Tapir 2.0.0, verified AC26 + AC28)

- **Source Detail markers are scriptable since Tapir 2.0.0** (#1377): open the 1:50 section window
  (`GetNavigatorItemTree {navigatorMapId:"ProjectMap"}` → `GetDatabaseIdFromNavigatorItemId` →
  `ChangeWindow {windowType:"Section", databaseId}`), then `CreateDetailMarkers` with a
  `clipPolygon` in that window's coordinates (x along the section line, y = absolute height; no
  closing point), `markerCoordinate`, `name`, `id`. Verified on AC26 and AC28: the marker reads
  back as element type `Detail` and a new Detail viewpoint appears in the Project Map.
  `CreateWorksheetMarkers` works the same way. `ModifyDetailMarkers` changes name, id, clip
  polygon, line type, angle, horizontal flag and marker pen — **but not the boundary `penIndex`**
  (fails with -2130312311 on 2.0.0, #2470). Rebuilding a detail from its source is still a UI step.
  `CreateDetails` remains the command for *independent* detail databases without model source.
  A reference to an existing (old 2D) detail sheet can still be drawn as 2D (frame + "D04" text).
- Once the marker exists, the detail is fully scriptable: find the `DetailDrawingItem` in the
  Project Map, `GetDatabaseIdFromNavigatorItemId`, `ChangeWindow {windowType:"Details", databaseId}`,
  then use the 2D create commands (`CreateLineElements`, `CreateArcs`, `CreateCircles`,
  `CreateSplines`, `CreateHatches`, `CreateTexts`, `CreateLabels`) in that database. Detail markers
  are readable as element type `Detail` (`DetailWorksheetDetails`: clipPolygon, linkData).
- **Hatches**: send the polygon *without* the closing point — a closed coordinate list (first =
  last) fails with "Failed to create new Hatch".
- **Reusing old 2D detail drafting**: copy by zones with a translation per zone, anchored on stable
  features (finished outer face, top edge of the new roof, surface of the existing roof); exclude
  everything the model/detail copy already shows; log every created GUID so the copy can be undone;
  render the layout and check visually before declaring it done.
- **Reading old 2D drawing sets**: old layout drawings are often clips of ONE 2D section window.
  Their `pos` is the model origin, so `model = (layout − pos) / drawingScale` turns each clip
  polygon into a model window; assign the old texts and dimensions (`GetDimensionData` gives exact
  witness coordinates) to the old views and re-measure every value from the current model instead
  of copying numbers.
- **Section and elevation settings are scriptable since Tapir 2.0.0:** `CreateSections` /
  `CreateElevations` (with `depth`, `name`, `id`, optional `details`), `GetSectionsAndElevationsDetails`
  and `SetSectionsAndElevationsDetails` (pens, line type, `horizontalRange`/`verticalRange`
  `Infinite|Limited|ZeroDepth|FitToZoneRange`, `verticalRangeMin/Max`, model effects, story handles,
  markers). Verified on AC26 and AC28: switching both ranges to `Limited` reads back as set.
  Name/id of existing ones: `ModifySections`. Check the Help page "Horizontale/vertikale
  Begrenzungen des Schnittes" — the vertical range only exists for *source* section markers.
  Drawings can still be clipped on the layout (below).

### Drawings and layouts (live session, AC26 / Tapir 1.7.1)

- A newly created section database only becomes reachable after it has been placed as a drawing;
  `ChangeWindow` by navigatorItemId is rejected on AC25/AC26.
- **Clipping drawings works — if `position` is computed right** (verified 2026-10-21 for sections,
  elevations and floor plans). `clipPolygon` is in layout coordinates; the drawing's `pos` is the
  layout location of the view's MODEL ORIGIN (content on the layout = pos + model/scale), and
  Archicad stores `pos = position − clipMin`. To show model window [mx0..mx1]×[my0..my1] with its
  lower-left at layout point (Lx,Ly):
  - clip = rectangle from (Lx,Ly) with size ((mx1−mx0)/scale, (my1−my0)/scale)
  - pos = (Lx − mx0/scale, Ly − my0/scale); send `position = pos + (Lx,Ly)`.
  A naive `position` puts the content outside the clip → "blank drawing" (the earlier failure).
  Section/elevation model coordinates: x along the marker, y = absolute height; obtain exact values
  with temporary `CreateAssociativeDimensionsOnSection` probes (bounding-box presets) +
  `GetDimensionData`, then delete the probes. Floor plans with a rotated view carry an extra
  offset: create once, read back `pos`, correct `position` by the error, recreate (converges in 1 step).
- Drawings of detail/worksheet views can be clipped the same way (their `pos` also refers to the
  view's model origin / saved zoom).
- **Drawing title can be removed via API**: `SetDetailsOfElements` →
  `details.typeSpecificDetails = {titleLibraryPartIndex: 0}` ("No title", titleElementId becomes
  null); `numberingType`/`customNumber` are settable the same way. Office style "title as layout
  text": remove the title and create the title text on the layout.
- **Recipe "place a drawing on a layout"** (observed AC28, Tapir 1.8.1 dev build, one session):
  1. `CreateDrawings` has no layer field — the drawing lands on the Drawing tool's default layer,
     which cannot be queried. If that layer is hidden, the drawing is invisible and not editable.
     Check with `GetLayers`; if needed show the layer (`CreateLayers` + `overwriteExisting`), set
     `details.layerIndex`, hide it again in a `finally` block and read the layer state back.
  2. Remove the title: `typeSpecificDetails.titleLibraryPartIndex: 0`.
  3. `typeSpecificDetails.isScaleIncludedInAutotextAndIndex: false` — otherwise the drawing's scale
     is appended to the title block's scale field ("1:100" becomes "1:100, 1:1").
  4. `typeSpecificDetails.isInNumbering: false` if the sheet's drawings must not be numbered.
  5. Move with `MoveElements` (reliable); `typeSpecificDetails.pos` returned success and left the
     drawing where it was.
  6. Check with `SaveCurrentWindowAsImage` of the layout.
- Setting `pos` on an UNclipped drawing is accepted and ignored; clipped drawings move when `pos`
  and `clipPolygon` are shifted together. To "move" an unclipped drawing, delete and recreate it.
- Drawings did not refresh after model/2D edits in AC26; delete and recreate the drawing at the same
  `position` (or test `UpdateDrawings` on the connected build). Log the current drawing GUID per
  sheet slot so a re-run replaces it.
- Layout texts (titles, legends, notes, index rows, date field) can be copied between layouts with
  `CreateTexts` (style + runs). Put them on a layer that is visible in every combination
  (layer 1 "Archicad layer"), otherwise they vanish with the user's layer settings. Moving or
  rewording a layout text on AC26/1.7.1 = recreate it (style copied) and delete the old one; when
  selecting texts by content, match precisely (a prefix match caught a second, older text).
- Layout settings: `SetLayoutSettings` with `customLayoutNumber`, `customLayoutNumbering`;
  `layoutName` was accepted and ignored on AC26 — rename in the UI.
- `PublishPublisherSet` only publishes an existing publisher set. List the sets with
  `GetPublisherSets` (since 2.0.0: name, root navigator item, saved output path — verified AC26 and
  AC28; `API.GetPublisherSetNames` gives names only). Adding a layout to a set is **not possible**
  through the Archicad API (Tapir's "API limits" page) — new sheets need the user to add them in the
  Organizer once. Interactive Schedules are listed by `GetSchedules` (since 2.0.0, verified);
  their rows cannot be read — build the list from `GetElementsByType` + property values.

### Dimensions in sections and plans (live session, AC26 / Tapir 1.7.1)

- `CreateAssociativeDimensions` with section-element witnesses returns a GUID for an element that
  does not exist (ghost) — use `CreateAssociativeDimensionsOnSection` presets instead:
  `WallSkinBorders` + `skinBorderIndices:[1,2]` gives clean core-face chains;
  `BeamOrColumnRefLineEndPoints` gives clean chains (coincident points become zero segments, which
  are not displayed); `BeamOrColumnBoundingBoxCorners` and `WallCompositeFaces` always add midpoints.
  Clean vertical (height) chains are not possible with presets; level dimensions:
  `CreateLevelDimensions` since Tapir 1.7.2 (verified; floor plan only).
- **Free (static) dimension chains anywhere, incl. vertical height chains in sections**: create short
  2D helper lines lying ON the dimension line between consecutive measuring points, then
  `CreateAssociativeDimensions` with witnesses `{elementId: line_i, inIndex: 1, special: 0}` for every
  line plus `{elementId: line_last, inIndex: 2}`, `referencePoint` = first point, `direction` = chain
  direction. Values are exact and the result is a normal Archicad dimension (helper lines disappear
  under the dimension line; give them the solid line type — the default line type may be dashed).
  The chain is static with respect to the model: recompute after model changes and keep the script.
  Witnesses on Roof elements resolve to wrong coordinates (segment ≈ distance to the origin) — use
  helper lines there too, also in floor plans. For plans of rotated buildings, work in a local frame
  (s along an edge, d perpendicular) and convert to model x/y.
- **Height marks in sections/elevations**: the Level Dimension tool is not available in
  section/elevation windows and the "Elevation dimension" method is UI-only → draw them as 2D:
  level line, filled triangle (solid-fill hatch with 3 points, apex on the line) and text "+22,86"
  (optional second line "OK Dach"). Keep text inside the drawing's clip window.
- Floor-plan beam witnesses: `special:0`; `inIndex` 1 = end point on the reference line,
  2 and 4 = begin corners (both sides), 3 = end corner.
- **Layer trap for new dimensions**: they land on the dimension tool's default layer. If that layer is
  hidden in the current layer state, the dimension is invisible AND not editable/deletable ("The
  element was not deleted, because it is not editable", "Failed to change element"). Show that
  layer during creation, set `details.layerIndex` to the target dimension layer (moving onto a
  hidden target layer works), hide it again. The same applies to probe dimensions — delete them
  while their layer is visible and check results.
- **Multi-line texts** work since Tapir 2.0.1 (#2462, verified AC26 + AC28): `CreateTexts` and
  `ModifyTexts` take `\n` line breaks, and `GetDetailsOfElements` reads back `text`/`rawText` with
  `\n` plus a `lines` array. On releases up to 2.0.0 they fail (-2130312696 "Failed to create new
  Text" / "Failed to modify the Text") when a line is longer than the line after it — there write
  one line break at most or let the text box wrap, and expect `\r` in the read-back.
- **Texts**: in floor plans pass `floorIndex` to `CreateTexts` (without it the text lands on floor 0;
  `SetDetailsOfElements.floorIndex` on texts is ignored). Text angle = direction of the edge it
  labels; `flipEnabled` keeps it readable. Texts over cut fills (walls): raise `drawIndex`. A text
  with background fill hides dimension lines under it — switch `usedFill` off or move it.

### Sheet set for a trade (e.g. roofer's quote) — proven sequence

1. Save, then work only through the API (user keeps working elsewhere).
2. Determine sheet budget: A3 = 0.42 × 0.297 m; subtract title block / note boxes; compute each view's
   window at 1:50 (model metres / 50) and decide 2–3 sheets before placing anything.
3. Place every view as a clipped drawing (formula above), remove the drawing title, add the title as
   layout text in the office style (copy style from an existing sheet).
4. Measure the needed geometry (probes / element details), then add chains with helper lines and
   height marks as 2D, all on the annotation layers of the view's layer combination; log every GUID
   per view so a whole view's annotation can be undone and regenerated.
5. Recreate the drawings, render each sheet with `SaveCurrentWindowAsImage`, fix overlaps/clipped
   text, cross-check chain sums against the model, update index row and date, save.
6. Compare against the previous (2D) drawings item by item — dimensions, height marks, legend
   letters, notes, view markers, section line, north arrow — transfer everything re-measured, and
   report values that changed (and design conflicts the new numbers reveal) instead of copying.

### Modelling details that affect documentation

- **Graphic override rules beat the renovation display** (observed AC28): a rule that recolours
  walls also recolours demolished and new walls. To keep the renovation look, restrict the rule's
  criterion to the renovation status. The rules shipped with the template (renovation) cannot be
  modified. Pen 0 (transparent) was refused on create with the misleading message "name must be
  unique". An object's background fill did not follow any rule — set the GDL parameter
  `gs_back_pen` instead.
- `CreatePolylines` takes the line type only as an index; set it by its GUID afterwards with
  `SetDetailsOfElements`.
- `ModifyDoors` with a new `width` shifted the door along the wall (`centerOffset` changed) in one
  observed case — send `centerOffset` with every width change and read it back.

- Elements on hidden/locked layers cannot be moved, deleted or modified ("layer is hidden",
  "not editable"). Showing layers via `CreateLayers overwriteExisting` changes the user's current
  layer settings — restore them afterwards and say so.
- `CreateWalls.zCoordinate` is stored as the bottom offset relative to the home story, not as an
  absolute elevation — set/verify `bottomOffset` explicitly.
- What a section shows where elements overlap is decided by building-material priority (e.g.
  masonry 625 beats timber 520). For timber that must stay visible (rafters, sill plates), assign a
  dedicated building material with higher priority instead of changing the global timber material.
- A locked Windows screen stops UI automation; API calls keep working.

## MEP: two different tools by Archicad version

AC ≤ 26 "HKLSE-Modeller" (MEP Modeler add-on) and AC ≥ 27 "HKLSE-Designer" (route API in Tapir mostly AC28+) are **different tools,
not a gap in Tapir's coverage**: the old one builds a network from separate HKLSE library objects
("Rohr Gerade 26", "Rohr Biegung 26", "Rohr-T-Stück 26", "Heizkörper 1 26"), the new one has a native
route element (polyline of segments, elbows generated) with its own Graphisoft API. The MEP route
commands (`CreateMEPRoutingElements`, `GetMEPElements`, `ConnectMEPElements`, ...) therefore need
AC28+ (AC26 answers "This command requires Archicad 28 or newer"). Explain this distinction to the
user before proposing a pipe import, and ask which version the project will be edited in later —
"editable afterwards" decides between the two.

AC26 objects keep their connections in GDL parameters (`ConPosX/Y/Z_n`, `ConSystem_n`,
`ConNominalWidth_n`, `MEP_Position`, `MEP_StrConnectionData` with the neighbour's **library part**
GUID and connection index, not the neighbour element) — a connection is "matching part type at a
coincident port", so a script connects by exact geometric snapping. Read them with
`GetGDLParametersOfElements` in the project's own version. **`CreateObjects` cannot place HKLSE
pipe parts on AC26** (straight, bend, tee, transformer fail with "Failed to create new Object";
radiators work): copy an existing part of the same type with `CopyElements` and reshape it via
`SetGDLParametersOfElements`; orient via `MEP_Position`, then place by the read-back
`MEP_NumConnectionData` port offsets and verify joint gaps < 1 mm — full procedure, topology
rules and valve placeholders in `references/mep-network-from-ifc.md`. Whether the MEP
Modeler's pet-palette edits then drag the neighbours along is a UI check for the user on the copy.
**Long builds and questions:** when a decision question times out unanswered and the work is on a
copy, continue with the recommended option and say so — the user expects progress, not a halt
("und?"). **No conversion path:** the MEP Designer was rebuilt from AC27 on; an AC26
project opened in AC27+ shows old MEP elements as plain GDL objects (Help AC28 "Migration von
HKLSE-Elementen"). New routes can be attached to them, but turning old pipes into routes means reading
their geometry and rebuilding with `CreateMEPRoutingElements` (AC28+) — an AC26 network that later
moves up is double work. Rebuilding a network from an engineer's IFC (geometry, stories, radiator
matching, properties, AC26 vs AC28 paths): `references/mep-network-from-ifc.md`.

## Object and fixture placement: measure, then snap

Library objects place at their libpart origin with orientation conventions the API does not
expose. Do not trust assumed sizes or rotations. Protocol:

1. Place **one** instance of every object type in a blank staging area far from the model.
2. Read its actual bounding box and facing convention back (`Get3DBoundingBoxes`,
   `GetDetailsOfElements`); use `RotateElements` to establish the rotation behavior.
3. Only then place/reposition all real instances using the verified dimensions and offsets,
   and delete the staging instances.

Parametric macro objects (stairs, kitchen blocks) are frequently unusable through the API —
prefer native elements or individual parts, and verify every placement by bounding box.

## Safety rules

- Never delete, overwrite attributes/favorites, bulk-create, change layout conventions, or
  perform Teamwork reserve/release without explicit confirmation.
- Default `overwriteExisting`-style flags to `false`.
- Delete/replace commands: `"dryRun": true` first where the schema has it, show the result, then
  run for real after approval (operating sequence step 7). Names from the user's words: `ResolveNames`
  first (step 4). First tries of changing scripts on a copy of the project.
- A lost or timed-out response to a changing command is not a failure: re-read the model (MCP:
  `archicad_get_job()`) before repeating it — the command may have run, a retry duplicates.
- If the open file is untitled or unsaved, say so before significant modelling.
- If a command is missing on the connected build, state the limitation and offer a manual
  Archicad step — never invent a command.
- If Archicad reports `Invalid program status (ongoing user input)` or names an open modal
  dialog, stop mutating: the host UI is blocked. Ask for the dialog to be closed, confirm
  recovery with a cheap read call, then resume.

## Output contract

Report: project/port used, planned vs. executed calls (high level), created/modified GUIDs and
counts, verification evidence, and any unresolved assumptions.

For pipelines that start from drawings/scans/references, accept the intermediate model from
`abstracting-building-models` and preserve its evidence/confidence/uncertainty fields in the
Archicad implementation notes.

