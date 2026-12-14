# Rebuilding a heating/pipe network from an MEP engineer's IFC

Goal shape: the engineer's pipes (IFC from mh-software, Revit MEP, ...) become **native, editable**
Archicad elements on the right stories, connected to the radiators already modelled, carrying the
engineer's calculation values.

## Decide first

Ask which Archicad version the project will be **edited** in later — "editable afterwards" decides
the path, and there is no conversion from old HKLSE objects to AC27+ routes.

| Path | Result | Use when |
|---|---|---|
| Merge IFC (`IFCFileOperation` method merge) | rigid imported objects; `storyIndex` only places the IFC's FIRST storey, multi-building files with own storey sets get messy | viewing/coordination only |
| Rebuild AC ≤ 26 (HKLSE library objects, copy-and-reshape, below) | one object per segment/fitting; editability depends on the MEP Modeler recognising the snapped ports | project stays in AC26 |
| Rebuild AC ≥ 28 (`CreateMEPRoutingElements` + `ConnectMEPElements`) | native routes, elbows generated, editable and scriptable | project is (or will be) on AC28+ |

A move to a newer Archicad is one-way, needs every collaborator on that version and a library
migration that actually completes — name these costs; do not recommend the upgrade as a side effect.
Do not propose "simplifying" fittings (dropping elbows/tees) when the goal is an editable network:
in AC26 the MEP Modeler needs them as objects; in AC28 they still define branches and carry values.
Valves are wanted as objects too, not only as properties on a pipe.

## Procedure (order that worked)

1. **Census offline** (below), building names → the user's house letters (ask once, store in memory).
2. **Radiator match** model ↔ IFC per building/storey (buckets) → pick a pilot storey.
3. **Calibrate on the copy** in a hidden Archicad: templates per part type, one reshape per type,
   read back `MEP_NumConnectionData`, IFC property write/read. Never on the user's open file.
4. **Plan locally** (`planner.py`-style script): topology + nodes + port directions + radiator
   re-routing → plan JSON. Print counts and a log of every skipped/odd element.
5. **Build** in one hidden run (exec'd step script), **verify joint gaps** from read-back, `SaveProject`
   with a NEW `projectPath` next to the copy, then images (`ZoomToElements` + `SaveCurrentWindowAsImage`,
   `ShowElementsIn3D`).
6. Report counts, gaps, open points; the user does the pet-palette test before other storeys.

## Read the IFC offline

- Never load the IFC into the conversation. Copy it to a local project folder, make a venv with
  `ifcopenshell numpy scipy`, and extract once into JSON: per `IfcElement` (skip `IfcCovering` insulation
  shells — HKLSE pipes have an insulation parameter) class, name, PredefinedType, placement
  (`ifcopenshell.util.placement.get_local_placement`, mm → m), container storey + its building
  (`util.element.get_container` / `get_aggregate`) and all psets (`get_psets`). Show counts per
  building/storey/class only.
- Quick census without libraries: `grep -a -o -E "^#[0-9]+ = IFC[A-Z]+"` counts entity types;
  `IFCPROPERTYSINGLEVALUE('<name>'` and `IFCPROPERTYSET(..., '<name>'` counts list values and psets.
- Check header (exporter, schema), length unit, `IFCSITE` rotation and every
  `IFCBUILDING`/`IFCBUILDINGSTOREY` elevation against `GetStories`.
- `ifcopenshell.geom` with `use-world-coords` returns mm for mh files — divide by 1000 when
  `abs(verts).max() > 1e4`.

## Topology from geometry (mh exports have no ports)

- Pipe axis = first SVD direction of the mesh; end points = mean of vertices at both extremes;
  radius = max distance from the axis.
- Attach a pipe end to the nearest non-pipe element vertex within **pipe radius + ~1 cm** — a fixed
  1 cm tolerance shatters the net, because end points lie on the axis, not on the fitting's surface.
  Valves sit 3–5 cm off the pipe end: allow up to ~8 cm for valves/fittings.
- Fitting↔fitting contacts (no pipe between): vertices of two fittings closer than 3 mm.
- Radiator ↔ pipe: pipe end inside radiator bbox + 3 cm. With these rules one storey became one
  connected net with every radiator attached; the remaining loose parts were real gaps in the IFC.
- Bend node = closest point of the two pipe axes; tee run = the most opposite port pair, branch
  perpendicular to it; valves whose box lies on a pipe split that pipe.
- mh specifics: `IfcValve` names `SymbolVentilFest` (REGULATING = thermostat valve RA-N, USERDEFINED =
  ball valve), `SymbolVentilRLV` (return lockshield), `3805Ventil` (flanged shut-off); `IfcPipeFitting`
  USERDEFINED "Kloepperboden" are end caps of manifolds — skip and log them.

## Geometry, matching, stories

- **Match radiators in world coordinates of their geometry**, not by placement origin: placement
  axes of mh terminals are rotated, so origins sit far from the body. Use `ifcopenshell.geom`
  (local verts) × placement matrix → world bbox centre; on the Archicad side compute the object's
  body centre from origin + `angle` + dimensions/2. Compare per building/storey: median offset
  near zero means a shared coordinate system and no transform is needed; otherwise fit
  translation + rotation from the good pairs and report residuals per radiator in cm.
- Report the match as buckets (< 15 cm, 15 cm–1 m, > 1 m) per building/storey, plus model
  radiators without IFC partner and IFC radiators without model partner; outlier groups show
  where the connection branches need re-routing. Pick a pilot storey with many < 15 cm pairs and
  a pump/distribution in it.
- Story = from absolute height against the project's story levels. Archicad moves an object whose
  origin is at/above the next story level to that story — risers starting at the level land one
  story up; assign them explicitly or start them just below.
- **The radiators in the Archicad model are the source of truth.** Keep risers and mains at the IFC
  position; re-anchor the two radiator valves on the model radiator's ports (port positions =
  origin + R(angle)·`MEP_NumConnectionData`) and re-route the branch from the last upstream fitting
  orthogonally (try all axis orders, pick the one without a backward kink, fewest bends; new bends
  carry property "Herkunft: ergänzt"). Upper port = supply when the ports are stacked.
