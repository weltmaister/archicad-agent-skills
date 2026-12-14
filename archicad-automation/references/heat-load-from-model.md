# Room heat load (DIN EN 12831-1 + DIN/TS 12831-1) from an Archicad model

## Measurement basis — answer this before anyone asks for "real" dimensions

- DIN/TS 12831-1:2020-04, 6.1: component areas **shall** be taken from external dimensions;
  internal components to half their thickness (Bild 9). Only the wall height **may** be simplified
  to the storey height (top of floor build-up to top of floor build-up). Openings: clear structural
  opening.
- DIN EN 12831-1:2017: internal or external dimensions; if the basis is unknown, external;
  "external is always acceptable (conservative)".
- So "use actual dimensions" can only mean the height rule; switching to internal dimensions leaves
  the German TS and mismatches the flat thermal-bridge surcharges ΔU_TB. With external dimensions
  the real height (mid-slab to mid-slab) ≈ storey height except at the top storey, sloped roofs and
  steps. Room volume for ventilation stays internal (zone area × zone height).
- Expect results above an older hand calculation that used internal dimensions: the measurement
  basis, not the climate value, dominates the difference.
- Public documentation of commercial programs (Hottgenroth, Dendrit, Solar-Computer, Plancal,
  Linear) on this point is not findable; ZUB Helena's manual documents external dimensions with
  storey and clear height per storey/room. Do not claim what other software does without a source.

## Norm texts

Keep the norm texts as local text extracts next to the project (`grep -n` for "Außenma",
"Geschosshöhe", "6.1") and quote section numbers; that answers norm questions faster and more
reliably than a web search.

## Calculating one building of a larger model

- Offer "use the rooms selected in Archicad" (`GetSelectedElements`, read-only, Tapir ≥ 1.0.1):
  the user selects the building's zones (marquee per storey or Ctrl+A with the zone tool) and
  presses the button. Keep only zone GUIDs of the read project; refuse with an instruction when
  none are selected; invalidate results on every change of the selection.
- Still read the WHOLE visible model and limit only results, sums, report, CSV and saving to the
  selection (`Heizlastergebnis.gefiltert`, `plan_erstellen(nur=…)`): what a wall borders on
  (neighbour room, neighbouring building) needs the zones behind it.
- Do not build this on the marquee or the 3D filter — Tapir cannot query the marquee and the
  3D-document filter command excludes it; the agreed scope is "visible in the current layer
  combination and renovation filter", like Archicad's Energy Evaluation.
- Do not require a project-specific property (e.g. a custom "Gebäude") for grouping — it is not
  standard; at most mention it as an optional grouping aid.

## Neighbour zones above and below

- Search the zone **above** further than the one below: a ceiling with roof build-up (insulation,
  rafters) can put the attic zone's floor ~1 m above the room top. Searching only ~0.9 m upward
  counts that ceiling against outside; 1.5 m upward stays below any storey height. Downward
  0.3/0.6/0.9 m steps suffice (floor slab + build-up).

## Terrain height (ground contact, depth below ground)

- Terrain = Meshes classified "Geländegeometrie" (Archicad Klassifizierung 26), often on hidden
  layers — list without visibility filter. Height = story elevation + mesh `level` + point z;
  details, timings and the local-triangulation rule: `tapir-verified-command-schemas.md` →
  "Field notes Tapir 2.2.0 on AC26".

## Where results and decisions live (IFC-compliant)

- Results only in Archicad custom properties of one neutral group ("Heizlast"), mapped to IFC by
  the IFC translator's property mapping — no `SetIFCPropertiesOfElements` (no double values).
  Standard sets first: `Pset_SpaceThermalDesign.TotalHeatLoss` (W) and `.HeatingDryBulb` at the
  space; `Pset_OutsideDesignCriteria.HeatingDryBulb` at the building fits θe; everything else in
  an own set (e.g. `Heizlast_12831`). Assumptions with reason/name/date have no standard set —
  readable text property in the own set; the tool's internal JSON state is not mapped to IFC.
- New custom properties are only available for elements whose classification is in their
  availability list; check the zones' classifications before writing (an unclassified zone gets
  no value).
- Test the first real write on a **copy in a second, hidden Archicad of the same version**, not
  in the user's open project: copy the `.pln` out of the sync folder, `runner_windows.start_hidden`
  via a scheduled task in the user's session, find the copy's port by its PID and `GetProjectInfo`, run
  read → calculate → plan → `ausfuehren` → read back → read the model again and check the saved
  working state comes back, then `QuitArchicad` without saving and delete the copy. The user's
  Archicad stays untouched and no file switch is needed. Verified on a 227-zone model: group +
  14 definitions + 2464 values in one `ExecuteCommands` batch in ~6 s, all read back equal; a
  ~500-character JSON text value was stored completely.
- Writing the site location (`SetGeoLocation`): set only `projectLocation` latitude/longitude,
  read `GetGeoLocation` before and after and confirm survey point, north and altitude unchanged;
  geocode the address with two services before changing it.
