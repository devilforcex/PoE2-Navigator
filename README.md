# PoE2 Navigator · Windows 11 preview

A small, click-through journal for Acts 1 and 2 for a centred Path of Exile 2 map. A single manual F6 press can give a temporary bearing to a **visible English label**. No continuous tracking, route planning, icon recognition or undiscovered-map data. Bulgarian and English instructions share the original English game names.

**This product isn't affiliated with or endorsed by Grinding Gear Games in any way.**

## Install locally

1. Use Windows 11 x64, an existing standard CPython 3.13 x64 with venv and pip, Windows PowerShell 5.1 and Windows English OCR. No administrator access needed. The launcher checks D:\Python\Python313\python.exe first, then python.exe on PATH. It does not install Python, Windows features or system runtimes.
2. Place the contents of this branch directly in D:\Vault\PoE2-Navigator. Install.cmd and README.md must be at that level. In an empty folder, a checkout from PowerShell also works:

       git clone --branch main https://github.com/devilforcex/PoE2-Navigator.git D:\Vault\PoE2-Navigator

   The main branch contains the Act 2 preview. Do not clone over an existing installation. The tray tooltip includes a startup fingerprint of the application source and catalogues. Compare it with the following command from the project directory after an update. A mismatch means the running version needs a restart.

       .\.venv\Scripts\python.exe -B -c "from navigator.core import preview_id; print(preview_id())"

3. Double-click Install.cmd. The installer refuses other destinations. It creates .venv and .runtime/tmp, downloads hash-checked Windows wheels from PyPI, runs tests, and starts the program on success. PySide6-Essentials supplies QtCore, QtGui, QtTest and QtWidgets. No global installation, registry edit, startup task or PATH change. Close the app before reinstalling. The launcher opens Start.cmd for subsequent use.
4. Choose whether to monitor Client.txt. The default Steam location is on D:. Right-click the compass in the notification area to select a different Client.txt or disable monitoring. Only area events are used. With logging disabled or unavailable, the journal remains usable.
5. The first selection is Ominous Altars. Use the tray menu for a different quest, BG/EN, boss notes, the Ranger reference, switching sides, marking completion, and the 0–3 altar count. The count is manual. Reset it if your instance changes. Exit from the tray to release all hotkeys.

## Interactive addon panel

Press F10 or choose Open addon panel from the tray. The independent, topmost
window provides Journal, Character and Website tabs. Select a quest to preview
it; only the explicit Mark complete action changes its status. Undo restores
the previous progress. Press Esc or F10 to close the panel. Close it and return
focus to the game before pressing F6. Windowed/borderless mode is recommended;
exclusive fullscreen, physical DPI and real-game focus still need validation.
F10 is registered globally with the other keys while Navigator runs. If a
conflict is reported, open the panel from the tray instead.

The passive HUD and website share a black/red theme. From Website, explicitly
confirm opening the current profile on drusabot.pro. The browser removes the
URL fragment and asks before applying the profile. Browser extensions and
history may see the initial URL. Profiles larger than 24 KiB use JSON export
and import instead. To return from the site, save its JSON and import it as a
new local profile. No automatic account sync or game access is added.

## Hotkeys

| Key | Effect |
| --- | --- |
| F6 | With the game focused and panel visible, analyse a single frame. Map mode by default. |
| F7 | Cycle through unfinished entries or the active-only selection. |
| F8 | Toggle the current boss note. |
| F9 | Hide or show the overlay. |
| F10 | Open or close the interactive Navigator panel. |

These are global, non-repeating Windows hotkeys while the app runs. Conflicts are reported at startup. F7 and F8 show a hidden panel. F9 does not release the hotkeys. Use the notification area to quit.

## Review quest progress

To bring dashboard edits back to an existing character, choose **Characters
and profiles → Review quests from JSON**. Check both character names, the
changed rows at the top and the active-only checkbox. Saving replaces all
quest statuses and the filter on the current character. It keeps the local
name, build and altar count. Cancel discards the draft. Undo restores the
previous saved progress. Use **Import profile** to create a separate character
with the entire backup instead.

