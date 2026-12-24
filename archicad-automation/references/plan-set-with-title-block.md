# Plan set with title block: views, annotation, layouts, PDF

Use when a finished model has to become a set of sheets (plans, roof plan, sections, elevations).
Measured on AC30 GER with Tapir 3.0.0; probe other versions.

## Order of work

1. Work on a local copy in a hidden Archicad. Note size, time and hash of the cloud file and keep a backup.
2. Fix sheet size, scale and title block column first (default for this user: DIN A3 landscape, 1:100,
   title block column on the right). Every annotation position depends on the free drawing area.
3. Set fonts everywhere: zone stamps, window/door GDL and markers, section/elevation markers, tool defaults.
   Fonts of stairs and markers are easy to miss; `pdffonts` on the published PDF is the proof. Find the
   offenders with `pdftohtml -xml` (font id per text).
4. Set up the views (below), then annotate each view from a script that logs its GUIDs per view and deletes
   only those before a rerun.
5. Create master layout, layout subset, layouts, drawings; publish; check the PDF; fix; rerun everything
   with one shell script. Expect several passes for collisions.
6. Save, copy back only if the cloud file still has the backup's hash and no `.lck` exists, compare hashes,
   then stop only your own instance (check its command line: other jobs may run Archicad in parallel).

## Views

- **Switch to a floor plan view before querying markers.** With a layout in front,
  `GetElementsByType` returns no sections or elevations and no error.
- **Hidden marker layer blocks `ModifySections`.** Show the layer in the layer combination, reactivate the
  view, modify, hide it again.
- **Roof plan shows cut bands or gaps around the ridge:** the floor plan cut plane is below the ridge. Set
  `cutPlaneHeight` above the ridge AND raise `topLevel.offset`; the height alone is capped by the top level.
  The cut plane is stored when the view is created: set the project preference with that story active,
  create a new view, delete the old one, and read the preference back in the other views.
- **Automatic stair texts stay visible** although `floorPlanLayout.showNumbering/showDescription` read back
  as false: the model view options decide too. Choose an MVO with `stairFloorPlanCompNumbering` and
  `stairFloorPlanCompDescription` false, then place your own short stair text.
- **Thin new walls look black at 1:100** because the skin hatches are too dense. Create a graphic override
  rule with fill type background-only, `fillTypeAppliesTo: {cutFill:true, coverFill:false, draftingFill:false}`
  (all three keys required) and the `criterionXML` copied from an existing rule for new elements; put it in a
  combination and set that on plans and sections. Renovation colours remain.
- **Coloured rooms compete with renovation colours:** set the used zone categories to white, save the old
  colours to a file first.
- **Part of an elevation is missing:** the marker's `depth` ends before it. Set the depth beyond the farthest
  part of the building and check chimneys and wings in all four elevations.
- **Terrain runs into the height marks:** shorten the elevation line to just beyond the building and place
  the marks outside it.
- **Horizontal gap through walls in a section:** an element on a hidden layer (e.g. a staffage ground slab) still
  intersects the walls while its layer has the same intersection group. Give that layer its own
  `intersectionGroupNr` in the section's layer combination; hiding it is not enough.
- **Terrain line runs through a cellar:** export the section twice, with and without the terrain layer, and use the
  version without terrain between the outer wall faces.
- **Presentation plans for a client:** derive own layer combinations from the working ones without dimensions,
  stamps, beams and roof structure; set room names and rounded areas in the document font afterwards, clear of
  furniture, door swings and walls. Leave the working combinations unchanged.
- **Caption the view direction from the axes:** in a section with west on the left, the view goes north. Check
  against the plan before writing "Blick zur Straße".
- **Section markers:** keep them inside the drawing's clip window including the letter; set
  `showLineAtMiddle:false` with a short `lineLength`, otherwise the line crosses the dimension figures.

## Annotation

- Chains in plans: associative witnesses on opening edges `inIndex` 2/3 without `line`; on walls
  `line:true` with `inIndex` 10/20 for the two faces. Compare `GetDimensionData` with the expected values
  after each chain; on a mismatch delete it and create the static version. Tell the user which chains are static.
- Static chains need no helper lines: witness points given only as `{coordinate:{x,y}}` work in plans,
  sections and elevations.
- Section/elevation x coordinates may be mirrored or offset against the building axis. Derive the mapping per
  view once and check it on the image before placing texts.
- Give dimension figures an opaque background; put room stamps, levels and stair texts where no chain, door
  swing or stair lies. Moving a stamp often creates the next collision, so render again after each move.
- State the units as drawn: "Maße in m, unter 1 m in cm" when the dimension style writes 38 instead of 0,38.
- **Zone area is about half the geometry:** the stamp shows the calculated area, reduced for low height.
  Compare `ROOM_NET_AREA` with `ROOM_CALC_AREA` for all zones; if the label is a DIN 277 area, show the
  measured net area instead.

## Layouts and PDF

- Rotated buildings: rotate the drawing (`CreateDrawings.angle`), not the model, and turn the north arrow by
  the same angle.
- Remove drawing titles, set titles as layout text, add legend, north arrow (plans only), scale bar, basis of
  the drawing (source, date, whether surveyed) and status in the title block.
- A publisher set that mirrors the layout book lists a newly created subset by itself; select it by its
  publisher item id in `PublishPublisherSet`.
- Check: page count and size (`pdfinfo`), fonts (`pdffonts`), every page as an image at 150 dpi. Ask the image
  check narrow questions (stamps free of figures? markers complete?) and verify its findings against the model;
  it also reports drafting conventions and rounding differences as errors.
