# Library elements and parameters instead of morphs

Read this before modelling windows, doors, shutters, roof battens, claddings, chimneys or glass walls.
A morph has no parameters, carries no opening logic and must be corrected by hand after every change.

## Order of choice

1. Parameter of the element that is already there (muntins, shutters, trim, door panel).
2. Another library part for the same opening (`ChangeLibraryPartOfElements`), then set the parameters.
3. The proper tool: beam, roof, curtain wall, skylight, stair, object.
4. A morph only for context (neighbouring buildings) or shapes that none of these can produce.

| Instead of morphs for | Use |
|---|---|
| Muntins | window parameters `gs_sh` (horizontal), `gs_sv` (vertical), widths `gs_spb` / `gs_sps` |
| Shutters, segmental arch | `F Segment-Abschluss 1-Fl`: `sonn`, `op_k` (pi = open, 0 = closed), `stock`, `matk`, `matl` |
| Shutters, rectangular | `bSunshade`, `gs_sunShade_iType`, `gs_shutter_*` |
| Projecting frame of a new window | `gs_trim_outside`, `gs_trim_thk_out`, `gs_trim_width_out`, `gs_trim_out_mat` |
| Gate and door boards | door element with a board surface on `gs_leaf_mat` |
| Battens, rafters, purlins | beams; `profileAngle` for the roof pitch |
| Paint on one side of a timber | `ModifyBeams` `segments[].topMaterial`, no extra plate |
| Roof lining | thin roof with holes, pivot line parallel to the main roof |
| Roof window that opens | skylight hosted in the roof |
| Fixed glazing flush with solar panels | glass roof piece one panel field wide, no frame, upper edge on a panel joint. Start it at the inner face of the eaves wall: glass over the wall shows the wall crown. Cut battens and lining to the same field. Ask whether the glazing opens before choosing; framed roof windows make a calm solar roof restless |
| Masonry arch | object `Ziegelsturz gebogen` (`A` span, `ha` rise, `lb` brick height, `tb` brick width, `iDetLev3D` 3): real bricks, own renovation status, also works above blind windows. Window parameters (`bMasonryArch`, `gs_masonry_arch_*`) only when arch and window share the status. A vertically curved beam (`verticalCurveHeight`) fits too but shows no bricks |
| Brick sill | object `Ziegelsturz schräg` with a side overhang `te` of 0.001 (straight soldier course); as window parameter `gs_sill_outside` with `iSillType` 2 (brick) |
| Glazing behind a narrow slit | slit = empty opening in the masonry; behind it one undivided fixed window in the lining wall, larger than the slit group so its frame stays out of sight. A window inside the slit reads as a small window with muntins |
| Historic cast-iron column | own GDL object with subtype column (`CreateLibraryParts`, `REVOLVE` for foot, shaft, neck ring and capital, `BLOCK` for the head plate), one element per column, all sizes as parameters. Working scripts: `templates/cast-iron-column.gdl`. Take proportions from a photo (shaft diameter to height) and report them as estimated |
| Kitchen units | `Unterschrank`, `Arbeitsplatte`, `Einbau Kochfeld` with their sink and tap parameters |
| Glass partition with posts | curtain wall from a favorite, `primaryPattern` / `secondaryPattern` for the grid |
| Chimney, stove | objects "Schornstein einzügig" (prefabricated), "Kamin freistehend"; set the chimney height through `ZZYZX`, `dimensions.z` was ignored |
| Railing on a stair | `CreateRailingsFromPolyline` with a z per node; its bounding box reads 0, so check it in an image |

## Traps

- **Shutters stay invisible although the parameter is on.** The model view option of the view decides
  (`GetModelViewOptionDetails`: `bWindow3DSunShade_enable`, `iWindow3DSunShade`). In the office
  template "30 Beispiel Entwurf" switches them off, "40" simplifies them, "50" shows them completely.
