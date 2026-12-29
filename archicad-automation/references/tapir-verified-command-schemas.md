# Tapir — verified command schemas (exact field names)

Authoritative field reference for the most-used Scan-to-BIM commands. Verified **live against Archicad 28 (Windows) running Tapir 1.5.x** and cross-checked against the add-on C++ source (`upstream/main`). When a create/modify call fails with `4002 ... additionalProperties` it almost always means a **wrong field name**, not a missing feature — look it up here first.

All commands go through the `API.ExecuteAddOnCommand` envelope (see SKILL.md "Protocol"). The field names below are the contents of `addOnCommandParameters`.

**This file** is the hand-verified gotchas + key-field layer for the most-used commands — practice knowledge only. The current command list with schemas is the Tapir website https://archicad-api.com/archicad-addon/ (newest release) and `scripts/ac_lookup.py cmd <Command> --tapir <version>` (exact installed release). `references/tapir-full-command-catalog.md` is frozen at 2.1.0 and no longer maintained. The "New since release …" sections below are historical notes, not a command list to keep up to date.

## Version/build variance — mandatory probe at session start

**Never assume the documented catalog matches the connected instance.** Different machines run different Tapir builds against different Archicad versions (e.g. one instance on AC26 with release 1.5.3 while another runs a 1.5.4-dev build on AC28 — several commands and fields differ). At the start of every session against a new/uncertain instance:

1. `GetAddOnVersion` → log the version (e.g. `1.5.3` vs `1.5.4`).
2. **Command availability** via the official envelope (not a Tapir command): `{"command":"API.IsAddOnCommandAvailable","parameters":{"addOnCommandId":{"commandNamespace":"TapirCommand","commandName":"X"}}}` — scan your working command list. (`GetDoorsDetails`/`GetWindowsDetails` exist on NO build.) WARNING — **namespace trap (verified live):** `GetProductInfo` and `Get2DBoundingBoxes` are NOT Tapir commands on ANY build — they are **official API commands** and work without the wrapper: `{"command":"API.GetProductInfo"}` (returns version/buildNumber/languageCode) and `{"command":"API.Get2DBoundingBoxes","parameters":{"elements":[...]}}`. A "missing on build X" finding for these two is a namespace mix-up.
3. **Field probes** for version-sensitive fields (create a probe element far outside the model, read back, delete): `CreateWalls.arcAngle` → `4002 additionalProperties` means **< 1.5.4**; `GetStories` stories without `height` → **pre-#434**; `GetDetailsOfElements` wall details without `begThickness` → **<= 1.5.3**.
4. Cache the result as a per-instance command/field matrix in the project folder and consult it instead of re-probing.

