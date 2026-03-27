---
phase: 04-appimage-packaging
plan: 03
type: execute
wave: 3
depends_on:
  - 04-appimage-packaging-02
files_modified:
  - dist/Dictor-x86_64.AppImage
autonomous: false
requirements:
  - PKG-01
must_haves:
  truths:
    - "On a clean Ubuntu 20.04 desktop, double-clicking the AppImage opens the Dictor window and the dictionary is usable"
    - "Startup is <2s to a populated, queryable dictionary"
  artifacts:
    - path: "dist/Dictor-x86_64.AppImage"
      provides: "Self-contained distributable AppImage"
      contains: "AppImage"
  key_links:
    - from: "dist/Dictor-x86_64.AppImage"
      to: "Runtime smoke mode"
      via: "DICTOR_SMOKE=1"
      pattern: "DICTOR_SMOKE=1"
---

<objective>
Manually verify the final AppImage on a clean Ubuntu 20.04 desktop for the end-user experience: double-click launch, <2s startup to usable dictionary, and offline dictionary correctness.

Purpose: The Phase 04 goal is user-observable; a real desktop verification closes the loop.
Output: Verified AppImage behaviors (or a concrete bug list).
</objective>

<execution_context>
@/home/workbox/Projects/Dictor/.opencode/get-shit-done/workflows/execute-plan.md
@/home/workbox/Projects/Dictor/.opencode/get-shit-done/templates/summary.md
</execution_context>

<context>
@.planning/ROADMAP.md
@.planning/phases/04-appimage-packaging/04-RESEARCH.md

Build + automated verification scripts:
@scripts/build_appimage_ubuntu2004.sh
@scripts/verify_appimage_ubuntu2004.sh

AppImage output location (from Plan 02 contract):
@dist/Dictor-x86_64.AppImage
</context>

<tasks>

<task type="auto">
  <name>Task 1: Produce AppImage using the Ubuntu 20.04 Docker build script</name>
  <files>dist/Dictor-x86_64.AppImage</files>
  <read_first>
    - scripts/build_appimage_ubuntu2004.sh
    - scripts/verify_appimage_ubuntu2004.sh
  </read_first>
  <action>
    Build the AppImage using the scripted Ubuntu 20.04 Docker build.

    - Run: `bash scripts/build_appimage_ubuntu2004.sh`
    - Ensure the output exists at: `dist/Dictor-x86_64.AppImage`
    - Then run the automated clean-system check:
      - `bash scripts/verify_appimage_ubuntu2004.sh dist/Dictor-x86_64.AppImage`
  </action>
  <acceptance_criteria>
    - dist/Dictor-x86_64.AppImage exists after the build script finishes
    - scripts/verify_appimage_ubuntu2004.sh exits 0 and prints `smoke_ok=1`
  </acceptance_criteria>
  <verify>
    <automated>bash scripts/verify_appimage_ubuntu2004.sh dist/Dictor-x86_64.AppImage</automated>
  </verify>
  <done>
    - A locally built AppImage is available for manual testing
  </done>
</task>

<task type="checkpoint:human-verify" gate="blocking">
  <name>Task 2: Human verify on a clean Ubuntu 20.04 desktop (double-click + <2s startup + offline dictionary)</name>
  <files>dist/Dictor-x86_64.AppImage</files>
  <read_first>
    - .planning/ROADMAP.md
    - .planning/phases/04-appimage-packaging/04-RESEARCH.md
  </read_first>
  <action>
    Run the built AppImage on a clean Ubuntu 20.04 desktop environment and verify the end-user experience.
  </action>
  <what-built>Dictor AppImage distributable and automated smoke verification</what-built>
  <how-to-verify>
    On a clean Ubuntu 20.04 DESKTOP system (fresh VM is fine):

    1) Copy `dist/Dictor-x86_64.AppImage` onto the machine.
    2) Make it executable:
       - `chmod +x Dictor-x86_64.AppImage`
    3) Double-click it in the file manager.
       - Expected: Dictor window opens.
    4) Time “ready” startup:
       - From a terminal, run `time ./Dictor-x86_64.AppImage` and observe:
         - the window appears quickly
         - dictionary becomes usable quickly
       - Also run the explicit budgeted smoke check:
         - `DICTOR_SMOKE=1 ./Dictor-x86_64.AppImage`
         - Expected: prints `smoke_ok=1` and `smoke_ms=<...>` with no `smoke_budget_exceeded=1`
    5) Offline dictionary correctness:
       - Type `dog` → definition appears
       - Type `definaton` → suggestions appear and the definition auto-previews top suggestion
  </how-to-verify>
  <acceptance_criteria>
    - Double-click launch opens the Dictor window on Ubuntu 20.04
    - DICTOR_SMOKE=1 run prints `smoke_ok=1` and does not print `smoke_budget_exceeded=1`
    - Dictionary is usable offline: `dog` definition renders; `definaton` yields suggestions
  </acceptance_criteria>
  <verify>
    <automated>bash scripts/verify_appimage_ubuntu2004.sh dist/Dictor-x86_64.AppImage</automated>
  </verify>
  <done>
    - You have either (a) typed "approved" or (b) described specific issues to fix.
  </done>
  <resume-signal>Type "approved" or describe issues</resume-signal>
</task>

</tasks>

<verification>
  - `bash scripts/verify_appimage_ubuntu2004.sh dist/Dictor-x86_64.AppImage` passes
  - Manual Ubuntu 20.04 desktop verification approved
</verification>

<success_criteria>
  - Dictor ships as a self-contained AppImage validated on Ubuntu 20.04 with bundled data and <2s smoke budget
</success_criteria>

<output>
After completion, create `.planning/phases/04-appimage-packaging/04-appimage-packaging-03-SUMMARY.md`
</output>
