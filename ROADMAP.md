# PoE2 Navigator roadmap

## Resume here

**Current priority: visual build review (WEB-13–15, TREE-04, GUIDE-01).**
The web implementation covers explicit stage shortcuts, a responsive slot
inventory, skill metadata, separate recorded weapon-set lists and review
navigation. QA-04 requires browser and Windows CI verification before release.
Windows HUD and in-game overlay work is deferred
by the owner; QA-02/03 remain open, not passed. Cloud sync remains opt-in.
No paid features are planned.

WEB-18 adds a local PoB2 code/XML import with preview and reversible
application to the current profile. It does not connect a GGG account.

UI-01 refreshes the site chrome with white text, true-red accents, clearer
actions and a compact account strip. GUIDE-01 adds contextual review cards
without inferring game progress.

GUIDE-01 now provides contextual review cards for saved resistances,
reference skill comparisons, guarded tree hints and the selected journal
entry. Named item recommendations and broader authored guides remain planned.

TREE-06 moves passive-node details into a viewport-bounded floating panel.
Hover or focus previews a node; selecting it pins the panel for reading.

WEB-17 and TREE-05 improve visual navigation and passive icons. The viewer
shows skill-group buttons beside their details and uses bounded, opt-in game
artwork for tree nodes, with local schematic symbols as a fallback.

WEB-16 groups the visual build into compact tabs. Inventory is the default;
skills, tree, stats and guidance show only when selected. The PR workflow
checks the tab interactions and responsive layout with synthetic data.

Use this file as the task register. Keep detailed test evidence in [PROJECT_MEMORY.md](PROJECT_MEMORY.md) and usage in [README.md](README.md). The main branch is the installation source. Integration does not imply live acceptance.

## How to maintain this list

- Give each new task a permanent ID, priority, outcome and verification step before starting it. Append new scope to Planned.
- Move the row to Current when work starts. Record Failed with the actual symptom and a retry condition. Record Blocked with the dependency and a way to resume.
- Move to Done only when evidence covers that row. Track live acceptance separately from implementation. Preserve earlier failures in the attempt log and link the follow-up ID.
- Update this file and the project memory after each task, including new issues, tests actually run and outstanding checks. Keep the resume paragraph current. Never record private game data.

## Current

| ID | Priority | Work | Evidence still needed |
| --- | --- | --- | --- |
| WEB-18 | P1 | Import a PoB2 share code or XML into the web viewer. | Verify bounded decoding, explicit preview, undo and responsive controls in Chrome CI. |
| UI-01 | P1 | Make site actions, navigation and links visually distinct. | Check white text, red selection, responsive layout and semantic controls in Chrome CI. |
| GUIDE-01 | P2 | Add a beginner review entry point, building on WEB-09. | Contextual cards link saved evidence and the selected journal/boss note. Verify card navigation in Chrome; named item recommendations and broader authored guides remain planned. |
| TREE-06 | P1 | Show passive details beside the pointer or focused row without scrolling the page. | Verify edge placement, internal scrolling, pinning and Escape in Chrome CI. |
| WEB-17 | P1 | Make site navigation and skill-group labels clear buttons. | Verify keyboard selection and narrow layouts in Chrome CI. |
| TREE-05 | P1 | Show passive-node symbols and optional matching game artwork. | Check safe paths, fallback and opt-in behavior; real tree display still depends on the pinned export. |
| WEB-16 | P1 | Compact build section navigation. | Verify tab selection, keyboard navigation, review shortcuts and narrow layouts in Chrome CI. |
| WEB-13 | P1 | One explicit stage selection for skills, items and tree. | Implementation provides session-only named shortcuts and original selection; validate switching and missing sets in a browser. |
| WEB-14 | P1 | Responsive equipment slot map and list fallback. | Implementation maps only unique known slots; verify narrow/wide layout, duplicates and item drawer. |
| WEB-15 | P1 | Show skill groups, recorded slot/weapon-set metadata and gem quality. | Implementation shows only explicit metadata; validate against representative authorized PoB exports. |
| TREE-04 | P1 | Improve linked tree/list navigation and separate weapon-set records. | Implementation adds search and guarded record selection without union; verify actual PoB semantics and browser interaction. |
| QA-04 | P1 | Verify the visual build before release. | 34 Node tests and web build pass; Windows CI runs synthetic Chrome viewport checks. Physical display, keyboard and game checks are separate. |

