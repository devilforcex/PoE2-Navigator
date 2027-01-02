# Project memory

### Returning dashboard changes to an existing profile

Added explicit review of JSON quest statuses and active-only filtering.
The dialog shows the source and destination, lists changes first and
preserves the current character's build, altar count and identity. The
empty HUD state disables edits to a hidden selection. 51 local Windows
tests passed, including BG/EN review, save, cancel, undo and invalid JSON.
The live profile was not altered. Restart the running desktop instance
to pick up the new commands.

### Review visible titles as an active list

Explicit staging only. No status is inferred on scan. A user can select
matched unfinished tasks, preserve done entries, review missing tasks and
save active-only navigation. 50 local tests passed, including BG/EN empty
and completed-only scans, cancellation, save and undo. On the preceding
zone-poll revision, 20 mocked F6 repetitions passed and the synthetic OCR
benchmark recorded 20 correct bearings, median 941.48 ms and p95 1046.68 ms.
Live game OCR quality has not been measured.

### Zone refresh during slow OCR

Ran `python -B -m tests.benchmark_zone` on Windows with 20 synthetic log
replacements of about 1.93 MB each, a one-second simulated OCR task and
a 10 ms Qt timer. Before / after in ms: poll median 36.16 / 0.05, p95
38.30 / 0.08. Zone application median 36.16 / 3.08, p95 38.30 / 4.03.
The longest observed timer gap fell from 52.22 to 11.48 ms. These are
local synthetic samples, not in-game frame rates. 49 tests passed locally.

The worker has one outstanding read per controller. A changed or disabled
source discards its pending result. The bounded reader checks complete
candidate lines in reverse order. A gap beyond the 2 MB read window clears
the old area and discards the first fragment to avoid trusting partial chat.
An event outside that window cannot be recovered until a new event arrives.

### Windows HUD checks