- **The segmental shutter macro ends without geometry** when left, right and top reveal differ.
- **Changing the library part resets values.** Set `hs` (springing height), height, sill height and
  sub-floor thickness again and read the bounding box; a front door floated 0.52 m above the floor.
- **A batch with one unknown parameter fails for the whole element.** Not every part has `hs`.
- **Compare the opening width after every library part change:** eight 0.10 m slits became 0.31 m wide with
  `Leere Fensteröffnung`; two slits then read as one opening. Send width, height, sill height and
  `centerOffset` through `ModifyWindows` and read them back.
- **`CreateObjects.angle` is in radians.** Degrees are accepted and turn the object to a wrong angle; the
  bounding box of a square part shows it.
- **Multi-segment columns:** the API cannot add segments. A template favorite with several segments can be
  reshaped (cross section, taper, surface per segment), but segment lengths are not kept (Tapir 3.0.0,
  Archicad 30). Use a GDL object or let the user set the lengths once and save a favorite.
- **Bounding boxes of new GDL objects** can have zero width in plan although the body is there. Check in 3D.
- **Reveal type "Anschlag" narrows the visible opening** by the left and right reveal value. Arches drawn for
  the full opening then seem to float. Compare with a neighbouring opening of the same nominal width.
- **`Ziegelsturz gebogen` keeps at least 0.02 m rise;** use `Ziegelsturz schräg` for straight courses.
- **Sills on new windows:** use the window parameters; keep separate objects where the sill has another
  renovation status than the window.
- **Brick lintel objects draw a rectangle in the floor plan.** Hide it with `ModifyObjects`:
  `isAutoOnStoryVisibility` false and `visibility.showOnHome` false. 3D, elevations and sections keep the object.
  Always check the floor plan after replacing morphs, not only the 3D view.
- **Cabinet rows need closed ends in plan:** `bShowCounterEdgeLeft` / `bShowCounterEdgeRight` on the end cabinets.
- **`Unterschrank`:** the origin is the rear left corner of the worktop, so a left overhang shifts the cabinet by
  that amount. The body height is `ZZYZX`; plinth and worktop are added to it.
- **Unreadable window parameters** ("Failed to get parameters", drawn as an empty hole): seen on one segment-arch
  window at a width of 1.624 m; recreating it at 1.623 m fixed it. Read parameters back after creating openings.
- **Infill walls** of an old opening are trimmed by new beams with a higher building material priority, even across
  design options. Compare the bounding box with the intended height.
- **`profileAngle` sign:** the z extent is the same for both signs. Measure a 0.1 m test beam with
  anchor TopCenter and compare the position across the roof, not the height.
- **Find an unknown parameter in the library scripts** (`GetLibraryPartScripts`, then search for `call`
  and the macro name): the accessory often sits in the part already in use under another name.
- **Skylights:** read the rafter axes first and place the window inside a rafter bay. Battens and lining
  have to be split at the new openings. Compute the height of the glass above the floor before
  promising a view out.
- **Steel profiles anchor differently from rectangular beams:** after `profileId` the same `zCoordinate`
  put the beam one profile height too low. Read the bounding box and correct it.
- **Profile surface keys differ:** beams take `segments[].extrusionMaterial`, columns
  `segments[].extrusionSurfaceMaterial`, both plus `endsMaterial`.
- **New stair under beams:** compute headroom at the beam edge and the gap at the exit before creating it.
- **"layer is hidden" on creation:** `ActivateLayerCombination` in the floor plan window first.
- **Elements in an inactive design option cannot be deleted:** move them to the active option, delete.
- **Reusing an ID** that still exists in the own register skips the creation silently. Compare counts.
- **Locked elements:** if no own script set the lock, leave them and ask the user.

## Attributes

Use the template's building materials, surfaces, lines and fills. Create a new one only when the template
has no equivalent, and say so. Clean up afterwards with `DeleteAndReplaceAttributes` (first `dryRun`,
backup of the file before). Painted steel: `Stahl lackiert` with surface `Farbe grau DB 701`.
