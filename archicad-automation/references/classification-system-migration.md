# Moving a project to another classification system (e.g. Archicad 26 → Graphisoft 2.0)

Goal: every element carries the class of the new template's system, no property value is lost, plans and schedules
show the same content, and the old systems can be deleted. Measured on Archicad 30 GER, Tapir 3.0.0.

**Convert the old system in place. Do not import a second system and move the elements.** Schedule criteria are
bound to the system's GUID, not its name: after a move, every schedule that filters by class is empty, without any
error, and geometry, stamp and property checks do not notice.

**Why setting a new class is risky at all:** the class decides which properties an element has. Removing the old
class deletes the values of every property that is not available for the new one, also without error.

## Before you start

1. **Inventory** (read-only): classes per element with `GetClassificationsOfElements` (all system ids), class names
   from `API.GetAllClassificationsInSystem` (recursive), hotlink membership from `GetHotlinkOwnersOfElements`.
   Pick the old system that most things refer to as the one to convert.
2. **Reference copy of the schedules**: publish a set with spreadsheet output (`PublishPublisherSet` with
   `outputPath`) and keep the xlsx files. `GetSchedules` returns neither rows nor criteria, so this is the only
   content check. Schedules outside the set stay unchecked: say so, or export the schemes and search them for the
   old name (`references/schedule-scheme-xml.md`).

## In-place conversion (order matters)

1. `UpdateClassificationSystems`: give the old system the template system's name, version, source, description, date.
2. `UpdateClassificationItems`: rename the items the new version calls differently (e.g. Kanal → Lüftungskanal).
   Do it before the import, otherwise the import creates a second item and the elements stay on the old one.
3. `ImportClassificationsXml` with `systemConflictPolicy:"merge"`, `itemConflictPolicy:"replace"`: adds the missing
   items, existing GUIDs stay. There is no export command; build the XML from the template's inventory (System: Name,
   EditionVersion, EditionDate, Description, Source, Items › Item: ID, Name, Description, Children).
4. Compare the tree with the template: same ids, parents, names, descriptions; no GUID of an old item changed.
5. **Property availability**: for each custom property add the classes from (a) the template's availability and
   (b) the same-named classes of the other old systems (`UpdatePropertyDefinitions`, `availability:{add:[…]}`), and
   read it back. Properties that are not editable, not expression based and without availability belong to a hotlink:
   skip them, changing them always fails.
6. **Elements of the other old systems** (often all zones): show and unlock all layers first, because Archicad refuses
   elements on hidden layers; set the new class, and remove the old one only when every new class was accepted.
7. **Building materials**: read with `GetClassificationsOfAttributes`; take the template's class by name, map the
   project's own ones by hand (parent class when the name is ambiguous) and list these for the user.

Elements, favorites, tool defaults, expression properties and override rules follow the renamed system by themselves;
read them back anyway. Tool defaults can carry absurd classes (roof = fire extinguisher): keep them 1:1 and ask.

## Gate before saving

Exactly one class per element and the right one; property values before = after (computed ones too); favorites,
defaults and rules only in the new system; layer states restored. Save under a new name, **reopen, publish the
schedules again and compare them row by row**, then run the normal stage gate. Only then call the stage verified.

Compare values on a sample (every 20th element of each group). A full read of ~18,000 elements took 16 minutes before
the change and over two hours after it. Print progress per block, so a slow run can be told from a stuck one.

## Deleting the remaining old systems

- Test on an unsaved file: `DeleteClassificationSystems`, then list the systems and compare values. Only the systems'
  own built-in properties (group `ClassificationSystemPropertyDefinitionGroup`) should disappear.
- A system used inside a `.mod` hotlink comes back at once. Change the classes in a copy of the module first.
  `OpenProject` refuses `.mod`, but a copy renamed to `.pln` opens normally. Import the new system there, classify,
  delete the old system, save, rename the saved file back to `.mod`. In the host: `ChangeHotlinkNodes`,
  `UpdateHotlinks` (use the node id returned by the first call), then delete the old systems. Element GUIDs and
  layers stay the same. The old, now unused node is gone after saving and reopening.
- IFC translator settings cannot be read (`GetIFCExportTranslators` gives names only): check with a trial export.

## When a separate system cannot be avoided

- **A look-alike system from an IFC hotlink**: same name and version as the template's, listed normally, only hotlinked
  elements use it, and every assignment fails (Tapir -2130312907, official API 6500). `dryRun` reports success, so
  test one real assignment on an unsaved file. Renaming another system to that name and version makes the look-alike
  disappear from the list, and the hotlinked elements read back in the renamed one.
- An imported system gets new GUIDs each time: look ids up by name, never store them.
- Things that then keep pointing at the old system: schedules (GUID), expression properties
  (`###Property:<system guid>###` in `expressions` of `GetAllProperties`), override rules ("<system> - <version>" in
  `criterionXML`, often fire protection; `ModifyGraphicOverrideRules` without `style`), favorites
  (export XML, replace system name and `EditionVersion`, import only the changed files with `OverwriteExisting`; the
  display text `valueDescription` of some list parameters is lost, the values stay), tool defaults
  (`SetClassificationsOfElementDefaults`).

## Module copy: align its attributes too

A `.mod` file carries its own attributes. If their names differ from the host's, `ChangeHotlinkNodes` /
`UpdateHotlinks` adds them to the host again (old surfaces, materials, fills). Module elements then use them, and
GDL objects that address attributes by index change as well. `GetDetailsOfElements`, bounding boxes, custom
property values and schedules do not show it.

- In the module copy: delete unused duplicates, then `RenameAttributes` so that index AND name equal the host's.
- Gate after every module change: attribute lists (index, name) before = after, also after a second
  `UpdateHotlinks`; and the built-in properties "Baustoffe (Alle)" and "Oberfläche (Alle)" of all elements
  before = after (about 5 min for 140,000 elements).
- An IFC export before/after, compared per object (type, property sets, values), finds this kind of change too.