| WEB-11a | P1 | Verify optional image loading and item inspection in a real browser. | Production Chrome smoke passed with a synthetic build; the owner confirmed icons in Firefox. A full imported build remains unverified. |

| ID | Priority | Work | Evidence still needed |
| --- | --- | --- | --- |
| QA-03 | P0 | Verify the HUD control bar on Windows in windowed/borderless mode. | Check focus, click-through, collapse, Journal/Character/Next/Boss/HUD, F6/F9, placement and DPI at 100% and 150%. Do not automate game input. |
| SYNC-02 | P0 | Verify Steam login and Windows pairing on the production site. | Check explicit upload, download, conflict rejection and device revocation with the owner's account; do not upload without consent. |
| QA-02 | P0 | Verify black/red HUD and F10 interactive panel in a real game session. | Check windowed/borderless focus, F10 conflict/close, click-through HUD, text fit at 100% and 150%, and F6 after returning focus. |
| ACT-01 | P1 | Cross-check Act 2 area names and eight event prompts against [PoE2DB](https://poe2db.tw/Act_2). | Verify all 21 code mappings and encounter variants in English in game. Keep The Forgotten Prisoner and Back in the Bottle neutral pending actual objectives. |
| DATA-01 | P1 | Validate the character response viewer with an authorized real export. | Nullable field implementation and synthetic checks passed (DATA-01a). Confirm real optional fields and socket formats without saving account data. |
| JRN-01 | P0 | Validate manual journal recognition in both acts. Synthetic Windows OCR passed for all 39 unique titles. | Check live shared titles, partial lists, active-only filtering, explicit selection, cancellation and undo across restart. Never mark completion from travel. |
| NAV-01 | P0 | Verify missing arrow fix in Act 2. Select Checkpoint as a landmark only. | Manual F6 with a visible isolated label on a centred Tab map. Compare expected and actual direction. Repeat without that label and confirm the explicit neutral reason. |
| NAV-02 | P0 | Verify incorrect bearings independently. | Test town and Freythorn at 0 and 3 altars, duplicate labels, focus loss and panned map limitations. Reproduce mismatches before changing matching rules. |
| REL-02 | P0 | Exercise install.py in a clean Windows runner and check the fresh HUD, fingerprint and single-instance lock. | Confirm interactive Install.cmd launch, real tray restart and hotkey release. Recheck PRs before merging. |
| QA-01 | P0 | Validate the running Windows HUD and tray restart. | Complete the Windows checklist below and confirm one instance after restart. |

## Failed attempts and unresolved observations

| ID | Observed result | Disposition |
| --- | --- | --- |
| F-01 | Live F6 produced no arrow during Earning Passage. Neither configured later-stage label was visible. | Offline Checkpoint recognition succeeded. Retest under NAV-01. A landmark does not locate enemies. |
| F-02 | Player reported wrong direction. A synthetic case joined words from separate OCR lines. | Regression fixed in #21. The original live cause remains unconfirmed under NAV-02. |
| F-03 | Old quests appeared after entering Act 2. | Act selection and filters fixed in #17, #22 and #23. Verify live under JRN-01. |
| F-07 | Initial Steam session endpoint returned 503. | #42 moved key preparation to install. Production session and login handoff passed. |
| F-06 | Windows held the test working directory after the second process posted success. | QA-01c waits for the interpreter and venv launcher to exit before cleanup. |
| F-05 | Reopening a completed quest from preview showed an unknown quest under active-only filtering. | Reproduced before JRN-01a. Verify live under JRN-01. |
| F-04 | README installation pointed at a branch missing Act 2. | Corrected preview branch and added a startup fingerprint. Confirm actual fresh install in REL-02. |

## Blocked

| ID | Dependency | Resume when |
| --- | --- | --- |
| API-01 | GGG still reports new applications unavailable. No approved client verified. Official character page linked in #42. | Recheck developer docs, terms and approval. Use OAuth with account:characters only after approval. Keep sync independent of navigation. |
| API-02 | Automatic hourly exchange ingestion needs a compliant application identity and request path. | Confirm public API requirements, rate limits and allowed deployment architecture. Test completed hourly data and backoff. Keep local import available. |
| WEB-01 | Hosted browser validation reached private sign-in. | Verify the authenticated deployment with owner access. Keep the existing Sites instance private. WEB-04 is a separate public deployment. Local browser verification is recorded separately. |

## Planned

| ID | Priority | Next deliverable and acceptance |
| --- | --- | --- |
| HUD-04 | Deferred by owner | Revisit Windows overlay improvements only after the visual web work. No overlay changes or game tests in the current draft. |

| ID | Priority | Next deliverable and acceptance |
| --- | --- | --- |
| TREE-03 | P1 | Add verified historical tree versions and explicit ordered leveling paths where source data supports them. | Do not infer allocation order from a node set; keep ascendancy and weapon sets separate. |
| WEB-09 | P2 | Add beginner-oriented guide sections for rotation by clear/rare/boss, ascendancy, story rewards, quest progress and concise FAQs. | Label authored guidance separately from imported values; never infer quest completion or live character state. |
| PERF-02 | P2 | Measure the new panel and existing OCR on the same fixtures before considering Rust. | Keep Python/Qt unless measurements justify a bounded native module; no rewrite is committed. |
| GEAR-01 | P1 | Compare two real PoB2 snapshots. Check same-name changes, conditional modifiers, extra socket formats, rune occupancy, skill groups, stat deltas, requirements and independent build undo. Distinguish imported values from calculations. |
| TREE-01 | P1 | Verify Ranger links and patch compatibility against real allocations. Check Precision Salvo, Primal Sundering and Escape Velocity. Resolve weapon-specific sets before expanding recommendations. |
| WEB-02b | P1 | Validate an authorized real hourly report separately from the synthetic WEB-02 checks. |
| ACT-02 | Deferred by owner | Add subsequent campaign acts with stable IDs, bilingual steps, verified aliases, source notes and isolated progress. |
| HUD-01 | P2 | Evaluate configurable hotkeys with conflict detection, rollback and restart tests. |
| PERF-01 | P2 | Compare preparation, OCR, capture and UI latency on identical fixtures before and after performance changes. Measure median, p95, misses and wrong bearings. Check responsiveness during slow OCR and log rotation. |

## Done

| WEB-12a | Verify the structured item drawer on production | Vercel served the merged version at drusabot.pro. Firefox synthetic imports opened and closed the drawer at 390×844, 1366×768 and 1920×1080. |

| WEB-12 | Structured item drawer and responsive layout | 26 Node tests and web build passed. Synthetic Firefox checks passed ten viewport sizes and 150% CSS zoom. Hosted reference metadata is RLS-protected; no image files are mirrored. |

| WEB-11 | Optional skill and equipment artwork, stable item cards and a separate inspector | 22 Node tests and the web build passed; pinned catalog regeneration matched. Browser acceptance remains WEB-11a. |

| WEB-10 | Stable equipment cards when expanded | Responsive bounded columns and full-row details; 19 Node tests and the web build passed. |

| ID | Verified scope | Evidence |
| --- | --- | --- |
| WEB-07 | Responsive black/red build viewer, skill groups, item details, saved stats and optional local icons | Node tests and a synthetic DOM integration check passed. Generic symbols are used without user-supplied icons. |
| WEB-08 | Read-only previews of explicit PoB skill, item and tree sets with session-only named variants | Node and synthetic DOM checks passed. Alternate stats are hidden rather than recalculated; profiles are unchanged. |
| TREE-02 | Bidirectional list/tree highlighting, zoom and pan for the pinned 1_0 GGG export | Hash, parsing, selection and synthetic DOM checks passed against the pinned export. Other versions and weapon sets remain guarded. |
| HUD-03 | Contextual on-screen Navigator buttons, with F6/F9 retained | Offscreen Qt tests passed with simulated Windows calls. [Windows CI](https://github.com/devilforcex/PoE2-Navigator/actions/runs/53232296116) passed 101 tests at both scales. Native focus and click-through remain QA-03. |
| SYNC-01 | Opt-in Steam-linked cloud profiles and Windows pairing | Isolated SQL tests cover ownership, single-use codes, revocation and version conflicts; local Python/Node tests passed. Real account acceptance remains SYNC-02. |
| HUD-02 | Black/red passive HUD and manual F10 interactive panel | Offscreen Qt tests cover selection, manual completion, undo, toggle, layout and theme rendering. Real game acceptance remains QA-02. |
| WEB-06 | Matching black/red website and opt-in profile handoff | Local Python/Node tests cover bounded UTF-8 fragments, rejection and file return path. Website deployment requires merge; no account sync. |
| JRN-01a | Keep active-only navigation consistent when reopening a completed quest | Controller and database reopen tests cover partial selection, cancellation, save and undo in BG and EN. 87 tests per scale. |
| QA-01b | Run full Windows smoke with Navigator closed | 16 cases per scale and F6-F9 registration passed. Start.cmd launched one instance afterward. |
| REL-02a | Clean Windows installer and lock check | [Run 53192780266](https://github.com/devilforcex/PoE2-Navigator/actions/runs/53192780266) passed 87 tests, fresh Act 2 HUD and second-process rejection on 4f9dca62bc. |
| QA-01c | Exercise native tray restart in a temporary profile | New process restored Act 2 and language, then released its lock in BG and EN. Global keys disabled. |
| QA-01a | Native Windows HUD checks alongside a running instance | 32 cases passed with a blank profile and no hotkeys. Real restart and click-through remain under QA-01. |
| REL-03 | Consolidate the desktop branch stack for main | All 37 remote development tips are ancestors of or equal to 0558c05. Installation instructions now use main. |
| REL-01 | Readiness review, decision to hold release | PRs #1–36 formed one continuous chain with passing checks through cc5f916. See project memory for test results and outstanding interactive gates. |
| WEB-02 | Local browser check of the published build with synthetic hourly files | Two leagues and hours, duplicate rejection preserving results, search, clearing and narrow viewport widths passed |
| WEB-05 | Steam OpenID handoff and official character page | #41 and #42. Production redirects to Steam and exposes the official PoE 2 character link. User-approved sign-in still needs a live check. |
| WEB-04 | Public desktop dashboard at [drusabot.pro](https://drusabot.pro) | PR #40 merged. Verified HTTPS, www redirect, requested title, blank profile and both act counts. No Hostinger changes. |
| WEB-04a | Public static package for Acts 1 and 2 | Four files, verified 43 entries and Ranger data. Local browser opened a blank profile, switched from 24 to 19 records and displayed Earning Passage. |
| WEB-03 | Desktop to local dashboard and back via JSON preview | Synthetic Act 2 character, Act 1 progress, altar count, filter and build survived reimport. Default profile export filenames ignored by Git. |
| DATA-01a | Nullable character fields and no-character response | Independent review against GGG reference and 81 local tests including BG/EN partial, null, malformed and complete synthetic data |
| D-01 | Act 1 catalogue, BG/EN overlay, local profiles, opt-in zone events, progress undo, one-frame manual OCR and profile exchange | README and project memory, #1–16 |
| D-02 | Act 2 catalogue with 19 entries, zone mapping, manual and automatic act selection | #17, #18, #22, #25 |
| D-03 | Journal review, additive staging, cross-act guards, selection and contextual Q&A | #23, #26, #27 |
| D-04 | Line-aware OCR, neutral outcomes, expiry, help and idle restart | #21, #25, #28 |
| D-05 | Synthetic eight-bearing checks, crop edges, centre threshold, duplicate labels and timing tests. Four-quadrant benchmark passed 20/20 per scale | #24 and project memory |
| D-06 | PoB2 review, equipment comparison, weak resistances, sockets, build updates and independent undo | #19, #32, #33. 80 local tests and CI passed at #33 |
| D-07 | Local GGG character response preview and official v7 tree comparison with guarded route suggestions | #20, #29–31 |
| D-08 | Owner-only Sites dashboard and local hourly exchange viewer | Sites revision d74d8a0. Synthetic Node checks passed. Local browser confirmed Act 1/2 counts, Earning Passage guidance and currency controls. |

## Windows acceptance checklist

- [x] Run `python -B -m tests.windows_smoke --hud-only` at 100% and 150% with Navigator open.
- [x] With Navigator closed, run the project environment command `python -B -m tests.windows_smoke` on Windows 11. Repeat in a separate shell with `QT_SCALE_FACTOR=1.5`. It temporarily registers F6–F9.
- [ ] Check windowed and borderless modes at 100% and 150%, all corners, compact mode, opacity, click-through, language fallback, focus, hotkey conflicts and shutdown.
- [ ] Verify manual F6 in both languages. Log expected vs actual direction and reason only. No frames, raw OCR, log lines or account data. Check absent targets, close-to-centre labels, rapid presses, F7/F9 and zone changes.
- [ ] Before release rerun `python -B -m unittest discover -s tests` and `python -B -m tests.benchmark_f6` at both scales. Require 20 consecutive synthetic passes per scale and passing CI. Keep live evidence separate.