Known variance (verified live). Release gates: **1.5.4** (roll-up #428–#457), **1.5.5** (+ #449 Morph, #458–#462), **1.5.6/1.5.7/1.5.8/1.5.9/1.6.0/1.7.0** (own sections below), **1.7.1** (2026-10-15), **1.7.2** (2026-10-19), **1.7.3** (2026-10-26), **1.8.0** (2026-11-02), **2.0.0** (2026-11-09), **2.0.1** (2026-11-23), **2.0.2 = current** (2026-11-30; own sections below). Tapir's own auto-update (since 1.7.0) offers new releases at Archicad start; **identify each instance by `API.GetProductInfo`, never by its port** — ports follow the start order. Since 2026-10 upstream releases **weekly** (Mondays; the first release of a month is a minor, e.g. 1.7.0, the others patches 1.6.x) — expect frequent version bumps and probe per instance. "<= 1.5.3" = all older releases:

| Feature | Releases <= 1.5.3 | Since release 1.5.4 (2026-07-21) |
|---|---|---|
| `CreateWalls`/`ModifyWalls` `arcAngle` | rejected (4002) → fallback: approximate the arc as a polyline of short segments, **chord error < half the wall thickness** | works (#435) |
| `GetStories` `stories[].height` | missing | works (#434) |
| Wall read-back `begThickness`/`endThickness` (normal wall) | missing (no thickness in read-back — track thickness in your own records) | works (= thickness, verified 0.365→0.365) |
| Zero-length wall in `CreateWalls` | **CRASHES Archicad** (data loss!) — ALWAYS sanitize source data | controlled per-item error, batch continues (#443) |
| Multi-segment (L/U) stair baseline | ALWAYS fails with `-2130313215` (#444) | works if the geometry is solvable (#445) |
| `CreateWalls.floorIndex`, `floorPlanPolygons`, `drawIndex` functional, `ChangeWindow.storyIndex` | missing | works (#436/#437) |
| Explicit `height` with a top-linked tool default (Walls+Columns, Create+Modify) | **ignored** (story link wins; template-dependent — cause of the old "height not honored" reports) | works — resolves the top link, height always applies (#446); WITHOUT `height` the link stays |
| Attribute family (`DeleteAttributes`, detail reads, new creates), Favorites complete, floorIndex in all creates | missing | works (#447/#448/#451) |
| Layout book & Navigator (#441) | missing | works |
| `UpdateZones`, full Morph coverage (Get/Create/Modify), 2D coordinate schema fix | missing | works **since 1.5.5** (#461/#449/#460) |
| `CreateRoofs` functional (multi-plane + NEW single-plane) | stub — every item returns `-2130313215` (#467) | works **since 1.5.6** (#482) |
| Keynotes + MEP (each AC28+), element grouping, 2D drawing elements, `ShowAlert`, drawing titles, `GetSpecialFolders`, `GetUserGSID` | missing | works **since 1.5.6** (#472/#473/#475/#484/#468/#464/#487/#478) |
| `SetStories` multi-story call | reliable (after the #423 fix in 1.5.3) | reliable |

## Common gotchas (these caused real false "feature missing" reports)

- **Enum properties: ALWAYS fetch the allowed values via `API.GetDetailsOfProperties`.** `GetAllPropertyNames` can report `String` where the real type is `singleEnum` (setting as string → `4008 "string instead of singleEnum"`); `GetDetailsOfProperties` returns `possibleEnumValues` with the EXACT spellings (spaces matter: `"T 30"`, not `"T30"`). Send as `{"type":"singleEnum","status":"normal","value":{"type":"displayValue","displayValue":"T 30"}}`. Rule of thumb: a semantically plausible-sounding property can carry the wrong values.
- WARNING — **Readback parsing for `singleEnum`:** the value sits in `propertyValue.value` as a **string**, NOT in `propertyValue.value.displayValue` — reading the expected path instead of the raw JSON has falsely reported a successful 25-value write as a failure.
- WARNING — **`DeleteAttributes` can silently delete nothing:** key `attributesToDelete` with `{attributeType, attributeId:{guid}}`, response `succeeded:true` — yet the attribute (live: a composite) remained and had to be removed by hand. Counter-check every attribute delete via `GetAttributesByType`.
- **Classification — two payload traps:** `SetClassificationsOfElements` needs `classificationSystemId` AND `classificationItemId` (item only → `succeeded:false` with an EMPTY error message); `GetClassificationsOfElements` expects `classificationSystemIds:[{classificationSystemId:{guid}}]` (bare `[{guid}]` fails). In the result, the tree name sits in the `id` field while `name` is empty.
- **`CreateComposites`: create and readback field names differ** — create `skins[]`: `buildingMaterialId`/`thickness`/`type:"Core"|"Finish"`/`framePen`; the readback names the same things `isCore`/`isFinish`/`skinType`/`framePenIndex`; `separators[]`: create `lineTypeId`+`linePen`, not `lineId`/`pen`. Using the readback as a create template yields `4002`.
- **GDL parameters: write only `gs_*` parameters.** `ac_*` prefixes are accepted with `success:true` and have no effect.
- **Check the active window BEFORE interpreting element counts:** Tapir only returns what belongs to the active database — a section window in front made all element counts read 0. `GetCurrentWindowType` is a mandatory step before any inventory.
- WARNING — **`GetElementsByType {elementType:"Stair"}` can reproducibly block in a real model** (>200 s timeout with 4 stairs, while Wall/Slab/Door/Zone answer in ms; SetDetails/GetPropertyValues on a SINGLE stair hung too). Approach: query stairs last, individually, with a short timeout; on hangs run the blockade diagnosis (see SKILL.md).

- **Live findings 2026-09-29 (AC28 GER / Tapir 1.5.9, a German office template; rule-driven build script `build_from_model.py`, catalog `modeling-rule-catalog.md`):**
  - WARNING — **The wall body side depends on the mirror state:** `details.flipped == false` (typical of office favorites) → exterior side LEFT of the drawing direction, body on the right with `Outside`; `flipped == true` (the wall tool default) → the opposite. The older "body left" rule (below) held only for mirrored walls. Flipping via `ModifyWalls` with swapped beg/end works (`flipped` stays).
  - WARNING — **`oSide = true` puts the swing on the LEFT of the host wall's drawing direction**, regardless of the mirror state (measured on the door's swing arc in `API.Get2DBoundingBoxes`) — "true = inside" holds only for mirrored, counter-clockwise-drawn exterior walls.
  - WARNING — **Enum properties with umlauts are silently ineffective through Tapir:** `SetPropertyValuesOfElements {"value":"Außen"}` → success, value unchanged. Reliable: `API.SetPropertyValuesOfElements` with `{"type":"singleEnum","status":"normal","value":{"type":"nonLocalizedValue","nonLocalizedValue":"Exterior"}}` (load-bearing: `LoadBearingElement`/`NonLoadBearingElement`/`Undefined`). Read back via `API.GetPropertyValuesOfElements` → `propertyValue.value.nonLocalizedValue`. Exception "Klassifizierung nach DIN 277": official API errors with 6702, Tapir with the display value works. "Tragende Funktion" is read-only on openings (6800).
  - WARNING — **On releases <= 1.6.0 `ChangeWindow {windowType:"FloorPlan", storyIndex:N}` does NOT switch the active story** (success, `actStory` unchanged) → automatic zones on upper floors fail. **Fixed in 1.7.0 (#752, verified AC26 and AC28):** it now activates the story, and an out-of-range index fails cleanly. Alternative on AC27+: `ChangeWindow {navigatorItemId}` with the `StoryItem` from `GetNavigatorItemTree {navigatorMapId:"ProjectMap"}`. Always confirm via `GetStories.actStory`.
  - WARNING — **`ApplyFavoritesToElements` is not geometry-neutral:** an upper-story morph dropped by −3.00 m, a roof covering rose by +0.04 m. Use favorites only as `favoriteName` at creation.
  - WARNING — **Beams in the tested template have a fixed segment length:** `CreateBeams` always yields 0.40 m (tool default) or 10.00 m (a precast favorite); `endCoordinate` and `ModifyBeams` do not change it. Verify length via `details.begCoordinate/endCoordinate`.
  - Wall favorites with a composite structure arrive single-skin through `CreateWalls` on releases <= 1.7.0 (fixed in 1.7.1) → sending `structureType`+`compositeId` along is safe on every version. Favorites bring layer, load-bearing function and position, but no classification.
  - 1.5.9 reads back: wall `flipped`, `referenceLineLocation`, `structureType`, `compositeId`, `relativeTopStory`, `topOffset`, `zoneRel`; `ModifyWalls` sets `referenceLineLocation`, `relativeTopStory`/`topOffset`, `zoneRel` (the old note "reference line only at create" is obsolete). Profile walls take the reference line from the profile.
  - Zones: "Fußbodendicke" (floor thickness) and "Abstand Oberkante"/"Lichte Raumhöhe" (top offset / clear height) are settable as length values through the official API; the relative top-story link only through Tapir (0 is ignored); the zone bottom offset is not settable (template convention). An automatic zone uses the inner edge.
  - Wall `CreateOpenings`: `basePoint` = centre on the wall line, `z` = sill; verify via the built-in property "Öffnung Brüstungshöhe zu Projektursprung" (GUID `D851A129-…`). No depth field → slots/niches cannot be built.
  - `CreateRoofs` multi-plane: `level` = underside at the eave of the base polygon, lowest point = level − `eavesOverhang`·tan α; `levels[0].levelHeight` has no effect with a single level. `CreateColumns`/`CreateBeams` take z absolute (`zCoordinate` of a beam = top edge).

- **`ModifyWalls` top-level key is `wallsWithDetails`, NOT `wallsData`.** With the wrong key the whole call is rejected and it *looks* like height/thickness aren't supported — they are.
- **`CreateZones` polygon goes INSIDE `geometry`, not at the top level.** Top-level `polygonCoordinates` is rejected.
- **`CreateLabels` uses `text` + `begCoordinate`**, not `position`/`coordinate`/`content`.
- **`CreateWalls` `height`: template-dependent on releases <= 1.5.3, deterministic on fixed builds.** If the wall tool default is top-linked, the story link wins and the explicit `height` is ignored (cause of the old "height not honored" reports; on other templates it works). **Since release 1.5.4 (#446):** an explicit `height` resolves the link and ALWAYS applies (verified live: Create 2.2 / Modify 1.8). On releases <= 1.5.3: check/re-set the height with `ModifyWalls` after the create and verify via bbox.
- **There is NO `GetDoorsDetails` / `GetWindowsDetails`** — calling them returns `4010` (command not registered). Use **`GetDetailsOfElements`**, which returns width/height/sillHeight/centerOffset/reflected/refSide/oSide for doors and windows. (The rendered 2D door-swing image is not retrievable via the API; check the swing visually in the host.)
- **`DeleteElements` needs `{"elements":[{"elementId":{"guid":...}}]}`** — the shorthand `[{"guid":...}]` **fails silently AND returns `succeeded:true`** (verified live: the call succeeded while 0 of 2 walls were deleted — a common root cause of "it didn't delete" / "duplicate" confusion). Since 1.6.0 the response is `executionResults[]` per element (see the 1.6.0 section, including the nonexistent-guid trap). Always re-check with a `GetElementsByType` count afterwards.
- WARNING — **Hidden layer = element is silently frozen (live-verified AC28, 2026-08-20; = upstream issue #555).** While an element's layer has `isHidden:true`, `SetDetailsOfElements` returns `success:true` and changes **nothing**; on releases <= 1.5.9 `DeleteElements` did the same and sometimes **hung >25 s**. **Since 1.6.0 (#679) a delete there is reported honestly, and since 1.7.2 (#861) `MoveElements`/`RotateElements` too** (verified with a locked layer, AC26 and AC28) as a failed per-element result ("not editable"); `MoveElements` was not re-tested. **`SetDetailsOfElements` now fails honestly too** (observed AC28, Tapir 1.8.1 dev build: "Failed to change element, because its layer is hidden") — still read back, but a success there is no longer suspect for this reason.
  - Live proof: a probe slab on a hidden layer — `SetDetailsOfElements` → new `layerIndex` returned success, readback unchanged; four `DeleteElements` calls returned success, `GetElementsByType` still listed the slab. After `CreateLayers {"layerDataArray":[{"name":"<that layer>","isHidden":false,"isLocked":false}],"overwriteExisting":true}` the **next** delete removed it immediately.
  - **Root trap:** creates without an explicit layer inherit the **tool default layer**, which can be a hidden one — such elements are born un-editable and un-deletable.
  - **Protocol before any delete/modify batch:** `GetAttributesByType(Layer)` → `GetLayers(attributeIds)` and check `isHidden` for every layer you will touch. If hidden: unhide via `CreateLayers` + `overwriteExisting`, mutate, then **restore `isHidden`** — the hidden state is part of the office template and must not be left changed.
  - This is the concrete mechanism behind "never infer success from a return value": here the return value is actively wrong, not merely uninformative.
- **Layers ARE fully manageable (corrected and verified live).** The full layer workflow works via Tapir — earlier "no layer setter" notes were a wrong-payload usage error.
  - **Set an existing element's layer:** `SetDetailsOfElements` with top-level key **`elementsWithDetails`** (NOT `elements`), each `{ "elementId": {guid}, "details": { "layerIndex": N } }`. Verified live: it sets `elem.header.layer` (wall moved layer 2→3, read-back confirmed). The common mistake is the wrong top-level key or putting `layerIndex` outside `details`.
  - **Create a layer by name:** `CreateLayers` → `{ "layerDataArray": [ { "name": "exterior-walls", "isHidden": false, "isLocked": false } ] }` (since 1.0.3; `overwriteExisting` optional). Verified live: created and confirmed via `GetAttributesByType`.
  - **List layers (names + indices):** `GetAttributesByType` → `{ "attributeType": "Layer" }`. Layer *indices* are stable within a file.
  - **Layer-true modelling from source OCG layers:** CreateLayers (ensure source layers exist) → GetAttributesByType (get indices) → create element → SetDetailsOfElements(layerIndex). No template file needed. (`ApplyFavoritesToElementDefaults` before create is an *alternative* for inheriting a favorite's layer; create commands themselves have no layer field.)
- **Read-back element wrapping:** `GetDetailsOfElements` / `Get3DBoundingBoxes` / `GetDimensionData` want `{"elementId":{"guid":...}}` items. Multi-element reads ARE stable on current builds — verified live with 30 elements in one call (AC28, 1.5.4-dev) and 25–45 in one call (AC26, 1.5.3). The old "query individually and retry" rule is only a fallback if a specific build/instance shows instability; don't pay the per-call overhead by default.
  - WARNING — **Instance-dependent — probe once per session.** On another AC28 instance (current main build, 2026-08-20) the opposite held: one `GetDetailsOfElements` with **10** elements hung for **>9 minutes** (300 s client timeout, never returned), while **30 single-element** calls completed in **576 ms total**. `Get3DBoundingBoxes` with 40 and even 5 elements timed out the same way. Cause unknown (`floorPlanPolygons` payload is a candidate). Therefore: at session start, time one 1-element and one 10-element read. If the batch is not clearly faster per element, loop single reads — 153 walls verified that way cost under 3 s.
- **Attribute GUIDs (building materials, composites, surfaces) change per file** → resolve them by name each session. Layer *indices* are stable.
- WARNING — **Element queries work in the active window's database, not "the floor plan"** (verified AC28, Tapir 1.7.2, 2026-10-20). `GetElementsByType` without `databases` lists the elements of whatever view is active: with a Section window open, a Detail marker on the floor plan was not found and the section's marker was. Check `GetCurrentWindowType` first, and pass `databases` (ids from `GetDatabaseIdFromNavigatorItemId` on the view's navigator item) or switch with `ChangeWindow` before relying on a list or a count. The same script can otherwise act on different elements depending on which window the user clicked last.
- **Never infer success from a return value or counter** — always confirm with an independent live read-back (`GetElementsByType` count, `GetDetailsOfElements`, or `Get3DBoundingBoxes`).
- Strict schemas everywhere (`additionalProperties:false`): any unknown field rejects the whole item.

## Create commands

### CreateWalls — array key `wallsData`
- Required: `begCoordinate` {x,y}, `endCoordinate` {x,y}, `zCoordinate` (number), `height` (number, **ignored at runtime when the tool default top-links to a story — see gotcha above**), `thickness` (number)
- Optional: `offset` (number), `referenceLineLocation` (enum: `Outside`/`Center`/`Inside`/`CoreOutside`/`CoreCenter`/`CoreInside`), `structureType` (enum: `Basic`/`Composite`/`Profile`), `buildingMaterialId`/`compositeId`/`profileId` ({guid} via AttributeId), `arcAngle` (number, radians)
- **`arcAngle` makes a curved wall (PR #435 — only since release 1.5.4; on 1.5.3 → `4002`).** `begCoordinate`/`endCoordinate` are the **chord** endpoints; a non-zero `arcAngle` bulges the wall into an arc spanning that angle (e.g. `1.0` rad over a 4 m chord). Verified live: `arcAngle:1.0` → `Get3DBoundingBoxes` y-extent 0.79 m (vs ~thickness for a straight wall), and `GetDetailsOfElements` echoes `details.arcAngle:1.0`. Unlike the placement enums below, `arcAngle` **is** read back. On pre-1.5.4 builds approximate arcs as a polyline of short straight walls with **chord error < half the wall thickness**.
- **`floorIndex`** (optional, **since release 1.5.4, #437**): place the wall directly on a story by its index (as returned by `GetStories`); when provided, `zCoordinate` becomes a **bottomOffset relative to that story** instead of an absolute height. Avoids the fragile reverse Z→story calculation when stacking floors.
- **`referenceLineLocation="Outside"` works, but wall *direction* decides which side the body lands on.** WARNING — **amended 2026-09-29:** the following holds only for mirrored walls (`flipped:true`, the wall tool default); non-mirrored walls (typical of office favorites) lie mirror-inverted — read `flipped` after the create (see the 2026-09-29 live findings above). **CORRECTED (re-verified live, four-wall rectangle test):** the reference line sits on the drawn coordinates; the wall body extends to the **LEFT-hand side of the drawing direction** (begin→end). So for a closed perimeter where the reference line must lie on the building outer edge AND the body must fall **inside**, walk the outline **COUNTER-clockwise with y pointing up**: South (0,0)→(11,0), East (11,0)→(11,10), North (11,10)→(0,10), West (0,10)→(0,0). Drawing it clockwise leaves the reference line on the contour but pushes the body **outside** (verified: all four bboxes protruded, e.g. west wall `x[-0.3,0]`), enlarging the building by the wall thickness. (An earlier version of this note claimed the opposite/right-hand rule — that was wrong; counter-clockwise is correct.) ALWAYS confirm with `Get3DBoundingBoxes`: the body must stay within the contour, not protrude.
- **Zero-length walls (`begCoordinate == endCoordinate`): build-dependent!** Since release 1.5.4 (**#443**) the item returns a controlled per-item error (`-2130313112` / APIERR_BADPARS, "Zero-length wall..."), the rest of the batch continues, and Archicad stays alive (verified live). On **older releases** a zero-length wall **CRASHES Archicad** (data loss!). Always sanitize source data (drop walls < 0.2 m) before batching — the guard is a safety net, not a license.

### CreateColumns — array key `columnsData`
- Required: `coordinates` {x,y,z} (3D)
- Optional: `height`, `axisRotationAngle` (rad), `width`, `depth` (rectangular only), `coreAnchor` (enum 3×3 grid: `TopLeft`/`TopCenter`/`TopRight`/`MiddleLeft`/`Center`/`MiddleRight`/`BottomLeft`/`BottomCenter`/`BottomRight`)

- WARNING — `structureType` is rejected (`4002 additionalProperties`, AC28, current main build 2026-08-20). `buildingMaterialId` was not probed on that build — verify before relying on it.

### CreateBeams — array key `beamsData`
- Required: `begCoordinate` {x,y}, `endCoordinate` {x,y}, `zCoordinate`
- Optional: `offset`, `slantAngle`, `arcAngle`, `verticalCurveHeight`, `width`, `height`, `anchorPoint` (enum: same 3×3 grid as column `coreAnchor`), `profileAngle`
- WARNING — **`slantAngle`: has no effect on all releases <= 1.5.7** (issue #508 — `isSlanted` was never set, the beam stays silently horizontal, read-back always 0). **Fixed upstream, included in release 1.5.8:** via **#507** (merged — `profileAngle` + explicit `isSlanted` in ModifyBeams + read-back, plus cross-sections) and **#526** (merged — `slantAngle` alone now also sets `isSlanted`, on the Create AND Modify side, **also for Columns**; closed #508). Measured values on a fixed build: slantAngle 0.3 over 6 m → z-extent 2.14; `profileAngle` 0.785 on a 0.2×0.4 profile → envelope exactly 0.424/0.424. After updating, probe the final #507/#526 field names (including explicit `isSlanted`).

### CreateSlabs — array key `slabsData`
- Required: `level` (number — Z of the reference plane), `polygonCoordinates` [{x,y}, >=3]
- Optional: `thickness`, `referencePlaneLocation` (enum: `Top`/`CoreTop`/`CoreBottom`/`Bottom`; basic slab supports only `Top`/`Bottom`), `polygonArcs`, `holes`
- WARNING — **Releases <= 1.7.0: `buildingMaterialId` and `structureType` are rejected** (`4002`) → slabs get the tool-default material; set it afterwards via SetDetailsOfElements/ModifySlabs. **Since 1.7.1 `CreateSlabs` accepts `structureType`, `compositeId` and `buildingMaterialId`** (verified, see the 1.7.1 section).
- WARNING — **`level` is absolute on create but story-relative on readback:** `CreateSlabs {level: 0.0, floorIndex: -1}` on a story at -3.10 produces a slab at absolute z -0.42..0.00 — but `GetDetailsOfElements` reports `details.level: 3.1` (= 0.00 - (-3.10)). A "find the slab at level X" filter written against the create value finds nothing.

### CreateZones — array key `zonesData`
- Required: `name` (string), **`numberStr` (string — MANDATORY, verified live: without numberStr → 4002; an older version of this file wrongly called it optional)**, `geometry` (object, see below)
- Optional: `floorIndex`, `categoryAttributeId` {guid}, `stampPosition` {x,y}
- `geometry` is one of two construction methods (schema `oneOf` — send exactly ONE):
  - **Automatic (associative):** `{ "referencePosition": {x,y} }` — a point **inside a closed wall loop**. Creates an **associative** zone whose boundary follows the surrounding walls (`manual=false`, i.e. real auto-updating room stamps). **Verified live: this works** — a zone was created from a seed point inside a wall rectangle. WARNING: the field is exactly **`referencePosition`**. Using `referencePoint`, or giving a point with no enclosing wall loop, makes the call fall through to the manual branch and fail with `"polygonCoordinates parameter is missing"` (-2130313112) — that error is a wrong-field / no-loop symptom, **not** proof that automatic mode is unavailable.
  - **Manual:** `{ "polygonCoordinates": [{x,y} >=3], "polygonArcs": [...], "holes": ... }` — explicit, non-associative polygon.
  - Do **not** send `referencePosition` and `polygonCoordinates` together (`oneOf` → -2130313215). Use automatic for associative stamps; manual when there is no clean wall loop.
  - **Zones as a tightness check of the wall model:** seed automatic zones from the room-text positions of the source plan; `-2130313215` means "no closed wall loop around the seed point" — every failure points at exactly one room with missing/leaky walls (live: 47 of 53 zones immediately; the 6 failures were precisely the unfinished rooms). The error pattern is a TEST RESULT, not a nuisance.

### Recreating a single zone (releases without `UpdateZones.zones`, observed AC28)
- The overlap guard refuses `CreateZones` while the old zone still exists: back up, delete, then create.
- The new zone inherits the Zone tool defaults **including custom properties** (e.g. location,
  tenant, file number) — wrong values with no warning. Before deleting, save the zone stamp
  parameters (`GetGDLParametersOfElements`), the classification and all custom property values;
  write them back after `CreateZones` and read them back.
- Since Tapir 2.0.0 prefer `UpdateZones {zones:[...]}` (see SKILL.md golden rules).

### CreateLabels — array key `labelsData`
- Required: **either** `begCoordinate` {x,y} **or** `parentElementId` {guid}
- Optional: `text` (string content), `floorInd` (number)

### CreateWindows / CreateDoors — array keys `windowsData` / `doorsData`
- Required: `ownerWallId` {guid}, `centerOffset` (number, from wall start)
- Optional: `sillHeight`, `width`, `height`, `reflected`/`refSide`/`oSide` (bool), `favoriteName` (string; from `GetFavoritesByType`)
- **Doors and windows are building components, not wall interruptions.** That a permit or as-built plan draws no door/window symbols is a drawing convention — **not a reason to use `CreateOpenings`**. Always place `CreateDoors`/`CreateWindows`; `CreateOpenings` remains a last-resort fallback for irrecoverably broken door/window defaults (see rebuild-session-host-defaults-and-fallbacks.md).

### CreateOpenings — array key `openingsData`
- Required per item: `ownerElementId` {guid} (any host: wall, slab, roof, shell), `basePoint` {x,y,z}
- Optional: `width`, `height`
- WARNING — **One item per call.** A single call with 7 items returned `elements: []` with no error and created nothing; the identical items created one-per-call all succeeded (live 2026-08-20, AC28, current main build).
- **Slab openings — anchor semantics (live-measured):** `basePoint.x` is the **centre** in x, but `basePoint.y` is the **upper edge**; `height` extends in **-y** from there. `width` is the x extent. `basePoint.z` is ignored (the opening cuts the host through its full thickness). Verified: `basePoint (24.445, 14.59)`, `width 3.55`, `height 1.775` → `Get2DBoundingBoxes` x 22.670-26.220, y 12.815-14.590.
- `Get3DBoundingBoxes` for an Opening reports a **degenerate z** (zMin = zMax = the home story level) regardless of the z sent — use the 2D bbox for verification, and verify the cut itself visually or via the host's plan geometry.
- **Use case beyond doors/windows:** slab voids that must be semantically visible downstream — a polygon hole in the slab is NOT an IfcOpening (see bim-element-modeling-rules.md). For plain geometric voids, `ModifySlabs` + `holes` is the lighter first path (WORKS under normal conditions — see ModifySlabs below); use `CreateOpenings` when the void must export as IfcOpening.

## Modify commands

### ModifyWalls — array key `wallsWithDetails`  (NOT `wallsData`)
- Required per item: `elementId` {guid}
- Optional: `begCoordinate`, `endCoordinate`, `height`, `thickness`, `bottomOffset`, `offset`, `structureType` (enum), `buildingMaterialId`/`compositeId`/`profileId`, `arcAngle` (number, radians — since PR #435)
- **`arcAngle` on `ModifyWalls` curves an existing straight wall** (or re-curves a curved one; only since release 1.5.4, on 1.5.3 → `4002`). Verified live: a straight wall set to `arcAngle:0.8` → `GetDetailsOfElements` `details.arcAngle` went `0 → 0.8`. Set `arcAngle:0` to straighten.

### ModifyDoors / ModifyWindows — array keys `doorsWithDetails` / `windowsWithDetails`
- Required per item: `elementId` {guid}
- Sets `width`/`height`/`sillHeight`/`centerOffset`/`reflected`/`refSide`/`oSide`.
- **Send the full intended payload** — omitted size fields can reset (e.g. width snaps back to default). Read back with `GetDetailsOfElements` to confirm.

### ModifySlabs — array key `slabsWithDetails`
- Accepts `elementId`, `zCoordinate`, `thickness`, `structureType`, `buildingMaterialId`, `compositeId`, **`polygonOutline`**, `polygonArcs`, **`holes`**.
- **Geometry changes WORK under normal conditions** (CORRECTION of an earlier revision of this file): `holes` verified live 2026-08-28 (real project: test slab + a 35-point storey slab with 6 holes, three times) and 2026-08-30 (scratch, merged-main build: `holes` AND `polygonOutline` applied + read back). The item error `-2130312912 "Failed to modify slab geometry."` measured on 2026-08-20 is a **conditional** case (condition unresolved; candidates: hidden layer, renovation status, solid-element operations/trims, linked elements) — therefore ALWAYS read back, never trust `success` alone.
- WARNING — **A geometry modify replaces the WHOLE polygon memo:** sending `polygonOutline` WITHOUT `holes` DELETES the existing holes (live 2026-08-30: outline changed, hole gone). Always send outline and holes together.
- WARNING — **A hole outside the slab outline is silently dropped** — `success:true`, hole missing in the readback (live 2026-08-30).
- **`Holes2D` schema:** the effective shape is `"holes": [{"polygonCoordinates": [{"x":...,"y":...}, ...]}]` — **since release 1.5.9 `polygonOutline` is accepted as an equal name** (#608). The readback always names the field `holes[].polygonOutline`. WARNING — version gate for mis-shaped holes: **on <= 1.5.8 four plausible variants are accepted and silently ignored**; **since 1.5.9** they return a named per-item error (`"Invalid hole at index N: ..."`, live-verified on the release binary). Applies to CreateSlabs/ModifySlabs/CreateRoofs/ModifyRoofs/CreateZones (manual).
- Name asymmetry with `CreateSlabs` (`polygonCoordinates` on create, `polygonOutline` on modify/readback): the wrong name yields `4002 additionalProperties` — do not misread as "the field does not exist".

## Stairs

### CreateStairs — array key `stairsData`  (verified live)
- Required: `baseLinePoints` [{x,y}], `zCoordinate`
- WARNING — **multi-segment L/U baselines (3+ points): version-dependent!** On releases <= 1.5.3 they ALWAYS fail with `-2130313215 "Failed to create new Stair"` (bug #444: the command filled the baseline's `edgeData/vertexData` by hand and thereby forced step segments onto every edge). **Fixed since release 1.5.4 (#445):** L- and U-baselines now create stairs, **provided the geometry is solvable** — the solver rejects e.g. U-runs whose parallel legs are so close that the flights/landings overlap (measured: a leg spacing of 1.4 m fails even with flightWidth 0.6; a spacing of 3.0 m with flightWidth 1.2 works). A solver failure still comes back as `-2130313215` in the **item** (`succeeded:true` at call level!) → always check items for `elementId` + cross-check the stair count. A curved baseline via `polygonArcs` is still rejected (schema). On unfixed builds: only straight 2-point stairs, otherwise use a 2D substitute.
- Optional: `totalHeight`, `flightWidth`, `stepNum` (int >=1), `riserHeight`, `treadDepth`
- WARNING — **HARD LIMIT (all releases <= 1.5.8, issue #425): `stepNum`, `treadDepth` and `riserHeight` are accepted but IGNORED** — the run length is auto-computed regardless of the sent values AND regardless of the baseline length. A straight source run **shorter** than the auto length cannot be matched — it overshoots. A community experiment documented in #425 (rules pinning via `API_StairRulesData`, following the maintainer's recipe) found that **`treadDepth` pinning works precisely** (run = N × treadDepth) while **`riserHeight` pinning does not take effect** (three iterations, including releasing the pitch rule and a +/-0.1% tolerance band) → joint run-length control remains an open issue; see #425 for status.
- **Pre-check BEFORE placing a straight stair:** estimate the expected run length — `runLength ~ (ceil(totalHeight / 0.17) - 1) * 0.26` (e.g. totalHeight 3.25 → ~19 steps → ~4.65 m). Compare against the run length available in the source plan: **if it does not fit, choose an L/U baseline (only on release >= 1.5.4, see above) or a 2D substitute right away** — do NOT place first. After placing, check the footprint via `Get3DBoundingBoxes` against the target space (the bbox is footprint-only, zMax=0 — verify the 3D height separately).
- **`ModifyStairs` since Tapir 2.0.0** (verified AC26 + AC28: `totalHeight` 2.8 → 3.0 reads back, risers re-laid out). Top-level key `stairsWithDetails`, fields directly on each item (no `details` wrapper): `flightWidth`, `totalHeight`, `stepNum`, `riserHeight`, `treadDepth`, the locks, finish/tread flags, walking line, rules. Before 2.0.0: no ModifyStairs — delete and recreate.
- `Get3DBoundingBoxes` for a stair returns only the footprint (zMax=0) — 3D height not verifiable that way.

## Dimensions (all associative, element-bound)

- `CreateAssociativeDimensions` — array key `dimensionsData`; each: `referencePoint` {x,y}, `direction` {x,y} (any non-zero vector — not limited to horizontal/vertical), `witnessPoints` [>=2; each `elementId` + optional `line`/`inIndex`/`special`/`nodeType`/`nodeStatus`/`nodeId`], optional `floorIndex`. Required: `referencePoint`, `direction`, `witnessPoints`.
- `CreateAssociativeDimensionsOnSection` — linear dimensions on a section view via wall/slab/beam/column/opening presets.
- `CreateWallThicknessDimensions` — associative wall-thickness dimensions for the given walls.
- `GetDimensionData` — read witness-point data from existing chains. **Field names (live-verified):** the segment value is `dimensionValue` (NOT `measuredValue`); each witness also carries `coordinate`, `coordinate3D`, `dimensionPosition`, `witnessForm`, `witnessVal`, `baseElementId`. The FIRST witness has `dimensionValue: 0` — segment values start at the second.
- WARNING — **API-created witnesses are `witnessForm: "Fix"`** — height/opening dimensions that need associative points are not reachable through the API (known gap).
- **Witness-point conventions (verified):** a witness point = `{elementId, line, special, inIndex}`. Wall outer edge: `line=false, special=1, inIndex=1`. Window edges: `inIndex=2` (near) / `3` (far). Column outer corner: `inIndex=3`. **One dimension with N witness points = a chain with N-1 segments** (use this to build dimension chains). Door witness points behave differently from window ones — verify per case.
- **Full `inIndex` corner mapping (`line:false, special:1`; live-measured 2026-08-20, AC28, current main build):** **Wall (4 corners):** `1` = begin corner on the REFERENCE-line face, `2` = end corner on the reference-line face, `3` = end corner on the FAR face, `4` = begin corner on the far face — along the axis use `1`/`2`, across it `1`/`4`. **Window:** `1` = near-side left edge, `2` = far-side left edge, `3` = **centre**, `4` = right edge. **Door:** `1` = low edge (near face), `2` = **centre**, `3` = low edge (far face), `4` = high edge. Practical rule for chains on opening edges: **low/left edge = `inIndex 1`, high/right edge = `inIndex 4`** for both doors and windows; only the centre index differs (`3` window / `2` door). Cheapest way to establish any element class's witness semantics on a new build: create one dimension with `inIndex` 1..4 on the SAME element, read `GetDimensionData.witnessPoints[].coordinate`, delete the probe dimension.
- **`referencePoint` = where the dimension LINE sits — derive it from the source, not arbitrarily.** Measure the source's dimension-line offsets (in a calibrated raster they are typically stacked at ~1.5 / 2.0 / 2.45 m outside the building: subdivision innermost, overall outermost) and place each chain there, or the chains will be at the wrong distance even when the values are correct.
- **Slabs cannot be dimension witnesses.** `CreateAssociativeDimensions` with a Slab `elementId` does not anchor on the slab edge — the witness collapses to a degenerate point (verified live: a slab witness produced a garbage chain value roughly equal to the absolute coordinate, i.e. anchored near the origin; other runs saw zero-length points). Consequence: an overall dimension to a slab edge that has **no wall or column on it** (e.g. a terrace slab's outer edge) is **not associatively measurable** — the nearest real element only yields the shorter value. Report this rather than faking it with a carrier element; delete such probe dimensions immediately.
- **Replicate the source's CHAIN STRUCTURE, not just its values.** Which edge each witness anchors (clear/light measure between finished faces vs. axis measure), which subdivisions the chain carries, its stacking tier, and its offset from the building are part of the task. Typical live failures: axis dimensions created where the source chains clear opening widths with the wall thicknesses between them; a chain measured to a wall AXIS instead of its outer face; separately created wall-thickness dimensions landing in the same tier as the main chain and visually merging with it; whole source subdivisions missing entirely. **If the anchors do not match the source, the chain is wrong — even when a number happens to look plausible. Numeric equality is not proof.**
- **Measure EVERY element class from the calibrated file** before placing — columns (centres + size), door/window centre-offsets + widths, and dimension-line offsets. Re-using remembered/assumed coordinates for one class while measuring the others is a recurring source of "X sits in the wrong place" (typical failure: columns and door offsets left on old assumed values after walls/rooms had already been re-measured).
- **Read the opening LAYOUT of each facade from the source — never carry over another project's opening chain.** A reused chain can be inverted: e.g. a wall modelled from an assumed `1|1|1.75|2.5|1.75|1|1` chain (two doors flanking a central wall) where the source actually has a single central 2-leaf terrace door with windows on either side — door and wall swapped. Verify against the source DIMENSION TEXT and the symbols (a door has a swing arc; a window does not), not against your own model read back through `GetDimensionData`.
- **Opening detection caveat:** a "dark-fraction < threshold" scan over the wall-thickness band false-positives on solid wall (thin inner edge line) and can invent extra openings; confirm each opening visually (frame symbol + swing arc) before trusting it.
- **Limitation:** only **linear** associative dimensions (plus wall-thickness and section variants). There is **no** create command for radial, angular, or level/elevation dimensions.
- WARNING — **ghost GUID with an active section/elevation window (issue #510, releases <= 1.5.7):** `CreateWallThicknessDimensions`/`CreateAssociativeDimensions` can return a GUID **without any element being created** (the GUID exists in no database) when a section/elevation window is active. Before dimension batches, make sure a **floor-plan window is active**, and confirm every created dimension via read-back. **Fixed since release 1.5.8 (#512):** a clean per-item error is returned instead. For real section dimensioning, `GetSectionElements` (#535, also 1.5.8) now provides the section witness anchors.
- **`CreateAssociativeDimensionsOnSection`: reachable since release 1.5.8** — `GetSectionElements` (#535) provides the required `API_SectElemID` GUIDs including owner IDs (on releases <= 1.5.7 no command handed out such GUIDs, #509). Workflow: section DB → `GetSectionElements` → sectionElementId as witness. Probe the schema before productive use.

## Stories (SetStories / GetStories)

- `GetStories` → `firstStory`, `lastStory`, `actStory`, `skipNullFloor`, and `stories[]` (each `index`, `floorId`, `dispOnSections`, `level`, `name`, **`height`**). `height` is the floor-to-floor height = level difference to the **next story up** (added in PR #434). The **topmost story has no `height`** (no story above it).
- `SetStories` — send the FULL desired `stories[]` (StorySettings: `dispOnSections`, `level`, `name`, plus optional `index` **only since PR #571**, see below; without `index`, matching is purely positional, bottom-up). It diffs against the current structure: more entries → inserts story at top; fewer → deletes from top; otherwise applies per-story level / dispOnSections / name / height changes. **Create, delete, and level/height change all work** (verified live on a project with a basement story).
- **Story numbering convention (verify EVERY time): the storey at reference level +/-0.00 (ground floor) gets index 0, basements negative (-1, -2, ...), upper floors positive (+1, +2, ...).** This is the standard convention in most European offices — treat it as the default unless the project dictates otherwise.
  - **Releases <= 1.5.8:** negative story indices CANNOT be created when the basement stories do not exist yet — `SetStories` creates new stories exclusively via `APIStory_InsAbove` at the top (issue #570). A list that includes basement entries makes the deepest basement story index 0 and pushes the ground floor up (verified live: levels -5.95/-3.10/0 produced indices 0/1/2). Workaround: if the basements already exist, only set levels/names positionally; if they are missing, ask the user to create the structure once in the Story Settings dialog ("insert below"). Do NOT silently continue with shifted numbering.
  - **FIXED since release 1.5.9 (#571):** `StorySettings` gains an optional `index`. Providing it on any story pins the numbering of the WHOLE list (story at position i becomes firstIndex+i), so basements can be created directly: `[{index:-2,level:-5.95,...},{index:-1,level:-3.10,...},{index:0,level:0,...}]` → firstStory -2, ground floor = index 0. Live-verified 8/8 (combined reshape, growing down by 2 in one call, shrinking from the bottom; `APIStory_InsBelow` lowers firstStory without renumbering). Non-consecutive indices → clean error `-2130313112 "The given story indices are not consecutive."`. Without `index` the behaviour is unchanged (backward compatible). **Gate probe:** send `index` — on <= 1.5.8 it returns `4002 additionalProperties`.
  - **Levels in the same call — version status (issues #573/#747; fixed in 1.5.9 and completed in 1.7.0):** on release <= 1.5.8 the levels of a combined call come out WRONG (ladder partly correct but offset, or applied relative). **Since 1.7.0 (#753, verified 8/8 on AC26 and AC28) one call converges whatever story is active**: `SetStories` activates the lowest changed story itself and restores the previously active story afterwards. On 1.5.9/1.6.0 one call converges **only while the active story is at or below the lowest story whose level changes** (isolated live on 1.6.0, AC28, 2026-10-02, two-story matrix, active story switched via navigator and confirmed via `GetStories.actStory`: with S0 active every change converged; with S1 active, changing S0 failed with the named error `-2130313215 "Failed to set the level of story 0: requested -1.0000, got 0.0000."` and the ACTIVE story moved instead, keeping the requested distance). AC26 (1.6.0) passes everything, but there the active story cannot be switched at all, so the failing case is never reached. This explains the earlier "#574 ineffective on AC28" reports.
    - **Recipe for 1.5.9/1.6.0 only** (not needed since 1.7.0): before a level change, activate the lowest story whose level changes (`ChangeWindow {navigatorItemId}` with its `StoryItem` from `GetNavigatorItemTree {navigatorMapId:"ProjectMap"}`, AC27+), confirm `GetStories.actStory`, then send the FULL list in one call and verify via `GetStories`. If the story cannot be activated, fall back to the two-pass workaround: create the structure with `index` first, then set the levels in a second pass — the full list per call, one target level per call, top-down.
  - **Always: after every `SetStories`, verify via `GetStories` that the storey at level +/-0.00 actually has index 0** — if not, fix it before doing anything else.
- **Storey height (floor-to-floor) is the level difference to the NEXT story up — it is a DERIVED, read-only value, not a settable per-story field.** `GetStories` reports it as `stories[].height` (PR #434), but `SetStories` has **no working settable height**: `SetStories({stories:[{index:0,height:H}]})` returns success yet does not establish a story height. To set the ground-floor storey height to e.g. 3.25, you still set it implicitly by placing the **next story's level**: `SetStories({stories:[{index:0,level:0,name:"Ground floor"},{index:1,level:3.25,name:"Upper floor"}]})` → verify via `GetStories` that story 0 now reports `height:3.25` (and story 1 sits at `level:3.25`). (A wall `height=3.25` alone makes the walls tall but leaves the storey height undefined.)
- **Standard recipe for the story grid:** send ALL desired stories in **ONE** `SetStories` call (including names), then a mandatory `GetStories` read-back. Verified live: 6 stories in one call, reliable (AC26, release 1.5.3 — the older "SetStories unreliable" note was the negative-index bug, fixed with #423). With a broken/uncertain grid: stack walls via absolute `CreateWalls.zCoordinate` (grid-independent) — or since release 1.5.4 use `CreateWalls.floorIndex`.
- Historical note: in releases before 1.5.3, level-change and delete failed with `-2130313112` on projects with a basement (negative story index) — fixed via the story-index correction (PR #423). If you hit that error, the running add-on predates the fix.
- **Stacking by elevation:** set a wall's absolute base with **`CreateWalls.zCoordinate`** (verified reliable: zCoordinate 7.0 → wall zMin 7.0). Do **NOT** use `ModifyWalls{bottomOffset:0}` afterwards to "stack" — it snaps the wall to the base of its home story and can dump all upper-floor walls onto z equal to the home story. Put height in `CreateWalls.height` and elevation in `zCoordinate` at creation time. (The SetStories level glitch on repeated calls was the negative-index bug fixed in PR #423; re-test on a current build.)

## Detail and Worksheet markers (verified 2026-10-20, Tapir 1.7.2, AC28)

Tested on a Detail marker placed by hand in a section. Worksheet markers share the schema
(`DetailWorksheetDetails`) but were not tested.

| Action | Command | Result |
|---|---|---|
| list | `GetElementsByType {elementType:"Detail"}` (`"Worksheet"`) | markers of the **active** view only; others via `databases` (see Common gotchas) |
| read | `GetDetailsOfElements` | `basePoint`, `angle`, `markerId`, `detailName`, `detailIdStr`, `isHorizontalMarker`, `isWindowOpened`, `clipPolygon`, `linkData.referredPMViewPoint` |
| move / rotate | `MoveElements`, `RotateElements` | marker and clip polygon move together. `rotation.beginPoint`/`endPoint` are **absolute** coordinates, not directions from the origin |
| layer | `SetDetailsOfElements {details:{layerIndex}}` | works |
| delete | `DeleteElements` | works; Archicad deletes the marker's Detail viewpoint with it (Project Map loses that Detail) |
| place | - | **`CreateDetailMarkers` / `CreateWorksheetMarkers` since 2.0.0** (verified AC26 + AC28, also inside a section window; creates the viewpoint). `CreateDetails`/`CreateWorksheets` still create independent viewpoint databases without a marker |
| rename / renumber / reshape | - | **not settable.** WARNING: `SetDetailsOfElements` with `typeSpecificDetails.detailName` or `.detailIdStr` returns `success:true` and changes nothing — read back |

Requested upstream as #1377 (place markers; settable name, ID, clip polygon, marker settings;
fail instead of silent success). Until then: place and edit Detail/Worksheet markers by hand.

## Element fields (Get/SetElementFields, since 2.0.1) — verified live on AC30 GER, 2026-11-29

Generic access to every field of an element's API struct by path (`thickness`, `refInd`,
`shellBase.edgeTrim.sideAngle`, `note.noteFont`). Use when no Tapir command has a key for a
setting; `ac_lookup.py fields <type> [path-regex]` tells which fields those are (checklist
https://archicad-api.com/field-coverage/, JSON `api-coverage/field-coverage.json` in the Tapir
repo, regenerated on every push to main; static estimate from the code).

- `GetElementFieldDefinitions {elementType}` → `structName`, `fields[] {path, type, kind, size,
  readOnly, ?variant}`. Generated from the **Archicad 29 and 30 DevKit headers; other Archicad
  versions answer "not available"** (Tapir docs). So on AC25–AC28 the whole family is unusable —
  fall back to the typed commands, GDL parameters or the UI.
- `GetElementFields {elements, ?fields}` → `elementFields[] {elementType, structName, fields,
  ?missingFields, ?inactiveFields}` (or ErrorItem). `inactiveFields` = union members that are not
  the active variant (e.g. `u.planeRoof.*` on a polyroof).
- `SetElementFields {elementsWithFields[] {elementId, fields:{path: value}}, ?dryRun}` →
  `executionResults`. One undoable `ACAPI_Element_Change` with a mask of exactly the given
  fields; **each value is read back and a value Archicad did not keep is reported as a failure
  naming the field and the kept value** — the opposite of the "accepted and silently ignored"
  class, if it holds. Still counter-read one element.
- Tool defaults: `Get/SetFieldsOfElementDefaults {elementTypes/fieldsOfElementDefaults}` — same
  paths; restore the old default afterwards (Tapir's own example does).
- Before probing, check the Archicad version (`API.GetProductInfo`): on AC25–AC28 a probe only
  confirms "not available" and proves nothing about the commands.
- **Live results (Tapir 2.0.1, Archicad 30.0.0 GER R1 3001, INT template, throwaway wall):**
  - `GetElementFieldDefinitions`: Wall → `API_WallType`, 65 fields (4 `readOnly`); Roof →
    `API_RoofType`, 108 fields (`shellBase.*`, `roofClass` readOnly). `GetElementFields` without
    `fields` returns all 65; optional values come as `{hasValue, value}` (`cutFillPen`, `refMat`).
  - `dryRun:true` → `executionResults[] {success:true, wouldChange:{oldValue:{…}, newValue:{…}}}`,
    model unchanged (read back).
  - **Partial apply:** `SetElementFields {thickness:0.35, height:2.2}` on a **composite** wall →
    `success:false`, error `-2130312311` "Archicad did not keep every value: thickness is 0.3. The
    other given fields were changed." — `height` **was** changed (2.2, confirmed by
    `GetDetailsOfElements` and `Get3DBoundingBoxes`). So `success:false` does NOT mean "nothing
    changed": always read back every field, or set one field per call when atomicity matters.
    Thickness of a composite wall comes from the composite; switch `modelElemStructureType`
    (or use the typed commands) first — not tested.
  - `refInd:3` (surface index) → not kept (stays 1), same error. `thickness:-1` → not kept,
    same error, model intact. The read-back guard works: the "accepted and silently ignored"
    class is reported here, not hidden.
  - `hasWindow:true` (derived flag, `readOnly:false` in the definitions) → `success:true`; not
    read back — treat derived flags as not writable until proven.
  - `GetFieldsOfElementDefaults {elementTypes:["Wall"], fields:["thickness"]}` →
    `fieldsOfElementDefaults[] {elementType, structName, fields}`. `SetFieldsOfElementDefaults`
    not tested.
  - The wall created by `CreateWalls` with `thickness:0.3` got the tool default
    `structureType:"Composite"` (thickness came out 0.3 because the composite is 0.3).


## New since release 1.5.4 (#436/#437)

These fields exist since release 1.5.4; older releases return `4002`. **Verified live (AC28):** `floorIndex=1` + `zCoordinate=0.25` → wall zMin exactly story level + offset (3.5); `floorPlanPolygons` returns the closed cut contour top-level in the details item; `GetStories.height` = level difference to the next story up (topmost has none).

- **`SetDetailsOfElements` → `drawIndex`** (#436): repositions display order via `ACAPI_Grouping_Tool` (direct `drawIndex` set is a Graphisoft bug and silently ignored). Known limits: Door/Window/Skylight min level 7 (host-based stepping for 8–14); generic `Opening` immovable; multiple openings in the same host in one batch end at the same level.
- **`GetDetailsOfElements` → `floorPlanPolygons`** (#437): optional per-element output — the cut-fill contour polygons as drawn in the floor plan, works for elements on any story (`allStories`) without switching the active view. Useful for outline extraction / overlay proofs.
- **`ChangeWindow` → `storyIndex`** (#437): documented to switch the active story by index with `windowType:'FloorPlan'`, but a silent no-op on every release up to 1.6.0. **Works since 1.7.0** (#752, see the 1.7.0 section). `ChangeWindow {navigatorItemId}` is AC27+ only; AC25/AC26 reject it.

## Field notes Tapir 2.2.0 on AC26 (heat-load tool, large survey-based project, read-only, 2026-12-13)

- **Commands that do NOT exist in 2.2.0:** `GetTypesOfElements`, `GetDetailsOfClassificationItems`.
  Element types: call `GetElementsByType` per type and match the GUIDs. Classification item names
  and ids: official command `API.GetAllClassificationsInSystem` (not a Tapir command, no
  `ExecuteAddOnCommand` envelope), walk the tree recursively through `children`.
- **`GetClassificationsOfElements`:** `classificationSystemIds` is a list of objects
  `[{"classificationSystemId":{"guid":…}}]`; a list of bare GUIDs fails (re-confirmed).
- **Terrain = Meshes** classified "Geländegeometrie" (system "Archicad Klassifizierung 26").
  `GetDetailsOfElements` on a Mesh returns `polygonCoordinates` (outline with z), `sublines`
  (contour/ridge lines, very dense: 50 000–80 000 points per mesh) and `level`.
  **Project elevation of a point = story elevation (`floorIndex` → `GetStories`) + `level` + point z.**
  Example: terrain on story "Meerespiegel" (−91.51 m), point z 81.5–91 m → terrain at −10 … −0.5 m.
- Terrain is a reference, not part of the building, and often sits on **hidden layers**: list it
  with `GetElementsByType` **without** a visibility filter (`IsVisibleByLayer` would drop it).
- Timing: `GetDetailsOfElements` for all 33 terrain meshes ≈ 10 s. A pure-Python Delaunay
  triangulation over all points took > 6 min — triangulate only the nearest points around each
  query point.
- **`HighlightElements` with an empty `elements` list** clears the highlight (ClearElementHighlight
  + redraw) and thereby also ends the 3D wireframe display switched on via `wireframe3D`.

## Releases 3.1.0 (2026-12-21) and 3.2.0 (2026-12-28), 9 new commands, 846 → 855

No command and no input key was dropped (schema diff 3.0.0 → 3.2.0). Installed 2026-12-29 on AC26, AC28,
AC30 GER and AC30 INT (SHA-256 = release digest).

- **New in 3.1.0:** `GetRenovationStatusOfElements {elements}`, `SetRenovationStatusOfElements
  {elementsWithRenovationStatus:[{elementId, renovationStatus}], dryRun?}`.
- **New in 3.2.0:** `Get3DModelBodiesOfElements {elements?, includeSurfaces?}`; `CreateWallEnds
  {wallEndsData:[{ownerWallId, end: Beginning|End, libraryPartName?, parameters?, id?}]}` (straight walls
  only, one per end; a wall end is a Window element); `SetProfileValuesOfElements` (one wall/beam/column);
  `Get/SetStairSymbolParametersOfDefaults` (tool defaults only, placed stairs do not change);
  `MoveClassificationItems` (rewrites the whole system by import, items keep their guid);
  `ShowQuickPick {items:[{id, label, detail?}], multiSelect?, allowCustomText?}` (waits for the user —
  never call it unattended).
- **New keys:** `dryRun` on `Recreate{Windows,Doors,Skylights,Zones,Stairs,Railings,CurtainWalls,AngleDimensions}`
  (41 commands have it now); `SetGDLParametersOfElements readBack`; `SaveCurrentWindowAsImage
  width/height/resolution`; `ScaleElements factorZ/centerZ` (morphs); `GetDetailsOfElements filters`;
  `GetViewOptions includeGDLOptions`; `GetCameras cameraSets`; `DeleteNavigatorItems deleteSubsetContents`
  (AC29+); `ModifyMEPPreferenceTables referenceIdsToAdd`; `SetElementNotificationClient clientId`.
- **The 3.1.0 notes say `SetDetailsOfElements` "now requires typeSpecificDetails.visible"** — this concerns only
  the new stair sub-element variant. A plain `{layerIndex}` change still works (measured AC26 + AC28).
- **Fixes that lift older warnings (release notes, not measured unless listed below):** `ReindexLayers`/
  `ReindexAttributes` move the conditions of graphic override rules along (3.1.0) and handle attributes used in
  window/door parameters (3.1.0); `GetSectionsAndElevationsDetails` returns the `databaseId` (3.1.0);
  `SetLibraries` takes the answer of `GetLibraries` as it is (3.1.0); `CreateObjects`/`CreateLamps` hit story and
  height also with a section window active (3.1.0); `CreateSurfaces` with `overwriteExisting` replaces the
  texture picture (3.2.0, #4463); `UpdateDrawings` reports per drawing and fails for one that stays outdated (3.2.0);
  graphic override rule/combination commands work on AC25/AC26 (3.2.0); `GetLayoutSettings` gives the layout
  name without its number on AC28+ (3.2.0); `GetCutPolygonsOfElements`, `GetSurfaceQuantitiesOfElements` and
  `ModifyLabels` with `midCoordinate` alone no longer close Archicad (3.2.0).

### Live checks 3.2.0 (2026-12-29, blank templates)

| | AC26 7004 GER | AC28 7006 GER | AC30 4000 GER | AC30 4000 INT |
|---|---|---|---|---|
| `GetAddOnVersion` / loaded module = installed `.apx` | ✓ | ✓ | ✓ | ✓ |
| all 9 new commands registered | ✓ | ✓ | ✓ | ✓ |
| `SetRenovationStatusOfElements`: `dryRun` changes nothing, real call reads back `Demolished` | ✓ | ✓ | ✓ | ✓ |
| `CreateWallEnds` creates; deleting the wall deletes it (`deletedDependentElements`) | created | ✓ | ✓ | ✓ |
| Morph axes: box 4×1×1, `xAxis` +Y → y 900…904, x 899…900 | ✓ | ✓ | not run | not run |
| `Get3DModelBodiesOfElements` after `ChangeWindow` to 3D: `present`, morph 6 faces | ✓ | ✓ | not run | not run |
| `CreateSurfaces` overwrite: new `texture.name`, `mirrorX` true → false | ✓ | ✓ | not run | not run |

- The surface check reads back names and switches only. `texture.name` was already right before the fix while
  the old picture stayed, so confirm the picture itself in a 3D image.
- `SaveCurrentWindowAsImage {width:1600, height:900}` of the 3D window: exact on AC28; AC26 wrote
  1599 × 900 and answered an **error although the file was saved** — check the file, do not just retry.

## Release 3.0.0 (2026-12-14, 4 new commands, 842 → 846)

Major version for the Tapir Palette rework and progress/cancel support; no command was removed and
no input key was dropped (schema diff 2.2.0 → 3.0.0). Installed 2026-12-14 on AC26, AC28, AC30 GER
and AC30 INT (SHA-256 = release digest); live checks: see "Live checks 3.0.0" below.

- **New commands:** `GetAppCommands {text?}` → `appCommands[] {appCommandId, text, category,
  isEnabled, isChecked, opensDialog}`; `ExecuteAppCommand {appCommandId, text?}` (refuses disabled
  commands, dialog commands, Save/Quit/Close Project/New & Reset, Close Tab of the floor plan, and any
  command while a dialog is open; with `text` it runs only while the menu text is still exactly that);
  `ShowScriptProgress {text?, done?, total?, end?}` → `{shown, stopRequested}` (ring in the Tapir
  Palette; nothing shown while the palette is closed); `TestProgressRing` (developer).
- **`ExecuteCommands` `resultOf`** (see SKILL.md step 8); `CreateDoors`/`CreateWindows` batchable
  (floor plan only). The batchable list is the enum `BatchCommandName` (`ac_lookup.py cmd
  ExecuteCommands --full`).
- **`cancelled: true`** (`CancelledFlag`) can appear in the answer of long reads/writes
  (`GetDetailsOfElements`, `GetPropertyValuesOfElements`, `SetPropertyValuesOfElements`, …) when the
  user pressed Esc / Stop: lists are then shorter than the input.
- `GetElementTable`: for a large project call `GetAllElements` once and pass the elements in chunks
  of ~2000 (pages without elements list the whole project again).
- `GetHotlinks {sourceLocation}`; `GetGDLParametersOfLibraryParts {parameterNames}`;
  `CreateLibraryParts isSubtype`; `GetMEPSystemGroups rootRoutingElementId`; dimension `textBox.useLeaderLine`;
  `lineCategory` (Drafting/Cut/Skin Separator) on lines, polylines, arcs, circles, splines;
  `ModifyZones linkToSettings.homeStoryDifference`; railing default node/segment models; curtain-wall
  boundary/corner frames; drawing title settings via `SetDetailsOfElements`. All from the release
  notes and schemas, **not exercised live** unless listed below.
- `ac_lookup.py` before 4.7.0 read only the first part of split groups in the 3.0.0 index (170 of 846
  commands with a schema, the rest showed "(none)") — fixed; refresh with `ac_lookup.py sources --tapir 3.0.0`.

### Live checks 3.0.0 (2026-12-14, blank templates, hidden Archicad)

| | AC26 7004 GER | AC28 7006 GER | AC30 4000 GER | AC30 4000 INT |
|---|---|---|---|---|
| `GetAddOnVersion` / loaded module = installed `.apx` | 3.0.0 ✓ | 3.0.0 ✓ | 3.0.0 ✓ | 3.0.0 ✓ |
| `GetAppCommands`, `ExecuteAppCommand`, `ShowScriptProgress` available | ✓ | ✓ | ✓ | ✓ |
| `ExecuteCommands` dryRun `CreateWalls` + `CreateDoors` with `resultOf` (wall of command 0) | success, `rolledBack:true`, 0 walls/doors left | same | same | same |

- `GetAppCommands {}` lists ~1450 entries on AC30. The Undo entry's text follows the last step and the
  UI language: "Rückgängig Create PolyLine / EG" (AC26 GER), "Rückgängig Create PolyLine / Ground
  Floor" (AC28/AC30 GER, English template stories), plain "Undo" (AC30 INT when nothing to undo yet).
  Search with the language's word, or filter by `appCommandId` (`commandId` differed: 769 GER vs.
  1025 INT for the entries found — **never hard-code the id**, read it each session).
- `ExecuteAppCommand` with a stale `text` is refused: `-2130312312 "The command's menu text is '…'
  now, not '…'"`. With the current text: `{success:true}`; on AC28 the polyline count went 1 → 0
  (undo verified by count; on the other versions the count probe used a wrong type name and is not
  evidence). Element type name for polylines is `PolyLine`.

## Release 2.1.0 (2026-12-03, no new commands, 836 → 836)

Installed 2026-12-03 on AC26 (7004), AC28 (7006) and AC30 (3001), all GER: SHA-256 equals the
release digest, `GetAddOnVersion` answers 2.1.0, the loaded module is the installed `.apx`, and
`GetZoneStampOfDefaults` answers on all three. Full catalog on AC28 and AC30 (465 checks): the
three checks that crashed Archicad on 2.0.2 pass completely; every other failure also fails with
the 2.0.2 build (re-run one by one), except one:

- **`ChangeWindow` with both `navigatorItemId` and `windowType`** answers `success: false` on 2.1.0
  (#2520 meant to keep it accepted, navigator item winning). Send only one of the two.

- **Crash fix #3211 is in** (the six inline `oneOf` input schemas, see the 2.0.2 section below).
- **#3223 is not fixed in 2.1.0** (fix #3224 came after the release): the 2.0.2 schema regressions
  listed below (`SetGDLDate`, `ModifyRoofs`/`ModifyShells` trimming body, module data) remain.
- New optional keys (from the 2.1.0 schemas, not exercised live): `CreateBeams`/`ModifyBeams`
  `begCut`/`endCut` (`BeamEndCut {cutType: Horizontal|Vertical|Custom, ?customAngle}`);
  `ModifyAssociativeDimensions` `witnessPointCoordinates [{index, coordinate}]`;
  `CreateLevelDimensions` `databaseId`; `ModifySections` `mainCoordinates` (staggered section
  line); `DeleteElements` response `deletedDependentElements`; `Set/MarkerParametersOfElements`
  and `SetMarkerLibraryPartOfElements` report `refused`; `ElementProfileValue`
  `measuredOnProfileAttribute`; `StairBaseLineVertex` `symmetricalLandingOffset`;
  `Coordinate3D.z` is optional; `AssociativeWitnessPoint` gains `vertexIndex` and more.

## New since release 2.0.2 (2026-11-30, 5 new commands, 831 → 836)

Installed 2026-12-01 on AC26 (7004), AC28 (7006) and AC30 (3001), all GER: `GetAddOnVersion`
answers 2.0.2, `API.IsAddOnCommandAvailable` is true for all five new commands on all three, and
`GetZoneStampOfDefaults` answers on all three (read-only call; the other new commands were
**not** exercised live — probe before relying on them).

- **Crash risk, see the golden rule in SKILL.md** (#3202/#3210, fix #3211 after the release):
  `GetLibraryPartScripts`, `Get/SetLinkedPropertyObjectsOfElements`,
  `GetClassificationItemVisibility`, `GetHotlinkDesignOptionTables`, `CreateAnalyticalLoads` —
  a wrong item crashes Archicad instead of returning a schema error.
  Confirmed on AC26/AC28/AC30 (Windows); on AC26/AC28 the catalog checks
  `classifications_of_attributes`, `classifications_of_elements` (both) and
  `set_library_part_scripts_embedded_part` (AC28) close Archicad on 2.0.2 and pass on 2.0.1.
- **Regressions against 2.0.1 (catalog AC26/AC28 GER, 2026-12-01; the same schema refactor):**
  `SetGDLDate` accepts a bare integer, a date without seconds and a month out of range — and
  writes them (the year becomes 2030); `ModifyRoofs`/`ModifyShells` no longer refuse a trimming
  body of the other element type, an unknown one or `Editable`; module data without content is
  no longer rejected; AC26 only: `GetModelExtent` answers "Failed to get the model extent".
  Validate these inputs yourself on 2.0.2 and read the result back.
- `DuplicateAttributes {attributes:[{attributeId|attributeType+attributeIndex, newName}]}` —
  copies any creatable attribute (layers, line types, fills, composites, surfaces, layer
  combinations, zone categories, profiles, pen tables, MEP systems, operation profiles, building
  materials; not pens or fonts) under a new name; `attributeIds` per item, error per item.
- `GetZoneStampOfDefaults` / `SetZoneStampOfDefaults {libraryPart|useStampOfCategory,
  categoryAttributeId}` — the zone stamp (`stamp.index/name/guid/isMissing`) and Zone Category
  of the Zone tool defaults. **Use when `CreateZones` fails because the default stamp is missing
  from the loaded libraries** (`isMissing:true`). The change is saved with the project like a
  change in the Zone Settings dialog. Live read on AC26 office template: "Raumstempel DIN 26",
  category "Wohnen und Aufenthalt" (01 NUF); on the AC28/AC30 international templates "Zone Stamp 02".
- `ModifyRadialDimensions {radialDimensionsWithDetails:[{elementId, linePen, marker, textHeight,
  textPen, textPosition, textDirection, textContent, customText, showOrigin, onlyDimensionText,
  prefix, textBox}]}` — the keys `CreateRadialDimensions` takes and `GetDetailsOfElements` returns.
- `GetPolygonVertexIdsOfElements {elements}` — vertex IDs (and edge IDs) of each polygon point of
  slabs, zones, roofs, meshes, fills …, outline and holes in `GetDetailsOfElements` order. The
  docs date it "since 2.0.1"; it is first in the 2.0.2 release.
- `SetDetailsOfElements` **`keepPosition`** (only with `floorIndex`): the element keeps its place
  in the model when its home story changes (moved back by the level difference, openings cut into
  it keep their height). Without it, changing `floorIndex` moves the element with the story.
- `GetDetailsOfElements` **`readFromOtherDatabases`** (default false): reads an element of another
  database (drawing on a closed layout, worksheet, section, master layout) in full without
  opening a window; without it such elements return only header fields with `fromOtherDatabase:true`.
  `GetDetailsOfElements` also reads MEP routes with segments, nodes and parts.
- `CreateLabels` without `text`/`runs` and without a favorite keeps the Label tool's current content.
- `CreateSections`: staggered section lines from `mainCoordinates` (an odd number of points is
  refused); works from any window.
- `SetDetailsOfElements` writes a Drawing's update type (`manualUpdate`).
- `CreateStairs` takes a per-item `layerIndex`; Create/ModifyStairs read the walking direction
  and walking line back.
- `Get/SetProjectPreferences`: new pages Calculation Rules, Legacy, Imaging and Calculation,
  Layouts, Data Safety.
- Stricter refusals instead of false success: empty names in `Create…` attribute commands,
  `SetActiveRenovationFilter` on a non-auto-rebuild viewpoint, `RenameNavigatorItem` on a
  publisher-set root, `ModifyCurtainWalls` geometry of a slanted curtain wall; `ModifyMorphs`
  fails when Archicad keeps the old story visibility; `CreateWalls`/`CreateMorphs` keep the given
  visibility/contour/fill. Exclusive limits are enforced in the input schemas (e.g. zone letter
  size `roomLSize` 0 is refused by the schema; fill pen ranges: background −1, foreground ≥ 1).
- Marketplace scripts: "Reduce Polyline Points", "Stories to STL for 3D printing".

## New since release 2.0.1 (2026-11-23, 42 new commands, 789 → 831)

Live-verified on AC26 and AC28 (GER, 2026-11-23, untitled projects from the office templates;
probe texts deleted and counted back):

- **Multi-line texts work** (#2461, fixed by #2462): `CreateTexts` and `ModifyTexts` with a long
  first line followed by shorter ones (`"…long line\nkurz\nx"`) succeed on both versions — up to
  2.0.0 they failed with -2130312696. Each line is written as its own paragraph (#2874).
- **Text read-back changed:** `GetDetailsOfElements` returns `text` and the new `rawText` with
  `\n` between lines (no longer `\r`), the new `lines` array (the lines as Archicad breaks them)
  and `runs` whose text ends in `\n` per paragraph. Compare against `text` or `lines`.
- **`docs/commands.json` is only an index now**: the schemas moved to
  `docs/commands/<group>.json`. `scripts/ac_lookup.py` follows the index (older caches are
  expanded on first use).

From the release and the merged pull requests, **not verified live — probe before relying on
them**:

- New commands: stories (`InsertStory`, `ModifyStory`, `DeleteStory`), cameras and camera sets
  (`Create/ModifyCameras`, `Create/ModifyCameraSets`), `Create/ModifyAngleDimensions`,
  `CreateRadialDimensions`, `Create/ModifyChangeMarkers`, `Create/ModifyPictures`,
  `ModifyPolylines`, `ModifyHatches`, `ModifyLayers`, `ModifyCurtainWallPanels`, element fields
  (`Get/SetElementFields`, `GetElementFieldDefinitions`, `Get/SetFieldsOfElementDefaults`),
  `Recreate*` for doors, windows, skylights, zones, stairs, railings, curtain walls and angle
  dimensions, `MergeFile`, `Create3DDocuments`, `GetTypedPropertyValuesOfElements`,
  `GetProfileValuesOfElements`, `SetInteriorElevationsDetails`, `ChangeLayoutSubsetSettings`.
- `GetElementsInDrawOrder` leaves out items whose element cannot be read (#2492/#2744); the
  crash (#1548) was already fixed in 2.0.0.
- `CreateStairs`: `treadDepth` is read back correctly (#2601).
- `CreateLabels` keeps the favorite's text when neither `text` nor `runs` is given;
  `ModifyTexts` takes `position` as `GetDetailsOfElements` reads it, and the wrap width reads
  back as `width`.
- `ModifyDetailMarkers` boundary `penIndex` (-2130312311 on 2.0.0) was **not re-tested**.

## New since release 1.8.0 (2026-11-02, monthly minor release)

Live-verified on AC26 and AC28 (GER, 2026-11-03, untitled projects, Archicad in demo mode) with
the community test runner's checks from the 1.8.0 tag:

- **`DeleteElements` with a nonexistent guid is fixed** (#749/#751): the unknown guid gets its own
  failed result and no longer rolls back a real element listed before it. The nonexistent-guid
  trap described in the 1.6.0 section applies to releases up to 1.7.3 only.
- **`MeasureTexts` refuses a text without `fontIndex` or `fontName`** (#1551): the schema now
  requires one of them; the call fails with 4002 instead of measuring with an undefined font.
- **`GetElementAtCoordinate` reports a miss as `found:false`** (#1550). WARNING: it hits a slab only
  when `z` is **at or above the slab's top surface**, like a click from above; a `z` inside the slab
  misses. Without `z` it looks at the story level and 1 mm above it, so it misses every slab whose
  top is above that (verified: a slab with its top at +0.1 m is found with `z:0.2`, not with `z`
  omitted, 0, 0.001 or -0.1). Pass `z` = the slab's `zMax` from `Get3DBoundingBoxes`.
- **Still open in 1.8.0:**
  - `CreateStairs.treadDepth` is still ignored (#425). The fix #750 was merged after the release
    and ships with the next one.
  - WARNING — **`GetElementsInDrawOrder` crashes Archicad** on every version up to 1.8.0 (#1548:
    the draw order walk runs without `DrawOrderInit`). Do not call it. The fix #1571 is tested on
    AC26, AC28 and AC29 and waits for a maintainer.
- **New (release notes, not verified live - probe before relying on them):**
  - Property objects: `GetPropertyObjectsOfElements`, `GetDescriptorsOfElements`,
    `Get/SetLinkedPropertyObjectsOfElements`; `ModifyPropertyValueOfElements` sets one value on
    several elements, all or nothing (AC27+).
  - `GetElementsByClassification`; favorites: `GetFavoriteDetails`, `GetFavoriteFolders`;
    dimension creation commands take `favoriteName` for text size and frame.
  - Hierarchical editing: `EditHierarchicalElement`, `FinishHierarchicalEditing`,
    `GetEditModeState`; `MergeElements`, `UnmergeElements`, `GetMergedElements`;
    `RefreshElements`; `GetVisibleSkinStatus`; `GetHotlinkOwnersOfElements`.
  - Texts: `ChangeTextContent` and `rawText` of text and label content.
  - `SetGraphicOverrideRuleOrder`; `Get/SetAutoIntersect`; the Zones page of
    `Get/SetProjectPreferences`; Project Info groups (AC30).
  - `MoveNavigatorItem` reorders within a folder and no longer reports false successes;
    `DeleteNavigatorItems` reports a refused delete as a failure.
  - The full list with schemas is in `tapir-full-command-catalog.md` (641 commands, 215 more than
    1.7.3).

## New since release 1.7.3 (2026-10-26, weekly patch with 106 new commands)

Live-verified on AC26 and AC28 (GER, 2026-10-26, untitled projects, installed through Tapir's own
update) with the community test runner's checks:

- **Element ID is settable** (#906): `SetDetailsOfElements {details:{id:"W-1"}}` sets it and
  `GetDetailsOfElements` reads it back in `id`; the `Create*` commands take `id` as well.
- **`FilterElements` filters by type, layer and story** (#917): `elementTypes`, `layerIndices`,
  `floorIndices` next to the flag `filters`; within one criterion any value matches.
- **Static witness points** (#1203): a `CreateAssociativeDimensions` witness point can be
  `{"coordinate": {x, y}}` instead of an element. Such points read back with `witnessForm:"Fix"`
  and stay put when the dimensioned element moves.
- **`MeasureTexts`** (#1129) measures a text before placing it: `length` in mm on paper, or in
  model units with `inModelUnits:true` (2.5 mm "Hello Tapir": 15.9 mm on paper, 1.59 m at 1:100).
  WARNING: each text needs `fontIndex` or `fontName` although the schema marks both optional;
  `fontName` must be the name of a font as Archicad lists it (look it up with `GetFontsByName`),
  not any Windows font name.
- **`GetCurrentWindowDrawingScale`** returns the active window's scale denominator (100.0 for
  1:100) without a saved view; `SetCurrentWindowDrawingScale` sets it.
- **Stair details are readable** (#826): `GetDetailsOfElements` returns `type:"Stair"` with details.
- **Still open in 1.7.3:** the `DeleteElements` nonexistent-guid trap (#749 — the fix #751 was tested
  on its build 27dbf58 and is due to merge), `CreateStairs.treadDepth` (#425/#750).
- **New or changed (release notes, not verified live - probe before relying on them):**
  - `DeleteNavigatorItems` deletes independent worksheets and details of the Project Map (#1050);
    marker-linked ones cannot be deleted that way. Placing Detail markers: `CreateDetailMarkers` since 2.0.0 (#1377, verified).
  - `ChangeWindow` accepts a `databaseId` without `windowType` (#1385); `GetNavigatorParentItems`
    and child counts in `GetNavigatorItemTree` (#1339).
  - Layouts and drawings: master layout in `Get/SetLayoutSettings` (#825), layout position in its
    subset at `CreateLayout` (#761), `GetLayoutSubsetSettings` (#1112), drawing printable border
    (#1397), `GetDrawingContentBoxes` (#1131).
  - Zones: reduction polygons (`GetZoneReductions`), automatic zone labeling
    (`SetZoneLabelingSettings`), the reference point of automatic zones in `GetDetailsOfElements`.
  - Openings (AC29-30): `GetOpeningDetails`/`SetOpeningDetails`; reveal and `revealDepthOffset` of
    windows and doors in `GetDetailsOfElements` (#898).
  - `SolveStairBaseline` (#1214), `GetHierarchicalElementOwners` (#1211), project data store in
    add-on objects (`Get/Set/DeleteProjectData`), `GetCurrentViewImage` (3D/rendering image without
    a file), `DeleteSelectedElements`, 3D styles and 3D window settings, structure display.
  - `DeleteElements` deletes the zones of a call before the other elements (#904).
  - The full list with schemas is in `tapir-full-command-catalog.md` (426 commands). Its
    `(since x.y.z)` labels now name the first release that really contains a command: 40 of the
    commands new in 1.7.3 are registered with "1.7.2" in Tapir's own reference.

## New since release 1.7.2 (2026-10-19, weekly patch with 43 new commands)

Live-verified on AC26 and AC28 (GER, 2026-10-19, untitled projects, through the update Tapir
offered itself) with the community test runner's checks:

- **Text content and size change on AC25–AC27 again** (#886, fixes #759): on AC26 a two-word text
  is resized (`7.5`) and rewritten (`"Changed text"`) by `SetDetailsOfElements`/`ModifyTexts`, and
  reads back. The "delete and recreate" workaround below is only needed on 1.7.0/1.7.1.
- **`MoveElements` and `RotateElements` report elements they cannot edit** (#861): a wall on a
  locked layer gets `success:false` per element and stays where it is. Before 1.7.2 the call
  reported success and did nothing. (`SetDetailsOfElements` on a hidden layer was not re-tested.)
- **New commands, verified:**
  - `GetQuantitiesOfElements {elements}` → `quantitiesOfElements[].{type, quantities, composites[]}`;
    one composite item per skin (one for Basic). A 5 x 2.5 x 0.3 m Basic wall reads
    `composites[0].volume` = 3.75 exactly. Types: Wall, Column, Beam, Slab, Roof, Shell, Morph,
    Zone and their segments.
  - `Get3DGeometryOfElements {elements}` → `geometries3D[].bodies[]` with world-coordinate
    `vertices` and planar faces; works for a curtain wall (subelements included).
  - `CreateCurtainWalls {curtainWallsData:[{coordinates:[two or more points], height}]}` creates a
    curtain wall with the tool's default pattern; `primaryPattern`/`secondaryPattern`/`cells` set
    the grid.
  - `CreateLevelDimensions {levelDimensionsData:[{position, level}]}`; with `parentElementId` the
    dimension is associative to a slab, mesh, roof ...
  - `CreateGridElements {gridElements:[{begCoordinate, endCoordinate}]}` and `GetGridElements`
    (AC26+).
- **Unchanged (fixes not yet merged):** `DeleteElements` nonexistent-guid trap (#749; #751 waits
  for a maintainer), `CreateStairs.treadDepth` (#425; #750 waits for a maintainer). Both still fail
  the runner's checks on 1.7.2.
- **New or changed (release notes, not verified live - probe before relying on them):**
  - `CreateZones` activates the story of an automatic zone itself (#854) - no `ChangeWindow`
    needed before an automatic zone on another story.
  - `CloneProjectMapItemToViewMap` and `CreateViewsInViewMap` now **require**
    `parentNavigatorItemId` (#776) - older calls without it are rejected.
  - `RenameNavigatorItem` fails when Archicad keeps the old name (#851); `ExportFavorites` answers
    with an ExecutionResult (#872).
  - GDL array parameters are written through the API (#558); `fontName` accepted on text and label
    styles and runs (#845); `CreateMEPRoutingElements` takes `layerIndex` (#881).
  - New: `Get/Set3DProjectionSettings`, rename/delete of design options, sets and combinations,
    `SaveCurrentWindowAsImage`, graphic override rules and combinations (+ current window's
    combination on AC30), electrical read/write and MEP fitting preference tables (AC30),
    `GetGridElementDefaults`, creation parameters for curved beams and box morphs (#878).
  - The full list of commands with their schemas is in `tapir-full-command-catalog.md`
    (regenerated from 1.7.2's own command reference, 314 commands).

## New since release 1.7.1 (2026-10-15, weekly patch)

Live-verified on AC26 and AC28 (2026-10-16, untitled projects):

- **`CreateSlabs` accepts `structureType`, `compositeId` and `buildingMaterialId`.** A composite
  slab reads back `structureType:"Composite"` with the sent `compositeId` and the composite's
  thickness; `structureType:"Basic"` + `buildingMaterialId` + `thickness` reads back exactly.
  Before 1.7.1 these fields were rejected with `4002`.
- **`CreateWalls` with `favoriteName` keeps the favorite's composite** (and reference line, top
  link, offsets per the release notes): favorites with a composite now arrive as composites. The
  older "arrives single-skin" rule applies to releases <= 1.7.0 only. Sending
  `structureType`+`compositeId` explicitly still works and stays the safe choice across versions.
- **`thickness` is now documented as Basic-only** for walls, slabs and roofs (matches the roof
  finding of 2026-10-02).
- **Unchanged (fixes not yet released):** the AC25–AC27 text-modification failure (below), the
  nonexistent-guid trap of `DeleteElements` (#749/#751), `CreateStairs.treadDepth` (#425/#750).
- **New (release notes, probe before use):** 17 additional wall fields in Get/Set/Create, IFC
  GlobalId per story in `GetStories` (AC28+), Teamwork commands for lockable object sets and
  hotlink management, `UpdateHotlinks`/`ChangeHotlinkNodes`, `Get/SetMarkerParametersOfElements`
  for window/door markers, RGB fill colours for hatches.

## New since release 1.7.0 (2026-10-04, first monthly minor release)

Live-verified on the official binaries for AC26 and AC28 (2026-10-05, untitled projects):

- **`ChangeWindow {FloorPlan, storyIndex}` activates the story** (#752; out-of-range -> `-2130313114 "storyIndex is out of range..."`). AC25/AC26 can now activate stories through Tapir for the first time.
- **`SetStories` converges with any active story** (#753): it switches to the lowest changed story internally and restores the active story (`actStory` reads the same before and after).
- **Text content on AC25-AC27 is complete** (#735): `"Hello Tapir"` reads back in full on AC26; `ModifyTexts` and `SetDetailsOfElements` content/height changes work there.
- WARNING (releases 1.7.0 and 1.7.1 only — **fixed in 1.7.2**, #886, verified on AC26 2026-10-19) — **AC25–AC27: modifying the content or size of a text with two or more characters fails** (1.7.0 and 1.7.1, AC26 verified 2026-10-16, deterministic across sessions): `SetDetailsOfElements` with `typeSpecificDetails.height` or `.text`, and `ModifyTexts` with `text` and/or `style.height`, return `-2130312713` ("Failed to change element" / "Failed to modify the Text."), element unchanged. A one-character text changes fine; angle, position, justification, layer and style-only changes work; `CreateTexts` works (full content since #735). AC28 is not affected. Likely tied to #735's UTF-16/character-offset handling for pre-28 versions (upstream #759). **Workaround on AC25–AC27: delete the text and create it anew** with the target content and size. (On 2026-10-05 this was misattributed to AC28 and to session state — the probe scripts identified the instance by port, and the ports had swapped.)
- **Batch reads are fast again** (#586 removes the floor-plan decomposition for non-construction element types): 10 walls in one `GetDetailsOfElements` 32 ms vs 10 single reads 122-213 ms on both instances (scratch project; a real-model re-measure is pending). Walls still carry `floorPlanPolygons`.
- **Unchanged (fixes not yet in a release):** `DeleteElements` still reports a nonexistent guid as deleted and rolls back a real element listed before it (#749/#751); `CreateStairs.treadDepth` still ignored (#425/#750). Both fixes were verified on a seat (2026-10-02) and await merge.
- **New (release notes, probe before use):** `SetIFCPropertiesOfElements`; survey point position and IFC map conversion X axis/scale in `Get/SetGeoLocation`; Archicad 30 builds; the Add-On's auto-update now runs the Tapir Installer.

## New since release 1.6.0 (2026-09-30)

Live-verified on the official binaries for AC26 and AC28 (2026-10-02, untitled projects):

- WARNING — **`DeleteElements` response changed (breaking, #679):** it now returns `{"executionResults":[...]}`, one result per input element in input order, instead of one top-level `success`. Success is decided by whether the element is really gone. Verified:
  - real element → `success:true`, gone; elements on a **hidden or locked layer** → `success:false` "The element was not deleted, because it is not editable.", element stays (the old silent no-op of #555 is gone for deletes; `MoveElements` not re-tested).
  - WARNING — a **guid that never existed is reported as `success:true`** in every position, and placed **after** a real element in the same call it **stops that element's deletion** (`[real, bogus]` → real stays with failed result `-2130313115`; `[bogus, real]` deletes the real one). Never pass unverified guids; always re-count with `GetElementsByType` after a delete.
- **Texts:** CreateTexts/SetDetailsOfElements work for content and size, with two traps:
  - the **size is set via `details.typeSpecificDetails.height`** (`SetDetailsOfElements {"elementsWithDetails":[{"elementId":{"guid":…},"details":{"typeSpecificDetails":{"height":7.5}}}]}`); `details.height` at the top is rejected with `4002 additionalProperties`. Verified 3.0 → 7.5 on AC26 and AC28.
  - WARNING — **on AC25–AC27 text content is truncated to the first character** on 1.6.0 (`"Hello Tapir"` reads back as `"H"`; AC26 verified). Fixed in 1.7.0 (#735) — but see the AC28 text-modification regression in the 1.7.0 section.
- **Not yet probed (release notes):** `SaveProject` works from any window (#683 — the 3D-window failure documented in the host-UI reference should be gone); `SetStories` keeps non-ASCII story names (#669); `GetStories` reports the height of the top story (#670); a crash on Slab bounds for slabs not drawn in the current window is fixed (#694); `GetDetailsOfElements.hotlinkId` is now an ElementId object (#704); object `dimensions` are in metres in CreateObjects/ModifyObjects/GetDetailsOfElements and `SetGDLParametersOfElements` sizes in the stored unit (#718–#720).
- **New commands/fields (release notes, probe before use):** `SaveProjectAsArchive`, `GetIFCExportTranslators` + named translator in `IFCFileOperation`, `DeleteEmbeddedLibraryItems` + `overwriteExisting` for `AddFilesToEmbeddedLibrary`, in-place editing of property definitions and classifications (extended `UpdatePropertyDefinitions`, new Update/Import commands), `circleBased` on CreateBeams/ModifyBeams, `sourceGuid` on navigator items, optional `name`/`nameType`/`angle`/`drawingScale`/`modelOffset` on CreateDrawings, clearing `isCutWithFrame` on drawings.
- **Unchanged on 1.6.0 (re-verified):** `CreateStairs` still ignores `treadDepth` (two calibration stairs with 0.25 and 0.32 come out identical, #425); `ChangeWindow.storyIndex` still does not switch the story (fixed in 1.7.0).

## New since release 1.5.9 (2026-09-09) — the first automated monthly release

The whole summer pile in one release. Live-verified on the official AC28 binary: `StorySettings.index` OK, hole validation OK, `fields[]` OK, `GetAutoTextKeys` OK. One-call SetStories levels depend on the active story (see Stories).

- **`SetStories.index`** (#571) + the level fix (#574 — converges only while the active story is at or below the lowest changed story; recipe in the Stories section)
- **Slab hole validation** (#608): mis-shaped holes now return a named per-item error; `polygonOutline` AND legacy `polygonCoordinates` accepted (see ModifySlabs)
- **`GetDetailsOfElements.fields[]`** (#609): deselect response parts — `fields:["type","layerIndex","details"]` suppresses `floorPlanPolygons` (the expensive part); omitting `fields` keeps the full payload. On batch-read trouble, filter first, fall back to single reads second
- **`CreateStairs.finishVisible`** (#580), **`ModifyWindows`/`ModifyDoors` `reveal`/`revealDepthOffset`** (#581)
- **`ApplyFavoritesToElements`** compares only the element-type ID (#585; fixes window favorites #577) — the stair-relocation issue (#576) remains open
- **Slab outlines/holes as curves** (#600), **`GetZoneBoundaries` batch input** (#602)
- **`SaveAsModuleFile`**, library set, roof trims, point-cloud commands (#625)
- **Text/Label full support + `GetAutoTextKeys`/`GetAutoTextName`** (#630/#631)
- **`GetAttributesByType.modificationTime`** (GSTime, seconds since 1970 UTC) + **complete `GetDimensionData` witness parameters** (#638)
- Selectable-Python fix (#595), Grasshopper catch-ups (#627/#607/#649)

## New since release 1.5.8 (2026-08-13)

Probe schemas before productive use:
- **`GetSectionElements`** (#535): list the section elements of a section database, **with owner element IDs** — closes the earlier "CreateAssociativeDimensionsOnSection unreachable" gap (#509): section witness anchors are now obtainable.
- **`CreateInteriorElevations`** (#545) — create interior elevations (previously not reachable at all, #466/#471).
- **`favoriteName` in ALL create commands** (#529) — no longer windows/doors only.
- Fixes: float indices in `SetDetailsOfElements` (#534, previously a silent fail), window/door **markers are preserved** instead of reset to the libpart default (#556, closed #551), error objects are now schema-conformant (#543 → #483), **every batch item starts from tool defaults** (#542 — no more state bleeding between items), publisher set by **name** in `GetNavigatorItemTree` (#536), polygon walls are rejected with a clear message (#547), `basePoint` places openings vertically (#544 → #533).
- Full Beam/Column/Wall/Slab coverage (#507) + effective `isSlanted` (#526) are included in 1.5.8 (see the CreateBeams gotcha).
- **Delivered in 1.5.9:** windows/doors are created from the **floor-plan database** (#559 — fixes the AC29 silent-fail class #481/#532), CreateDrawings validation (#562), GDL array write path (#558).

## New since release 1.5.6 (2026-07-31)

Probe schemas before productive use (only `CreateRoofs` is verified live, see below):
- **Keynotes** (#472, AC28+): manage the keynote tree + place keynote labels.
- **MEP commands** (#473, AC28+): create/modify/connect/query MEP elements.
- **Element grouping** (#475): `GetGroupsOfElements`, `GetElementsOfGroups`, `Get/SetSuspendGroupsMode` — also solves the "SetDetailsOfElements fails on grouped elements" problem (#465).
- **2D drawing elements** (#484): full GET/SET/Create support for pure drawing elements (lines etc.) — relevant for survey-plan linework.
  - WARNING — **`CreateLines` is the ATTRIBUTE command** (creates line types, `Line` attributes) — a geometric payload is rejected with `4002` on `#/linesData`. For 2D linework that must not become BIM geometry (stair treads and arrows, furniture outlines), use **`CreatePolylines`** (`polylinesData[].coordinates`) — creates real `PolyLine` elements; set the layer afterwards via `SetDetailsOfElements`.
  - WARNING — `CreatePolylines` rejects `floorIndex` (`4002`); the polyline lands on the **active** story (readback-observed, one consistent case) → set the story via `ChangeWindow` before creating.
- `ShowAlert` (#468, dialogs), drawing titles via Get/SetDetailsOfElements (#464), `GetSpecialFolders` (#487), `GetUserGSID` (#478).
- **`CreateRoofs` works** (#482) — details in the Roofs section below.

## New since release 1.5.4 (July 2026 wave) (#447/#448/#451/#455/#456)

**`floorIndex` now in ALL create commands (#448) — WARNING: TWO semantics (verified live):**
- **`CreateWalls`**: with `floorIndex` set, `zCoordinate` becomes a **bottomOffset RELATIVE to the story** (floorIndex=1 @ level 3.0 + z=0.25 → zMin 3.25). Original #437 semantics, unchanged.
- **All others** (Column/Slab/Object/Lamp/Beam/Stair/Roof/Morph, #448): the z coordinate stays **ABSOLUTE** — `floorIndex` only pins the home story, the offset is computed internally as `z - story level` (floorIndex=1 @ 3.0 + z=0.25 → zMin 0.25!). Same field name, different meaning — do not mix them up when stacking floors.

**Attribute family (#447):**
- **`DeleteAttributes`** — attributes (e.g. test layers) are now deletable: `{ attributes:[{attributeId:{guid}}] }`.
- Detail reads per type: `GetLayers`, `GetBuildingMaterials`, `GetComposites`, `GetFills`, `GetLines`, `GetPenTables`, `GetProfiles`, `GetSurfaces`, `GetZoneCategories`, `GetMEPSystems` — WARNING: input **`attributeIds` is MANDATORY** (verified: without it → 4002); for **listing** keep using `GetAttributesByType`, then fetch details selectively. An optional `fields` array filters the response fields.
- New creates: `CreateFills`, `CreateLines`, `CreatePenTables`, `CreateProfiles`, `CreateZoneCategories`, `CreateMEPSystems`.

**Favorites complete (#451):** `ApplyFavoritesToElements` (on EXISTING elements, not just defaults), `UpdateFavoritesFromElements`, `RenameFavorites`, `DeleteFavorites` — all registered (verified via availability scan). Probe schemas before use.

**Miscellaneous:** GDL **array** parameters now editable (#455, `SetGDLParametersOfElements`); script slots/toolbar (#456, host UI); Grasshopper components for 193/196 commands (#457 — affects only the GH plugin, not the HTTP API).

**New since release 1.5.5 (2026-07-21):** **`UpdateZones`** (#461 — update existing zones, verified registered); **full Morph coverage** `GetDetailsOfElements`/`CreateMorphs`/`ModifyMorphs` with the full `API_MorphType` parameter set (#449); 2D coordinate reference in the response schema fixed (#460); browser palette as a tkinter alternative for Python scripts (#459, host UI). Probe schemas before use.

## Layout book & Navigator (#441 — since release 1.5.4)

Large documentation/layout command set. On older releases → `4002`/`4010`. The layout chain below is **verified live (AC28)**; for the rest (view map / custom scheme) check the exact schemas against the upstream `Examples/*.py` (`test_layout_workflow.py`, `test_navigator_views.py`, `test_layout_custom_scheme.py`).

**Layout book — verified chain (navigator ID → databaseId → settings):**
1. `GetNavigatorItemTree` — input **`navigatorMapId`** (STRING enum: `PublicViewMap`/`ProjectMap`/`LayoutBook`/`PublisherSets`; WARNING: NOT as a `{type:...}` object — that is the *official* `API.GetNavigatorItemTree`, not the Tapir variant). Response: `navigatorItemTree` with `children[].navigatorItem` = `{type (BookItem/LayoutItem/MasterFolderItem/MasterLayoutItem/...), name, navigatorItemId:{guid}, prefix, children[]}`.
2. `GetDatabaseIdFromNavigatorItemId` — input `{navigatorItemIds:[{navigatorItemId:{guid}}]}` → response **`databases:[{databaseId:{guid}}]`**.
3. `GetLayoutSettings` — input `{layoutDatabaseIds:[{databaseId}]}` → response **`layoutSettings:[{layoutName, horizontalSize, verticalSize, leftMargin, topMargin, rightMargin, bottomMargin, customLayoutNumber, customLayoutNumbering, doNotIncludeInNumbering, displayMasterLayoutBelow}]`** (sizes in mm; A1 = 841×594).
4. `SetLayoutSettings` — input `{layoutsData:[{layoutDatabaseId:{guid}, <settings fields>}]}`. Confirmed live: `customLayoutNumber '' → 'X99'`, `customLayoutNumbering false → true`, reversible. **Proven rules:** `horizontalSize`/`verticalSize` only on **master layouts**; `displayMasterLayoutBelow` is silently ignored on normal layouts → **verify via read-back**.
- `CreateLayoutSubset` — subset with numbering options (style, prefix, startAt, continueNumbering...).
- `CreateLayout` — layout with `layoutParameters` (size, margins, numbering, master by name or ID). (Alternatively the older `CreateLayouts` (plural) from #370 exists with `layoutsData:[{masterLayoutName, layoutName}]`.)
- `GetLayoutCustomScheme` — read user-defined layout scheme / custom data.

**View map / Navigator**
- `CreateViewMapFolder` — folder in the view map.
- `CloneProjectMapItemToViewMap` — clone a project-map item as a view.
- `CreateViewsInViewMap` — create views in the view map.
- `SetViewRotation` — set view rotation (relevant for plan north / orientation).
- `GetNavigatorItemTree` — read the navigator tree (starting point for all navigator ops).
- `MoveNavigatorItem` / `RenameNavigatorItem` / `DeleteNavigatorItems` — move/rename/delete navigator items.

**Workflow:** `GetNavigatorItemTree` (get IDs) → build the view map (`CreateViewMapFolder`/`CloneProjectMapItemToViewMap`/`CreateViewsInViewMap`) → `CreateLayout` (master by name) → place the view as a drawing → `PublishPublisherSet`. This largely closes the earlier gap where view-to-layout placement was manual-only — **re-verify live on the connected build**.

## Roofs / Meshes / Railings (create coverage)
- WARNING — **`CreateRoofs`: version-dependent!** On **all releases <= 1.5.5** the command is an unconditional stub — every item returns `-2130313215 "Multi-plane roof creation is not yet supported"`, NO payload works (issue #467); there, substitute roofs as slab/morph. **Fixed since release 1.5.6 (2026-07-31, #482). Verified live:**
  - **Multi-plane (default):** the existing schema now works — `level` + `polygonCoordinates` (= pivot polygon) + optional `levels[{levelAngle,levelHeight}]` (1–16, radians) + optional `eavesOverhang` (the contour is generated automatically by offset; measured: 0.5 → exactly +/-0.5 m). Without `levels` the tool defaults apply.
  - **Single-plane (NEW):** `pivotLine:{begCoordinate,endCoordinate}` + optional `angle` (rad) → one inclined plane; the plane **rises to the left of the line direction** (flip the line = other side). Measured: 30 degrees over 4 m depth → rise of about 2.7 m including thickness.
  - Mixed forms are cleanly rejected (`levels`/`eavesOverhang` + `pivotLine`, or `angle` without `pivotLine`); errors as usual **in the item** (`succeeded:true` at call level).
  - **Thickness — CORRECTED 2026-10-02 (live on 1.6.0, AC26 and AC28, both roof classes):** `thickness` is NOT ignored. When the roof tool default is a **composite**, the new roof inherits `structureType:"Composite"` and the composite defines the thickness, so a sent `thickness` has no visible effect (readback `thickness:0.345`, `structureType:"Composite"` for sent 0.20 and 0.40). **Send `structureType:"Basic"` together with `thickness`** — then the thickness applies exactly (readback 0.20 / 0.40). For a composite roof send `structureType:"Composite"` + `compositeId`. (An earlier note here claimed the single-plane branch bypasses `thickness` — that was a misreading of this composite default.)
  - **Height model of the single-plane form (live-measured 2026-08-20, AC28, current main build):** with thickness `t` (0.345 m was the composite default in that measurement), `level` is the **lowest point** = the BOTTOM face at the pivot line; the top face there is `level + t/cos a`, at horizontal distance L it is `level + L*tan a + t/cos a` (verified over L = 8 m at a = 0 / 0.1 / 0.22147 rad → bbox z-spans 0.345 / 1.1494 / 2.1549, exactly formula-true). **To place a driving/walking surface at a target height, subtract `t/cos a` from it to get `level`** — `level` = target height sits the surface a full thickness too low.
  - Usable as a **ramp** (several single-plane roofs with one common angle, tops continuous). Semantic caveat: it remains an IfcRoof — flag that for IFC/quantities, or consider Morphs (project decision).
  - `GetDetailsOfElements` for a Roof: on older builds `{"error":"Not yet supported element type"}` (issue #569); **on 1.6.0 it returns roof details** (`roofClass`, `structureType`, `thickness`, `level`, `angle` — verified 2026-10-02). Read thickness and structure type back after every create; use `Get3DBoundingBoxes` for the heights.
  - WARNING — **Schema change since release 1.5.9:** `polygonCoordinates` is now REQUIRED even for the single-plane form — `pivotLine`+`angle` alone (valid on 1.5.6-1.5.8) returns `4002 'required' on #/roofsData/0`. `pivotLine`+`polygonCoordinates` together is accepted (creates a single-plane roof). Probe per build before use.
  - **`ModifyRoofs` — roof geometry is effectively immutable after creation:** on <= 1.5.8 builds, `level` was accepted and silently ignored (`succeeded:true`, bbox unchanged); since release 1.5.9, single-plane roofs at least get an honest per-item error `-2130312313 "Only multi-plane roofs are supported."` (live 2026-08-30). Correction = delete + recreate.
- **`CreateMeshes`** exists and works — usable for terrain source layers (schema: `ac_lookup.py cmd CreateMeshes` or archicad-api.com). Reading existing terrain meshes (sublines, height formula): "Field notes Tapir 2.2.0 on AC26" above.
- **`CreateRailings` since Tapir 1.8.0** (verified AC26 + AC28 with 2.0.0): `railingsData[{coordinates[], floorIndex, bottomOffset, height, favoriteName|templateElementId}]`. Posts, rails and panels come from the favorite, a template railing or the tool default. Linking a railing to a slab or stair edge is not possible through the Archicad API (Tapir "API limits").
- WARNING — **AC29 issue (#481, unresolved on <= 1.5.8):** on Archicad 29 (observed with 1.5.5), `CreateWindows`/`CreateDoors` can return a **GUID without any element being created** (silent, no crash, also for single items, also with a valid favorite). A drastic proof of the meta rule: **NEVER infer success from the return value — always cross-read via `GetElementsByType` count / `GetDetailsOfElements`.** (A fix creating windows/doors from the floor-plan database, #559, is merged for the release after 1.5.8.)

## Read-back (GetDetailsOfElements)
Input: `{ "elements": [ { "elementId": {"guid": ...} } ] }`.

**Response shape (verified live, 1.5.4-dev):** each item has **top-level** `id`, `type`, `layerIndex`, `floorIndex`, `drawIndex` plus the type-specific `details` object. So the element's **layer is read at top level** (`detailsOfElements[i].layerIndex`), NOT inside `details` — but *setting* it goes through `SetDetailsOfElements` with `details.layerIndex` (asymmetry!).

Returned `details` per type:
- **Wall:** geometryType, `arcAngle` (radians; non-zero = curved wall, since PR #435), structureType, zCoordinate, begCoordinate, endCoordinate, height, bottomOffset, offset, flipped, **begThickness/endThickness**. CORRECTION (verified live): `begThickness`/`endThickness` are returned **for normal walls too** and equal the wall thickness (probe: create 0.365 → read-back 0.365/0.365) — the earlier "thickness is not returned" note only holds for **<= 1.5.3** builds. (`geometryType` currently reports `"Straight"` even for an arc-curved wall; read `arcAngle` to detect curvature.)
- **Slab:** structureType, thickness, level, offsetFromTop, zCoordinate.
- **Column:** origin, zCoordinate, height, bottomOffset. **No cross-section / no `coreAnchor`** (known gap).
- **Beam:** zCoordinate, begCoordinate, endCoordinate, level, offset, slantAngle, arcAngle, verticalCurveHeight (+ `profileAngle` since the #507 fix; `slantAngle` reads 0 on all releases <= 1.5.7, see the CreateBeams gotcha). **No cross-section / no `anchorPoint`** (known gap).
- **Window/Door:** width, height, sillHeight, centerOffset, reflected, refSide, oSide.

> Placement fields set on create (`referenceLineLocation`, `coreAnchor`, `anchorPoint`, `referencePlaneLocation`) are **not currently echoed** by GetDetailsOfElements, so they cannot be read back for verification yet.

## Object/fixture placement limit (verified live)

`CreateObjects` places a library part at a point, but its **anchor and rotation are not reliably controllable** via the API:
- Small sanitary/appliance parts (WC, washbasin, shower cabin, washing machine, kitchen sink, cooktop — tested against a localized standard library) place fine but anchor at their back/top edge (~0.25–0.3 m offset from the given point); nudge the input coordinate to centre them.
- Macro/parametric parts are unusable as a single object: parametric stair library parts fail with `-2130313112 Failed to create new Object`; an all-in-one parametric kitchen part creates a huge sprawling corpus. Use **individual parts** (sink + cooktop) instead of the parametric kitchen.
- **`CreateObjects` has no rotation field** — `angle`/`rotation`/`rotationAngle`/`orientation`/`direction` are all rejected (`additionalProperties`); the object is placed at default orientation. **Workaround (since 1.5.3): rotate it afterwards with `RotateElements`** (generic, works on any element incl. objects). Input: `elementsWithRotations[]`, each `{ elementId, rotation: { beginPoint{x,y}, endPoint{x,y}, origin{x,y} }, copy? }` — the angle is given by the arc from `origin→beginPoint` to `origin→endPoint` (not a scalar angle). So fixtures that need turning (a WC against a side wall, an L-kitchen) CAN be oriented: create at the point, then `RotateElements`.
- **Take opening WIDTHS (and column sizes/axes) from the dimension TEXT, not from pixels.** Pixel-measuring an opening gave 2.25 m for a terrace door whose dimension chain clearly reads 2.50 m — the written value is authoritative; pixels are only for elements that carry no dimension.
- Always verify with `Get3DBoundingBoxes` and correct the input coordinate by the measured offset.

## Verifying against a measured source plan (calibrated overlay)

The reliable end-check for a scan-to-BIM rebuild is a **calibrated overlay** of the live model on the source raster — not screenshots or bbox spot-checks:
1. Get the source as a file (PDF/JPG/PNG, high-res). Calibrate px-to-m by projecting dark pixels onto X and Y and reading the strong wall lines; two known dimensions fix origin + scale (worked example: x=0 → px 2878, x=13.5 → px 6067 ⇒ 236.2 px/m; y=0 → px 4623, y=10 → px 2258 ⇒ 236.4 px/m).
2. **Measure** ambiguous geometry (non-rectangular rooms, stair run, fixture centres) from the calibrated image instead of guessing — e.g. an L-shaped utility room is found from the wall line under the stair, not assumed.
3. Dump live geometry (walls begin/end via `GetDetailsOfElements`; openings/columns/objects via `Get3DBoundingBoxes`) to JSON, then draw it over the source at the calibrated transform.
4. **Tooling gotchas:** matplotlib + Tapir HTTP calls in one process can break the sockets, and files written on one host can read stale/truncated on another host's mount. Do the Tapir reads in a plain script (no matplotlib) → JSON, and render the overlay with matplotlib **on the same host** that holds the file. If your agent runtime cannot reach localhost of the Archicad host, run the HTTP calls host-side.
