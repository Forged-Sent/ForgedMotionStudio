# Combined one-hand support candidate

**2026-11-23 — Support technical PASS; visual PARTIAL. Movement not assessed;
human approval pending; bilateral optimization BLOCKED.**

Continues [isolated finger closure](MPFB_FINGER_CLOSURE_REVIEW.md) from `9893264`
on `codex/mpfb-combined-support`. The candidate combines the six reviewed
`cup-composite` rotations with all eight reviewed ring/PIP/DIP increments. No
angles were increased. The validated −20° thumb, mesh attributes/topology,
weights, inverse binds, equipment geometry and all tolerances are preserved.
The original reference close-up was inspected again before implementation;
its upper-head support does not establish a one-handed horizontal shaft grip.

## Composition and checks

Repeated `--cup-combine-from` arguments allow existing reviewed components from
different runs. Each required pose must resolve to exactly one source; missing,
ambiguous, unused, duplicate or failed sources are rejected. Each selected
source pose is re-exported and must match its reviewed GLB bytes before the new
combination is generated. The old single-source CLI and six-case default remain
compatible. Composition never inherits equipment or bilateral approval.

`combined-bare` contains five preserved base cases, nine byte-matched component
poses and the fresh `close-composite`. The new combination passes all existing
technical gates. Whole-hand edges range **0.536932–1.801519×** rest length, with
middle PIP nearest the unchanged 0.5× lower limit. No screened triangle area
collapses or tested disjoint digit/palm proper crossings were detected.
Independent full-mesh prediction differs from export by at most **0.436 µm**.
All three thumb joint matrices and 777 pure-thumb vertices remain exactly fixed;
mixed thumb/palm skin moves by up to **0.733706 mm** under its existing weights.

The separate forearm diagnostic retains its inherited **0.331573×** minimum
edge ratio and seven edges below 0.5×. It is not an existing acceptance gate and
is not waived or promoted here. Technical PASS is scoped to the current checks,
not whole-character anatomical acceptance. Proper-crossing masks exclude mixed
faces, coplanar overlap and containment; static endpoints do not establish
continuous collision safety, force balance or grip stability.

## Actual equipment result

After the bare combination passed technical and bounded contour review, the
existing equipment placement built `combined-support/one-hand-support.glb`.
The regenerated bare combination first matched its newly reviewed bytes.
The unchanged dumbbell has an actual palm/shaft surface gap of **2.035410 mm**;
maximum measured hand and other-body vertex penetration is **0 mm**. These pass
the original <5 mm contact and <3 mm penetration gates. The gap is unchanged
from `cup-shaft`, so the combination has not repaired the limiting palm contact.

Supplemental actual-triangle measurements confirm the missing finger contact:

| Region | Prior cupped shaft gap | Combined shaft gap |
| --- | --- | --- |
| Palm | 2.035 mm | 2.035 mm |
| Thumb | 0.518 mm | 0.518 mm |
| Index | 59.100 mm | 59.100 mm |
| Middle | 55.076 mm | 54.826 mm |
| Ring | 52.335 mm | 49.851 mm |
| Pinky | 40.342 mm | 40.342 mm |

These use actual lateral shaft triangles and majority-weight region faces,
excluding mixed faces. They are supplementary diagnostics, not new acceptance
gates or anatomical segmentation. The nearest head is still 25.822 mm from the
ring and 6.920 mm from the pinky. The equipment world matrix is exactly unchanged.
All **1,381 vertices with any thumb influence** are exactly unchanged relative
to the previous cupped support; the 0.733706 mm mixed-thumb motion relative to
the original m20 pose is inherited, not introduced by the new closure increments.
`contact-detail.json` and its hash-bound reproduction script record these facts.

Actual context and three-quarter 960-pixel renders, plus context/side 320-pixel
views, show four curled fingers but a shaft still over the palm heel. Fingers
do not visibly surround it. **Bare combined contour PASS does not mean secure
equipment support PASS.** Support appearance remains PARTIAL; no force balance,
load-bearing, anatomy or exercise claim is made. The static candidate preserves
the failed/unapproved statuses of earlier exercise and Heatsy milestones.

