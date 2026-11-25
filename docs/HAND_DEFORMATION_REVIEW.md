# Controlled hand deformation laboratory

**2026-11-25 — PARTIAL. Corrected middle-PIP cycle passes scoped technical
checks; a naturally articulating complete hand has not been demonstrated.**
Agent visual assessment: improved local contour, still PARTIAL. Human approval
pending. Bilateral fitting, equipment optimization and exercise promotion remain
blocked. The evidence does not establish that MPFB is fundamentally unsuitable.

Branch `codex/hand-deformation-lab` starts at `0f592ff`, retaining `a9c931f` and
the [previous research](HAND_INTERACTION_RESEARCH.md). The user explicitly
authorized separately named derivatives of pivots, binds, weights, topology,
skinning and correctives. Protected originals and six pre-existing user edits
were not used as writable experiment files.

[Interactive laboratory](http://127.0.0.1:8765/studio/hand-deformation.html) ·
[320-pixel video-only loops](http://127.0.0.1:8765/outputs/hand-capabilities/deform-02/capture-reviewed/preview.html) ·
[independent LibHand comparison](http://127.0.0.1:8765/outputs/hand-capabilities/deform-reference02/review.html).
Choose the initial study to inspect axis, pivot, weight, DQS and rejected
strain-corrective alternatives. The refined study contains the corrected PIP
and rejected transfer to the rest of the hand. All cameras are shared within
each MPFB comparison. Reference-model cameras are separately labeled source
conventions; they are not calibrated anatomical camera matches across models.

## What was reproduced and separated

The actual prior GLB reproduces middle-PIP collapse in a two-second numerical
test. At its closed pose, that boundary reaches 0.068253× edge length; the
previous full-cycle minimum of 0.013482 remains reproducible. The prior
Handhold reach improvement did not solve deformation. No Handhold source,
equipment definition, protected thumb pose or Heatsy asset was altered here.

The laboratory holds rest geometry, dimensions, target motion and thresholds
constant. It samples isolated middle PIP from 0–90° in 5° increments and exports
six-second cycles with 181 keys, independently evaluated at 361 times. Combined
four-finger motion remains MCP/PIP/DIP 60/75/45°, with thumb and palm rays held.
This is an engineering articulation target, not a measured or approved fist.
The wider 90° isolated test is not substituted for the combined 75° PIP target.

| Hypothesis | Controlled observation | Conclusion |
| --- | --- | --- |
| Export/coordinate corruption | Saved Blender rest matrix vs inverse bind: 5.96e−8 maximum component error; pivot error 0.030 µm. Failing vertices 14660/56182 map to native 14343/55553 with identical weights | No observed corruption at this witness; anatomical placement is a different question |
| Inferred hinge axis | Actual endpoint-delta axis is 7.367° off local X. Native local-X sweep still fails | Axis convention matters but is not the dominant isolated fix |
| Pivot location | Cross-section-centred pivot reduces closed-pose crossings and delays some compression; alone still fails | Geometry-relative pivot placement contributes |
| Weight transition | Smoothing and 16 mm longitudinal transitions delay failure but do not remove it. A wider transition helps only with the other controls | Sharp/poorly located transition gradients contribute; smoothing alone is inadequate |
| LBS alone | DQS/Preserve Volume alone still fail and can worsen full-hand extrema | Quaternion blending is useful but insufficient |
| Local topology | MPFB hand region has 12,716 triangles, no duplicate geometric faces and no rest-degenerate faces under the inspected threshold. The PIP boundary has 800 triangles | Insufficient subdivision is not established. No topology-changing experiment was justified by this evidence |
| Combined correction | Centred middle PIP + 32 mm longitudinal transition + DQS passes the isolated exported cycle | A useful local correction exists; generalization remains unproven and fails the current full-hand test |

The native source audit used MPFB 2.0.16's `rig.default.json` and
`DefaultFingerHelpers.py`. Helpers use local-X flexion and lock the other axes
in IK, which is a rig convention rather than anatomical ground truth. Current
macro-adjusted helper-cube centres determine original pivots; raw fallback JSON
coordinates cannot replace them. The available `goblet.blend` is a downstream
reimport, not an untouched original authoring scene. It confirms preservation
at the inspected witness, not every upstream vertex or a superior native rig.

MyoSim's inspected middle PIP/DIP axes are local X and its ranges reach roughly
90°, while other digits use different local frames. This supports a bounded
engineering sweep, not direct copying of physiological limits into MPFB.
Sources and licenses remain in the [research ledger](HAND_INTERACTION_LICENSES.md).
The earlier inspected [tendon-gliding photographs](https://www.nth.nhs.uk/resources/hand-therapy-tendon-gliding-exercises/)
remain qualitative shape references only; no medical routine or timing is used.

## Controlled exported comparison

Minimum ratios below are **whole-hand minima over 361 exported samples**, not
just a selected endpoint. Crossings are nonadjacent, welded-face proper
intersections at the closed pose, with the existing 0.1 mm interior margin.
Coplanar overlap and containment are not covered.

| Isolated PIP candidate | Minimum edge | Closed crossing pairs | Result |
| --- | ---: | ---: | --- |
| Original | 0.06808 | 64 | FAIL |
| Native local-X axis | 0.07847 | 56 | FAIL |
| 16 mm axial weights | 0.08925 | 71 | FAIL |
| Cross-section pivot | 0.05458 | 30 | FAIL |
| DQS, original weights/pivot | 0.12563 | 54 | FAIL |
| Local strain/area corrective | 0.50762 | 64 | FAIL despite edge/area pass |
| Pivot + strain corrective | 0.47078 | 35 | FAIL, including intermediate morph interpolation |
| Centred pivot + 32 mm weights + DQS | **0.55363** | **0** | **Scoped technical PASS**, visual/human approval separate |

The last candidate passes edge/area checks at all 361 samples, has zero proper
crossings at five phases, preserves outside-hand geometry within correspondence
tolerance, and returns exactly to the start. Joint transforms and normals remain
finite. Physiological joint-limit compliance and continuous collision safety
are not established by these tests.

The full-hand transfer is **rejected**: minimum edge 0.043815, 197 failing
deformation samples and 140 closed-pose crossing pairs. Original full-hand
values are 0.013481, 207 samples and 546 pairs. Improvement is not acceptance.
All original single-joint sweeps also find MCP/DIP failures, usually beginning
at 20–25° in this setup; pinky MCP first fails at 35°. The shared problem extends
beyond the first middle-PIP witness.

## Implemented derivative and mechanism

`hand_lab_refine.py` centres the PIP in a ±2 mm longitudinal cross-section of
the selected source mesh. The middle offset in bone-local coordinates is
approximately **(−2.210, 0, +5.562) mm**. It changes that joint's inverse bind,
adds the equivalent parent-frame translation and countertranslates the child.
Independent rest preservation is within **0.129 µm** for the middle-only case.
The cross-section bounding-box centre is a geometric estimate, not a measured
anatomical joint centre.

The 32 mm transition means a clipped linear distal fraction over bind-Y
coordinates −16…+16 mm. Selection requires MCP+PIP weight mass >0.99999 and
|Y|<40 mm. It rewrites 419 vertices, retains the rest mesh/topology and leaves
other regions untouched. Hard eligibility boundaries and tiny discarded
other-joint mass are disclosed limitations. The all-PIP variant tests thickness
scaling and three-way PIP/DIP blends; it does not pass general hand acceptance.

Blender's Preserve Volume uses quaternion rotation interpolation, whereas core
glTF skinning is LBS. Therefore the working runtime derivative uses **33 sampled
POSITION/NORMAL corrective targets**, with animated weights, over existing skin
transforms. For each target the producer solves the inverse of the actual
per-vertex blended linear map to convert desired world displacement into a
pre-skin delta. This respects glTF's morph-before-skin order; simply adding
world-space offsets would be wrong. It is an offline pose-path bake, not a
universal corrective that can yet follow arbitrary Handhold poses.

Official references: [Blender modifier API](https://docs.blender.org/api/4.5/bpy.types.ArmatureModifier.html)
and [Khronos glTF skins/morphs](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#_morph_targets).
No custom runtime skinning engine or new runtime package was introduced.

The screen-targeted strain projector is retained as a **rejected control**.
It constrains edge lengths and unsigned areas but has no tissue, volume,
orientation or self-contact model. A separate bounded triangle-separation
experiment increased intersections from 75 to 1,305 and moved vertices by up
to 42.6 mm; it is rejected, not combined into the selected derivative.

The PIP region's convex-hull envelope changes from 0.800× rest for original
closure to 1.168× for the centred/wide/DQS case. This is an explicitly labeled
**envelope proxy**, not closed skin volume or proof of tissue incompressibility.
Visible rounding/bulging and shading/facet limitations remain for review.

## Independent LibHand reference

The source Blender model was loaded with auto-execution disabled. Its full
weights were retained: 3,210 vertices have more than four influences, up to nine.
Native LBS and Preserve Volume were evaluated before exporting morph-only bakes,
so the runtime does not silently truncate those weights. Source rest is already
mildly bent. Local-X bend signs were selected geometrically toward the palm;
the original authored fist pose and calibrated opposition were not available.
Consequently these are matched engineering tests within LibHand, not a validated
reproduction of its published fist illustration.

At 75° PIP, native LBS reaches 0.03055× minimum edge and Preserve Volume 0.07117×;
both also have disjoint-digit crossings. Combined 60/75/45° bends fail as well.
The export retains all unique geometric faces, but drops one verified duplicate
opposite-winding source triangle. That multiplicity/winding difference is
documented in `topology-audit.json`; no unchanged-index claim is made. Native
baked-state vertex correspondence is within 5.27 nm. Between-state interpolation
is a separate approximation, not exact native skinning at every time.

LibHand therefore does **not** justify replacing MPFB. Its CC BY 3.0 model
notice and attribution accompany all local derivatives; the source file remains
unchanged. No restricted MANO assets or learned weights were introduced.

## Validation and artifacts

- **212 project tests PASS in 54.114 s** on the final run, including meaningful DQS/LBS contrast,
  morph-before-skin ordering, crossing detection and rest-preserving bind tests.
- **24 GLBs: zero glTF errors.** LibHand exports have zero warnings. MPFB retains
  the non-root skin warning; some weight derivatives also report joint indices
  in zero-weight slots (25 in the selected PIP), which have no contribution.
  Missing buffer-view targets and unused preserved accessors are additional
  hints/information. These are not a production-clean export claim.
- All 20 MPFB exports × five phases pass native Blender 4.5.11 correspondence:
  worst vertex error about **1.340 µm**, below unchanged **10 µm**. Native Preserve
  Volume vs analytic DQS passes four angles with worst hand error **4.382 µm**.
- Browser checks evaluate 2,050 sampled vertices, including both original
  failing-edge vertices, at five times. Refined exports agree within **0.204 µm**.
  This is Three.js CPU vertex evaluation plus rendered visual evidence, not an
  independent GPU transform-feedback measurement.
- All six refined GLBs reproduce **byte-for-byte** in `deform-reproduce`.
- New laboratory validation uses 361 deformation samples and five-phase
  nonadjacent self-crossing checks. Existing thresholds are unchanged.
- The selected GLB is **63,935,624 bytes**, versus 5,977,404 for its original
  comparison. Its 33 dense morph targets are deliberately expensive diagnostic
  data. Sparse/reduced corrective bases, broader consumer support and mobile
  performance are not validated. Video-only previews avoid this load.
- Local paired-model loading measured **1.44–1.89 s** in the reviewed capture;
  browser seek roundtrip p95 was **2.83–3.38 ms** across the eight video captures.
  These are local diagnostic timings, not GPU frame-time or mobile benchmarks.
- All **1,139 original protected baseline files** are byte-identical. Of the
  expanded 6,732-file snapshot, **6,731** remain byte-identical, including the six
  pre-existing user edits. The only changed file is the existing HTTP server's
  append-only access log (`outputs/heatsy-bodyweight/server-error.log`). It was
  not truncated or restored to conceal that activity. See
  `outputs/hand-deformation/preservation-final.json`.
- The independent source/native reviewer checked the source-rig conventions,
  pivot/bind preservation, DQS comparison and LibHand export. The coordinator
  reviewed that implementation and the actual rendered/decoded evidence.
  Neither agent review confers human anatomical approval.

Main artifacts are under `outputs/hand-capabilities/deform-01/` (initial rejected
controls) and `deform-02/` (refined PIP and failed transfer). Each contains the
manifest, GLBs, build report, sampled validation, native parity and glTF reports.
The selected derivative is `deform-02/pip-centred-wide-dqs.glb`, SHA256
`96671654905e72c93be0397ddc08dc220d88abd8437fd279de951386b2015f23`.
Final 960/320 images and eight six-second 320×320 MP4s are in
`deform-02/capture-reviewed/`; the first capture's hidden-control failure remains
separate. The laboratory includes synchronized playback, scrubbing, speed,
orbit/zoom, palm/dorsal/side/three-quarter, whole-character and joint views,
skeleton, PIP influence, strain colors and failing-edge overlays.
`capture-final-status/report.json` verifies the final UI and numerical parity;
the earlier video capture retains its exact viewer sources under
`capture-reviewed/source/`. `outputs/hand-deformation/visual-review.json`
binds the separate agent visual assessment to the inspected artifacts.
The reference viewer's final UI evidence is in
`deform-reference02/capture-reviewed/`; both references remain explicitly FAIL.
The final status-gate browser test rejects stale manifest hashes, incorrect
asset hashes and nonboolean pass values. Existing grasp-research browser checks
also pass (`outputs/hand-research/viewer-deformation-link/report.json`).

## Reproduction

Dependencies already present were used: Python 3.13.7, NumPy 2.3.5, SciPy 1.17.0, pinned Blender
4.5.11, existing Three.js r170, Playwright and ffmpeg. No installation script or
new runtime dependency was added. Builders refuse existing output folders.
Start the existing local server with `python -m http.server 8765 --bind 127.0.0.1`.

```powershell
python studio/hand_deformation_lab.py --run lab-new
python studio/hand_lab_export.py --run deform-new --refined
python studio/hand_lab_validate.py --run deform-new
python studio/hand_lab_native.py --run deform-new
python studio/hand_lab_browser_reference.py --run deform-new
node studio/validate_gltf.mjs outputs/hand-capabilities/deform-new/pip-centred-wide-dqs.glb
$env:PLAYWRIGHT_BROWSERS_PATH='C:/Users/Cornw/AppData/Local/ms-playwright'
node studio/hand_lab_capture.mjs deform-new capture-reviewed
python studio/hand_lab_reference_view.py --run deform-reference-new
node studio/hand_lab_reference_capture.mjs capture-reviewed deform-reference-new
python -m unittest discover -s tests -v
```

Browser capture additionally requires the hash-bound `browser-reference.json`
generated from `LabClip.posed`; the recorded runs already contain it. The
comparison's study selector names the two reviewed runs; use `?run=deform-new`
only after generating/reviewing that run. `hand_lab_reference.py` runs with the
pinned Blender and writes only its fresh, fixed `libhand-01` directory;
`hand_lab_reference_view.py` adapts that bake to the existing viewer. Do not
delete old evidence to rerun those fixed-name reference scripts.

## Decision and next work

Retain the middle-PIP centred/wide/DQS derivative as the smallest demonstrated
technical improvement. Do not promote the full hand, substitute LibHand or
claim that rig replacement is necessary. No topological edit is supported by
the current diagnosis. The remaining failure is dominated by region-specific
placement/weight transitions and combined-articulation contact, with skinning
method contributing; the relative anatomical causes are not fully resolved.

Next use the existing joint laboratory to calibrate MCP/DIP transition regions
and pinky mixed influences, preserving the successful PIP as a regression.
Review its rounded contour before generalizing it. A real full-hand solution
must pass independent hook, cup, opposition and pinch motion, not inherit a
single-joint PASS. Those configurations were not fabricated in this milestone.
Handhold bone mapping, wrist ownership, pad definitions and arbitrary-pose
correctives can resume only after those hand prerequisites. No cylinder sanity
check, bilateral fitting or exercise animation was promoted here.