- Before connecting, check both radiator connectors' `ConSystem_n`: radiators with both set to
  supply are corrected in the same build (`SetGDLParametersOfElements`).

## AC26: place HKLSE parts by copy-and-reshape

- `CreateObjects` fails for HKLSE pipe parts ("Rohr Gerade 26", "Rohr Biegung 26",
  "Rohr-T-Stück 26", "Rohr-Transformer 26") and most valves; radiators, "3-Wege Ventil 26",
  "Absperreinrichtung, Rohrleitung 26" (2D symbol only, no connections), "Boden montierte Pumpe 26"
  and "Horizontale Split-Gehäuse Pumpe 26" create fine. Probe the full candidate list in one
  `CreateObjects` call — each item answers separately.
- Pipe parts: `CopyElements` of an existing part of the same type (keeps all MEP settings) with
  `count` = number needed, one call per type; then `SetDetailsOfElements` (floor, layer, `id`) and
  `ModifyObjects` (`angle: 0`, `origin`).
- Inventory **templates per part type** first (`GetElementsByType Object` + `GetDetailsOfElements`
  libPart name + layer). Parts on hidden layers cannot be copied: in the hidden copy run
  `ModifyLayers isHidden:false` on the template layers first.
- Valves without a template: "3-Wege Ventil 26" as placeholder (2 inline ports on its x axis, third
  ignored), sized via `boxLen/boxWidth/boxHeight`; mark it with a property naming it a placeholder.
- **Orientation:** set `MEP_Position` = [0,0,0, X(3), Y(3)] — X = the part's local x axis in world
  coordinates, Y = second axis. For a straight pipe X = unit(B−A), `MEP_StraightLength` and
  `ConPosX_2` = length, origin = A. For fittings X = −(outward direction of port 1), Y in the bend/tee
  plane. The script derives `RotationAround*` from it; written rotations are overwritten.
  `MEP_BendAngle` is writable; `MEP_BendRadius` and `ConLength_n` are not (script-controlled).
- **Then read back `MEP_NumConnectionData`** (26 values per connection: position(3), direction(3), …;
  world-oriented, relative to the origin) and compute the origin so the bend corner / tee foot /
  valve port lies on the planned node. Do not derive port offsets from the part's parameters.
- Verify by recomputing every joint (pipe port vs. fitting port) from a second read-back — gaps
  < 1 mm is the acceptance test. Reducer widths (`ConWidth_n` on tees/transformers) are sometimes
  reset by the part script; count those failures from the `SetGDLParametersOfElements` results.
- `GetLibraryPartDetails` needs AC28+; find available part names with `GetAvailableLibraryParts`
  (filter the large result by name on the host).

## Properties

- All engineer values as local IFC properties with `SetIFCPropertiesOfElements` (AC25–27): custom
  pset names work (`mhEigenschaften-*`), numbers as `IfcReal`, texts as `IfcLabel` (strip mh's
  padded strings), plus the IFC GlobalId and name; batches of 1500 items run in seconds. Read back
  with `GetIFCPropertiesOfElements`.
- Values used in schedules/labels (DN, system, mass flow, kv, valve setting) additionally as
  Archicad properties — check they are available for the elements' classification, otherwise they
  silently stay undefined.
- Set `ConSystem_n` to the project's MEP system names ("Hz - Vorlauf"/"Hz - Rücklauf") and
  `ConNominalWidth_n` as "DN 20", `ConWidth_n` = outer diameter in m (DIN EN 10255 table).

## Work on a copy, at scale

All trials and the build run on a local copy opened in a hidden Archicad of the project's version
(`scripts/hidden_ac_steps.py`; a step may exec a host-side Python file for long build logic with
`tapir()`/`res`/`save()` in scope — never name a variable `L` there, it shadows the logger). Save
the built result under a new file name next to the copy, never into the cloud folder. One storey
(~1 100 objects, ~18 000 properties) builds in ~13 min; the shell tool's 600 s limit means
starting the task and polling `probe.done`. Let the user test editing (pet palette "Verbindung
verschieben") in the result before the next storeys.
