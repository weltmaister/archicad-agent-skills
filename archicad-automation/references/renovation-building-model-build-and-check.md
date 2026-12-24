# Building a renovation model (existing / demolished / new) from a plan set

Measured on Archicad 30 GER with Tapir 3.0.0. Use for "model this planning state in the open file"
jobs with renovation status, composites, DIN pens and classification.

## Order of work

1. Fix the planning state first (latest revision, cross-checked against the previous one for
   new/demolished). Use its date in folder and view names, and compare that date with the notes
   before saving: a wrong date in a view folder looks like a different planning state.
2. Copy the `.pln` as a backup outside the synced folder before the first write.
3. Work in a local building frame (u, v) with one transform function to model coordinates. Every
   script imports it, so a rotated building never needs hand-computed coordinates.
4. Keep a ledger file `own id -> guid, type, status, class, target rect/z`. Create functions skip ids
   already in the ledger, so a script can be rerun after a partial failure and every element can be
   checked against its target later. Write build notes next to it: conventions, assumptions, open points.
5. Place one throwaway probe per element type far outside the model, measure it, delete it.
6. Build: attributes and profiles -> walls -> openings -> slabs, beams, columns, roofs -> skylights,
   stairs, railings -> solid element links -> zones -> classification and categories -> views.
7. After each group compare `Get3DBoundingBoxes` with the targets (z and plan position).
8. Check zone areas against the printed room areas; list every room that is off by more than 2 %.
9. Check plans, sections, elevations and 3D, fix, save, confirm `LastWriteTime`.

## Conventions measured

| Subject | Rule |
|---|---|
| Heights | `CreateWalls.zCoordinate` and zone `bottomOffset` are relative to the home story; slab `level`, beam and column z, roof `level` are absolute. An error of exactly one story height means the wrong one was used. |
| Wall body | `referenceLineLocation:"Outside"`, `flipped:false`: the body lies right of the drawing direction, so the exterior is on the left. |
| Door swing | `oSide:true` opens to the left of the wall direction; the hinge is at the wall start when `oSide == reflected`. |
| Windows | `refSide:true` puts the sill on the outside of such a wall. |
| Slanted beam | `slantAngle` is measured from the horizontal. |
| Zones | Set `floorThickness:0`, otherwise the zone body starts above the given level. |
| Stairs | Send `extraTopTread:false` and `extraBottomTread:false`, otherwise the stair is one tread too long. |
| Slab holes | Where a hole is refused or missing on read-back, draw the slab outline around the opening. |
| Segmental arches | The springing height is a GDL parameter, `hs` on the windows and `h` on the segmental doors. |

## Traps

- **Door cuts the wall below its threshold.** The GDL parameter `iHoleUnderThreshold` can be "to wall
  bottom" or "to current story". For walls that continue below the door set it to 3 (own height) with
  `thresholdBottomOversize:0`, and `subFloorThickness:0` through `ModifyDoors`. The door's bounding box
  looks correct either way; prove it with `GetCutPolygonsOfElements` of the wall on the door axis.
- **Two roofs with different eaves heights do not meet on the line drawn in plan.** Compute the valley
  from the top surfaces of both planes and use that polyline for both outlines. `ModifyRoofs` keeps the
  guid, skylights and solid element links; send the holes again and read them back.
- **Walls and roof structure up to the roof:** build them too high and trim with
  `CreateSolidElementLinks`, `SubtractionUpwards`, one link per roof plane.
- **Floor plan cut height:** a raised ground floor above the default cut plane of about 1 m shows no
  walls, doors or windows, although the elements exist. Set `SetProjectPreferences
  {floorPlanCutPlane:{cutPlaneHeight}}` before `CreateViewsInViewMap`; each view keeps its own height
  (reopen the view and read the preference to prove it).
- **Roofs covering lower plans:** restrict `visibility` and `fillVisibility` in `ModifyRoofs`
  (`isAutoOnStoryVisibility:false`), and set the stair `floorPlanLayout.storyVisibility`.
- **New parts turn black in DIN pen tables.** The template's renovation override colours by pen index
  (11 new, 12 demolished in the GER template) and the DIN 1356-1 tables define those pens black. Read
  the pens with `GetGraphicalOverrideStyleOfElements`, then `CreatePenTables` with the DIN table as
  `sourceAttributeId` and only those two pens recoloured. Do not change the template table.
- **Zones colour the drawing as new construction.** Give zones the status "Bestand" and hide their
  layer in the layer combination for sections and elevations.
- **Which renovation filter:** plans and sections use the demolition/new filter; elevations and 3D use
  the final-state filter, otherwise the override hides the real surfaces.
- **Reference bodies in the same place** (LoD2 block, solid operators) flicker through the model. Keep
  them on a helper layer and hide it in dedicated layer combinations copied from the template's.
- **Zone stamps** may print a window ratio of 0 when the window sits in the outer wall and the zone
  borders on a separate lining wall. Switch off lines that are not reliable. Keep the same
  text size for all stamps, also in narrow rooms, even if they overlap something (user rule).
- **Classification fails for elements on hidden layers.** Activate a view that shows all layers first.

## Judging the images

Image analysis of renders reports many defects that are plan content, renovation colours or level of
detail, and misses others. Treat each finding as a hypothesis and test it with a number: plane heights
along the valley, cut polygons, bounding boxes, a pixel colour count, element visibility. Fix only what
the number confirms. Ask about one concrete spot per image instead of "any errors?".

## Report to the user

State separately: what was built and from which planning state, measured agreement with the plan
(including the rooms that deviate), assumptions that went into the model (layer build-ups derived from
a total thickness, parts added because the plan omits them, shifted lines), and what is still missing.
Compare ramps and terraces with the terrain mesh and name the places where they end below it.