## Evidence and reproduction

Existing movement, Heatsy and catalog assets remain unchanged. No new exercise
animation or MP4 is generated. Generated evidence stays local and uncommitted
under `outputs/hand-capabilities/`.

- **176 tests PASS in 59.729 s**; new regression covers complete, unique review
  ownership and failure propagation across multiple source runs.
- Both newly generated unique GLBs (bare combination and equipment support)
  pass glTF validation with zero errors and the previously disclosed non-root
  skinned-node warning. Reused poses match previously validated bytes.
- A fresh `combined-support-reproduce` build reproduces all seven case GLBs.
- **4,304 protected files** remain byte-identical. Six pre-existing user edits
  are retained outside the task commit. No outputs, reference cache or assets
  are committed.
- Chromium 145.0.7632.6: maximum node parity error **0.997 µm**, below the
  unchanged 10 µm limit. Bare capture has 166 PNGs; support has 78 per pass.
  Support peaks at one asset/mixer, three geometries, one texture and two
  programs; all tracked resources return to zero (8 loads/8 disposals).
  Final reviewed capture passes all five missing/stale sidecar checks.
  Resource counts are not frame-rate or mobile performance measurements.
- Independent strong-model code review found no material issues. Analytical
  prediction and browser capture were delegated in bounded scopes; final
  integration/image review remained with the coordinator. No lower-cost
  capability margin or savings are claimed.

Local [before/after review](http://127.0.0.1:8765/outputs/hand-capabilities/combined-support/review.html),
[support viewer](http://127.0.0.1:8765/studio/hand-capabilities.html?run=combined-support&case=one-hand-support),
and [bare-hand review](http://127.0.0.1:8765/outputs/hand-capabilities/combined-bare/review.html).
Choose **Arm context** in the viewer to see the entire implement. Evidence files
include `validation.json`, `visual-review.json`, `capture/reviewed/report.json`
and `preservation.json` in `combined-support/`. The GLB SHA256 is
`518eba94b7fe5682c58b5401613309b819a7d00918aa9abb15e3adacf6aa1114`.

Next milestone: establish a matched one-hand shaft contact target and evaluate
the equipment/contact frame against the actual palm and digit surfaces. More
curl alone has not produced useful shaft contact. Any new placement or pose
must retain the thumb, geometry and tolerance gates and receive its own review;
bilateral optimization remains blocked.

Use fresh run names with the pinned Blender 4.5.11 LTS toolchain:

```powershell
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background --factory-startup -P studio/hand_capabilities.py -- --run combined-new --support-from final --thumb-support-from thumb-refine --thumb-pose thumb-plane-m20 --cup-combine-from cup-composite --cup-combine-from closure-probe --cup-pose close-composite
python studio/hand_capabilities_validate.py outputs/hand-capabilities/combined-new/manifest.json
$env:PLAYWRIGHT_BROWSERS_PATH='C:/Users/Cornw/AppData/Local/ms-playwright'
node studio/hand_capabilities_capture.mjs --run combined-new
# Equipment requires separate technical and rendered review of the combination:
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background --factory-startup -P studio/hand_capabilities.py -- --run combined-new-support --support-from final --thumb-support-from thumb-refine --thumb-pose thumb-plane-m20 --cup-support-from combined-bare --cup-pose close-composite
python studio/hand_capabilities_validate.py outputs/hand-capabilities/combined-new-support/manifest.json
node studio/validate_gltf.mjs outputs/hand-capabilities/combined-new-support/one-hand-support.glb
python -m unittest discover -s tests -v
```

The retained wrist-only failing control keeps aggregate validation **PARTIAL**
and its CLI exit **2**. No acceptance threshold is weakened to make the aggregate
green. Input and tool hashes are recorded by the existing manifest, validator
and browser evidence contracts. The analytical `combined-prediction.json` is
pre-export evidence; actual exported validation takes precedence.