Right-click the tray icon and open **Journal · edit progress**. Set each known state to Active or Done. Leave uncertain entries Unknown. Save to persist locally. Enable **active only** to limit Next and Previous to your active entries. Without that filter unknown entries are included. Direct quest selection still allows review. **Undo last progress change** restores the previous quest statuses and filter for the current profile without changing the altar count.

Optional title lookup — choose **Next F6 · journal (full window)**, focus the game with the English quest list visible and press F6 once. This explicitly includes the full visible client area, including chat and any overlapping windows. Hide private content first. The next scan returns to normal map mode. Cancel the armed mode from the same menu.

Recognized titles in the selected act appear first with a star. For a partial list choose Add matches without replacing to stage only unique, unknown titles in this act while keeping all other statuses and the filter. A title shared across acts or specific to another act disables bulk replacement. Check shared titles manually. Verify their status against the game before saving. A star does not mean active or complete. Missing entries retain their status. Cancel discards edits. No account sync, background scans or quest inference from travel.

If the visible list contains all your active tasks, **Use only recognized
titles as active** stages a replacement for the active list. It keeps done
entries, changes unmatched active entries to unknown and selects active-only
navigation. Review partial matches and add any missed tasks before Save.
The button is unavailable when no unfinished titles matched. Cancel discards
the draft, and Undo restores the previous saved statuses and filter.

## Ranger build review

Import a PoB2 build and open **Characters and profiles → Character details**.
Enabled gems show their imported levels when available. For Ranger profiles
with Lightning Arrow, each selected group is compared separately with the
local reference. Level 15 is an editorial checkpoint for changing the
priority from the main attack to boss preparation. It is not a game
requirement. Verify available sockets, alternate support names and
requirements before making changes. No damage simulation is performed.

### Saved stats and passive route

Character details shows recognised PoB2 PlayerStat values from the exported
configuration. Resistances are compared only when all three elemental
values are available. These values may describe a planned build.

For Lightning Arrow Rangers, the Precision Salvo check follows one verified
branch of the selected tree in versions 0_4, 0_5 and 1_0. It reports the
next connected node only for an unbroken allocation from the entry
attribute. Weapon-set specialisation, unknown versions and inconsistent
allocations require manual review. Check the tooltip and available points
in game. No live tree or point budget is assumed.

### Sockets and runes

The selected item set shows recorded rune names and free slots. Only a
matching number of explicit S sockets and Rune lines with a literal None
entry establishes a vacancy. A missing row means occupancy is unknown.
When all three elemental resistances are available, the review suggests
lesser runes for the lowest elements on helmet, body armour, boots or
gloves with free sockets. Check ownership and the current in-game tooltip.
No stash access or rune replacement is performed.

## Compare items

Choose **Characters and profiles → Compare items**. Manually paste one
English item description on each side, current first. Compare shows the
candidate minus the current value for recognised pairs. Missing or
incomparable values use a dash. The dialog keeps no history.

Weapon DPS averages each listed damage range, sums the averages and
multiplies by the displayed attacks per second. It ignores skill scaling,
critical hits and conditional effects. Modifier lines are not applied again.
Check item class, socket contents, attribute requirements and any unsupported
lines manually. Resistance changes are percentage points on the items.
This tool does not calculate the character's capped resistances.

## Questions and answers

Open **Questions and answers** from the tray. The first entries describe
the current quest, boss, logged area and F6 state when opened. Search for
words such as `old quests`, `F6 arrow` or `Lost Lute` in any order.
The default list follows the current act and F7 filter. Searching also includes completed and filtered entries from that act, with their saved status. Explicit previews stay visible. This is local keyword
search. It does not submit queries, scan the screen or edit progress.
Open it again after changing the selected target or quest.

## HUD and character profiles

Open **HUD settings** from the tray to choose a corner, scale, opacity, target and shortcut visibility, or the compact layout. The HUD is click-through and does not take game focus. Use **Compact HUD** for a quick toggle. Windowed/borderless mode is recommended; exclusive fullscreen and DPI placement still need interactive validation.

Use **Characters and profiles** to create, switch, rename or delete local profiles. Each has its own quest statuses, selected quest, active-only filter and altar count. The first launch migrates the old journal into **Default** without deleting the legacy tables. Back up the database before upgrading if you need to return to an older version. The language, HUD and optional log settings remain global.

