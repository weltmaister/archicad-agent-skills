"""Compare a project's attributes with a newer version's template (offline, read-only).

Inputs are inventory JSONs written by dump_attrs.py (via hidden_ac_steps.py):
  project_json   the project opened in the NEW version with library migration (usage data only exists from AC27)
  template_json  the new version's template
  old_tpl_json   optional: the old version's template (adds 'auch in alter Vorlage' hint)

Writes zuordnung_attribute.json/.csv (+ .xlsx when openpyxl is installed) into --out and prints a count table.
Status per project attribute: AC_GLEICH (same normalised name) / AC_AEHNLICH (difflib >= 0.72, a proposal only)
/ OHNE_GEGENSTUECK. Decisions should be keyed by the attribute GUID: it stays the same across versions.

Usage: python3 compare_template_attrs.py project.json template.json [old_template.json] [--out DIR]
"""
import argparse, csv, datetime, difflib, json, os, re
from collections import defaultdict

TYPES = ["Layer", "LayerCombination", "Line", "Fill", "Composite", "Surface", "BuildingMaterial",
         "Profile", "ZoneCategory", "PenTable", "MEPSystem", "OperationProfile"]
TYPE_DE = {"Layer": "Ebenen", "LayerCombination": "Ebenenkombinationen", "Line": "Linientypen", "Fill": "Schraffuren",
           "Composite": "Mehrschichtige Bauteile", "Surface": "Oberflächen", "BuildingMaterial": "Baustoffe",
           "Profile": "Profile", "ZoneCategory": "Raumkategorien", "PenTable": "Stiftsets", "MEPSystem": "HKLSE-Systeme",
           "OperationProfile": "Nutzungsprofile"}
UNUSED_KEY = {"Layer": "layer", "Fill": "fill", "Surface": "surface", "BuildingMaterial": "buildingMaterial",
              "Composite": "composite", "Profile": "profile", "Line": "lineType", "PenTable": "penTable",
              "ZoneCategory": "zoneCategory"}
# Types Archicad's "Löschen und Ersetzen" / Tapir DeleteAndReplaceAttributes can replace
REPLACEABLE = {"Layer", "Line", "Fill", "Surface", "BuildingMaterial", "Profile", "ZoneCategory"}


def load(path):
    return json.load(open(path, encoding="utf-8"))["inventory"]


def headers(inv, ty):
    h = inv.get("hdr_" + ty, {})
    return h.get("attributes", []) if isinstance(h, dict) else []


