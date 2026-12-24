# Site context model (Umgebungsmodell) from open state geodata

Build a massing context around a project from free official data (German state surveys, here
LGB Brandenburg; other states publish the same products) straight into the open Archicad project
through Tapir. Proven on AC30 / Tapir 3.0.0: 92 LoD2 buildings, DGM mesh, aerial picture,
parcel line, georeferencing — about 1 h including checks.

## Data (LGB Brandenburg, licence dl-de/by-2-0)

All under `https://data.geobasis-bb.de/geobasis/daten/`, 1 × 1 km tiles named `<prod>_33<E km>-<N km>`
(e.g. `lod2_33417-5790`). Directory listings are plain HTML: `curl -sL -A Mozilla/5.0 <dir>/ | grep -oE ...`.

| Product | Path | Use |
|---|---|---|
| LoD2 buildings, CityGML | `3d_gebaeude/lod2_gml/lod2_<tile>.zip` | Morph per building part |
| DGM1, xyz 1 m | `dgm/xyz/dgm_<tile>.zip` | Mesh terrain, resampled to 5 m |
| DOP20 RGB, jpg + jgw | `dop/rgb_jpg/dop_<tile>.zip` | Picture in the floor plan |
| ALKIS shape per county | `alkis/Vektordaten/shape/alkis_shape_<kreis>.zip` (~140 MB) | Find the parcel, parcel line |
| bDOM 0.2 m, GeoTIFF float32 + tfw | `bdom/tif/bdom_<tile>.zip` | Trees: vegetation height = bDOM − DGM |
| ALS laser point cloud, LAZ (~130 MB/tile) | `als/laz/als_<tile>.zip` | Leafless trees (winter flight), see step 12b |

bDOM comes from image matching of the same flight as the DOP, so tree positions match the aerial
picture. `ndom/NDOM_<tile>_LAS12.laz` is only the bDOM−DGM raster packed as LAZ (one class, 25 M
points = 0.2 m grid) — no extra information, skip it. The ALS tile is the real laser scan; check its
meta html for "Laserscanbefliegung" — a **winter** flight records the branches of trees that were
leafless at the DOP/bDOM flight. Large downloads break off: resume with `curl -C -` until `unzip -l`
reads the archive.

Credit on every plan/image: "© GeoBasis-DE/LGB, dl-de/by-2-0". Record each product's date
(meta html of the tile: Bildflugdatum, Laserscanbefliegung) in a Readme next to the data.

## Procedure

1. **Find the site without guessing.** Open `Flurstueck.dbf` of the county shape (pyshp) and match
   `gemarkung` + `flur` + `flurstnr` or `lagebeztxt` (address text; it can differ from the plan title
   block — this is how a wrong street name in old plans is resolved). Iterate `iterRecords(fields=[...])`;
   the dbf is ~0.5 GB. The parcel centroid gives the tiles needed (a site near a tile edge needs two).
2. **Identify the project building** in LoD2 by intersecting each part's GroundSurface footprint with
   the parcel (shapely); LoD2 has no house numbers.
3. **Parse CityGML yourself** (ElementTree): Building and BuildingPart → `boundedBy` → Ground/Wall/Roof/
   ClosureSurface → `gml:posList`. **Check the namespace version in the file header first** —
   LGB tiles are CityGML **1.0** (`.../citygml/building/1.0`); a 2.0 parser silently finds 0 buildings.
   Surfaces are counterclockwise seen from outside, exactly what `MorphBody.polygons` expects.
4. **Local frame:** origin = a corner of the project building's LoD2 ground polygon, z0 = its lowest
   ground z (NHN), no rotation (project y = grid north). Subtract the origin from every coordinate —
   never send UTM-sized numbers to Archicad. Say explicitly that ±0.00 is then the LoD2 building foot,
   not the finished floor of the planner's drawings, and offer a fixed z shift once that is known.
5. **Selection:** square of the agreed size (300 × 300 m worked) around the parcel centroid; keep parts
   whose footprint centroid lies inside.
