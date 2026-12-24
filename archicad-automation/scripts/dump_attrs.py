# Read-only inventory of attributes, properties, classifications and view settings of the open project.
# Runs inside hidden_ac_steps.py as a {"py": "dump_attrs.py"} step (tapir/api/res/save/L in scope).
# Never changes anything. Result lands in res["inventory"]. Usage/index commands need AC27+.
TYPES = ["Layer", "LayerCombination", "Line", "Fill", "Composite", "Surface", "BuildingMaterial",
         "Profile", "ZoneCategory", "PenTable", "MEPSystem", "OperationProfile"]
DETAIL = {
    "Layer": ("GetLayers", "layers", ["isHidden", "isLocked", "isWireframe", "intersectionGroupNr"]),
    "Line": ("GetLines", "lines", ["lineType", "period", "height", "scaleWithPlan"]),
    "Fill": ("GetFills", "fills", ["subType", "scaleWithPlan", "useForWalls", "useForDraft", "useForCover",
                                   "horizontalSpacing", "verticalSpacing", "angle", "percent"]),
    "Composite": ("GetComposites", "composites", ["useWith", "skins"]),
    "Surface": ("GetSurfaces", "surfaces", ["materialType", "surfaceColor", "transparency", "fillId", "texture"]),
    "BuildingMaterial": ("GetBuildingMaterials", "buildingMaterials",
                         ["id", "manufacturer", "description", "connPriority", "cutFillIndex", "cutFillPen",
                          "cutFillBackgroundPen", "cutSurfaceIndex", "thermalConductivity", "density", "heatCapacity"]),
    "Profile": ("GetProfiles", "profiles", ["useWith", "width", "height"]),
    "ZoneCategory": ("GetZoneCategories", "zoneCategories", ["categoryCode", "color", "stampName"]),
    "PenTable": ("GetPenTables", "penTables", ["isActiveForModel", "isActiveForLayout", "pens"]),
    "MEPSystem": ("GetMEPSystems", "mepSystems", None),
}
inv = {}
def safe(name, fn):
    t0 = time.time()
    try:
        inv[name] = fn(); L("inv", name, "ok", round(time.time() - t0, 1))
    except Exception as e:
        inv[name] = {"exception": repr(e)[:400]}; L("inv", name, "EXC", repr(e)[:200])
    res["inventory"] = inv; save()

safe("addOnVersion", lambda: tapir("GetAddOnVersion"))
safe("productInfo", lambda: api("API.GetProductInfo"))
safe("projectInfo", lambda: tapir("GetProjectInfo"))
for ty in TYPES:
    safe("hdr_" + ty, lambda ty=ty: tapir("GetAttributesByType", {"attributeType": ty}, 900))
    hdr = inv.get("hdr_" + ty, {})
    ids = [{"attributeId": a["attributeId"]} for a in hdr.get("attributes", [])] if isinstance(hdr, dict) else []
    if not ids:
        continue
    if ty == "LayerCombination":
        safe("det_" + ty, lambda ids=ids: tapir("GetLayerCombinations", {"attributes": ids}, 900))
    elif ty in DETAIL:
        cmd, key, fields = DETAIL[ty]
        out = []
        for i in range(0, len(ids), 200):
            p = {"attributeIds": ids[i:i + 200]}
            if fields: p["fields"] = fields
            r = tapir(cmd, p, 900)
            out.extend(r.get(key, [r]))
        safe("det_" + ty, lambda out=out: out)
safe("attributeIndexes", lambda: tapir("GetAttributeIndexes", {"attributeTypes": TYPES}, 300))
safe("unused", lambda: tapir("GetUnusedAttributes", {}, 1800))
safe("properties", lambda: tapir("GetAllProperties", {"includeAvailability": True}, 900))
safe("classificationSystems", lambda: tapir("GetAllClassificationSystems", {}, 300))
safe("graphicOverrideRules", lambda: tapir("GetGraphicOverrideRules", {"includeCriterion": False}, 300))
safe("graphicOverrideCombinations", lambda: tapir("GetGraphicOverrideCombinations", {}, 300))
safe("modelViewOptions", lambda: tapir("GetModelViewOptions", {}, 300))
safe("renovationFilters", lambda: tapir("GetRenovationFilters", {}, 300))
fav = {}
for et in ["Wall", "Column", "Beam", "Window", "Door", "Object", "Lamp", "Slab", "Roof", "Mesh", "Zone", "Stair",
           "Railing", "CurtainWall", "Shell", "Skylight", "Morph", "Hatch", "Line", "Text", "Label", "Dimension"]:
    try: fav[et] = tapir("GetFavoritesByType", {"elementType": et}, 120)
    except Exception as e: fav[et] = {"exception": repr(e)[:200]}
safe("favorites", lambda: fav)