def key(s):
    # Normalise: casefold, NBSP, typical office prefixes, punctuation. Adjust the prefix list per office.
    s = (s or "").replace("\u00a0", " ").casefold()
    s = re.sub(r"^(mw|wi|außenwand|decke|dach|boden)\s*\|?\s*", "", s)
    s = re.sub(r"[,|/()\-_.+]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def xl(v):
    # Excel refuses control characters (Archicad's own layer is named '\x14')
    return re.sub(r"[\x00-\x1f]", lambda m: "<%02X>" % ord(m.group()), v) if isinstance(v, str) else v


def compare(kol, tpl, old):
    unused = {t["type"]: {a["attributeId"]["guid"] for a in t.get("unusedAttributes", [])}
              for t in kol.get("unused", {}).get("attributeTypes", [])}
    rows, missing, summary = [], [], defaultdict(lambda: defaultdict(int))
    for ty in TYPES:
        a_new = {key(a["name"]): a for a in headers(tpl, ty)}
        k_old = {key(a["name"]) for a in headers(old, ty)} if old else set()
        idx_new = {a["index"]: a for a in headers(tpl, ty)}
        hit = set()
        for a in sorted(headers(kol, ty), key=lambda x: x["index"]):
            k = key(a["name"])
            uk = UNUSED_KEY.get(ty)
            used = "?" if uk not in unused else ("nein" if a["attributeId"]["guid"] in unused[uk] else "ja")
            target, score = None, 0.0
            if k in a_new:
                status, target, score = "AC_GLEICH", a_new[k], 1.0
            else:
                m = difflib.get_close_matches(k, list(a_new), n=1, cutoff=0.72)
                if m:
                    status, target = "AC_AEHNLICH", a_new[m[0]]
                    score = round(difflib.SequenceMatcher(None, k, m[0]).ratio(), 2)
                else:
                    status = "OHNE_GEGENSTUECK"
            if target:
                hit.add(key(target["name"]))
            same_idx = idx_new.get(a["index"])
            if status == "AC_GLEICH":
                action = "Vorlagen-Definition übernehmen (nach Name)"
            elif status == "AC_AEHNLICH":
                action = ("ersetzen durch Vorschlag (prüfen)" if ty in REPLACEABLE
                          else "prüfen: Typ ohne Löschen+Ersetzen")
            elif used == "nein":
                action = "löschen (unbenutzt, kein Gegenstück)"
            else:
                action = "behalten (eigen / alter Standard)"
            rows.append({
                "Typ": TYPE_DE[ty], "typ_api": ty, "Status": status, "benutzt": used,
                "Index Projekt": a["index"], "Name Projekt": a["name"].replace("\u00a0", " "),
                "Ordner Projekt": "/".join(a.get("folderPath", [])),
                "Vorschlag Vorlage": target["name"] if target else "", "Index Vorlage": target["index"] if target else "",
                "Ähnlichkeit": score, "auch in alter Vorlage": ("ja" if k in k_old else "nein") if old else "",
                "Index-Konflikt": ("Vorlage hat dort '%s'" % same_idx["name"]) if same_idx and key(same_idx["name"]) != k else "",
                "Aktion (Vorschlag)": action, "Entscheidung": "",
                "geändert": datetime.datetime.fromtimestamp(a.get("modificationTime", 0)).strftime("%Y-%m-%d"),
                "guid": a["attributeId"]["guid"]})
            summary[ty][status] += 1
            summary[ty][status + "_benutzt"] += used == "ja"
        for k, a in a_new.items():
            if k not in hit:
                missing.append({"Typ": TYPE_DE[ty], "typ_api": ty, "Index Vorlage": a["index"], "Name Vorlage": a["name"],
                                "Ordner Vorlage": "/".join(a.get("folderPath", [])),
                                "Aktion (Vorschlag)": "aus Vorlage anhängen"})
                summary[ty]["NUR_VORLAGE"] += 1
        summary[ty]["Projekt"] = len(headers(kol, ty)); summary[ty]["Vorlage"] = len(a_new)
    return rows, missing, summary


def write_xlsx(path, rows, missing, summary):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter

    def fmt(sh):
        for c in sh[1]: c.font = Font(bold=True)
        sh.freeze_panes = "A2"; sh.auto_filter.ref = sh.dimensions
        for i, col in enumerate(sh.columns, 1):
            sh.column_dimensions[get_column_letter(i)].width = min(48, max(8, max(len(str(c.value or "")) for c in col) + 2))

    wb = Workbook(); ws = wb.active; ws.title = "Übersicht"
    ws.append(["Typ", "im Projekt", "in Vorlage", "gleich", "davon benutzt", "ähnlich", "davon benutzt",
               "ohne Gegenstück", "davon benutzt", "nur in Vorlage"])
    for ty in TYPES:
        s = summary[ty]
        ws.append([TYPE_DE[ty], s["Projekt"], s["Vorlage"], s["AC_GLEICH"], s["AC_GLEICH_benutzt"], s["AC_AEHNLICH"],
                   s["AC_AEHNLICH_benutzt"], s["OHNE_GEGENSTUECK"], s["OHNE_GEGENSTUECK_benutzt"], s["NUR_VORLAGE"]])
    fills = {"AC_GLEICH": "E2F0D9", "AC_AEHNLICH": "FFF2CC", "OHNE_GEGENSTUECK": "FCE4D6"}
    for ty in TYPES:
        sub = [r for r in rows if r["typ_api"] == ty]
        if not sub: continue
        sh = wb.create_sheet(TYPE_DE[ty][:31]); cols = [c for c in sub[0] if c != "typ_api"]; sh.append(cols)
        for r in sub:
            sh.append([xl(r[c]) for c in cols])
            sh.cell(sh.max_row, cols.index("Status") + 1).fill = PatternFill("solid", fgColor=fills[r["Status"]])
        fmt(sh)
    if missing:
        sh = wb.create_sheet("Nur in Vorlage"); cols = [c for c in missing[0] if c != "typ_api"]; sh.append(cols)
        for r in missing: sh.append([xl(r[c]) for c in cols])
        fmt(sh)
    fmt(ws)
    wb.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project"); ap.add_argument("template"); ap.add_argument("old_template", nargs="?")
    ap.add_argument("--out", default=".")
    a = ap.parse_args()
    rows, missing, summary = compare(load(a.project), load(a.template), load(a.old_template) if a.old_template else None)
    os.makedirs(a.out, exist_ok=True)
    json.dump({"summary": summary, "rows": rows, "nurVorlage": missing},
              open(os.path.join(a.out, "zuordnung_attribute.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if rows:
        with open(os.path.join(a.out, "zuordnung_attribute.csv"), "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=";"); w.writeheader(); w.writerows(rows)
    try:
        write_xlsx(os.path.join(a.out, "zuordnung_attribute.xlsx"), rows, missing, summary)
    except ImportError as e:
        print("xlsx skipped:", e)
    print(f"{'Typ':24} {'Projekt':>7} {'Vorl.':>5} | {'gleich':>11} {'ähnlich':>11} {'ohne':>11} | nur Vorlage")
    for ty in TYPES:
        s = summary[ty]
        print(f"{TYPE_DE[ty]:24} {s['Projekt']:7} {s['Vorlage']:5} | "
              f"{s['AC_GLEICH']:4} ({s['AC_GLEICH_benutzt']:3} b) {s['AC_AEHNLICH']:4} ({s['AC_AEHNLICH_benutzt']:3} b) "
              f"{s['OHNE_GEGENSTUECK']:4} ({s['OHNE_GEGENSTUECK_benutzt']:3} b) | {s['NUR_VORLAGE']}")


if __name__ == "__main__":
    main()