6. **Office standard first:** read layers and favorites (`GetFavoritesByType Morph/Mesh`). German
   template had "60 Nachbarbebauung", "60 Urgelände", "60 Gelände", "60 Grenzen",
   "00 Hilfskonstruktion" and favorites "Modellkörper" (Morph), "Gelände 1m" (Mesh) — use them
   instead of new layers. Put the LoD2 copy of the project building on the helper layer as reference
   only; it is modelled properly from the plans.
7. **Morphs:** `CreateMorphs` with `favoriteName`, `layerIndex`, `floorIndex:0`, `basePoint` = first
   vertex (z 0), `body:{bodyType:"Solid", vertices (relative to basePoint), polygons:[{vertexIds}]}`.
   Dedupe vertices (round to mm), drop the closing ring point and repeated indices. One test building
   first, compare `Get3DBoundingBoxes` with the source min/max, then batches of 20 (92 in 1.5 s).
   Expect some bodies with `isClosed:false` (LoD2 T-junctions); they render fine — report the count.
8. **Terrain:** `CreateMeshes` with the rectangle of the 5 m grid as `polygonCoordinates` (3D) and every
   interior grid row as one `sublines[]` entry; `level:0`, `skirtType:"SolidBodyWithSkirt"`. Then
   `ModifyMeshes {ridges:"AllSmooth", showLines:false}` so the plan is not covered in grid lines.
9. **Aerial picture:** stitch/crop the DOP tiles with PIL to the square (jgw origin is the pixel centre:
   corner = origin ∓ 0.1 m), save JPG, send as `imageData` base64 to `CreatePictures` (no file transfer
   to the Archicad host needed; 1500 px ≈ 600 KB is fine), `anchorPoint:"BottomLeft"`, width/height in m,
   `floorInd`, `layerIndex`. **Draw order:** mesh `drawIndex 1`, picture `2`, morphs above
   (`SetDetailsOfElements`) — otherwise the mesh cover fill hides the picture in plan.
10. **Parcel line:** `CreatePolylines` on the boundary layer (no `id` — polylines have no Element ID).
11. **Georeference:** `SetGeoLocation` — `surveyPoint.position` = origin E/N/NHN,
    `positionInProject` 0/0/0, `geoReferencingParameters` (EPSG:25833, ETRS89, DHHN2016, UTM 33N,
    xAxisAbscissa 1 / Ordinate 0, scale 1); `projectLocation` lat/lon of the origin and
    `north = radians(90 + meridian_convergence)` (pyproj `Proj(...).get_factors(lon,lat)`;
    about −1° west of 15° E), so sun studies use true north. Read back with `GetGeoLocation`.
12. **Trees (include them by default — the user expects a context model with trees):**
    - Resample bDOM and DOP to a 0.4 m grid over the square, DGM bilinear (`scipy.ndimage.map_coordinates`);
      chm = bDOM − DGM.
    - Candidates: chm > 3 m, outside LoD2 footprints buffered 1.5 m, `binary_opening` ×2. **No greenness
      (ExG) filter** — it drops red-leaved trees (copper beech) and dark conifers; height alone is enough.
    - Gaussian σ≈1.2 px, local maxima in a 3.2 m window above 4 m; crowns by `ndi.watershed_ift` on the
      inverted chm with the peaks as markers; drop crowns < 7 m² or height < 4.5 m; diameter =
      2·√(area/π) clamped 3–16 m; then suppress a tree whose centre lies within 0.45·(mean diameter)+0.8 m
      of a larger one (removes nested duplicates). ~240 trees on 300 × 300 m.
    - Draw red circles on the DOP crop and let vision check hits/misses before placing anything.
    - Place with `CreateObjects` `libraryPartName:"Konzeptioneller Baum"` (Conceptual Tree Model; Tapir
      3.0.0 keeps the absolute `coordinates.z` = DGM height, there is no `offset` number), layer
      "60 Pflanzen außen", parameters `A`=`B`=`widthGreen`=d, `ZZYZX`=H, `heightTrunk`=clamp(0.35·H,1.5,6),
      `heightGreen`=H−trunk, `diamTrunk`=clamp(H/50,0.2,0.8). One test tree, then batches of 40.
    - Verify: bounding box zMax = z+H and width = d for every tree (5 cm).
    - Tag every tree's Element ID with its source ("Baum bDOM h.. d..", "Baum kahl ALS2018 …",
      "Baum Waldfüllung …") so the user can select/hide one group via Find & Select.