Reproduced the altar bar being overpainted by the compass background
(filled sample #3e3d2d instead of #edc879). Moved it into the area row.
Compact mode now respects an empty filter and marks explicit completed
previews. 47 local Windows tests passed. The opt-in desktop smoke check
passed 16 cases each at Qt DPR 1 and 1.5 using a temporary copy of the
legacy journal. F6–F9 registration and release, tray availability, native
styles, bounds and opacity were checked. No in-game clicks, physical
monitor scaling changes or live map captures were tested.

### Equipment sockets

Checked the explicit Rune rows in PoB2 Classes/Item.lua and slot labels in
Classes/ItemsTab.lua at 66a0eb82fc49797a5cca1a7fa8eb23fea1099409.
See [rune reference](https://poe2db.tw/us/Rune). Only selected armour
with explicit vacancies and complete, unequal elemental values receives
suggestions. 45 local Windows tests passed. A read-only legacy database
copy migrated in memory and preserved selected entry, active/done sets
and altar count through a profile JSON round trip. No live gear verified.

### Saved stats and Precision Salvo

Reviewed PoB2 [tree data](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/tree/66a0eb82fc49797a5cca1a7fa8eb23fea1099409/src/TreeData)
for 0_4, 0_5 and 1_0. Confirmed connections in both directions and bonuses
along 63888 → 9275 → 5704 → 62166 → 19337. Checked PlayerStat serialization
and WeaponSet children against Modules/Build.lua and Classes/PassiveSpec.lua.
No runtime fetch. 44 Windows tests passed locally including missing values,
conflicting stats, non-default active tree, version and specialisation guards.
Synthetic profiles only. No verification of live stats or skill availability.

### Ranger build review

The character dialog now displays explicit gem levels and selected-set
support comparisons. Removed groups and disabled gems are skipped. Unknown
or ambiguous set IDs no longer select a different set. The level 15 split
is a guide preference. 42 local Windows tests passed, including synthetic
missing levels, inactive groups, truncated sets and both UI languages.
Actual player exports and in-game compatibility remain unverified.

### Manual item comparison

Added a local English item-text comparison dialog with BG/EN controls.
40 local Windows tests passed. Synthetic checks cover displayed weapon ranges, modifier double-counting,
resistance losses, missing stats, raw sockets and invalid input. No game
access or background clipboard reads. Actual item text variants require
validation before expanding the parser.

### Contextual help

The read-only tray Q&A uses a snapshot of the current selection, progress,
boss note, area, map labels and scan state. Other entries use catalogue
guidance. No new integrations. 36 local Windows tests passed, including
offscreen BG/EN searches, empty results, missing targets and journal privacy
guidance. Live tray behavior and actual map directions remain unverified.

### F6 capture timing on top of PR #6

Reproduced F8 showing the HUD during the 90 ms pre-capture delay in a
mocked snapshot. Defer showing it until capture restores visibility.
This does not establish the cause of the original direction report.
35 local Windows tests passed, including scaled geometry, stale result
delivery, simulated expiry and shutdown. The single manual capture test
also passed 20 consecutive times.

Run `python -B -m tests.benchmark_f6` in the project environment for a
synthetic 900 x 520 upper-left label with real Windows OCR and offscreen Qt.
20 local runs had zero misses and zero wrong bearings (expected -150 +/-10
degrees). Median / nearest-rank p95 in ms: delay 93.32 / 95.33, synthetic
copy 0.32 / 0.39, dispatch and preparation 45.43 / 77.82, OCR 870.62 /
934.70, matching and UI polling 31.03 / 31.79, total 1028.52 / 1105.27.
This baseline excludes live capture and physical display latency.
Real map, DPI and hotkey acceptance remain open.

### Quest review and filtering

F7 and Previous skip completed entries. Optional active-only filtering and
editable statuses share the existing local profile. The explicitly armed
next F6 reads one full client image locally to suggest visible English titles
for review. Default F6 retains the map crop. Neither OCR nor travel determines
status. GGG developer guidelines, reference and Terms reviewed before changing
capture scope. Character quest_stats describes passive rewards only.

21 local tests passed including synthetic Windows OCR, simulated single-shot
capture, BG/EN review, cancel/save, empty filter and database reopen.
Real quest layout, OCR accuracy and in-game focus transitions remain unverified.

### Zone guidance for The Lost Lute

The reported panel combined a quest destination with a town target. Optional
catalogue guidance now pairs zone-specific text with a matching heading. Town
offers Una and Waypoint. Farmlands excludes the area name. No inventory or
completion inference. Local suite passed 17 tests including both languages,
stale results after travel and unknown-zone fallback. Live map labels and
the updated panel in game remain unverified.

### F6 reliability changes

Supersedes nearest-label behavior. A unique match outside the centre is required.
Use the tray to narrow the target. Stale capture callbacks respect F9 and shutdown.
Local Windows results — 16 tests passed, including drawn arrows in eight directions,
BG/EN, absent and ambiguous targets and simulated cancellation. The mocked manual
capture test also passed 20 consecutive iterations with a bounded completion wait.
On a seeded synthetic 1382x864 BGRA buffer, 50 warm conversion samples gave
median/p95 of 8.75/9.50 ms with channel reorder and 0.23/0.27 ms directly,
with identical grayscale output. This excludes acquisition and OCR.
The user-reported in-game symptom remains unverified. Keep the interactive
matrix in ROADMAP.md open, including DPI, game focus and live label accuracy.

### F6 stability follow-up on 224f399

User reported missing or incorrect bearings in game. No live reproduction yet.
The mocked single-capture test failed three times in four consecutive local suite
runs with a missing angle after 420 ms. CI run 52883478732 passed. A timing issue
in the test is possible and does not establish the cause in game. See ROADMAP.md
for the regression and interactive acceptance plan. Documentation only.

## 2026-12-31 · Windows preview

Scope: independent, one-frame, user-triggered assistance. Support UI languages BG and EN, with English game labels. No gameplay control. Rules and dataset references are in README. Read project notes before changing the code.

- Core: versioned JSON → local SQLite catalogue and preferences. Selection, completion and Freythorn altar count are separate. Stable IDs preserve progress. Duplicate quest variants share a card. Three bonus encounters are distinct from the 21 quest names.
- Windows: global RegisterHotKey with MOD_NOREPEAT. One F6 entry point, foreground-title guard, bounded single BitBlt of the central area, local OpenCV and Windows OCR over stdin. Frames are ephemeral. Matching uses adjacent words, distance from centre and a stale-result guard. Arrow expires after 7.5 seconds.
- Zone tracking: optional tail of Client.txt, reading only and retaining the most recent area event. Both named entries and generated area codes are supported. Unverified codes such as G1_8 and G1_9 are deliberately left as identifiers. The initial local check resolved the most recent town area. No user log data is committed.
- Setup: standard CPython 3.13 x64, project-only venv, pinned win_amd64 wheels and local temporary storage. The production installer accepts only the dedicated D: destination. Hosted Windows checks use an isolated virtual environment under the runner checkout instead.

### Evidence and limits

- Local Windows: nine standard-library / Windows OCR tests passed, including a synthetic Ritual Altar image, rotation and truncation of test log data, missing labels, SQLite reopen, and rejection of installation on C:. GUI tests require project dependencies.
- Hosted Windows Server 2022: run 52883234302 passed all 12 original tests, including Qt offscreen rendering in both languages, synthetic OpenCV → OCR recognition and a mocked F6 acquisition. A subsequent change adds a thirteenth native message dispatch test and captures the scan version in a local variable. Check the latest PR run for its result.
- The development session could read the intended local directory but could not write there. No local dependency installation was performed. Windows 11 interactive tray, real hotkeys in the game, live capture, DPI placement, and first launch from the target folder remain acceptance items. No live quest completion or GPS is claimed.
- To continue, open the dedicated project directory with write access, check out the feature branch into the empty directory, run Install.cmd and check the interactive acceptance list. Never overwrite local changes.

## 2026-12-31 · HUD and local character profiles

- Added configurable click-through HUD position, scale, opacity, compact mode and optional target/shortcut labels. F6 remains an explicit one-frame action.
- Migrated the legacy journal into a local Default profile without deleting the old tables. Profiles keep independent progress, selection, filter and altar count. One-step undo restores the prior progress state.
- Added versioned profile JSON backup/restore and read-only PoB2 code/XML import/export. Public share links are allowlisted; no account login, cookies, background fetching or game-file access was added.
- A public Maxroll PoE2 share and a pobb.in share were successfully fetched in a local test. The Maxroll fixture also exposed a separate item-definition layout, now handled by the read-only summary. No public build data is bundled.
- The portable tests and Qt offscreen smoke test passed on Linux with a stub for Windows integration. [Windows CI run 53027048283](https://github.com/devilforcex/PoE2-Navigator/actions/runs/53027048283) passed all 32 tests. Interactive overlay placement, focus, opacity and real-game OCR remain to be verified.
- Mobalytics and poe.ninja internal build APIs are not used; their published restrictions are linked in README. Maxroll guide pages without a PoB share link or code are not imported automatically.

## Act 2 catalogue

Added 19 entries, act selection and scoped review, Q&A and progress. Tested initial G2 selection and manual override. Windows unittest discovery passed 53 tests. Live F6 and event routes remain unverified.

## Act 2 zone resolution

Mapped 21 codes from PoE2DB Quest and added eight Act 2 event prompts. Normal F6 skips capture when no label exists. Windows unittest discovery passed 54 tests with simulated zone changes. Actual label visibility remains unverified.

## Item context

Compare uses saved PoB2 level, attributes and weakest elemental resistances. Local tests cover partial snapshots, ambiguous requirements and missing bonuses. Real item format variants remain unverified.

## Alternative Ranger paths

Checked the pinned PoB2 TreeData source above for versions 0_4, 0_5 and 1_0. Confirmed direct links and bonuses along 63888 → 26068 → 37389 → 28061 → 35878 → 50884 and 35901 → 62464 → 17854. Synthetic tests cover each prefix, gaps, full paths and unsupported trees. No live allocation or optimality claims.

## OCR line boundaries

Reproduced a false east bearing from adjacent Mawdun and Mine tokens on different OCR lines. Retained line IDs in memory and shared the row matcher with journal review. A generated Windows OCR fixture checks all four quadrants, ambiguity and absence. This does not verify in-game alignment.

## Act transitions

Auto-advance now handles a later Act 2 event and defers during journal work. Manual mode persists per local profile. Synthetic tests cover repeated events, switching profiles, restart, travel back and an empty active filter. Live travel remains unverified.

## Contextual Q&A

Filtered default entries and stale map labels when F7 has no matches. Search includes hidden references with status. Confirmed BG/EN Act 2 empty selection, completed search, clearing search and missing label hints in the offscreen suite. 62 local tests passed.

## F6 scaled quadrant benchmark

The original single-target synthetic run passed 20/20 (total median 1021.12 ms, p95 1081.91 ms). The expanded benchmark cycles four labels across quadrants and checks identity and bearing within ten degrees. Each scale passed 20/20 with zero misses and wrong bearings. Times below are median / p95 in milliseconds.

| Scale | Frame copy | Prepare + dispatch | OCR | Match + UI | Total |
| --- | --- | --- | --- | --- | --- |
| 1.0 | 0.33 / 0.41 | 45.41 / 93.35 | 795.26 / 912.52 | 15.50 / 31.17 | 950.93 / 1096.72 |
| 1.5 | 0.71 / 0.96 | 45.44 / 61.20 | 818.78 / 896.85 | 30.71 / 30.96 | 1003.03 / 1066.45 |

All 62 tests also passed with QT_SCALE_FACTOR=1.5. Offscreen Qt and scaled synthetic frames exclude game capture and physical display latency. No speedup claim or live acceptance.

## Tray restart

Added a manual restart and preview version tooltip. Mock tests check busy guards, repeat requests, normal quit, lock release, launch arguments and failure messaging. Running game and older Navigator left untouched. Live restart remains unverified.

## Earning Passage correction

The player reported no arrow. The supplied example showed the raider objective and a visible Checkpoint, but neither configured later label. Local in-memory recognition located the landmark to the left. No frame or raw OCR retained. Separated initial guidance from manual landmarks and later targets. 65 local tests passed. Live F6 remains unverified.

## Partial journal review

One manual journal scan checks the combined catalogue to flag shared and other-act titles. The editable table stays act-specific. Additive staging skips ambiguous and completed entries and retains offscreen active quests. BG/EN tests cover cancel, save and undo using synthetic mixed lists. Live journal OCR unverified.

## Journal target selection

Confirmed Earning Passage by isolating right-side recognition results from the supplied image in memory. This was an offline check, not a live journal scan. Added explicit active-target selection in the journal transaction, including selection-only undo across restart. BG/EN tests cover cancel, save, invalidated selection and act boundaries.

## F6 outcome lifetime

Only successful bearings arm the 7.5 second timer. Expiry removes the angle and prompts a new manual scan. Neutral outcomes persist in memory until context reset. BG/EN tests check the help dialog, missing and ambiguous labels, centre, timeout, failure and target changes. Live validation remains open.

## Official character response preview

Reviewed GGG developer documentation, reference and terms. New application processing unavailable at review time. Implemented offline, read-only Get Character preview. Synthetic BG/EN tests cover optional fields, malformed nodes and item data. No live API access or real response verified.

## Passive links

Checked the GGG version 7 layout and official five-node example. Covered class mismatch, weapon sets, overrides, duplicate nodes, unsupported flags, host validation and truncated data. No personal tree tested.

## Official link route hints

Checked Ranger integerId 2 in pinned PoB2 TreeData for 0_5 and 1_0 and the class encoding in PassiveSpec.lua. Tested all prefixes in both languages and missing patch, gap, set and class guards. No live allocation tested.

## Build progress

Added explicit update alongside new profile import, with one local build restore slot independent of journal undo. BG/EN offscreen tests cover initial assignment and cancel. Synthetic tests cover reopen, duplicate update, separate journal undo, deletion, stats, equipment names and passive changes.

## Equipment differences

Checked itemId serialization in pinned PoB2 Classes/ItemsTab.lua. Compare bounded item lines as multisets, distinguish empty and absent slots, suppress ambiguous definitions. Tests cover repeated bonuses, conditional text, rune replacement, missing definitions and duplicate slots. Real snapshots remain unverified.

## Session checkpoint after PR #33

See ROADMAP.md for current priorities and outstanding live checks. Desktop reference f5ba717. Owner-only Sites revision d74d8a0 reached sign-in remotely. The matching clean local checkout rendered Act 1 and Act 2 with 24 and 19 entries, correct Earning Passage guidance and currency controls. No browser file import or authenticated deployment verified. Temporary local server stopped.

## DATA-01a

Optional fields now accept null or absence. An explicit empty socket list shows zero while an unknown count stays omitted. An independent reviewer checked the GGG schema. 81 tests passed locally. DATA-01 remains open for an authorized real export. Live HUD check deferred while Navigator owns the hotkeys.

## WEB-02 and WEB-03

Local browser checks of Sites revision d74d8a0 used synthetic data only. Verified two hourly files, two leagues, duplicate-hour retention, no-match filter and clear. Document width matched scroll width at 383 and 416 CSS pixels. Desktop-generated profile imported into the browser. The JSON preview text passed desktop validation and matched the original after reimport in memory. No download or authenticated hosted session tested. Git now ignores default profile exports.

## REL-01 release review

Hold release. At review PRs #1 through #36 were open and mergeable, each with a successful check. Verified contiguous base/head OIDs and ancestry from origin/main through cc5f916. Independent startup review found the README clone branch 135220a lacked Act 2. Updated preview installation instructions and added a source/catalogue fingerprint excluding runtime data. No merge or release performed.

Baseline cc5f916 passed 81 tests per scale. Synthetic F6 total median/p95 ms: 1017/1285 at 1x and 1057/1314 at 1.5x. Preview 2a7cbd97f7 passed 82 tests per scale, 979/1126 and 1019/1081 respectively. Each run passed 20/20. These are offscreen samples. Fresh install, actual restart, Windows hotkey smoke and manual live bearings remain unverified. Running Navigator was left untouched.

## REL-03 consolidation

User requested consolidation on main and deletion of superseded branches. Verified 37 remote development tips reachable from 0558c05 with 40 commits beyond the original main. PR #37 CI passed. Preserve history by fast-forward and remove only verified merged refs. Live acceptance remains separate.

## JRN-01 full-window recognition

Run the project Python with `-B -m tests.journal_ocr` on native Windows Qt with English OCR. This opt-in test renders synthetic text in memory without capturing desktop pixels. Offscreen Qt rendered missing glyphs here, so the test checks the platform first.

At 1280x720 Windows returned Vimat Lies Sealed instead of What Lies Sealed. Global thresholding failed four frames and removing the contrast adjustment failed two. A journal-only whole-phrase alias corrected the one baseline failure without relaxing map matching. All 14 frames passed at 1280x720 and 1920x1080 combined, including blank and mixed-act lists. The independent main-based branch passed 83 tests at each of 100% and 150%. Real game typography and live journal review remain unverified.

## ACT-01 source and regression check

The [Act 2 index](https://poe2db.tw/Act_2) lists all 18 distinct names used by the 21 configured area codes. Three Halani Gates entries and two Deshar entries do not prove the suffixes. Confirm codes with paired opt-in zone events before changing aliases.

The eight extra prompts agree in scope with the index. The Trial of Time uses the Confluence, Ancient Beacons involves nearby monsters and The Runeseeker involves Runestones. Desert Omens and Ash and Bone depend on the journal's area list. A Call to Arms and Taming the Serpents point to Varric at the caravan. What Lies Sealed asks for a summon. Objective wording alone cannot establish visible map labels.

[The Forgotten Prisoner](https://poe2db.tw/The_Forgotten_Prisoner) (KillTheTraitor) and [Back in the Bottle](https://poe2db.tw/Back_in_the_Bottle) (DjinnHunter) have no actionable steps in the checked entries. Keep both neutral until the journal and a matching visible label establish a target.

84 tests passed at each of 100% and 150% offscreen after correcting a test literal damaged by shell encoding. New cases cover the five variant codes and both neutral quests after a manual landmark in both languages. These are synthetic inputs. Live NAV and ACT checks remain open.

## QA-01a native Windows checks

Preview b242626fd4 passed 16 isolated HUD cases per scale at Qt DPR 1 and 1.5. Verified visibility, quadrant, height, containment, native transparent and no-activate styles and 75% opacity for four corners, two layouts and both languages. The HUD-only command skips profile copying and global hotkey registration. The original process held the same lock before and after the test. Its start time predates the journal fix.

Synthetic F6 passed 20/20 per scale without misses or wrong bearings. Median and p95 in milliseconds were 940.70 and 1003.34 at 1x, 964.27 and 1109.14 at 1.5x. The combined suite passed 85 tests per scale. Actual game focus, click-through, text fit, hotkey release, tray restart and real bearings remain open.
Follow-up QA-01b: after the earlier instance exited, full Windows 11 smoke passed all 16 cases at each scale. F6-F9 registered in both processes and cleanup ran. Start.cmd then launched one Navigator process chain with a live lock owner. This was a cold launch, not a tray restart. Actual F6 input remains manual.
JRN-01a preview 4f9dca62bc. Before the fix a reopened City of Seven Waters remained visible instead of Earning Passage under active-only filtering. Selection now uses the same pending set as F7. File-backed controller tests reopen the database after cancellation, explicit selection and undo with mixed-act titles in both languages. All 87 tests passed at 1x and 1.5x. The dialog acceptance result is mocked. Live F6 and tray restart remain open.
REL-02: CI now exports tracked files to an absent installation directory on its disposable Windows runner and invokes install.py directly. Local tests.install_smoke passed on the existing environment with an isolated profile, offscreen Act 2 HUD, preview 4f9dca62bc and real second-process lock rejection. Message boxes are mocked in the child. No interactive first-run prompt, tray restart or hotkey release claim.
REL-02a Windows run 53192780266 confirmed install.py completed all 87 tests, dependency imports, offscreen HUD and duplicate rejection on preview 4f9dca62bc. Interactive Install.cmd and tray checks remain under REL-02.
QA-01c: python -B -m tests.restart_smoke passed on native Windows in BG and EN. The actual QAction and QProcess.startDetached ran in isolated profiles. The new process restored a2_water and language, then exited and released its lock. An early cleanup race was corrected by waiting for the interpreter and venv launcher. Dialogs and notifications were suppressed, the key map was empty and logs disabled. The live instance was unchanged. Interactive tray and hotkey handoff checks remain open.
WEB-04a public build checked locally. Only the HTML page, atlas, catalogue and markets scripts are included. No profiles, private data or desktop binaries. WEB-04 requires authenticated hosting access. No DNS or deployment changes. Act 3 deferred.
WEB-04 completed. Vercel deploys web from main in a separate project. Both aliases moved together. HTTPS www redirects to the apex. Verified the production title, 24 and 19 quests and Earning Passage. Previous project retained. DNS updates recommended by Vercel were not required for this cutover. Mobile-specific work deferred.
WEB-05: #42 production returned an anonymous session and reached the Steam Community sign-in page for the public domain. The official PoE 2 character link is present. Simulated OpenID checks passed. Live account confirmation remains unverified. Session cookies expire after eight hours or redeployment. No game data is obtained by Steam login.

## 2027-01-02 · HUD-02 / WEB-06

Added a black/red click-through HUD and an independent F10 overlay panel for
journal, local character actions and website handoff. The panel only changes
quest status after explicit confirmation by the user. It never sends input to
the game; F6 still requires the game to be focused and scans one frame.

The website uses the same palette. Windows can open an explicitly confirmed
profile as a bounded URL fragment; the web page removes the fragment before
offering acceptance. Larger profiles use JSON files. Returning to Windows
uses the existing JSON import. No account sync, price integration or new
dependencies were added.

Local evidence: 86 Python tests passed on Windows with offscreen Qt, plus
3 Node tests after the web build generated a temporary ignored session key.
Synthetic HUD and panel render checks passed. The offscreen Qt font backend
on this machine displayed missing glyphs, so visual acceptance requires a
normal Windows session. No real-game capture, focus, DPI or live browser
login was tested. CI and QA-02 remain separate gates.

### Verification follow-up and resume

The first 150% offscreen run exposed a test assumption on a small screen:
the requested HUD scale exceeded the available geometry. The HUD now keeps
its aspect ratio when constrained; the test samples the actual rendered scale.
After the correction, 86 Python tests passed at both 100% and 150%, and all
3 Node tests passed after the web build. The Windows CI workflow now checks
both scales and the web tests. Real-game QA-02 is still pending.

Resume: use main as the single long-lived branch. Keep at most one temporary
working branch per repository, merge verified work into main and retire
only merged branches. Do not discard unmerged work. The website and Windows
share the profile format, not a Steam/PoE account sync. No Rust/Go rewrite
or paid features are planned without measured evidence and an explicit request.

### Integrated verification

The unified work includes the prior journal/OCR branch (PR 39), which already
contains the source-check work from PR 38. After resolving the documentation,
workflow and smoke-test conflicts, 91 Python tests passed at 100% and 150%;
all 3 Node tests passed after the web build. The fresh-install smoke still
requires the CI-created project virtual environment. Real-game QA-02,
NAV-01 and NAV-02 remain open.

## 2027-01-02 · SYNC-01

Added explicit Steam-linked cloud profiles, one-time device pairing, current-user
DPAPI protection for Windows credentials, revision checks and a private
Supabase schema. The Vercel server uses a separately provisioned sensitive
key; the database stores only its SHA-256 digest. No user profiles were
uploaded during testing. The web page loads a single cloud profile only into
an untouched blank page after sign-in; uploads always require a click.

Local Windows tests: 96 Python tests at both 100% and 150%, and 4 Node tests
after the web build. Transactional SQL tests used synthetic identities and
rolled back; they covered cross-account isolation, pairing, revocation and
stale versions. The live Steam sign-in and device pairing still need owner
acceptance under SYNC-02. Do not treat the synthetic checks as a real login.

## 2027-01-02 · Visual build viewer research

Reviewed a user-supplied interface reference. Useful patterns: persistent contents and variants; equipment arranged by slot with item details; skill/support groups and act-based gem order; separate clear, rare and boss rotations; a zoomable passive tree with a leveling list and reciprocal node highlighting; staged ascendancy and story rewards. The guide also includes filters, FAQ, summary and a changelog.

These are design findings, not implemented features. WEB-07/08, TREE-02 and WEB-09 track the proposed scope and acceptance checks. Imported PoB2 data can supply selected-set names, gear text, node IDs and saved stats; visual assets, tree coordinates and ordered progression require separate permitted, versioned data. Do not equate an active gem with a passive node without an explicit relationship. No private recording, account data or third-party artwork is included.


## 2027-01-02 · Visual viewer and HUD controls

Implemented WEB-07/08, TREE-02 and HUD-03 in the preview. The viewer uses
safe text rendering, optional local raster icons, explicit PoB set selection
and session-only named variants. Alternate sets do not reuse saved stats.
The tree uses only a user-requested, hash-pinned official GGG export; no game
artwork or account data is bundled. The official 1.0.1 geometry was checked
against the PoB 1_0 node layout. Other versions and weapon sets are guarded.
The list and schematic share node IDs for reciprocal highlighting.

Local checks: 17 Node tests, a synthetic DOM integration smoke with the
pinned export and variant switching, and 45 selected Python tests (44 passed,
one skipped), including offscreen Qt/controller tests with Windows calls
simulated. The official export hash and 4,952 base nodes / 5,940 links were
verified locally. Native Windows focus, game click-through and DPI are not
verified; QA-03 remains open. No real profile or recording was included.

The owner approved releasing the current build. Vercel Git deployments are
enabled for main only; verify production deployment and the live domain.
GitHub visibility is independent of the live site. Do not publish game art, private profiles or source exports. Before any
commercial use or broader distribution, review GGG's current developer and
IP terms and any asset permissions.

Windows CI [run 53232296116](https://github.com/devilforcex/PoE2-Navigator/actions/runs/53232296116) passed 101 Python tests at both scales and 17 Node tests on the implementation commit. The following commit only records this evidence. No physical game focus or click-through test was performed.

## Equipment layout regression

The owner reported narrow, vertically compressed equipment cards when expanding an item. Replaced the incomplete named-area grid with bounded responsive tracks; expanded details span the row. The new CSS contract tests failed on the old layout and passed after the change. All 19 Node tests and the web build passed. Browser access to the local preview was unavailable, so live visual acceptance remains unverified.

## WEB-11: visual item and skill references

Added an opt-in artwork catalog based on the pinned RePoE PoE2 snapshot in
ART_SOURCES.md. It contains paths, not game artwork. A unique match is distinct
from a base-type fallback. Equipment cards use a separate inspector; raw PoB
text remains available on request. The browser sends no profile or referrer to
the image CDN. Visitors must enable the external images explicitly.

All 22 Node tests and the web build passed. Regenerating the catalog from the
pinned snapshot reproduced its contents. Six representative CDN image URLs
returned WebP responses. A production Chrome smoke test decoded skill, support and unique images and
opened the item inspector using a synthetic build. The full build, Firefox
and narrow layouts remain WEB-11a. Missing or ambiguous matches fall back.

## WEB-12: structured item inspector

The item drawer reads PoB tags before display, keeps unknown and conditional
lines, separates known properties and requirements, and distinguishes missing,
unknown, empty and filled sockets. Original text is collapsed. Rarity and
base names come from the imported item header; no stats are calculated.
A synthetic Firefox Playwright run passed ten viewport sizes and a 150% CSS
zoom case, including drawer bounds, stable cards, Escape and focus return.
An initial 150% test exposed a viewport-height overflow; inset-based sizing
fixed it. All 26 Node tests and the web build passed. Physical displays and
a full personal build remain unverified.

The Supabase catalog was verified as three RLS-protected rows: 1,842 bases,
1,387 gems and 507 uniques, at the pinned RePoE revision. It stores metadata
and paths, not image files. No Mobalytics pages or artwork were mirrored.
The viewer continues to use the bundled catalog without sending profiles.

Production verification: Vercel served merge 8b1b2b4 at drusabot.pro.
A synthetic Firefox profile opened and closed the live item drawer at
390×844, 1366×768 and 1920×1080. No account login or profile upload was used.

## Visual build review

The owner reviewed Mobalytics Desktop with a Lightning Arrow guide. The useful
patterns were level-stage selection shared by equipment, skills and tree;
slot-based equipment; grouped gems; and a zoomable tree. The in-game overlay
was not verified and is deferred. No game account was connected for review.

The visual build review adds explicit, session-only stage shortcuts; a responsive
slot map with list fallback and separate unknown/duplicate slots; recorded
skill labels, slot and weapon-set flags; passive-list search and separately
selectable, bounded WeaponSet records; and a review navigation section.
It does not infer a leveling order, calculate alternate stats, combine weapon
sets, upload profiles, modify Windows HUD, or access the game.

All 34 Node tests, JavaScript syntax checks and the web build passed locally.
The stage and equipment controls were tested with DOM doubles. The cloud
browser could not reach the local preview and the browser download was blocked.
The Windows pull-request workflow runs the synthetic visual smoke page in
headless Chrome at four viewport widths. Real PoB weapon-set semantics,
physical displays and in-game checks remain unverified.

## WEB-16: compact build navigation

The viewer now shows one section at a time using top tabs for inventory,
skills, passive tree, stats and guidance. Arrow keys, Home and End select
tabs; review shortcuts open the matching section. The selected section is
preserved when switching a build stage. Image settings and variant management
are collapsed. Node tests cover selection and keyboard targets; the Windows
workflow runs the synthetic Chrome smoke at four viewport widths.

## WEB-17 / TREE-05: navigation buttons and tree icons

The site navigation now uses distinct buttons. Skill groups have a
keyboard-accessible selector beside their details, or above them on narrow
screens. The tree draws original schematic symbols from recorded node text
when artwork is off or unavailable. Optional matching artwork uses only
validated skill-icon paths in the verified tree export and the existing
Poe2DB image opt-in. No game files or account data are read. Only a bounded
number of visible images is requested at a time; missing images fall back.
Sample public CDN HEAD responses were WebP; the browser smoke is run in CI.

## TREE-06: floating passive details

The tree no longer places node details below the canvas. A viewport-bounded
panel previews the hovered or focused node, can be pinned, and scrolls
internally when its text is long. Escape and Close restore keyboard focus
when the panel was focused. The panel flips at the viewport edge and
repositions on resize and page scroll. Synthetic Node and Chrome checks
cover placement, hover, internal scrolling, pinning and dismissal.

## GUIDE-01: contextual review cards

The guidance tab now prioritises a recorded weak elemental resistance when
all three values are available, names only explicitly empty armour sockets,
and compares supported Ranger skill groups against the existing reference.
Guarded tree hints and the currently selected journal entry, including its
existing boss note, link to their respective views. Journal information is
refreshed when the tab opens. No quest status, gear or build is changed, and
alternate-stage statistics are not inferred. Named item recommendations
remain out of scope pending verified reference data.

## UI-01: clearer site chrome

The site uses white primary text, neutral secondary text and red selection
accents. Header actions are native buttons; the external character link is
styled as a labelled link action. Navigation precedes the compact account
strip. The journal banner is shown only in the journal view, and journal entries
have distinct selectable cards. Responsive styling and palette checks are
covered by synthetic browser smoke and Node tests.

## WEB-18: local PoB2 import

The web viewer accepts a pasted PoB2 code or a local XML/TXT file. It
decompresses zlib data in the browser with size limits, rejects XML entity
declarations, and validates the build before enabling apply. Applying changes
only the current profile's build; the journal and name are preserved. A
single undo restores the previous build. No GGG request is made. Cloud save
remains a separate explicit action. Unsupported browsers can use XML instead
of compressed codes.
