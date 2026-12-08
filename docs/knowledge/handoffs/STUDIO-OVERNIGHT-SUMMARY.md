# Morning handoff · 7 December 2026

**PASS for internal product review.** A reviewer can compare the saved front and side views of two squat examples, watch a repetition, rotate a model, inspect a dumbbell, kettlebell or barbell, read the evidence gaps and save a review record. Both exercises use synthetic motion. Exercise instruction and public release remain unapproved.

## Three-click demo

Open the [Studio on this computer](http://127.0.0.1:8765/). It opens the evidence library with **Dumbbell goblet squat** selected. The server was running during verification. To start it again, run these commands in PowerShell.

```powershell
Set-Location C:\ws_c\ForgedMotionStudio
python -m http.server 8765 --bind 127.0.0.1
```

1. Click **Quick Peek** to play the front-view video. [Preview](http://127.0.0.1:8765/studio/equipment/preview.html)
2. Click **Side**. Watch the dumbbell and hands through the bottom of the repetition. [Side-view screenshot](../../../output/playwright/studio-review/run-hicZOD/quick-peek-side.png)
3. Click **Open interactive view**. Drag to orbit the held setup. **Grip detail** shows the thumb web that still needs review. [Interactive view](http://127.0.0.1:8765/studio/equipment/index.html?demo&output=library&grip=shaft) · [Screenshot](../../../output/playwright/studio-review/run-hicZOD/interactive.png)

Back twice returns to the selection. **Reference notes** and **Technical notes** open the source text. **Save packet** checks the local files, updates the visible status and downloads a metadata-only JSON record. The goblet download identifies the shaft grip, dumbbell, source motion and eight checked files. On a narrow screen use **Choose an example**. For standalone equipment choose the implement again inside **Open 3D gallery**. [Evidence library](http://127.0.0.1:8765/studio/review/) · [Actual download](../../../output/playwright/studio-review/run-hicZOD/sample-packet.json)

Captures use a 1280 × 900 desktop viewport and a 320 × 800 mobile viewport. The full-page images extend below the fold. [Desktop](../../../output/playwright/studio-review/run-hicZOD/desktop.png) · [Mobile](../../../output/playwright/studio-review/run-hicZOD/mobile.png) · [Mobile with missing evidence](../../../output/playwright/studio-review/run-hicZOD/missing-mobile.png) · [Walkthrough](../../../output/playwright/studio-review/run-hicZOD/walkthrough.webm)

## Independent checks

| Check | Result | Evidence |
| --- | --- | --- |
| Full Python suite | **PASS** · 333 tests, zero skips, 155.438 seconds | `python -m unittest discover -s tests -v` · [Log](../../../work/studio-packet3-integration/python-final.log) |
| Packet unit tests | **PASS** · 4 tests, including absent fingerprints, changed files and invalid validation records | `node --test tests/studio_review.test.mjs` · [Log](../../../work/studio-packet3-integration/node-after-rename.log) |
| Product browser and downloads | **PASS** · five examples on the actual loopback server, both viewports, zero unexpected browser errors. Each download's file list, observed hashes and expected hashes matched the selection and disk. Viewer disposal left zero cached models, mixers, geometries, textures and programs | `node studio/review_smoke.mjs --demo-server` · [Smoke report](../../../output/playwright/studio-review/run-hicZOD/smoke.json) |
| Partial or stale evidence | **PASS** · missing outputs, changed model at the same URL, stale report, unreadable fingerprint manifest and unknown selection exercised. Bodyweight 3D still opened with its MP4 missing. The page and download both reported the changed model as unverified | [Browser checks](../../../studio/review_smoke.mjs) |
| Product glTF | **PASS** · byte-identical validation copies of the two animated GLBs each had one warning. The three standalone implements had zero warnings. All five had zero errors | [Five validator reports](../../../work/studio-packet3-integration/gltf/) |
| Rebuilt held checkpoint | **PASS** · GLB, measurement and witness table matched packet 2 byte-for-byte. Khronos reported zero errors and five inherited warnings | [glTF report](../../../outputs/hand-capabilities/elbow-packet3-checkpoint/joint.glb.gltf.json) · [Reproduction hashes](../../../work/studio-packet3-integration/reproduction.json) |
| Held checkpoint consumer parity | **PASS** · maximum surface difference over 70,959 vertices at the held frame was 1.239666 µm in Blender and 0.277318 µm in Chromium. Both passed the original 10 µm gate | [Blender](../../../outputs/hand-capabilities/elbow-packet3-checkpoint/blender-parity.json) · [Chromium](../../../outputs/hand-capabilities/elbow-packet3-checkpoint/capture/browser.json) |
| Physical phone, nontechnical usability and human movement review | **NOT VERIFIED** · mobile evidence is a Chromium viewport. A named reviewer still needs to watch the exports | [Review board](../WORK.md) |

### Held elbow and wider arm

**Held Gate A — BLOCKED.** The best exported comparison remains the rebuilt joint checkpoint. The quarter-strength welded target was the largest raw sample that met the local strain and fold guard. It preserved torso clearance, wrist, dumbbell and the same six grip patches. All 33 crease crossings persisted, 32 exceeded 0.1 mm and the worst straddle increased from 1.620064 to 1.620414 mm. Engineering visual review remains **PARTIAL**. The independent repeat returned the expected exit **2** and reproduced the raw positions, decision report and six comparison images byte-for-byte. [Raw report](../../../outputs/hand-capabilities/elbow-packet3-reference/reference.json) · [960 px crease](../../../outputs/hand-capabilities/elbow-packet3-reference/compare-crease-960.png) · [320 px whole arm](../../../outputs/hand-capabilities/elbow-packet3-reference/compare-context-320.png)

**Wider arm — BLOCKED.** Of 7,536 eligible edges, 27 remained below half bind length and 49 above twice bind length. Both endpoints of every failing edge were pinned outside the fitted region. The worst stretched edge requires at least 27.297 mm of combined endpoint travel. Articulation remains **BLOCKED** with an empty accepted interval. Consumer parity for the rejected raw array is **NOT VERIFIED** because it failed before derivative export. For a future arm study, the board points to the shoulder-girdle-to-elbow rig and skin transition. [Elbow handoff and reproduction commands](STUDIO-OVERNIGHT-ELBOW.md) · [Architecture decision](../../architecture/HAND-INTERACTION.md#decision-after-the-bounded-welded-reference)

The separate Heatsy repair remains **PARTIAL** on its recorded result. Its 10.0187 µm native Blender discrepancy exceeded its 10 µm gate. Packet 3 reran the MPFB checkpoint parity. It did not rerun the Heatsy build. [Heatsy repair evidence](../../HEATSY_DEFORMATION_REPAIR.md)

## Integration, files and custody

- **Packet 1** added the root launcher and favicon, the review page, catalogue, status and packet code, fingerprints, stylesheet, smoke runner and JS tests. It updated the bodyweight return link, README, ignore rule, system map and work board. [Product handoff](STUDIO-OVERNIGHT-PRODUCT.md) · [Review source](../../../studio/review/) · [Studio viewer](../../../studio/index.html)
- **Packet 2** added the four `studio/hand_elbow_held_*.py` tools (audit, compare, diagnose, reference), their Python tests, the elbow handoff and hand-interaction decision. The packet-2 board row was present only in its bundle. [Held-elbow tests](../../../tests/test_hand_elbow_held_reference.py) · [Verified local bundle](../../../work/elbow-held-reference-packet2.bundle)
- **Packet 3** fixed a launch failure on the documented server. It served browser `.mjs` modules as `text/plain`. Chromium rejected them even though the temporary test server had passed. Browser entry, catalogue and packet imports now use `.js`, with module type declared locally. Packet 3 also corrected the visible verification state, isolated missing preview media from 3D availability, added the loader's utility dependency, and made missing fingerprints explicit in JSON. The smoke runner now tests port 8765 and checks actual downloads. The preservation audit now rejects combined rename/edit Git statuses. Both test files, the work board, system map and product handoff link were updated. [Initial browser error](../../../output/playwright/studio-review/run-cnV1ef/smoke.json) · [Packet exporter](../../../studio/review/packet.js) · [Audit](../../../studio/hand_elbow_held_audit.py)
- **Preservation PASS.** All six owner files and their launcher backups matched the original SHA-256 values. Selected original equipment-use dumbbell and goblet, bodyweight squat, wrist-only hand control, combined hand and joint checkpoint also matched. Of the 25,010 packet-2 snapshot paths, 25,001 retained their bytes in place. The other nine are intentional product source, test or documentation revisions, with their original bytes retained. All 120 files in the additional archive inventory matched. [Baseline audit](../../../work/studio-packet3-integration/baseline-audit.json) · [Final results, six filenames and hashes](../../../work/studio-packet3-integration/preservation.json)
- **Local branch commit BLOCKED.** The checkout stayed on `codex/overnight-studio-20261207-001412` at `825298b57fc8486f7c4ec48430856e1d4456576c`. Packet 1 has no commit. Packet 2's verified bundle contains `b3d99e99e54945477c819a03ad025174b4439a6a` against that parent. Packet 3's sandbox grants read-only access to `.git`. The index is empty of staged changes. The combined local source patch against HEAD excludes all six owner files and generated evidence. Its changes are already in this checkout. [Source patch](../../../work/studio-packet3-integration/overnight-source.patch)

The verified toolchain was Python 3.13.7, NumPy 2.3.5, SciPy 1.17.0, Pillow 11.3.0, Node 22.19.0, Three.js 0.170.0, Playwright 1.58.2, Chromium 145.0.7632.6, Blender 4.5.11 LTS and Khronos glTF Validator 2.0.0-dev.3.10. Use the ignored local outputs and installed dependencies in this checkout. The source pins measure exact file bytes, including Windows line endings. A clean LF checkout or regenerated output can produce **NOT VERIFIED**. No external download or quota was needed. The smoke runner uses the local Playwright browser cache at `C:/Users/Cornw/AppData/Local/ms-playwright`. For elbow reproduction, choose unused output names and check each native command's exit code before continuing. Only the rejected reference solver is expected to return 2.

## Next five tasks

1. In an owner-writable session, review the combined source diff and commit it locally, excluding the six owner files and all generated evidence.
2. Watch a first-time reviewer complete the three clicks, identify the thumb-web defect and explain the downloaded packet's human approval state. Record where they hesitate.
3. Repeat selection, playback, orbit and packet download on a physical phone. Record the device, browser and any control that cannot be reached or read.
4. Give an internal reviewer a checkout without generated outputs. Use the missing-file list to restore one complete proof and verify its download against the reviewed hashes.
5. Take **one** bodyweight proof through a named movement, anatomy and rights review. Record the decision and required fixes against the exported file hashes before expanding the catalogue.

## Human release decision

For the exact variation and export, a named movement reviewer must inspect front and side playback through setup, descent, bottom, return and the loop seam. Compare stance, feet, knee tracking, trunk and arm motion to variation-matched evidence. For the goblet fixture, inspect each hand on the vertical shaft, the thumb web, wrist orientation, clearance and equipment travel. The bodyweight proof still shows sole lift and rigid arms. The shaft proof lacks matched close-up references. [Bodyweight evidence](../../MILESTONE_REVIEW.md) · [Equipment evidence](../../EQUIPMENT_LIBRARY_REVIEW.md)

An anatomy reviewer must inspect skin folds, joint deformation, intersections and what the colored muscle regions represent. A rights reviewer must verify motion source, applicable performer consent, derivative and redistribution rights, and required model, code and media notices. The release owner must record the reviewers, scope, exact hashes, open defects and a positive release decision. The saved Studio packet keeps human approval **Unapproved**. [Reference integration guide](../../../reference-library/integration-guide.md) · [Work board](../WORK.md)
