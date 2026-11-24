# MPFB isolated hand capabilities

**2026-11-23 — PARTIAL. Bilateral optimization remains BLOCKED.** This separate
diagnostic responds to the request to establish individual hand capabilities
before another goblet fit. It does not replace the catalog, shaft squat, rejected
head-support evidence or unresolved Heatsy repair.

## Observed result

| Static case | Technical | Coordinator visual review, 960 / 320 px | Human |
| --- | --- | --- | --- |
| Neutral open hand | PASS | PASS for coherent open-hand shape; coarse surface detail remains | Pending |
| Distributed forearm rotation | PASS | PASS for isolated palm-up wrist continuity | Pending |
| Additional 20° wrist bend | PASS | PASS for isolated modest bend | Pending |
| Wrist-only roll control | FAIL | FAIL: sharp wrist narrowing and thumb-web distortion | Pending |
| One-hand shaft support | FAIL | FAIL: shaft floats above palm | Pending |

These are engineering screens, not approval of anatomical fidelity, physiological
range or exercise instruction. “Neutral” means the unchanged local hand pose in
this fixture, not an independently established anatomical neutral position. The
fingers are open/spread, not a demonstrated relaxed resting hand or closed grip.
No bilateral solve, full movement, replacement hand, topology edit, skin-weight
edit, equipment enlargement or disguised contact was attempted.

## What the comparison isolates

The final wrist-only control and distributed-roll case reach the same wrist
endpoint: maximum rotation-matrix component difference **6.81e-7** and position
component difference **0.446 µm**. Both retain the same finger/metacarpal local
transforms. The approximately 92° fixture roll is applied either at the wrist
or through the two existing forearm bones, split by bone length. This is not a
clinical supination range measurement.

The wrist-boundary edge range changes from **0.319–2.081×** rest length in the
wrist-only control to **0.785–1.322×** with distributed roll. The fixed screen is
0.5–2.0× for edges at least 0.5 mm long, plus a triangle-area screen. Core hand
transport remains rigid within the 10 µm threshold. The distributed case still
has **seven forearm-region edges below 0.5×**, outside the isolated wrist gate.
Whole-arm context images expose this residual elbow/forearm limitation.

| Possible cause | Supported conclusion |
| --- | --- |
| Skeletal degrees of freedom | Existing quaternion wrist/forearm joints can produce these isolated poses. Rotation locks are false and no imported pose constraints intervene. Thumb opposition and closed-grip adequacy are NOT VERIFIED. |
| Coordinate transforms | Exported joint positions, orthonormal transforms, original binds, core surface transport and matched control endpoint pass. No evidence of a global coordinate/bind failure in these cases. |
| Skin weights | Concentrated relative wrist rotation collapses the weighted transition; distributing the rotation improves it with weights unchanged. This implicates pose/roll distribution interacting with skin blending, not proof that weights alone are defective. |
| Mesh topology | The unchanged neutral hand remains coherent. Coarse contours remain visible. These results do not justify a replacement hand or establish topology as the primary cause; local topology and weights have not been independently separated. |

The one-hand failure has a narrower explanation. The unchanged open thumb limits
shaft lowering within nine bounded equipment-only centerline placements. Actual
exported palm/shaft triangles are **6.678 mm** apart, failing the existing **5 mm**
contact gate; measured hand and other-body vertex penetration is **0 mm**. The
limiting point is predominantly thumb-weighted vertex 67851. A read-only probe
lowering the dumbbell 2 mm gives a 4.685 mm gap but 1.334 mm thumb penetration.
That numerical pass is rejected visually; it would not prove physical palm
support. This does not show that all one-hand poses are impossible. Individual
thumb positioning and contact targets remain unproven, not a demonstrated lack
of skeletal DOF.

## Evidence and preservation

Final local artifacts are under `outputs/hand-capabilities/final/`:

- `manifest.json`: five static GLBs, Blender joint expectations, source/script
  hashes, actual sample time, rig DOF inventory and prerequisite review hashes.
- `validation.json`: decoded geometry/normal/weight/topology/bind preservation,
  163-joint parity, rigid core, deformation regions and actual equipment surfaces.
- `visual-review.json`: recorded coordinator observations, separately bound to
  manifest and validation bytes; never inferred from technical PASS.
- `capture/reviewed/`: palm, dorsal, side, three-quarter and arm-context images
  at 960 and 320 pixels, per-case UI screenshots and browser report.
- `review.html`: lightweight image-only comparison; click 320 px for 960 px.
- `licenses/` and `ATTRIBUTION.md`: retained source attribution.

All **2,270 protected files** in the task-start hash inventory remain unchanged,
including the original 1,139-file baseline, later evidence, catalog, motion and
reference caches. Six pre-existing user edits are left unstaged. Generated
artifacts remain ignored and local. Original source hashes:

| Input | SHA-256 |
| --- | --- |
| Bodyweight source GLB | `d5338f85672114c0b0d40dfb07f4249009e8e97990800dd657775594dfc43ca7` |
| Existing shaft goblet GLB | `98785f00eb2a925a945b8538cf513bf62268097a885fa8f7304233a9264fd6da` |
| Standalone dumbbell GLB | `eadc1cd47bead9993cce7cee306a25cd92653b418ad7ff4760c636720295ae4d` |

Pinned toolchain: Blender **4.5.11 LTS**, Three.js **0.170.0**, Playwright
**1.58.2**, gltf-validator **2.0.0-dev.3.10**. The source is imported at **24 fps**,
sampling its frame 1 at **1/24 s**, then held in a single time-zero exported key.
It is not exactly the original 1/30 s starting pose. This retained sample is
explicit, so the already-reviewed fixtures remain byte-identical.

Earlier `initial`, `support`, `reviewed` and `reviewed-02` directories are retained
as evidence. The first two review runs used a wrist-local-axis control whose
endpoint differed by 17.243°; they must not support a matched causal comparison.
`final` uses the corrected common forearm axis and an explicit endpoint gate.
The other four case GLBs remain byte-identical. The support builder now refuses
to continue if regenerated neutral/rotation/bend hashes differ from the poses
whose visual review passed. A new recipe requires a new review.

## Reproduction

From the repository root, with the existing local source artifacts and reviewed
`initial` prerequisite packet available:

```powershell
& work/toolchain/blender-4.5.11-windows-x64/blender.exe -b --factory-startup --python-exit-code 1 -P studio/hand_capabilities.py -- --run repeat --support-from initial
python studio/hand_capabilities_validate.py outputs/hand-capabilities/repeat/manifest.json
node studio/validate_gltf.mjs outputs/hand-capabilities/repeat/one-hand-support.glb
$env:PLAYWRIGHT_BROWSERS_PATH='C:/Users/Cornw/AppData/Local/ms-playwright'
node studio/hand_capabilities_capture.mjs --run repeat
python -m unittest discover -s tests -v
python -m http.server 8765 --bind 127.0.0.1
```

The capability validator intentionally exits **2 / PARTIAL**: the control and
support fail. It is not an all-green build. Without a prerequisite review, omit
`--support-from` to generate only the four hand/wrist diagnostics. Review their
actual captures before authoring a hash-bound `visual-review.json`; do not
auto-promote a numerical result. Captures and builds refuse an existing output
directory. To regenerate the gallery from the final reviewed evidence, use
`python studio/hand_capabilities_review.py --run final --capture-label reviewed`
before `review.html` exists.

Viewer: `http://127.0.0.1:8765/studio/hand-capabilities.html?run=final`.
Comparison: `http://127.0.0.1:8765/outputs/hand-capabilities/final/review.html`.
The viewer is static: orbit/zoom and view presets work, but it does not expose
playback or scrubbing for a held pose. No new MP4 or animated exercise is claimed.

## Validation

Validation completed with **155 unit tests PASS in 45.968 s**, five GLBs each
with **zero glTF errors and one disclosed `NODE_SKINNED_MESH_NON_ROOT` warning**,
and all 2,270 protected hashes unchanged. This local consumer still requires
parity checks; other GLB consumers are untested. Final GLBs reproduce all five
corrected `reviewed-02` case hashes. The diagnostic validator's expected exit
remains 2, independent of the passing test suite and file-format validator.

Chromium **145.0.7632.6** captured **56 final screenshots**. All five cases compare
163 joint positions against Blender within **0.997 µm** of the unchanged 10 µm
gate. Actual fetched GLB, manifest and review hashes match disk. Five missing or
stale sidecar tests leave the relevant status unreviewed. Repeated selections
retain one asset/mixer, at most three geometries, one texture and two programs;
all reach zero on disposal. These are lifecycle measurements, not mobile-device
frame-rate or loading-latency benchmarks.

## Next gate

Human review of the isolated neutral/rotation/bend images remains pending. The
next bounded technical experiment is **one thumb articulation at a time**, with
the unchanged hand and equipment, to distinguish usable thumb DOF/axis mapping
from local blending/topology limits. It must establish convincing one-hand
support before bilateral optimization resumes. Preserve the same contact and
penetration limits and reject visually false contact even inside their numeric
tolerances. The existing shaft squat technical PASS and Heatsy PARTIAL remain
independent.

Strong-model work was retained for geometry, transform diagnosis, validation and
integration. Independent agents reviewed transform mechanics, exported evidence
and browser lifecycle. Lower-cost capability headroom was not established, so no
unverified cost-saving claim or lower-capability delegation was made.
