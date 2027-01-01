# Roadmap

## 0.1.1 • Stabilize F6 before Dashboard work

Reported in play — F6 gave no bearing or an incorrect one. The cause is open.
Track missing and incorrect bearings separately. Reproduce each before changing matching rules.

1. **Diagnose.** Show the selected quest, zone, expected labels and outcome in BG/EN.
   Distinguish focus, capture failure, OCR timeout, absent label, ambiguous match and target at centre.
   Keep diagnostics local and ephemeral. Never save frames, raw OCR or log lines.
2. **Check direction.** Use synthetic labels at eight bearings and compare the drawn arrow
   with the expected direction. Cover crop edges, the 2.8% centre exclusion, duplicate text,
   clutter, split words and multiple DPI settings. Check the nearest-label rule against
   quest intent. Prefer a neutral compass with a reason when the target is ambiguous.
3. **Check timing.** Replace the mocked test's fixed 420 ms wait with a bounded wait
   for completion. Exercise rapid presses, focus loss, F7/F9, zone and altar changes
   during capture and OCR, expiry and shutdown. Ignore stale results and preserve visibility.
4. **Measure before optimizing.** Compare capture, preprocessing, OCR and UI latency
   on the same fixtures before and after each change. Record median, p95, misses and
   wrong bearings. Check UI responsiveness during log rotation and slow OCR.
   Preserve one ephemeral frame per accepted manual F6 and opt-in zone-only log reads.

### QA and troubleshooting

- Require 20 consecutive mocked F6 passes, full Windows tests and CI. Verify both UI
  languages, F6–F9 conflicts, reversible progress and no arrow for absent targets.
- On Windows 11 check a centred Tab map in town and Freythorn, altar counts 0 and 3,
  windowed and borderless modes, 100% and 150% scaling. Record expected vs actual
  direction and outcome without game captures. Recheck deliberately panned maps as
  an unsupported case. Keep interactive acceptance open until verified.
- Add BG/EN help for missing and incorrect arrows, map centring, visible English
  labels, hotkey conflicts and the difference between a bearing and a walkable route.
- After acceptance, prioritize local character profiles, Dashboard, gear, sockets,
  gems and passive recommendations. Keep optional API sync independent of navigation.

## Preview 0.1
- Act 1 journal, BG/EN guidance, local progress, tray controls and quick boss notes.
- Optional zone event tail and F6 one-frame English text recognition.
- Ranger reference stored independently in data/ranger.json.

## Interactive acceptance
- With Navigator closed, run `python -B -m tests.windows_smoke` from the
  project environment on Windows. The check briefly registers F6–F9 and
  displays the HUD in each corner using a temporary database. Repeat in
  a separate shell with `QT_SCALE_FACTOR=1.5` for simulated scaling.
- Check non-interception of clicks, focus changes, scaling, hotkey conflicts and shutdown on Windows 11.
- Compare detected bearings against visible centred map labels in town and Freythorn. Confirm absence of direction for missing targets. Do not collect gameplay frames.
- Validate encounter variants and unresolved area codes against player-observed labels. Check language fallback and high DPI.

## Later
- Add further act catalogues with stable unique IDs. Extend grouping by act, zone aliases and source notes before release.
- Build Assistant preview checks explicit Ranger level and active Lightning Arrow
  groups against a local reference. Extend to passive and equipment context.
- Item Comparison preview accepts two manually provided English descriptions.
  PoB2 comparison checks saved requirements and weak elemental resistances. Validate additional socket formats and conditional modifiers against manually supplied text.
- Consider a user-selectable shortcut set. Recheck GGG policy before every integration.

## HUD and profiles preview

- Local character profiles, reversible progress changes, versioned backup/restore and PoB2 share-code import/export are implemented. See README for the supported public share links and provider limits.
- Validate the HUD on Windows 11 with windowed/borderless PoE2, 100% and 150% scaling, all corners, opacity and compact mode. Verify click-through behavior and F6–F9 conflicts in game.
- Future build assistance must distinguish imported labels from verified calculations. Do not infer completion, automate gameplay or access game memory.

## Act 2 follow-up

Validate 21 mapped area codes and event prompts in game. Resolve The Forgotten Prisoner and Back in the Bottle before enabling map targets.

## Ranger routes

Three reference paths are available for Lightning Arrow. Validate in-game node labels and separately allocated weapon sets before extending coverage.

## Repeatable F6 check

Run python -B -m tests.benchmark_f6 in the project environment with QT_SCALE_FACTOR set to 1 and 1.5 in separate processes. Check 20 consecutive results per scale. The synthetic four-quadrant check passed at both scales. Live acceptance remains open.

## Account integration

Local Get Character JSON preview available. Verify with a consented real response. Recheck GGG registration and client approval before adding OAuth or any account requests.

Official PoE2 v7 tree comparison is available locally. Verify real links and patch compatibility before suggesting allocations from link differences.

Official v7 route hints now require explicit matching patch selection. Validate real character links before expanding to additional classes.

PoB2 import now supports explicit update with a one-step build restore. Validate real snapshot differences, including same-name equipment modifier changes.

Same-name equipment comparison now includes numeric, socket and rune lines from synthetic snapshots. Real variant-specific modifiers still require validation.
