# Tapir script palettes (ShowScriptUI) — rules that hold

For Python scripts that show an HTML page inside Archicad (`ShowScriptUI` / `GetScriptUIResult`,
Tapir ≥ 1.7; `scriptId`/`uiId` for several palettes since 2.0).

## Page ↔ script channel

- `window.ACAPI.SubmitResult(string)` writes ONE slot (`ScriptUIPalette::pendingResult` in
  `archicad-addon/Sources/ScriptUIPalette.cpp`); `GetScriptUIResult` consumes and clears it. A
  second submit before the script polls **overwrites the first silently**. Therefore:
  - send the whole state or one action per submit, with a sequence number (`folge`/`seq`);
  - block further submits in the page until the script re-shows the page (a `sent` flag reset by
    the reload);
  - in the script, ignore numbers ≤ the last processed one and report a gap (n > last+1) to the user
    instead of pretending all clicks ran.
- `ACAPI.ClosePalette()` only hides the palette (as does its ✕); the poll loop ends on
  `isOpen:false`. Right after `ShowScriptUI`, `isOpen` can read false for a moment — allow a
  start-up grace period before ending the loop. It stays false for good while the Windows screen
  is locked **or the Archicad main window is minimized** (`ShowScriptUI` still answers success):
  when the grace period runs out without the palette ever opening, tell the user (stderr + a
  message on the next show) instead of ending silently, and ask them to restore Archicad.
- Closing the palette ends the script, and Tapir's Stop button kills it without cleanup: all
  in-memory state (fetched data, assumptions, confirmations) is gone on the next start. Persist
  what the user decided **in the model, not in a file next to the output** (the user rejects
  side files: they get lost when the .pln is copied and other add-ons cannot see them): custom
  properties of the tool's own property group at the zones — a readable text property (mapped
  to IFC) plus a JSON property the tool reads back at start; project-wide parts at every heated
  zone. Write them only through an explicit "Save to Archicad" button with preview, all values
  in one undo step (`ExecuteCommands`, see SKILL.md batching), show "unsaved changes" in the
  footer, and treat what was read from the model as saved.
- Tapir has no command to start a palette script from outside. To relaunch one for a live check,
  run it the way the palette does — `uv run --script <script.py> --port <port>` — in the user's
  Windows session (scheduled task with an Interactive principal).
  A local script folder appears in the palette via `localFolders` in
  `%USERPROFILE%\Documents\Tapir\config.json` (write it without BOM).
- Do not pass `navigationDisabled: true` — re-shown HTML then does not load (community report).
- Escape every model-derived string (`html.escape`) and keep `</` out of inline JSON; never fill
  tables via `innerHTML` with raw names (`<`, `&` break them).

## Look: Archicad dialog style (community convention, Tapir Discord #share-a-script)

Community template "UIStyleTemplate" (tkinter by CarlosM, CSS port for ShowScriptUI by Pablo
Ferrer). Rebuild the values in your own CSS rather than copying the file unless it carries a licence
(shared files become MIT only once the Tapir bot files them as a GitHub issue):

- background `#F0F0F0`, Segoe UI 9 pt, title 11 pt bold, secondary text 8 pt `#6B6B6B`;
- sections as collapsible bands: `details.section > summary`, 22 px, `#D6D6D6`, small triangle,
  UPPERCASE bold title;
- label column + control rows; buttons 88×21; 6 px progress bar; status line coloured
  OK `#2E7D32`, warning `#B26A00`, error `#C62828`;
- footer: version `vX.Y.Z` bottom left (never in the title), buttons bottom right;
- Enter never runs an action that changes the model; changing buttons only after a preview.
- Upper-case band titles in Python, not with CSS `text-transform` — it turns formula symbols
  into capitals (θe → ΘE); keep words with Greek letters or `_` as written.
