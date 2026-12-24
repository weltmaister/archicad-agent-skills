# PhotoRender perspective and presentation sheet (AC30 GER, Tapir 3.0.0, measured)

- **Render large images only at night, small proofs (<= 960 px) by day**; set Archicad and its Cineware child to priority Idle. The user's notebook has 32 GB.
- Use "Finales Rendering, langsam" only for small closed rooms (3-7 min at 1280 px). Large open rooms took about 19 min per image and an exterior view blocked Archicad for over 35 min with > 17 GB. The "Test-Rendering, schnell" scenes need 10-90 s up to 1280 px. Render ONE image in both qualities and compare before queueing a series.
- **Never kill Cineware.exe**: Archicad then shows "muss neu gestartet werden" and every call hangs until the dialog is closed. Save first, restart, answer "Projektwiederherstellung" with Abbrechen.
- The 3D window draws elements of design options see-through. Judge materials by PhotoRender, not by GetCurrentViewImage.
- A new perspective view inherits graphic overrides and renovation filter: set "Keine Überschreibungen" and "05 Endzustand".
- The "Außen - Tageslicht" scenes ignored the sun of Set3DProjectionSettings and of cameras (pixel difference 0.02). Working light: lamp object "Sonnenobjekt" (bSetSunManually, angleSunAzimuth/angleSunAltitude in radians, intensity about 42, c4dShaParalellWidth 200 because the default 5 m drops shadows) with "Außen - Blaue Stunde, Test-Rendering, schnell". Find the azimuth by a 45-degree series of thumbnails and compare facade brightness by numbers.
- Overwriting an existing surface may not reach Cineware (texture and colour stayed). Create a new surface name.
- Trees: "Laubbäume" show black planes in the Tageslicht scene and are clean in Blaue Stunde.
- Put trees, ground and lamp on an own staffage layer, visible only in the perspective's layer combination.
- Solid operations: hidden operators (other design option or renovation filter) do not cut. Link the walls to the existing roof as well as to the new ones.
- Columns placed inside a wall opening (gate boards, steel linings) vanish in 3D because the wall body wins the intersection. Use a door element with a board surface on leaf and frame instead of separate parts (`references/library-elements-instead-of-morphs.md`).
- Muntins, shutters or sills set by GDL parameters but missing in PhotoRender: the detail level hides them, not the renderer. Set `iDWDet3DMode: 2` and `iDWDet3D: 19` on the opening for muntins and frames, and give the perspective view a model view option that shows accessories ("50 Beispiel Ausführungsplanung") for shutters. Do not rebuild them as Morphs.
- Morph bodies need volume: extrude LoD2 roof polygons (0.12 m) to give neighbour roofs their own material.
- Aerial image as terrain: surface 300 x 300 m on the mesh; shift the image cyclically so the project origin is its lower left corner, then position and scale fit. Credit the survey office on the sheet.
- Compare variants with one fixed camera: SetDesignOptionCombinationOfViews on the perspective view, reopen the view, set the renovation filter, render. Set context elements to renovation status Bestand, otherwise they vanish in the Bestand image.
- Blind window: place the window library part "Nische Segment-Abschluss" (or "Wand Nische Rechteckig") and set GDL parameter C (Tiefe); it cuts a closed recess and keeps the wall surface. The Opening tool with limited depth is the alternative for rectangular niches.
- Stepped brick reveal: the reveal types "Anschlag" and "Außen-Anschlag" of the arched windows left gaps next to separately modelled frames. Brick Morph prisms (two jambs plus arch segments, concentric radius) in front of the frame render cleanly. Plan width is the outer width; inset the frame by the step.
- PhotoRender can add a black strip below the picture at wide formats: crop before placing.
- Views through several glass layers (glazed passage, glass roof) took 9-17 min even at 900 px in the fast scene. Run them last, as a tracked background job, with no other API work queued.
- Killing the client script does not stop a running render: Archicad finishes the image first. Poll until a cheap call answers before sending changes, otherwise they time out unapplied.
- New master layouts get 15 mm margins and clip the content: create with layoutParameters margins 0 and check the PDF text for missing first letters.

## Interior perspectives

Order: furniture and lamps, 480 px camera proofs of all rooms, one contact sheet to judge them, corrections, then the final series as a detached job with a log.

- Camera 1.30-1.55 m high, target at nearly the same height (vertical edges stay vertical), 62-82 degrees of view depending on room size, standing in a corner and looking diagonally. A black image means the camera stands inside a shaft, wall or piece of furniture: move it.
- Day images: physical daylight scene. Evening images: "Blaue Stunde" with the lamps on. Rooms without daylight: a lamps-only scene.
- Layer the light: wall lamps for base light, pendants over table and island, floor and table lamps as islands. One warm light colour for all. Switch off the shadow parameters of wall lamps, otherwise the housing shades its own light.
- Too bright wall spots come from lamps close to the wall: lower `gs_light_intensity` there and add no floor lamp in the camera's foreground.
- Change lamps from the perspective view. In the floor plan the lamp layer may be hidden; GDL changes and deletes then fail per element. Read the element list back afterwards.
- Develop the raw images with one script (exposure from the median, soft highlight curve, weak white balance). Brick and wood rooms need a weaker white balance than white rooms or they turn blue. When an image stays dark, check the script's exposure cap before rendering again.
- Slab edges at voids show the insulation skin of the composite: override `sideMaterial` with the wall surface. Select a surface by its exact name and read it back; a substring match picked a wrong colour.
- Wood painted only on the glass side: override the top surface of the beam (`ModifyBeams` `segments[].topMaterial`) for rafters, battens AND purlins, no extra plates. Compare old and new roof crop side by side.
- A retouched model error (line, edge) is reported to the user as still present in the model.
