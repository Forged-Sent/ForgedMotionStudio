# Cycle 007 · MPFB thumb contact and transport

**Three-region contact passed on four separate static hand poses and through the existing right-arm arc. Full grip and full curl remain BLOCKED.** The fitted thumb clears the shaft and both heads, retains every earlier palm and little-finger face, and adds a 12–14-face distal pad patch. The three other pads remain outside contact reach at the fixed shaft. [Static comparisons at 960 and 320 px](http://127.0.0.1:8765/outputs/hand-capabilities/named-grip-thumb-cycle007-review/review.html) · [Matched moving views and two-second MP4](http://127.0.0.1:8765/outputs/hand-capabilities/curl-thumb-cycle007-review/review.html) · [Review ZIP](../../../outputs/hand-capabilities/curl-thumb-cycle007-review/review.zip)

| Capability | Measured status |
| --- | --- |
| Wrist and forearm mapping | **PASS** within the named diagnostic. The fixed `wrist.L` and `wrist.R` targets, forearm transforms and shaft poses match their controls. Four tests use one hand at a time. |
| Static thumb contact | **PASS** on right and left neutral and supinated poses. All three equipment solids have zero vertex penetration and zero penetrating skin triangles. The fixed palm and little-finger patches survive. |
| Right-arm transport | **PASS at 65 samples** for the existing 31.248°–47.248° elbow arc. All 172 palm, 14 thumb and four little-finger faces persist. The wrist remains neutral and the dumbbell follows the same 101.145 mm path. |
| Contact sensitivity | **PARTIAL.** Five of eight independent perturbations retain the three patches and clear all geometry checks. |
| Full grip, bilateral grip and complete curl | **BLOCKED.** Index, middle and ring remain open. The paired loaded hold and complete exercise have no qualification from this study. |
| Appearance, human movement and release | Appearance **PARTIAL**. Human review and movement/source-rights approval **PENDING**. Public use remains unapproved. |

## Static wrist, shaft and thumb

Base `200747bb9f9fe647186dfac23cd14fb3fb33f4a0` on `codex/sol-max-hands-20261209-223144`, continuing the run founded at `1879393b8d8c0e8933f53ab0da9d4377744301f3`. The runner selected GPT-6.2 Sol with max reasoning and owns the checkpoint. The original MPFB skin and neutral wrist control identify the rig (`f7bccfb7b8425c3da7975ffba90c32b8fce675beacb92fd4d9ab053d0156f036`). The catalog dumbbell identifies the implement (`eadc1cd47bead9993cce7cee306a25cd92653b418ad7ff4760c636720295ae4d`). [Source rig](../../../outputs/realistic-athlete/wrist-cycle001/open-neutral.glb) · [Catalog dumbbell](../../../outputs/equipment-library/dumbbell.glb) · [Named wrist and solver evidence](SOL-MAX-HAND-SYSTEM-CYCLE-002.md)

The offline study reruns Handhold at `270b74ee4d5c64f8e7d7ac19aea760115d3aba59` on the exact archived request. The output reproduces SHA-256 `88f6f96203afafb509be463931d4e83902c8df0d8c45259f3b9a8e8d13de763e`. The checkout, source notice, archived notice and new copies agree on MIT SHA-256 `f95988124673c284825e5db5950053bcd3af9ac5effc433542517e9657479563`, copyright 2026 Handhold contributors. The study uses the upstream solver in its isolated working copy. It imports no upstream meshes, motion or trained weights and changes no runtime dependency or license. The MPFB CC0 and tooling notices, project and equipment MIT notices and other inherited notices are byte-identical. [Solver trace](../../../outputs/hand-capabilities/named-grip-thumb-cycle007-review/solver-output.json) · [Full Handhold MIT notice](../../../outputs/hand-capabilities/named-grip-thumb-cycle007-review/licenses/HANDHOLD-MIT.txt) · [Attribution](../../../outputs/hand-capabilities/named-grip-thumb-cycle007-review/ATTRIBUTION.md)

The fit varies anatomical CMC adduction, opposition and twist, then MCP and IP flexion, using the guarded Handhold output as the starting pose. The shaft, wrist, arm and other finger rotations are fixed. The solver evaluates the MPFB skin on the catalog geometry, screens each retained face and clips skin triangles against the three convex equipment components. The exporter changes only three thumb joint rotations and an appended four-weight accessor. It reuses Cycle 006's mixed thumb-web support on 394 right or 402 left rows. Joint slots, positive influence assignments, inverse binds, rest position, topology, materials and the binary prefix remain identical. Skin outside the thumb influence set has zero measured displacement. [Fitter](../../../studio/hand_thumb_contact.py) · [Exporter](../../../studio/hand_thumb_contact_study.py) · [Bounds, local axes and quaternions](../../../outputs/hand-capabilities/named-grip-thumb-cycle007-review/poses.json)

| Static candidate | Retained seed palm / new total | Thumb faces | Closest thumb pad to shaft | Clearance at thumb-side head | Minimum thumb-web edge |
| --- | ---: | ---: | ---: | ---: | ---: |
| Right neutral | 171 / 171 | 12 | 0.742 mm | 3.518 mm | 0.599× |
| Right supinated | 171 / 172 | 14 | 1.071 mm | 4.677 mm | 0.547× |
| Left neutral | 172 / 172 | 13 | 0.904 mm | 4.170 mm | 0.568× |
| Left supinated | 172 / 172 | 13 | 0.904 mm | 4.170 mm | 0.568× |

All four retain their original four little-finger faces. The guarded seeds had **10.011 mm shaft and 17.663 mm head vertex penetration**, with 307 shaft-entering and 918 head-entering faces in each exported control. The fitted exports have no solid entry or proper body crossings incident to changed thumb skin. Their smallest whole-skin shaft clearances are **0.193–0.194 mm**. The same-angle right-supinated rotation-only control retains the new thumb patch and clears equipment, then fails web deformation at **0.357×** against the **0.5×** edge floor. Mixed-web support raises the minimum to **0.547×** with the same joint rotations and pad contact. [Decoded geometry and exact face witnesses](../../../outputs/hand-capabilities/named-grip-thumb-cycle007-review/validation.json) · [Same-angle 960 px wrist and palm captures](../../../outputs/hand-capabilities/named-grip-thumb-cycle007-review/capture/comparison/)

The palm and three-quarter comparisons show the thumb pad beside the shaft in the fitted poses. The equipment head partially obscures the thumb in side and oblique views. The other three digits visibly remain open. At 320 px, both galleries and the live viewer load without horizontal overflow. [Right supinated before, 960 px](../../../outputs/hand-capabilities/named-grip-thumb-cycle007-review/capture/comparison/r-supinated-open-palm-960.png) · [Right supinated after, 960 px](../../../outputs/hand-capabilities/named-grip-thumb-cycle007-review/capture/comparison/r-supinated-candidate-palm-960.png) · [Matched wrist and palm comparisons](../../../outputs/hand-capabilities/named-grip-thumb-cycle007-review/review.html)

## Boundaries of the measured grip

An independent static sensitivity check decoded eight additional GLBs around the right supinated pose. Both ±0.5° IP probes, both ±0.5 mm axial slides and the −0.15 mm radial slide retain all three patches. At −0.5° CMC opposition, the shaft acquires six penetrating faces and 0.024 mm of vertex depth. At +0.5° it clears but loses two of the original 14 fitted thumb faces. A +0.15 mm radial slide loses three palm faces. These are local tolerance measurements around the fixed mount. [Held-out offsets and geometry](../../../work/overnight/sol-max-hands-20261209/cycle-007/static-holdout/report.json)

The index, middle and ring closest distances in the fitted static exports are **38.395, 46.598 and 29.599 mm**. A separate reach calculation on the right-supinated and left-neutral decoded skin uses the `[0°,16°]`, `[0°,24°]` and `[0°,12°]` joint intervals and the actual lateral shaft geometry. For each eligible face it subtracts a weighted bound on joint-driven corner and centroid motion from the midpoint distances. The resulting best-face gap lower bounds are **22.487 mm index, 29.993 mm middle and 19.103 mm ring** over the complete intervals. Even with deformation, contact normals and self-collision omitted from the bound, no face can meet the 2 mm contact band under that fixed mount and those axes. A deeper single-digit reach or independently calibrated shaft pose is a separate task. [Right reach calculation](../../../work/overnight/sol-max-hands-20261209/cycle-007/distal-reach-r-supinated.json) · [Left reach calculation](../../../work/overnight/sol-max-hands-20261209/cycle-007/distal-reach-l-neutral.json)

## Two-second right-arm diagnostic and package

The [motion adapter](../../../studio/athlete_curl_thumb.py) applies the measured static thumb pose to Cycle 004 GLB `d21989c54b5e4d355c7b393c49592e605c0f0d0f5d8761ac385739bc7acafb7d`. At every sampled time, the hinge keys, equipment matrices, neutral wrist, smoothed elbow weights, all other joint matrices and all non-thumb skin positions match the parent. The original animation accessors and buffer bytes remain intact. The synthetic elbow lift and return uses no performer data. [Updated GLB](../../../outputs/hand-capabilities/curl-thumb-cycle007-review/wrist-mounted.glb) · [Pose data and source hashes](../../../outputs/hand-capabilities/curl-thumb-cycle007-review/motion.json)

At 65 decoded times the elbow minimum stays at **0.546×**, the web minimum is **0.547×** and non-gripping skin clears the implement by **52.883 mm**. All intended three-region faces persist and exact equipment clipping finds no penetration. The endpoint surface and matrices match at the seam. The three remaining pad failures still make the two-second diagnostic **BLOCKED** for full grip. [Motion geometry and witnesses](../../../outputs/hand-capabilities/curl-thumb-cycle007-review/geometry.json) · [Original versus fitted moving palm at peak, 320 px](../../../outputs/hand-capabilities/curl-thumb-cycle007-review/review.html) · [Peak wrist, 960 px](../../../outputs/hand-capabilities/curl-thumb-cycle007-review/review-captures/wrist-mounted-1000ms-wrist-960.png)

The standing curl reference packet establishes the palm-forward variation, with no synchronized source take or measured pad positions. The linked MedBridge PDF text was accessible. Page screenshot retrieval failed. The local wrist-curl preview shows distinct forearm support and hides the distal pad on the turning frames. The local farmer's walk candidate shows paired carry handles. Those visuals supply context for the comparisons, and no reference imagery or derived performer movement is in the export. The high-bar support packet remains separate. [Exact curl packet](../../../reference-library/packets/standing-single-arm-dumbbell-supinated-biceps-curl.md) · [Provider sheet](https://upswinghealth.com/wp-content/uploads/2020/09/Elbow-Strain.pdf) · [Carry packet](../../../reference-library/packets/farmers-carry-two-dumbbells.md) · [High-bar packet](../../../reference-library/packets/high-bar-barbell-back-squat.md)

## Verification and reproducibility

- **11 reviewed GLBs** passed Khronos with zero errors and one inherited warning apiece. All eight separate sensitivity GLBs also passed schema validation. Blender `4.5.11 LTS` (`4db51e9d1e1e`) and Chromium `145.0.7632.6` independently decoded the static GLBs and the moving case at nine times. Maximum skin errors are **1.225 µm** and **0.248 µm**. Moving implement errors are **0.918 µm** and **0.061 µm**. Nine static evidence faults and six moving evidence faults resolve to **NOT VERIFIED** and recover after restoring the original bytes. [Static consumer report](../../../outputs/hand-capabilities/named-grip-thumb-cycle007-review/capture/comparison/report.json) · [Moving Blender](../../../outputs/hand-capabilities/curl-thumb-cycle007-review/blender-parity.json) · [Moving Chromium and recording](../../../outputs/hand-capabilities/curl-thumb-cycle007-review/capture/browser.json)
- The 25-member review ZIP preserves the **BLOCKED** verdict and rejects 18 missing or altered member probes. It carries the baked pose and motion data, exact rights notices, GLB, poster and MP4. Chromium reopens the packaged GLB and MP4 at 320 px and matches the equipment position at 0.5, 1.0 and 1.5 s. The 24 fps loop decodes to 48 frames with equal decoded endpoints. [ZIP](../../../outputs/hand-capabilities/curl-thumb-cycle007-review/review.zip) · [Reopen readback](../../../work/overnight/sol-max-hands-20261209/cycle-007/browser-reopen.json)
- The second static build reproduces all nine GLBs, manifest, validation, pose and solver trace byte for byte. The independent clean source overlay at the base commit reproduces both moving GLBs, motion, geometry, manifest, parity samples and MP4. It reruns Blender and Chromium and verifies its own review ZIP. The source and output hashes for the six owner files and 45 prior identities match. Python **401** and Node **11** pass. The relaxed athlete selector, prior 40-fault held viewer and squat archive browser tests pass. [Custody and test audit](../../../work/overnight/sol-max-hands-20261209/cycle-007/audit.json) · [Clean rebuild](../../../work/overnight/sol-max-hands-20261209/cycle-007/clean-rebuild.json) · [Test and tool logs](../../../work/overnight/sol-max-hands-20261209/cycle-007/)

Use fresh run names when repeating a build. The static study builds and verifies with exit **2 / PARTIAL**. The moving build and seal exit **2 / BLOCKED** for full grip. The portable recipe and ZIP integrity checks exit **0**.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$grip = 'named-grip-thumb-cycle007-reproduction'
$arc = 'curl-thumb-cycle007-reproduction'
$blender = 'work/toolchain/blender-4.5.11-windows-x64/blender.exe'
python studio/hand_thumb_contact_study.py $grip
python studio/hand_thumb_contact_study.py $grip --verify
foreach ($model in (Get-ChildItem "outputs/hand-capabilities/$grip" -Filter '*.glb')) {
    node studio/validate_gltf.mjs $model.FullName
}
& $blender -b --factory-startup -t 2 --python-exit-code 1 -P studio/hand_contact_blender.py -- $grip
node studio/hand_capabilities_capture.mjs --run $grip --capture-label review --surface-parity
python studio/athlete_curl_thumb.py $arc --grip-run $grip
$out = "outputs/hand-capabilities/$arc"
node studio/validate_gltf.mjs "$out/control.glb"
node studio/validate_gltf.mjs "$out/wrist-mounted.glb"
& $blender -b --factory-startup -t 2 --python-exit-code 1 -P studio/hand_grip_motion_native.py -- $arc
node studio/hand_grip_motion_capture.mjs $arc
python studio/athlete_curl_thumb.py $arc --seal
python studio/animation_recipe.py verify "$out/recipe.json" --variation standing-single-arm-dumbbell-supinated-biceps-curl
python studio/animation_recipe_archive.py pack "$out/recipe.json" "$out/review.zip" --variation standing-single-arm-dumbbell-supinated-biceps-curl
python studio/animation_recipe_archive.py verify "$out/review.zip" --variation standing-single-arm-dumbbell-supinated-biceps-curl
python -m unittest discover -s tests -v
node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs
```

## Next work

1. Calibrate a deeper ring-finger reach on the same MPFB wrist and compare supported skin through the required MCP, PIP and DIP angles. Retain the three existing patches and confirm all shaft and head margins before adding another digit.
2. Extend elbow support above 47.248° using a separate held-out trajectory. Keep the wrist and three contact patches pinned and measure skin crossings before progressing to a full curl recipe.