**Export profile** saves a versioned JSON backup, including any imported build and its source. **Import profile** creates a new profile and never overwrites an existing one. Keep backups private if your build contains personal notes. Export a PoB2 code separately with **Export PoB2 code**. Imported builds are read-only references: the character view shows available selected skill, equipment and tree labels, not calculated DPS or live game state.

## Import a PoB2 build

Open **Characters and profiles → Import PoB2 code / link**. Paste a PoB2 share code, XML, a local XML/text file, or a public HTTPS share link. Supported link shapes are:

- Maxroll PoE2 PoB share links: https://maxroll.gg/poe2/pob/ID
- pobb.in, pob.codes, PoE2DB, Pastebin and Rentry share links.

For a Maxroll guide, use its **Open in PoB** link or copy the PoB code. A guide or planner is not itself a PoB code. Mobalytics and poe.ninja do not authorize this app to use their internal build APIs; copy the code from the page instead. Some guides only offer a planner file, which is not supported. No login, cookies, scraping, background requests or bypass of access controls. A link is fetched once only after the user selects Preview; failures and redirects are not retried. External endpoints can change.

Sources: [Path of Building PoE2 share-link definitions](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/blob/dev/src/Modules/BuildSiteTools.lua), [PoE2DB public API](https://poe2db.tw/us/pob), [Mobalytics terms](https://mobalytics.gg/terms/), [poe.ninja API policy](https://poe.ninja/docs/api). Verify current provider terms before adding integrations.

## First run in Freythorn

Use windowed or borderless mode, English in-game labels, and a centred Tab map. Close inventory, chat and side panels. Focus the unobstructed game with the exact title Path of Exile 2 or Path of Exile 2 (64-bit). Press F6 once when a target label is visible. Keep other windows off the game during capture.

The compass looks for a single matching label in the central 72% of client width and 80% of height. It measures direction from the centre without testing walkability. The direction expires after 7.5 seconds and on zone or quest changes. An expired arrow prompts a fresh manual scan. Failed scan reasons remain visible until the next scan or a context reset, including hiding the panel or changing targets. F6 help includes the current status and area. Windows OCR is local and can take several seconds.

If several labels match, right-click the tray icon and choose **F6 target** to narrow the search, then return to the game and press F6. The selection resets on quest, zone, log or altar-count changes. The compass stays neutral for duplicate matches, missing labels and targets within 2.8% of the crop height from the centre. A panned map, an off-centre player or unrelated text can still give a wrong direction. See **F6 help** in the tray for troubleshooting.

The altar guide looks for Waypoint in town, Freythorn or Ritual Altar in Hunting Grounds, then Ritual Altar in Freythorn. Set the counter to 3 to switch to final arena/boss/skull labels. Collect and use the Gembloom Skull and return to Finn. Mark the quest complete manually. F8 shows the boss tip. The Ranger profile is a reference for Lightning Arrow and Lightning Rod, not live build detection.

## Privacy and troubleshooting

- Screen access occurs only after F6. One visible desktop crop (central map or explicitly selected full client for the journal) is passed in memory through OpenCV and Windows OCR over a local pipe. No network OCR, files or clipboard. A foreground title check is a guard, not identity verification. Other windows covering the client can be captured.
- Optional read-only log polling every 2.5 seconds looks for named entries or generation codes. Only the latest known zone is shown. Unmapped Act 1 and 2 codes remain codes. Other acts can show '?'. The log may describe an earlier session. The monitor never triggers capture.
- .runtime/journal.sqlite stores local profiles, progress, imported build XML, settings, log path and a refreshed quest catalogue. No game files are edited. Back this up with the app closed. Removing the project removes all local app state.
- If the OCR test fails, check whether English OCR is already present in Windows. The installer does not add language packs. On a black frame, try borderless mode on a single display. If a key is reserved by another app, exit the conflicting app and restart. For diagnostics, run .\.venv\Scripts\python.exe -B main.py from the project directory.
- Test with .\.venv\Scripts\python.exe -B -m unittest discover -s tests -v. A Python without Qt/OpenCV can run the standard-library and Windows OCR tests only. See PROJECT_MEMORY.md for evidence and limits.

## Data provenance

Reviewed 2026-12-31. The journal includes 21 distinct quest names, grouping duplicate variants of Secrets in the Dark and Blank Runes, plus three optional permanent-bonus encounters. Event, league and Shadow-specific entries may be absent from your instance. The order is a checklist, not a dependency graph. Text is original and condensed. Treat the current in-game tracker as authoritative.

- [GGG developer policy, overlay guidelines and API scope](https://www.pathofexile.com/developer/docs)
- [GGG Terms of Use, section 7](https://www.pathofexile.com/legal/terms-of-use-and-privacy-policy)
- [PoE2DB Act 2 quest catalogue](https://poe2db.tw/Act_2) and [campaign routes](https://pathofexile2.tools/campaign/act-2)
- [PoE2DB Act 1, areas, rewards and quest identifiers](https://poe2db.tw/us/Act_1)
- [Metaroad quest list](https://metaroad.gg/poe2/database/quests?c=Act+1) and [The Hunt Begins](https://metaroad.gg/poe2/database/quests/the-hunt-begins)
- [Act 1 route and conditional encounters](https://guiapoe2.com/en/guias/campana-poe2-acto-1-misiones/)
- [Ominous Altars](https://www.poe2wiki.net/wiki/Ominous_Altars) and [Freythorn walkthrough](https://allthings.how/path-of-exile-2-freythorn-king-in-the-mists/)

Independent preview, no guarantee of game compatibility or official approval. Check current policies before use.

Use tray > Act to select a chapter. With log monitoring enabled, Auto-advance to Act 2 follows an Act 2 zone on startup or during travel. Returning to an Act 1 zone never rolls the selection back. Choosing either act manually disables auto-advance for that profile until re-enabled in the same menu. This local preference is excluded from JSON exports. This does not complete quests. Journal review (including JSON), F7, counts and title matching are scoped to the current act. The active-only filter applies across acts. Act 2 includes nine route guides, eight event prompts and two journal-only references. The [area table](https://poe2db.tw/us/Quest) maps 21 Act 2 codes. Unmapped codes cannot provide named-zone hints. A quest without map labels skips normal F6 capture. Manual journal scans still work.

Item comparison checks explicit Requirements blocks and inline Requires: Level 21, 40 Dex entries against the selected PoB2 snapshot. It highlights changes to a lowest elemental resistance when all three are known. Missing item bonuses remain unknown. No post-swap totals or equip eligibility are inferred.

For a Lightning Arrow Ranger, the character view can suggest the next node toward Primal Sundering (elemental attacks) or Escape Velocity (evasion and movement) alongside Precision Salvo. Only continuous prefixes from the recorded anchors are considered. Counts describe nodes remaining along that route, not available points or a shortest path. Check the current tree before spending.

Map and journal recognition respect Windows OCR line boundaries. A shorter alias within the same matched label does not create a second target. Separate matches still suppress the arrow.

Hover over the tray icon for the running version. Choose Restart Navigator to reload local changes when idle. A restart closes the overlay and releases hotkeys and the instance lock before starting the same interpreter. Pending one-shot scans are discarded. Older versions require Quit followed by Start.cmd.

Earning Passage starts with the Hyenic Raiders tracker objective. It has no confirmed corresponding map label. Use F6 target to select a visible Checkpoint as a landmark only, or explicitly select Rathbreaker or The Ardura Caravan for later steps. Target selection resets on zone or quest changes and never marks progress.

In journal review, set an entry to Active and pick it under Show after saving to change the HUD target. Only active quests in this act appear. The default keeps the current target if eligible. Save applies status and selection together. Cancel discards both and Undo restores the previous saved state.

## Local GGG character response

Characters and profiles > GGG API character · local JSON opens an existing authorized Get Character response (UTF-8, up to 4 MiB). Select the response wrapper containing character, not a token, profile backup or list of characters. This preview reads only the selected file. It does not authenticate, fetch, upload, update a profile or mark quests. It shows reported equipment, skills, socket counts, socketed item types, rune modifiers, passive IDs, specialisations and quest bonuses when present. Socket counts do not indicate availability. The [reference](https://www.pathofexile.com/developer/docs/reference) describes inventory as PoE1 only. Live account access requires a registered client and account:characters authorization. Check [registration availability](https://www.pathofexile.com/developer/docs) before pursuing it.

## Official passive links

Use Characters and profiles > Compare passive trees. Paste an official https://pathofexile2.com/game/passive-skill-tree/ link and optionally a second target link. The local [version 7 decoder](https://www.pathofexile.com/developer/docs/reference) compares node IDs, weapon sets and overrides. Format version does not identify a balance patch. No network request, profile mutation, point cost or route inference.

For two Ranger links, select the same verified game patch (0.5 or 1.0) only when known for both. The viewer suggests the next node on a continuous path toward Precision Salvo, Primal Sundering or Escape Velocity if the target contains that complete path. Ascendancy changes, overrides or weapon sets on that route suppress recommendations. Verify adjacency and available points in game.

PoB2 import previews reported stat changes, equipment names in matching slots, socket changes, skill groups and compatible passive sets. Choose New profile for a separate character or Update current build to keep quest progress. Check the displayed profile before updating. Undo build update restores one previous local snapshot, including an empty build. History is excluded from profile exports. The first 30 named slots can show literal numeric, socket and rune line changes even for identical item names. The minus and plus markers indicate removed and added text, including conditional effects, not calculated character totals. At most 12 lines per direction are shown per slot. Missing slots are distinguished from explicit empty slots.

## Opt-in cloud profiles

Sign in with Steam at https://drusabot.pro and open Cloud profiles. Create a
one-time pairing code, then open Characters and profiles → Cloud profiles in
Windows and paste it. Codes expire after 10 minutes; device access expires
after 30 days and can be revoked from the website. Windows protects its
device token with current-user DPAPI; it is not included in profile exports.

Upload the current profile explicitly as a new cloud profile, or select an
existing one and confirm an update. Downloads create a separate local profile
and never overwrite one. Stale versions are rejected rather than silently
overwritten. The website loads a single cloud profile into an untouched blank
page after sign-in; otherwise select and load it manually. Changes are never
uploaded automatically. The cloud limit is 512 KiB per profile; use JSON
export/import for larger builds. Steam sign-in identifies the account only;
it does not fetch PoE characters or grant game access.

### Server provisioning

The Vercel production project requires the sensitive environment variables
`NAVIGATOR_SUPABASE_PUBLISHABLE_KEY` and `NAVIGATOR_SYNC_SECRET`, plus
`NAVIGATOR_SUPABASE_URL`. Generate the server secret with a cryptographic
random generator (32 bytes, lowercase hex); store only its SHA-256 digest of
the decoded bytes in `navigator_private.keys.server_key_hash`. Never commit
or print the secret. The RPC fails closed until provisioned. The two SQL
migrations are applied in order. The private tables have RLS enabled and no
client table grants; only the guarded RPC is exposed.

## Visual build preview and HUD controls

The Windows HUD has a compact, separate control bar for Journal, Character,
Next, the current boss note when available, and HUD visibility. Collapse it
when space is tight. F6 remains the explicit one-frame scan, and F9 hides or
restores the overlay and controls. F7, F8 and F10 remain optional shortcuts.
Buttons operate Navigator only: they never send input to the game or capture
its screen. Windowed/borderless mode is recommended. Native Windows focus,
click-through and DPI behavior still need real-game verification under QA-03.

The Hero view presents the imported PoB2 snapshot as grouped skills,
equipment cards, saved stats and notes. Select a card to inspect its properties
and runes without expanding the grid. A base-type image is labelled separately
from a unique item's image.

Choose **Покажи игровите изображения** to load matching skill, support and item
images from the Poe2DB image CDN. The browser remembers this choice locally.
The CDN sees requested image paths and the visitor's IP address, not the
profile or account name. Images may be unavailable; a symbol is shown then.
See [art sources](ART_SOURCES.md). You may also select your own permitted PNG,
JPEG or WebP icons named after the exact gem or item. Local files stay in the
current tab and are never uploaded.

When the XML contains multiple skill sets, item sets or tree specs, the
variant controls preview explicit combinations. Named combinations last only
for the current tab and do not modify the imported profile. Saved PlayerStat
values belong to the original selection and are hidden for other combinations;
the site does not recalculate them.

For tree version 1_0, choose Load official tree or select the pinned official
GGG data.json file. Fetching occurs only on request, sends no profile or
cookies, and verifies the Git blob hash before use. The allocated-node list
and schematic tree highlight each other. Use the list for accessible selection,
the zoom buttons and dragging to navigate. Other versions, ascendancy nodes
and weapon-specific allocations are not silently combined. The exported node
set does not establish a leveling order. See the [GGG data exports](https://www.pathofexile.com/developer/docs/data).

Vercel Git deployments are enabled for main in web/vercel.json; other branches
are disabled. A successful production build publishes the web app to the
configured domain. Windows changes are distributed separately. Making GitHub
private does not by itself protect the live website.

## Item inspector and display sizes

Select an equipment card to open the read-only item drawer. It separates
recorded properties, requirements, tagged modifiers, item states and sockets.
Unknown or conditional lines remain visible without guessing their effects.
The original PoB text is collapsed by default. Close with the button or Escape;
focus returns to the selected card. On narrow screens the drawer is a bottom
sheet. Item values come from the imported snapshot, not live calculations.

The optional browser smoke test uses synthetic data only. Build with
`cd web && node build.cjs`, then from the repository root run
`node tests/browser-build-smoke.cjs` with Playwright and its Chromium browser
available in the project environment. Set `BROWSER=firefox` to test Firefox,
or `CHROMIUM_PATH` for an existing Chromium executable. The matrix covers
390×844, 768×1024, 1280×720, 1366×768, 1920×1080, 1920×1200,
2560×1440, 2560×1600, 3440×1440 and 3840×2160, plus 150% CSS zoom.
These are synthetic viewport checks, not physical monitor or in-game tests.

## Visual build review

The stage bar switches explicitly selected PoB skill, item and tree sets
together. Named combinations last for the current tab only. The inventory
view places unique known slots on a responsive schematic; switch to the list
or inspect unrecognized/duplicate slots separately. No priority is inferred.

Skill cards show only recorded metadata. The passive viewer can search the
allocated list and, when explicit bounded WeaponSet records are present, show
each record separately without merging it into the main tree. The review
section links to available data; it does not mark quests complete or calculate
new stats. The Windows pull-request workflow runs a synthetic browser check.

For a synthetic check of this draft, serve the repository locally with
`python -m http.server 8765 --bind 127.0.0.1` and open
`http://127.0.0.1:8765/tests/visual-draft-smoke.html` in a browser. The page
reports its checks without loading a profile or requesting external assets.

The visual viewer uses top tabs for **Инвентар**, **Умения**, **Пасивно дърво**,
**Показатели** and **Насоки**. Select a tab to show its content below. Use
Left/Right, Home or End to navigate from the keyboard. Image settings and
variant management are expandable; the selected tab stays open when changing
the preview stage.

Skill-group names are selectable buttons beside the details on desktop and
above them on narrow screens. The passive tree shows local schematic symbols
by default. Choose **Покажи игровите икони** in the tree to opt into matching
Poe2DB artwork; the same setting also controls item and skill images. The CDN
sees requested image paths and the visitor's IP, not the profile. Missing art
falls back to the schematic symbol.

In the passive tree, hover or focus a node to preview its details beside the
pointer or list. Click the node or **Задръж** to keep the panel open. Scroll
inside the panel for longer descriptions; press Escape or **Затвори** to
dismiss it. The panel stays within the viewport.

The **Насоки** tab shows review cards based on the saved build and the
currently selected journal entry. Resistance cards require all three recorded
elemental values; Ranger comparisons use the existing reference, not live
calculations. Open a card's section to inspect it. Journal links do not change
quest status, and a different preview stage does not recalculate stats.

The site header separates profile actions from navigation. Primary text is
white, secondary text is light grey, and red marks the active view and
primary actions. External destinations remain links; action controls are
buttons. The journal banner is shown only in the journal view.

Use **PoB2 код** to paste a Path of Building 2 share code or choose an XML/TXT
file. Preview first, then load the build into the current Navigator profile.
The profile name and journal progress remain unchanged. The undo bar restores
the previous build; use **Запази JSON** to keep the result. Decoding happens
locally and does not sign in to GGG or upload the code.
