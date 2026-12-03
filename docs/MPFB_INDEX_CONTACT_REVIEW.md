# MPFB single-index shaft contact

2026-12-02 · FMS-11 · isolated branch `codex/mpfb-single-index-contact` from `d134132`.

**Decision — BLOCKED at target feasibility.** With the shaft, wrist, forearm,
palm and thumb fixed, the index pad cannot enter the 2 mm band through the
reviewed articulation or the measured flexion plane while meeting the existing
MCP deformation gate. Experiment A ends here. The baseline support remains a
scoped technical PASS and visual PARTIAL. Movement is unassessed and human
approval is pending. Handhold and bilateral fitting remain blocked.

[Matched 960 and 320 views](../outputs/hand-capabilities/single-index-proof/review.html) ·
[Original static GLB](../outputs/hand-capabilities/combined-support/one-hand-support.glb) ·
[Byte-identical inspection copy](../outputs/hand-capabilities/single-index-proof/baseline.glb) ·
[Reachability and witness data](../outputs/hand-capabilities/single-index-proof/reachability.json).

## Reproduced baseline

| Region | Minimum gap to actual lateral shaft |
| --- | ---: |
| Palm | 2.035410 mm |
| Thumb | 0.518223 mm |
| Index, whole digit | 59.100085 mm |
| Middle | 54.826392 mm |
| Ring | 49.850740 mm |
| Little | 40.342163 mm |

The fixed distal pad proxy has **29 welded samples and 31 actual exported
faces** covering 93.841 mm². Its minimum triangle-to-triangle gap across all
shaft facets is **93.547 mm** and its median sample gap is **98.915 mm**.
Zero pad faces and zero pad area lie within 2 mm. Those separations are
visible at 960 and 320 pixels. The palm and dorsal views show the barrel over
the palm heel and four curled fingers above it. In the side and wrist views a
dumbbell head occludes much of the shaft. The close-up and arm context show
the separation and the held wrist frame. The annotated and plain views use
the same GLB and camera. There is no adjusted pose to render.

All six regional measurements and all transforms stay exact because the
inspection copy matches the original bytes. Maximum body vertex penetration
and proper body/equipment crossings are zero. Majority-weight index faces have
zero proper crossings with palm, thumb, middle, ring and little finger faces.
These screens omit coplanar overlap and containment. The hand measures
0.536932–1.801519× for eligible edges with zero screened area collapses.
The inherited forearm diagnostic still reaches 0.331573× outside the wrist
gate. [Baseline metrics](../outputs/hand-capabilities/single-index-proof/validation.json) ·
[Combined support review](MPFB_COMBINED_SUPPORT_REVIEW.md).

## Selected contact target

The horizontal barrel has 48 lateral triangles, a 17.000 mm vertex radius
and a 150.000 mm axial span. Its local +X axis maps to world
`(0.995082, 0.000286, -0.099051)`. The exposed MCP-facing facet nearest the
MCP consists of equipment triangles **18 and 19**. The target witness lies
on face 19 at world `(0.233203499, 1.195721513, 0.350137727)` metres. It
clears the static palm and thumb surfaces by 15.635 and 9.538 mm at that
point. The paired closest point from the current pad to that facet is
97.377 mm away. Their winding-normal dot is −0.991. The closest pair over
the entire shaft uses shaft face 24 and has normal dot −0.609.