12b. **Leafless trees (offer by default):** image matching sees no crown for trees still bare at the
    flight, so the bDOM step misses them (parks, old solitaires). Fill them from the winter ALS:
    - laspy + lazrs, `chunk_iterator`, keep points in the square with class ≠ 2 (ground) and ≠ 7;
      `np.maximum.at` into the same 0.4 m grid, minus DGM, clip 0–40 m, `grey_closing(size=3)`.
    - Candidates: winter chm > 2.5 m, outside buildings, and **not under dense summer canopy** —
      use `binary_opening(summer_chm > 3, iterations=2)` dilated ×2, NOT plain `summer_chm > 3`: bare
      crowns leave scattered 10–18 m spikes in the bDOM that otherwise mask exactly the trees sought.
    - Peaks: Gaussian σ 2 px, 5 m window, > 5 m; watershed crowns; keep area ≥ 10 m², h ≥ 6 m,
      d clamped 4–16 m; require ≥ 1 % summer spikes (> 3 m) inside the crown (some branches matched →
      tree still stands); skip if closer than 0.6·(sum of radii) to an existing tree.
    - Risk to state: a tree felled between the ALS and the DOP flight can still appear. ~35 on 300 × 300 m.
12c. **Forest backdrop (offer by default):** closed forest is only 60–75 % filled by single-tree
    detection. Take summer canopy (chm > 3, outside buildings, opened ×2), components ≥ 600 m²,
    eroded 1.5 m; hex grid 6 m with ±1.2 m jitter (fixed seed); height = 3 m max filter of the chm,
    d = min(7, 0.5·H+1); keep a point only if farther than 0.85·(sum of radii) from every existing
    tree (0.75 overfills, 0.95 leaves gaps). ~60 on 300 × 300 m. Call it backdrop, not trees.
    - Check 12b/12c on one DOP image with one colour per source before placing; crop suspicious spots
      and look again (vision on the full 1500 px image misplaces coordinates by tens of pixels).
    - Tell the user: closed forest is a backdrop, a few hits are hedges; crowns over streets are real
      overhangs; it is no tree survey.
13. **Verify:** counts per type; every morph's bounding box against the source (tolerance 1 cm);
    building base z minus DGM z at the footprint centroid (median ≈ −0.1 m, nothing floating);
    floor-plan image (`ZoomToElements` on the picture + `SaveCurrentWindowAsImage`) checked for
    offset/rotation/mirroring. Roof overhangs of 1–3 m beyond the morphs are normal (morph = ALKIS
    footprint, DOP = roof view, not true-ortho). Check `GetCurrentWindowType` before every
    `SaveCurrentWindowAsImage` — the user may have switched to 3D, and the image then shows 3D, not
    the plan. After switching windows for checks, switch back to the window the user had in front.
    If the mesh is not visible in a 3D image, say so and ask the user to look (white top surface on a
    white background vs. a hidden layer/filter cannot be told apart from the image).
14. **File it:** data + Readme (sources, dates, licence, origin, layers, limits) into the project's
    Grundlagen folder in the cloud; scripts and a GUID log stay local. Do not save the .pln unless asked.

## Limits to tell the user

LoD2 roofs are schematic, dormers/overhangs/small outbuildings partly missing; trees are derived, not
surveyed (steps 12–12c); ALS and DGM can be years older than the buildings and the DOP.
