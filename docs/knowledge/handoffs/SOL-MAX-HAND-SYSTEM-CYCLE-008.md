# Sol Max cycle 008 | MPFB thumb-web and little-finger folds

**PASS for sampled unloaded skin.** The composed MPFB export clears the compound wrist and digit regression at all 241 samples. The archived thumb-web motion and new little-finger loop also pass. Appearance and movement remain **PENDING**. The sampled shapes use the original CC0 MPFB mesh and four-weight rig.

[Matched 320 and 960 px views](http://127.0.0.1:8765/outputs/realistic-athlete/wrist-fold-cycle008-web/review.html) · [Right thumb-web close-up](../../../outputs/realistic-athlete/wrist-fold-cycle008-web/comparison/archived/witness-R-web-close-960.png) · [Right little-finger close-up](../../../outputs/realistic-athlete/wrist-fold-cycle008-little/comparison/isolated-little/witness-R-little-close-960.png) · [Portable review ZIP](../../../outputs/realistic-athlete/wrist-fold-cycle008-web/review.zip)

## What changed

The [local projector](../../../studio/hand_oriented_skin.py) measures a crease edge along its transported rest direction and a triangle against its transported rest normal. The previous unsigned projection could pull an edge past the crease and still recover its length. The [frozen field](../../../studio/hand_fold_basis.py) fits signed local corrections offline on fixed angle grids, then exports sparse position and normal targets driven by ordinary glTF morph weights. Bone tracks, mesh topology and inverse binds are preserved. Whole-weld deltas keep split UV vertices together. The palm and distal pads retain their exact positions against the matched supported controls.

The [web study](../../../studio/athlete_fold_study.py) uses the calibrated palm-plane CMC adduction axis. The [little-finger study](../../../studio/athlete_little_fold.py) adds a PIP field after the retained Cycle 003 corrective while keeping its existing targets and sampled weights. The [composed exporter](../../../studio/athlete_fold_composite.py) uses a denser CMC and MCP grid plus the earlier four-digit blends confined to original influence slots outside the complete incident web. The complete driver key schedule is supplied in all current exports. A future caller needs to include every driver rotation key in the bake schedule.

## Exported geometry

| Study | Samples | Observed result |
| --- | ---: | --- |
| Composed wrist, thumb and finger motion | 241 | **PASS.** The denser web field and 6,545 disjoint digit blend rows raise the left/right hand edge minima to 0.5386× and 0.5156×. Web area minima are 0.1566× and 0.1679×. Both wrist bands stay above 0.7974×. Zero proper crossings, collapsed faces, added seam displacement, pad displacement or endpoint drift. Maximum web morph displacement is 0.854 mm. [Decoded geometry](../../../outputs/realistic-athlete/wrist-fold-cycle008-composite/geometry.json) |
| Fresh composed poses | 17 | **PASS** for decoded geometry at nine independent off-grid keys and their midpoints. The same fields and weights give a 0.5141× minimum edge and 0.1690× minimum area, with zero crossings. Wrist bands stay above 0.8089×. The sparse clip exceeds native Blender parity in both control and candidate. Additional keys on the same quaternion paths restore consumer parity. [Independent measurements](../../../outputs/realistic-athlete/wrist-fold-cycle008-composite-holdout/geometry.json) · [Sparse consumers](../../../outputs/realistic-athlete/wrist-fold-cycle008-composite-holdout/comparison-fresh/asynchronous/consumer-readback.json) · [Resampled consumers](../../../outputs/realistic-athlete/wrist-fold-cycle008-composite-holdout-resample/comparison/consumer-readback.json) |
| Archived thumb/index motion | 181 | **PASS.** Right face `25592` recovers from 0.0695× to 0.1362× area at 2.044 s. Its projected area changes from −0.0052× to +0.1038×. The corrected clip has zero qualifying collapsed faces or crossings and a 0.588 mm maximum local displacement. [Indexed mesh witness](../../../outputs/realistic-athlete/wrist-fold-cycle008-web/comparison/archived/witness-mesh-960.png) |
| Original compound wrist and digit fit | 241 | **BLOCKED.** Left/right minimum web areas fall to 0.0935× and 0.0896×. Left/right whole-hand edge minima reach 0.3946× and 0.3981× outside the web. Both wrist bands clear the strain gate. [Regional measurement](../../../outputs/realistic-athlete/wrist-fold-cycle008-thumb-grid/regional-comparison.json) |
| Archived little-finger poses | 1 per pose | **PASS.** The isolated and coupled right-hand minima improve from 0.4985× and 0.4825× to 0.5498× and 0.5468×. The previous isolated crossing between faces `17874` and `17877` clears. [Isolated indexed mesh witness](../../../outputs/realistic-athlete/wrist-fold-cycle008-little/comparison/isolated-little/witness-mesh-960.png) |
| New wrist, ring and little-finger loop | 241 | **PASS.** The right minimum improves from 0.4668× to 0.5319×. The left minimum is 0.5422×. The previous frozen field crossed at 35 samples. The appended corrective has zero crossings and no qualifying collapsed faces. Maximum displacement is 0.776 mm. [Decoded deformation](../../../outputs/realistic-athlete/wrist-fold-cycle008-little/geometry.json) |

The four-angle lattice underfit between construction points. At three failing off-grid poses, direct signed projection restored local area to 0.178–0.190× within 0.686 mm. The current eight position targets can represent these sampled corrections within 0.020 mm when coefficients are fit directly to the witness. The denser grid uses 77 CMC and MCP samples per side. A separate blend probe recovers the four-finger length gate at five exact failing poses, while leaving web geometry identical. The composed profile combines both changes on the same regression pose track. [Alternative support probe](../../../work/overnight/sol-max-hands-20261209/cycle-008/composition-probe.json) · [Web-grid comparison](../../../outputs/realistic-athlete/wrist-fold-cycle008-thumb-grid/regional-comparison.json)

The shared gates are 0.5–2.0× rest edge length for edges at least 0.5 mm long, at least 0.1× area for eligible triangles and zero hand-incident proper crossings. The collision check excludes weld-adjacent triangles, coplanar overlap and containment. These measurements apply at decoded keys and midpoints. The signed values in the witness plates describe the local fold orientation.

## Matched review

The thumb-web repair appears at close range around the radial crease. The shaded silhouette change is small at 320 px. The indexed mesh plates mark the affected triangle and edge, with a shared millimetre scale. The wrist alignment and fingertip positions match within each supported-to-corrected pair. The full-body stills retain the earlier hip and knee appearance concerns. [Side loop](../../../outputs/realistic-athlete/wrist-fold-cycle008-composite/comparison-composite/asynchronous/side-loop.mp4) · [Wrist loop](../../../outputs/realistic-athlete/wrist-fold-cycle008-composite/comparison-composite/asynchronous/wrist-loop.mp4)

| Shared camera | 320 px per panel | 960 px per panel |
| --- | --- | --- |
| Standing front | [320](../../../outputs/realistic-athlete/wrist-fold-cycle008-composite/comparison-composite/asynchronous/standing-front-context-320.png) | [960](../../../outputs/realistic-athlete/wrist-fold-cycle008-composite/comparison-composite/asynchronous/standing-front-context-960.png) |
| Descent side | [320](../../../outputs/realistic-athlete/wrist-fold-cycle008-composite/comparison-composite/asynchronous/descent-side-context-320.png) | [960](../../../outputs/realistic-athlete/wrist-fold-cycle008-composite/comparison-composite/asynchronous/descent-side-context-960.png) |
| Bottom oblique | [320](../../../outputs/realistic-athlete/wrist-fold-cycle008-composite/comparison-composite/asynchronous/bottom-three-context-320.png) | [960](../../../outputs/realistic-athlete/wrist-fold-cycle008-composite/comparison-composite/asynchronous/bottom-three-context-960.png) |
| Bottom right wrist | [320](../../../outputs/realistic-athlete/wrist-fold-cycle008-composite/comparison-composite/asynchronous/bottom-R-wrist-close-320.png) | [960](../../../outputs/realistic-athlete/wrist-fold-cycle008-composite/comparison-composite/asynchronous/bottom-R-wrist-close-960.png) |
| Bottom right palm | [320](../../../outputs/realistic-athlete/wrist-fold-cycle008-composite/comparison-composite/asynchronous/bottom-R-palm-close-320.png) | [960](../../../outputs/realistic-athlete/wrist-fold-cycle008-composite/comparison-composite/asynchronous/bottom-R-palm-close-960.png) |
| Return left palm | [320](../../../outputs/realistic-athlete/wrist-fold-cycle008-composite/comparison-composite/asynchronous/return-L-palm-close-320.png) | [960](../../../outputs/realistic-athlete/wrist-fold-cycle008-composite/comparison-composite/asynchronous/return-L-palm-close-960.png) |

The air-squat packet's cached ACE side still shows unloaded hands forward and low. The StrengthLog frames show a clasp. The staggered wrist and finger tracks are synthetic stress poses on the preserved Counterbalance body motion. Calibrated hand angles are missing from the reference packet. [Exact variation packet](../../../reference-library/exercises/squat/air-squat.md)

## Consumers and custody

Khronos reports zero errors and one inherited warning per core GLB. Blender 4.5.11 `4db51e9d1e1e` and Chromium 145 with Three r170 read the composed indexed skin within 2.003 µm and 0.237 µm at nine poses. The paired side and wrist MP4s each decode to 96 frames at 24 fps. The clean source overlay reproduces the composed GLB, basis and both MP4s, and reruns the two consumers. [Exact consumer receipt](../../../outputs/realistic-athlete/wrist-fold-cycle008-composite/comparison-composite/asynchronous/consumer-readback.json) · [Clean overlay](../../../work/overnight/sol-max-hands-20261209/cycle-008/clean-composition.json)

The sparse fresh clip returned a 12.694 µm Blender difference at 2.033 s on both the unmodified control and the composed candidate. Adding keys along the same quaternion paths restores Blender and Chromium agreement within 1.961 µm and 0.237 µm at the same nine probes. The sparse GLBs and their failed consumer report are retained. [Resampling and decoded GLB comparison](../../../outputs/realistic-athlete/wrist-fold-cycle008-composite-holdout-resample/same-motion.json)

The composed model SHA-256 is `19b92cfb141675f5382a2f56dbde2b116bda073165467148c9caed001e505187`. The portable 21-member archive retains **PARTIAL** engineering and **NOT VERIFIED** equipment contact. Its SHA-256 is `ced5725c6af574b736bbd3b7f55d728a12f791ccd3ace43598cc4fb2878c5c3a`. It rejects 16 altered or missing members. Chromium verified the 320 px gallery, rejected seven changed or missing inputs, recovered on restoration and synchronized three GLB and MP4 poses from the ZIP. [Browser review](../../../work/overnight/sol-max-hands-20261209/cycle-008/gallery-browser-v2.json) · [Archive audit](../../../work/overnight/sol-max-hands-20261209/cycle-008/audit-final.json)

The Python suite passes 404 tests and Node passes 11. The existing relaxed-athlete smoke passes its eight evidence faults, the held viewer passes its 40 cases, and the saved air-squat, carry and bounded-curl archives reopen at their original verdicts. All six owner files and 45 prior identities match. The runner owns the source checkpoint. [Prepared suite and archive logs](../../../work/overnight/sol-max-hands-20261209/cycle-008/)

## Reproduce on the prepared checkout

Cycle base `577315610569709e6f3154b625e554f086d3594d` on `codex/sol-max-hands-20261209-223144`, continuing the overnight run from `1879393`. The parent elbow control is `3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da`. Build records bind source, pose and model identities. The MPFB 2.0.16 CC0 asset and local MIT motion notices match their saved copies. The Handhold checkout remains `270b74ee4d5c64f8e7d7ac19aea760115d3aba59` with MIT file digest `f95988124673c284825e5db5950053bcd3af9ac5effc433542517e9657479563`.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
python studio/athlete_fold_study.py fit wrist-fold-repeat-web
python studio/athlete_fold_study.py export wrist-fold-repeat-web
python studio/athlete_fold_validate.py wrist-fold-repeat-web
python studio/athlete_little_fold.py fit wrist-fold-repeat-little
python studio/athlete_little_fold.py export wrist-fold-repeat-little
python studio/athlete_little_fold.py validate wrist-fold-repeat-little
python studio/athlete_fold_composite.py wrist-fold-repeat-composite --web-run wrist-fold-repeat-web
python studio/athlete_fold_composite.py wrist-fold-repeat-composite --verify
node studio/validate_gltf.mjs outputs/realistic-athlete/wrist-fold-repeat-composite/asynchronous-corrected.glb
python -m unittest discover -s tests -v
node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs
```

The original web study returns exit 2 for its blocked compound case. The local captures use `work/athlete-wrist-capture-cycle001.mjs` and Blender `4.5.11 LTS` with `cycle-003/native_skin.py` on the same exact camera and pose jobs. [Commands, source overlays and logs](../../../work/overnight/sol-max-hands-20261209/cycle-008/)

## Next work

1. Extend the sparse composed holdout to a densely keyed motion with independent wrist, thumb and index timing. Continue measuring area, direction and nonadjacent crossings on the actual exported mesh before increasing the angle range.
2. Apply the qualified local support to a single ring-finger approach on the Cycle 007 fixed shaft. Preserve the existing palm, thumb and little-finger contacts and recheck both heads. Full grip and curl acceptance remain **BLOCKED** pending the missing pads and deeper elbow support.