- Tooltips: a `title` on every input, button **and every value row**. Write them for an architect
  who has never done this kind of calculation: (1) what the value is in plain words, (2) why it
  matters for the result (direction of effect, e.g. "colder → higher heat load"), (3) where it
  comes from in Archicad's own wording, (4) what to do when it is missing or red; give typical
  values or class examples as `•` lists; the norm reference goes LAST. Several sentences with `\n`
  line breaks are expected — a bare norm citation ("TS Tab. 11") counts as no explanation.
  Buttons that read or change model state (re-read model, clear highlight, save) additionally say
  **why** they are needed, **what happens** (read-only or not, duration) and the **prerequisites**
  (view/layer combination, zones, materials). Leave out meta remarks about the report or who will
  check the value ("so the consultant can recalculate it", "appears in the printout") — the user
  finds them superfluous. Keep
  the texts in one module (de + en, same keys) and test a minimum length plus a line break for
  the technical keys (a length floor around 150 characters; higher floors reject good short
  texts). API command names (`GetGeoLocation`) are not a source for the user — name the
  Archicad dialog/field.
- **Show tooltips with an own page element, not the native `title` popup.** CEF draws native
  tooltips at the DPI of the monitor the palette is on and ignores the page zoom, so they come out
  much larger on a second monitor. Keep `title` in the HTML as the text source; a delegated
  `mouseover` handler moves it to `data-tip` (removes `title`, so the native popup never shows)
  and fills a fixed `#tip` div after ~450 ms (`white-space:pre-line` for `\n`, 8 pt, max-width
  ~340 px, clamped inside the window, hidden on `mouseout`/`mousedown`). Guard the IIFE with
  `if(!document.addEventListener)return;` so the node test fake still runs. A PrintWindow capture
  never shows hover states — verify hover in headless Chromium (below).
- Strip `title="…"` **and `on…="…"` handler attributes** before checking the visible HTML for
  formatting defects (e.g. doubled brackets) — tooltip text and JS calls like `send(f())` are not
  on screen.

## Input: selection lists, not typed keys

- Decisions with a limited set of answers (room type heated/unheated/outside, room use → set
  temperature, element type for a missing U-value, airtightness class, shielding) are `<select>`
  lists. Never make the user type internal keys (`u:fenster`, `raumart:<GUID>`): the user picks a
  kind first, only the fields of that kind are shown (CSS class per kind + a small `na_zeige()`),
  and the script builds the key itself and rejects values outside the lists.
- Rooms in a list show number + name from the model, sorted by storey/number. Room uses show
  their resulting value ("Bad, Dusche – 24 °C"); the model's own value still wins over a choice.
- Reasons come from a list of typical sources (site visit, existing documents, measurement,
  funding-body requirement, consultant requirement, standard value, estimate) plus "Other …"
  which reveals a free-text field; reuse the same reason widget everywhere a reason is required.
  The name is prefilled from the user field.
- Lay forms out as a two-column grid (`grid-template-columns: 8.5em 1fr`, controls
  `width:100%`, free-text field in column 2 under its list, buttons indented to the field
  column) — inline label+control rows look ragged next to Archicad's dialogs.
- The palette is ~520 px wide: list items with value + reason + status + button are **blocks**
  (title and status on top, label/field grid below), never a 5-column table — the table
  overflows and squeezes the status column to one letter per line. Titles are readable phrases
  ("U-Wert für fehlende Bauteile: Fenster", "Raumart eines Raums: unbeheizt · 1 Raum"), never
  internal keys; existing values with few choices are lists too, an existing reason not in the
  list preselects "Other" with its text filled in.

## Lists the user confirms (assumptions, proposals)

- Split into two bands: **open** (on top) and **confirmed** (folded, with count). A confirmed
  entry leaves the open list immediately and stays changeable in the confirmed band — leaving it
  in the open list with an "unconfirmed" look after the click reads as "the click did nothing".