Declared contact target for this test is at least three edge-connected
pad triangles, with all corners and centroids within 2 mm of the shaft and
opposed normals with dot ≤ −0.5. The existing <5 mm palm contact,
<3 mm vertex penetration, 0.1 mm proper-crossing margin, 0.5–2× eligible
edge and 0.1× area gates remain in force. The 2 mm and connected-patch checks
define the new pad objective. Archived palm-up wrist-curl frames establish
orientation but leave distal seating occluded. The separate upper-head and
vertical-shaft packets cover other grips. Target geometry comes from the
pinned export. [Reference scope](MPFB_HAND_READINESS_DECISION.md#appearance-at-the-matched-phases).

## Reachability with the source mesh and arm fixed

| Index joint | Exported world center, metres | Measured local flexion axis | Static increment / late bare cycle |
| --- | --- | --- | --- |
| MCP `finger2-1.L` | `(0.239136, 1.159485, 0.409631)` | `(0.965750, 0.000000, 0.259475)` | 15.00° / 69.25° |
| PIP `finger2-2.L` | `(0.245088, 1.173943, 0.433231)` | `(0.960396, 0.000003, 0.278637)` | 15.00° / 78.00° |
| DIP `finger2-3.L` | `(0.247674, 1.195380, 0.446545)` | `(0.960323, 0.001188, 0.278888)` | 10.00° / 42.00° |

MCP–PIP is **28.309 mm**, and PIP–DIP is **25.367 mm**. Summing the
actual inverse-bind offsets and segment length under the pad's two positive
skin influences encloses every pad triangle in a **52.772 mm** ball about
PIP. This grants unconstrained PIP and DIP rotation and ignores clearance and
normal alignment. To get within 2 mm of any lateral shaft point, PIP must
reach at least **2.844 mm wristward** of the MCP plane. With the full 69.25°
turn demonstrated in the separate bare cycle, even an arbitrary rotation
direction places PIP at best **1.381 mm fingerward**, leaving a **6.225 mm**
minimum pad gap on this optimistic bound. The necessary MCP turn from neutral
is at least **77.813°** before considering other position components,
orientation or collision. No PIP or DIP changes can close the shortfall
inside that envelope.

The second bound tests the original measured flexion axis and all rotations
within an engineering **15° neighborhood** of it. For each closed angle
interval, either the PIP projection cannot reach or an eligible MCP transition
edge fails its existing ratio limit. Linear skinning lets the calculation use
1,305 edges with MCP influence and zero PIP/DIP influence. Their squared length
along the axis is a sinusoid. Analytic extrema and a rotation-distance allowance
cover entire intervals. For example, over +56.25° to +67.5° relative to the
static MCP, edge `15959–38931` is at most **0.3633×** rest even after that
allowance. At higher rotations an edge stretches to at least **2.2579×**.
All nine intervals in the neighborhood proof are excluded without exporting
or fitting a pose. Joint ranges and the neighborhood describe this engineering
test. The glTF stores free local quaternions, and more extreme off-plane
parameters and physiological ranges remain unverified. The later bare-hand
derivative uses a separate calibration and does not establish deformation
quality for the old equipment fixture at those angles.

Only the static baseline has measured collision results. The reach and edge
bounds exclude the adjusted pose before any prospective palm, thumb or digit
collision checks become applicable. Previous frame shifts encountered actual
body/equipment crossings. [Rejected frame variants](MPFB_CONTACT_ALIGNMENT_REVIEW.md).

## Validation and preservation

- All **283 unit tests** passed in 119.641 s, including four new tests for
  interval coverage, unresolved directions and weighted distal reach.
- Blender 4.5.11 LTS reproduced all seven support GLBs byte for byte. Two
  reachability runs reproduced the baseline GLB, manifest, validation and
  reach report. glTF validation recorded zero errors and one inherited
  non-root skinned-node warning. [Reproduction hashes](../outputs/hand-capabilities/single-index-proof/reproduction.json).
- Blender compared all **70,959** evaluated vertices with maximum symmetric
  error **1.229 µm**. Chromium 145.0.7632.6 matched **164** decoded world
  transforms, including the equipment matrix, and captured 38 PNGs across
  both profiles. Camera geometry is identical between the corresponding plain
  and annotated views. Three.js CPU skinning of all 70,959 vertices agreed
  with the independent NumPy positions within **0.245 µm**. [Blender](../outputs/hand-capabilities/single-index-proof/blender-parity.json) ·
  [Browser transforms and cameras](../outputs/hand-capabilities/single-index-proof/browser-parity.json) ·
  [Browser skinning](../outputs/hand-capabilities/single-index-proof/browser-skin-parity.json).
- **22,519 unique protected files** matched five existing manifests, covering
  the 1,139-file equipment baseline, the bare-hand checkpoints and six user
  edits. The prior 5,761-sample animation evidence is retained by hash. This
  study evaluates a held frame. [Preservation audit](../outputs/hand-capabilities/single-index-proof/preservation.json).

## Reproduction

From the repository root with the pinned local inputs, use fresh run names.

```powershell
python reference-library/tools/prepare_goblet.py --check
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background --factory-startup -P studio/hand_capabilities.py -- --run single-index-control-new --support-from final --thumb-support-from thumb-refine --thumb-pose thumb-plane-m20 --cup-support-from combined-bare --cup-pose close-composite
python studio/hand_capabilities_validate.py outputs/hand-capabilities/single-index-control-new/manifest.json
python studio/hand_index_feasibility.py --run single-index-proof-new
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background --factory-startup -P studio/hand_contact_blender.py -- single-index-proof-new
node studio/validate_gltf.mjs outputs/hand-capabilities/single-index-proof-new/baseline.glb
$env:PLAYWRIGHT_BROWSERS_PATH='C:/Users/Cornw/AppData/Local/ms-playwright'
node studio/hand_contact_capture.mjs --run single-index-proof-new --capture-label contact
node studio/hand_capabilities_capture.mjs --run single-index-proof-new --capture-label context
python -m unittest discover -s tests -v
```

The support rebuild validation's aggregate PARTIAL comes from the deliberately
failing wrist-only control. Its `one-hand-support` row passes. The reachability
script records BLOCKED independently of successful artifact generation.
For inspection, serve the checkout on loopback with
`python -m http.server 8765 --bind 127.0.0.1` and open the
[rotatable static fixture](http://127.0.0.1:8765/studio/hand-capabilities.html?run=single-index-proof&case=baseline).

## Next milestone

Run one separately scoped equipment-frame experiment. Anchor actual palm and
thumb surface witnesses first, then test whether a distal shaft placement can
admit the fixed index pad within its reviewed articulation and clear all
triangle-crossing gates. Verify the frame before exporting any new index pose.
Keep the current wrist and forearm as controls and retain failed placement
evidence. Additional digits, secure support, movement and bilateral fitting
remain separate gates.
