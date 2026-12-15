# Studio handoff for 11 AM · 8 December 2026, Phoenix

**PASS for internal review on this checkout.** A reviewer can inspect two recorded squat proofs and three implements, reopen a saved camera and playback speed, and download the file checks for the selected proof. **Held arm Gate A and the expanded arm boundary remain BLOCKED.** Movement, anatomical appearance and public use await human decisions. [35-second captioned walkthrough](../../../output/playwright/studio-review/studio-morning/studio-walkthrough.mp4)

## Try it in two minutes

From the repository root, run the following command and leave the terminal open. Port 8774 gives this review its own local server. The prepared checkout contains the generated models, recordings and installed viewer dependencies. Links to captures and downloads below resolve on this computer.

~~~powershell
python -m http.server 8774 --bind 127.0.0.1
~~~

1. Open the [Studio](http://127.0.0.1:8774/). **Dumbbell goblet squat** opens with front and side stills. **Recorded pass · files unchecked** describes the existing technical report. The thumb-web pinch and missing grip close-ups are listed under **What needs review**.
2. Choose **Quick Peek → Side → Open interactive view**. Drag to orbit, then select **Grip detail**. Browser Back returns to the side recording. **Evidence library** returns to the selected proof.
3. Choose **Set up review → Side → Slow · ½×**. Press Play and select **Save review manifest**. Open the JSON and append its `reopen` path to the local server URL to reopen that view. The grip, implement and muscle highlights are fixed in each recording. [Actual saved setup](../../../output/playwright/studio-authoring/run-Pczvvg/goblet-squat-experimental-side.json)
4. Back in the evidence library, choose **Save packet**. Open the JSON and read `statuses`. The goblet sample has a recorded technical pass, partial visual review and unapproved movement and human statuses. The packet contains file paths and fingerprints. A changed file produces a diagnostic download with **NOT VERIFIED**. The setup page blocks its manifest until verification succeeds. [Verified packet](../../../output/playwright/studio-review/run-rQ1u2e/sample-packet.json) · [Changed-model packet](../../../output/playwright/studio-review/run-rQ1u2e/changed-packet.json)
5. On a narrow screen use **Choose an example → Kettlebell → Open 3D gallery**. Try **Side**, then **Evidence library**. Kettlebell and barbell have standalone inspection only. [320px gallery capture](../../../output/playwright/studio-review/run-rQ1u2e/kettlebell-inspection-320.png)

## Implementation status

| Feature | Working scope and limits |
| --- | --- |
| Evidence library and 3D | Two MPFB squat proofs and separate dumbbell, kettlebell and barbell pages. Video and 3D availability are checked separately. The goblet proof demonstrates a synthetic vertical shaft hold. Upper-head support is a separate static prototype. [Product handoff](STUDIO-NEXT-PRODUCT.md) |
| Saved review setup | Front/side and 1×/½× are available for both squat recordings. The setup verifies the displayed video, recipe, model, records and license notices, then checks the evidence again on save. Bodyweight has rigid arms and visible sole lift. Its related air-squat reference differs in arm position. [Authoring handoff](STUDIO-NEXT-AUTHORING.md) |
| Packet integrity fix | Previously, removing the fingerprint list after opening the page could still yield a cached pass. Each save now rereads the list. The regression removes it between opening and saving, checks the affected path in the JSON and UI, then restores it and gets a pass on the same page. [Failure download](../../../output/playwright/studio-review/run-rQ1u2e/unavailable-pins.json) |
| Equipment selection fix | A failed switch could pair the kettlebell heading with the previous goblet guidance. The selected address and evidence link now follow the request. Only status and recovery navigation remain available for the model while it is loading or unavailable. The 404 regression restores the file and opens the correct inspection. [Failure screenshot](../../../output/playwright/studio-review/studio-morning/gallery/outputs/equipment-library/missing-kettlebell.png) |
| Authoring and rights | Pose editing, equipment substitution and release export remain outside this workflow. The setup records MIT code, synthetic motion and procedural equipment, CC0-1.0 core character assets, and GPL-3.0-or-later MPFB tooling. Public-use rights are unreviewed. Research media stays private. The separate Heatsy lane retains CC BY-SA 4.0 notices. [Setup manifest](../../../studio/review/setup-manifest.js) · [System boundaries](../../architecture/SYSTEM.md) |

## Stage 4 verification

| Check | Result on the working tree |
| --- | --- |
| Full suites | **PASS** · `python -m unittest discover -s tests -v` ran 336 tests in 178.127 s on Python 3.13.7. `node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs` ran all 10 Node tests on 22.19.0. Zero failures or skips. [Python log](../../../output/playwright/studio-review/studio-morning/checks/python.log) · [Node log](../../../output/playwright/studio-review/studio-morning/checks/node.log) |
| Library, downloads and layout | **PASS** · `node studio/review_smoke.mjs` used local Chromium 145.0.7632.6 and Playwright 1.58.2. All five actual downloads matched disk and the expected hashes (9 goblet files, 7 bodyweight, 6 per implement). No unexpected browser errors or horizontal overflow. Each direct equipment entry loaded one model. [Smoke report](../../../output/playwright/studio-review/run-rQ1u2e/smoke.json) · [1280 × 900 viewport](../../../output/playwright/studio-review/run-rQ1u2e/desktop.png) · [320 × 800 viewport](../../../output/playwright/studio-review/run-rQ1u2e/mobile.png) |
| Saved setups | **PASS** · `node studio/authoring_smoke.mjs` verified three downloads, including the displayed MP4, SHA-256 revision and 22 goblet or 20 bodyweight files. It reopened the goblet side view at half speed. Missing-at-open and changed-at-save models cleared the player, prevented downloads and recovered after restoration. Zero unexpected browser errors. Screenshots are full-page captures at the stated viewport widths. [Smoke report](../../../output/playwright/studio-authoring/run-Pczvvg/smoke.json) · [Desktop](../../../output/playwright/studio-authoring/run-Pczvvg/desktop.png) · [320px](../../../output/playwright/studio-authoring/run-Pczvvg/mobile-320.png) |
| Gallery lifecycle and Quick Peek | **PASS** · Ran `node studio/equipment_catalog_check.mjs` and `node studio/equipment_capture.mjs --preview-only` from the [isolated gallery copy](../../../output/playwright/studio-review/studio-morning/gallery/). Four selection cycles held at two cached assets and one active mixer. Explicit disposal and teardown with a load in flight ended with zero cached models, mixers, geometries, textures and programs. Quick Peek requested only the page and two 320px videos. [Catalog report](../../../output/playwright/studio-review/studio-morning/gallery/outputs/equipment-library/catalog-check.json) · [Preview requests](../../../output/playwright/studio-review/studio-morning/gallery/outputs/equipment-library/quick-peek-check.json) |
| glTF integrity | **PASS with warnings** · `node studio/validate_gltf.mjs <copied-glb>` on six byte-identical copies with Khronos 2.0.0-dev.3.10. Zero errors. Each squat had one skinned-node warning, each standalone implement had zero warnings, and the static arm had five warnings. The copies kept generated reports away from original assets. [Inputs, report hashes and commands](../../../output/playwright/studio-review/studio-morning/arm/verification.json) |
| Consumer parity | **PASS for the static held frame** · Blender 4.5.11 LTS and Chromium measured all 70,959 body vertices against the raw reference, plus joint and equipment checks. Maximum body error was 1.239666 µm and 0.277318 µm respectively against 10 µm. Chromium captured 14 views at 960px and 320px. [Blender report](../../../output/playwright/studio-review/studio-morning/arm/outputs/hand-capabilities/upper-limb-stage3-readback/blender-parity.json) · [Chromium report](../../../output/playwright/studio-review/studio-morning/arm/outputs/hand-capabilities/upper-limb-stage3-readback/capture/browser.json) |
| Human and physical-device checks | **NOT VERIFIED** · Desktop Chromium and a 320px viewport covered layout and interaction. Physical-phone usability, assistive technology, human movement/anatomy acceptance and public release still need named reviewers. |

### File identities

Both squat proofs use `motions/synthetic/squat.json` (SHA-256 `8707ffd2547de40629f193c9667136485ba51a59b99b9212a44bcefb47c13ad9`) and the recorded MPFB 2.0.16 exports. Tool and source provenance identify OpenGym3D `ea3a601` and MPFB tooling `f47e9a1`. The replay used Three.js 0.170.0. The walkthrough uses this run’s browser footage, screenshots and selected fields from the actual downloads. Its 525 H.264 frames decoded successfully. [Full file and capture hashes](../../../output/playwright/studio-review/studio-morning/checks/evidence-sha256.json)

| Artifact | SHA-256 of file bytes |
| --- | --- |
| `outputs/bodyweight/squat-technical.glb` | `d5338f85672114c0b0d40dfb07f4249009e8e97990800dd657775594dfc43ca7` |
| `outputs/equipment-library/goblet.glb` | `98785f00eb2a925a945b8538cf513bf62268097a885fa8f7304233a9264fd6da` |
| `outputs/hand-capabilities/upper-limb-stage3-readback/rejected.glb` | `c20076ecf9d47c18352482c5ef585734f3c81a1e577e8a0d6be65a3417e9e334` |
| Downloaded goblet review packet | `82004b5e0cf3f041dcea67bd4c9499573b0b05766165590bc35b233d410f4d06` |
| Downloaded goblet side/½× setup | `80d9827c8c3c92b783d371208fbc3e08b62537fd4dfd60937e9b4263bcc5fdc6` |
| Private walkthrough MP4 | `9a850f9449121d939caae9fde74a4dcd2975238e6444facefc0aa21f7ae5c60c` |

The setup’s internal `revision` is `32777cbb1a37dc3512a8c13516760fb8ac562c7a0a31706e6ee663014d1f08db`. It fingerprints compact JSON before the revision is appended. The table hashes the delivered, formatted file.

## Arm and deformation decision

**Held Gate A BLOCKED.** Stage 3’s shoulder-to-elbow candidate kept the distal frame, torso clearance, dumbbell and all six contact patches fixed. The checkpoint had 33 proper crease crossings. The candidate had 23, including nine newly introduced pairs and 21 crossings above 0.1 mm. Face 75521 collapsed to 5.34% of bind area. The largest additional fold was 61.17° against a 10° guard. Engineering visual review rejected the candidate. [Measured endpoint](../../../outputs/hand-capabilities/upper-limb-stage3-held/endpoint.json) · [Matched crease view](../../../outputs/hand-capabilities/upper-limb-stage3-held/compare-crease-960.png)

**Expanded boundary BLOCKED.** Across 7,536 eligible edges, the candidate restored 75 of the 76 wider length failures. Zero edges remained compressed and one remained stretched. Edge 24749/65336 reached 2.003707× bind length against a 2× upper limit. The accepted articulated interval is empty. Stage 4 checked the existing rejected static GLB in both consumers. The proposed next engineering slice is an isolated bind-neutral shoulder/elbow support rig with the hand and equipment pinned. [Study, source hashes and migration choice](STUDIO-NEXT-UPPER-LIMB.md)

**Heatsy repair remains PARTIAL** on the recorded result. Its native Blender discrepancy was 10.0187 µm against 10 µm and deformation acceptance still failed. Stage 4 exercised the MPFB consumers. The separate Heatsy repair entrypoint was not rerun and its documented exit 2 remains a partial result. [Repair report](../../HEATSY_DEFORMATION_REPAIR.md)

## Branch and custody

One registered worktree at `C:/ws_c/ForgedMotionStudio` on `codex/studio-product-20261207-to-11am`. The gallery and arm test directories are ordinary local fixture copies. These are all commits from the overnight base through stage 4 verification.

| Stage | Commit or state |
| --- | --- |
| Base · internal evidence workflow and elbow diagnostics | `d6fba4a7effdb399bc5c04af03b8f0c577eed146` |
| 1 · product | `8bff0ab9ddd720d3d12f018c1030c874c0763d2f` |
| 2 · authoring | `a621c3248f79bdb2fff9ac162a3142805e8a8361` |
| 3 · arm, HEAD at verification | `19082bbf741889fb718e0c20bd03432a475d67e7` |
| 4 · integration | Working-tree changes, empty index. The external launcher owns the local commit after handoff. |

**Preservation PASS.** Two complete reads agreed with the expected names and SHA-256 values for 27,340 output files (27,259 inherited and 81 stage 3 additions), with zero additions, removals or byte changes in stage 4. Both sorted inventory files hash to `a99f247f99127a21a747549ff48249dc958219d54ff9537a6d009033b068981d`. All 74 separately archived work/review files also matched. The historical viewer log append documented in stage 3 is included at its stage 3 hash. The six owner files listed below each matched the launcher's original hash and backup, retained an unstaged modification, and have no commits in this overnight range. [Entry audit](../../../output/playwright/studio-review/studio-morning/preservation/before.json) · [Exit audit and six hashes](../../../output/playwright/studio-review/studio-morning/preservation/after.json) · [Per-output inventory](../../../output/playwright/studio-review/studio-morning/preservation/after-outputs.json)

- `docs/FREE_ASSET_RESEARCH.md`
- `docs/HOME.md`
- `docs/UPSTREAM_README.md`
- `docs/architecture/RISKS.md`
- `docs/knowledge/OBSIDIAN-SETUP.md`
- `motions/cc0/mesh2motion/LICENSE-CC0.md`

The launcher’s stage 4 source scope is `studio/review/{packet,review}.js`, `studio/review_smoke.mjs`, `studio/equipment/{index.html,style.css,viewer.js}`, `studio/equipment_catalog_check.mjs`, `docs/architecture/SYSTEM.md`, `docs/knowledge/WORK.md` and this handoff. Generated evidence, binaries, downloaded reference media and private files stay local. No push, merge, deployment or publication occurred.

## Next five product milestones and human choices

1. **Observe a first-time reviewer on a physical phone.** Ask them to open an implement, return to its evidence, save a side view and explain the human status from the JSON. Choose whether the internal workflow is ready for more reviewers or needs a specific interaction fix.
2. **Make one local proof recoverable on another checkout.** Give an internal reviewer the expected paths and fingerprints. Verify that they can restore a missing reviewed file and recover the saved view. Choose whether the current recovery instructions suffice.
3. **Review one bodyweight export end to end.** A named movement reviewer checks feet, arms, timing and loop seam in both recordings. An anatomy reviewer inspects the surfaces. Record accept, request changes or defer for each responsibility against the exact GLB hash.
4. **Decide the upper-limb engineering budget.** Choose between deferring arm work and funding the isolated bind-control slice. Require protected hand, equipment, seam and bind parity before a held-shape trial. Keep articulated, bilateral and equipment movement work gated on a passing held shape.
5. **Decide the scope of any future release.** Have a rights reviewer record source, applicable consent, licenses, notices and redistribution terms for one candidate. The release owner can retain internal-only status, request replacement evidence, or separately authorize release review after the movement and anatomy gates pass.