- Multi-select: a checkbox per open entry, one per group header (ticks all members; stop the
  click from folding the `<details>`), one "all"; above them ONE reason widget and ONE "confirm
  selected" button. Each entry is confirmed with the value currently in its row (so rows can be
  changed first); the script validates every entry before setting any (all or nothing).
- Creating an entry for several rooms: `<select multiple>` for rooms, same value for each,
  validate all first.
- Large groups (hundreds of proposed room types) stay grouped by value with folded member lists
  capped at ~50.

## Page state survives the redraw

Every action re-shows the whole page, so anything the user opened is lost unless sent back:
- give every `<details>` a stable key (`data-k="b:<band title>"`, `"g:<group value>"`); `send()`
  adds `{klapp:{key:open}, scroll:<content scrollTop>, dpr}` to every action; the controller stores
  them and the page renders `open` from the stored map (default per band) and restores
  `scrollTop` on `DOMContentLoaded`. Scroll the content container (`.inhalt`), not the document.
- Required-field errors say WHICH field is missing ("Begründung fehlt …" / "Name fehlt – Feld
  Bearbeiter oben"), never a combined "reason and name are required". Prefill the user name from
  the newest confirmation stored in the model. Append every rejected action with its sent JSON to
  a log file in the output folder — when the user reports an error you cannot reproduce, that log
  is the only evidence.

## Progress during long actions (reading a large model takes minutes)

- The reader takes an optional `fortschritt(text)` callback: "n/N step" before each step plus
  counts inside batched steps ("Bauteile 200 von 1.234", called per `GetDetailsOfElements` batch).
  Keep N equal to the number of `weiter()` calls and assert first = "1/N", last = "N/N" in a test.
- The controller writes the text into the status line and redraws the palette with
  `ShowScriptUI` (same `uiId`), throttled (≈2 s, injectable clock) because every show rebuilds the
  page; a redraw failure must not abort the action.
- While the action runs, redraws must stay locked: a state flag (`laeuft`) renders
  `<body class="busy laeuft">` and the JS sent-flag already `true`, and the CSS shows the status
  text instead of the generic "please wait". Otherwise a redraw re-enables buttons mid-action and
  the single `SubmitResult` slot loses or reorders clicks.
- Set and clear the flag in the shared entry point (`einlesen()`), not only in the button
  handler — other actions (calculate) call the same reader. Call readers that lack the new
  parameter (old fakes) without it on `TypeError` naming that parameter.

## Size: CEF scaling differs from Archicad (measured AC26, Windows 150 %)

- Inside the ShowScriptUI palette CEF reports `devicePixelRatio` 2.25 at Windows 150 %, so 9 pt
  text renders 1.5× larger than Archicad's own palettes (cap height ~17 px vs ~12–13 px). Measure
  first: a probe page that submits `devicePixelRatio`, `innerWidth`, computed font size.
- `ShowScriptUI.zoomLevel` has no effect on AC26 (zoom API exists only from AC27). Fix in the page:
  pass the display scale from the script and set
  `document.documentElement.style.zoom = scale / devicePixelRatio` when they differ by >5 %.
  Verified on the 150 % primary monitor: zoom 0.667 gives Archicad's text size.
- **Use the scale of the monitor the palette is on, not the system scale.** Archicad 26 is
  per-monitor aware: a palette dragged to a 100 % second monitor reports 96 dpi there while
  `GetDpiForSystem()` still says 144, so a system-based zoom makes the text 1.5× too large. In the
  script: `SetProcessDpiAwarenessContext(-4)` (per monitor v2; a scheduled-task process reports
  96 without awareness), find the palette window by title AND a class containing `Palette`
  (`DGLeftPaletteClass`; the Tapir script list carries a static with the same title) via
  `EnumWindows` + `EnumChildWindows` (it can be a child of the main frame), then
  `GetDpiForWindow(hwnd)/96`; fall back to the system DPI when not found. Ask it on **every**
  redraw (a `skala_holen` callback in the controller), so moving the palette is followed on the
  next click. Also send `devicePixelRatio` with every action and log changes — it is the only
  evidence of what the embedded CEF did when the user reports a size jump.
- Avoid fixed `min-width` on body; grid value columns `minmax(0,1fr)`, `overflow-wrap:anywhere`,
  cap the source column — otherwise a horizontal scrollbar appears at the default width.

## Testing a palette without Archicad

- Build the page from a pure function of a state object; test the HTML (every input/button has a
  `title`, no `<form>`, no key handlers) with `html.parser`.
- Test the inline JS in `node -e` with a minimal fake `document`/`window.ACAPI` that records
  submits; prove the test bites by mutating the guard once (remove the sent-flag → test must fail).
  Name the probe's variables differently from the page's globals, or `var` re-declaration masks them.
  Run the node subprocess with a fixed locale (`env={**os.environ, "LANG": "C.UTF-8", "LC_ALL":
  "C.UTF-8"}`) — an unusable `LANG` inherited from the agent shell makes node segfault (exit 139)
  before any page code runs.
- Test every action also in the states that come BEFORE its usual prerequisite (e.g. "fetch
  climate data" before the model is read) and assert the **visible result in the HTML**, not only
  the status message — a success message over rows that still say "missing" is the typical bug
  when the view reads from an object that does not exist yet.
- Visual and interaction check in headless Chromium: write the built page to a file and drive it
  with Playwright (`uv run --with playwright python probe.py`; if Playwright's own browser is not
  downloaded, pass `chromium.launch(executable_path=<~/.cache/ms-playwright/chromium-*/chrome-linux64/chrome>)`).
  Replace `window.ACAPI` with a recorder before clicking, switch to the right tab first
  (`evaluate("reiter('…')")` — rows of a hidden tab cannot be hovered), then hover a row and
  assert `#tip` visible + text, select list options and assert which fields show, click the
  button and assert the submitted JSON. Screenshot full page and inspect it with vision for
  alignment. The final check still has to happen in Archicad (embedded Chromium, DPI scaling).
- For a reported click bug, run the **full round trip** in Playwright: build the page from the
  real controller, click, feed the recorded JSON into `controller.aktion(...)`, rebuild, reload,
  and assert the result on the new page (entry moved band, group still open, scroll kept). Also
  click every button of the tab once in a loop from a fresh state and print what each sends and
  what the controller answers — it finds handlers that send wrong or empty fields. Use the
  project venv's Python (with playwright installed) so the test helpers import.
- Live check in Archicad: capture the palette window itself with `PrintWindow(hwnd, dc, 2)`
  (`scripts/printwindow_capture.ps1`), which works even when another window covers it; a
  full-screen `CopyFromScreen` shows whatever is on top (often the chat app). UI Automation sees
  the palette frame but not the WebView content, so read texts from the image. Check the palette
  for a horizontal scrollbar and cut-off texts at its default width.
  Find the palette by enumerating the Archicad process's windows **and child windows** (a docked
  or second-monitor palette is a `DGLeftPaletteClass` child of the main frame; a top-level
  search by title misses it) with a per-monitor-aware process; the `DGBrowserClass` child is the
  page. Record each monitor's DPI and the palette's `GetDpiForWindow` when text size is in
  question. A capture that comes back uniformly one colour means the content is not drawable
  right now (e.g. locked session) — do not read it as an empty page.
- Getting the capture back over SSH: save JPEG on the host, write it as base64 **with line
  breaks** (`[Convert]::ToBase64String(bytes, InsertLineBreaks)`) into a file, then fetch it in
  chunks of ~100 lines (`Get-Content … | Select-Object -Skip n -First 100`) and compare the line
  count — long single lines and large stdout blocks arrive truncated. Verify the JPEG with PIL.
- For logic checks against the live model, prefer a read-only probe script run in the user's
  session (scheduled task, Interactive principal): it reaches Archicad's localhost port, whereas a
  plain SSH process may not.
