# MPFB rigid dumbbell placement

2026-12-03 · FMS-11 · local branch `codex/mpfb-rigid-shaft-placement` from `9d14d8b`.

**PARTIAL. The rigid fits improve three-region proximity and fail collision
acceptance.** The original palm-heel support retains its scoped technical PASS.
The two exported placements are diagnostic rejects. Their visible overlap and
shaft orientation make them unsuitable as a grip. Movement is unassessed and
human approval is pending. Handhold and bilateral fitting remain blocked.

[Matched 320 and 960 px views](../outputs/hand-capabilities/rigid-placement-proof/review.html) ·
[Original GLB](../outputs/hand-capabilities/rigid-placement-proof/baseline.glb) ·
[Three-patch fit](../outputs/hand-capabilities/rigid-placement-proof/three-patch-fit.glb) ·
[Axial clearance attempt](../outputs/hand-capabilities/rigid-placement-proof/axial-clearance-fit.glb).

## Fixed hand and equipment

The original static GLB and the [fixed-shaft reach report](MPFB_INDEX_CONTACT_REVIEW.md)
reproduce byte for byte. True lateral shaft gaps are **2.035 mm at the palm**,
**0.518 mm at the thumb**, and **93.547 mm at the distal index pad**. The
whole-index gap is 59.100 mm. The index angles in the held fixture are 15° MCP,
15° PIP and 10° DIP relative to its neutral control. The independent bare cycle
reaches 69.25°, 78° and 42°, respectively, with different deformation calibration.
Its most generous MCP bound still leaves 6.225 mm of distal-pad clearance in the
original equipment frame. [Reproduced reach report](../outputs/hand-capabilities/rigid-placement-control/reachability.json).

The fixed wrist frame has world origin `(0.199661, 1.154813, 0.300134)` m.
Its axes point across the palm, out of the palm, and toward the fingers. The
frozen index MCP, PIP and DIP positions and matrix columns are in the report.
The barrel's exported radius is 17 mm over 150 mm of shaft, with 141 mm exposed
between the heads. Each head has a 55 mm radius and 55 mm thickness. The two
head centers are at equipment-local X = −98 and +98 mm. The original barrel
center is `(0.222005, 1.204261, 0.336482)` m in world coordinates. [Exact
geometry and frames](../outputs/hand-capabilities/rigid-placement-proof/placement-feasibility.json).

The inspected wrist-curl reference shows a generally level implement across
the palm and supported forearm. Its image scale and occlusion leave precise
thumb/index seating unresolved. The cached goblet packet concerns a separate
upper-head variation. The placement hypotheses use the actual exported tissue
and barrel geometry for their coordinates. [Reference packet workflow](../reference-library/packets/README.md) ·
[Prior reference inspection](MPFB_HAND_READINESS_DECISION.md#appearance-at-the-matched-phases).

## Hypothesis A · rigid placement

The projected thumb and index-pad hulls must fit within the same barrel radius
plus their individual contact bands. This gives a **41.000 mm** maximum
separation perpendicular to the shaft. The original direction and the earlier
MCP-line and PIP-line directions have optimistic separations of **44.571**,
**53.658**, and **55.786 mm**. Translation and shaft roll cannot close those
differences. The earlier PIP fit's zero whole-index gap occurred with 81 raw
proper body crossings. Seventy remain with the 0.1 mm crossing margin. [Earlier export measurements](../outputs/hand-capabilities/alignment-review/validation.json).

This study built **36 surface-derived lines** from palm, thumb and distal-pad
face pairs, plus **12 level thumb–index lines**. Each pair uses its real face
centroids and normals to propose a barrel center. The third region ranks the
line. Skin and equipment convex cap planes then determine admissible axial
slides. Twenty-six of the free-direction lines produce three connected
proximity patches in their forecast placement. The level lines produce none.

The roll-independent check uses the inscribed circle of each actual equipment
part. At each of the 48 tested axes it bounds the axial range in which any
triangle from all three tissue regions can approach the exposed shaft. Even
with every roll, every slide in that larger range, and a 1 mm center offset in
any transverse direction, the retained lines cannot meet the 3 mm penetration
gate. This excludes the tested lines and their transverse neighborhoods. Other
directions remain outside the bounded experiment. [Line certificates and actual
world matrices](../outputs/hand-capabilities/rigid-placement-proof/placement-feasibility.json).

The patch screen requires three welded edge-connected faces. Every corner and
centroid must be within 5 mm for palm or thumb and 2 mm for index, with normal
dot ≤ −0.5 on the exposed shaft. The existing <3 mm penetration, proper crossings
with 0.1 mm margin, 0.5–2× eligible edge and 0.1× area gates remain in force.
The fixed input regions contain 663 volar palm faces, 798 palmar or inward-facing
thumb faces, and the 31 faces of the previous distal-pad proxy.

| Export | Shaft turn from original | Palm / thumb / distal index gap | Largest connected palm / thumb / index patch | Maximum depth | Proper crossings raw / at margin |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 0° | 2.035 / 0.518 / 93.547 mm | 1 / 15 / 0 faces | 0 mm | 0 / 0 |
| Three-patch fit | 77.964° | 0 / 0 / 0 mm | 17 / 120 / 7 faces | 5.417 mm | 325 / 296 |
| Axial clearance attempt | 69.210° | 0 / 0 / 0 mm | 24 / 125 / 11 faces | 5.500 mm | 301 / 277 |

The index patches in the two fits have maximum sample gaps of **1.919** and
**1.969 mm**, with median normal dots **−0.885** and **−0.857**. Their zero
overall gaps occur at intersecting surfaces. Both exports preserve exact body
positions and bone transforms. Whole-hand strain remains **0.536932–1.801519×**
with zero screened area collapses. The inherited forearm minimum of 0.331573×
remains outside the scoped wrist acceptance gate. [Contact and deformation metrics](../outputs/hand-capabilities/rigid-placement-proof/validation.json).

The lower-depth fit crosses both heads into the hand, including 19 proximal-head
crossings at the wrist margin. Its nearest head-to-forearm surface gap is 22.026 mm.
The axial attempt clears both heads in vertex penetration. Its distal head is
0.295 mm from the hand and its proximal head still has **24 proper hand crossings**
at margin. Its nearest head-to-wrist and head-to-forearm gaps are 0.907 and
30.414 mm. The distinction matters because head vertex clearance alone misses
these crossings. [Per-head distances and crossings](../outputs/hand-capabilities/rigid-placement-proof/validation.json).

## Hypotheses B and C · remaining constraint

Neither rigid placement provides a collision-free frame for an index adjustment.
The shaft penetrates **4.290 mm** into non-index skin in the three-patch fit.
In the axial attempt its deepest **5.500 mm** witness, vertex `56563`, is
weighted only to `finger1-2.L` and `finger1-3.L`. Those vertices stay fixed
under any index-only rotation. The thumb and palm support frame therefore
needs a different configuration before another finger pose is meaningful.

The next milestone is **one equipment-specific transverse shaft grip
configuration**. Use a palm-up reference with visible thumb and index staging
to establish a new contact frame near the finger roots. Test the index pad,
thumb, palm and both heads against that geometry before considering a new
wrist solver or hand representation. The original MPFB fixture remains the
regression control.

## Validation and preservation

- **288 tests PASS** in 107.100 s, including five new tests for the shaft
  geometry, roll-independent clearance, and connected face patches.
- Independent builds match all three GLBs and three JSON reports byte for byte.
  The export audit verifies the nine target witnesses on their actual triangles
  and confirms that the dumbbell root translation and rotation are the only
  GLB changes. [Reproduction and witness audit](../outputs/hand-capabilities/rigid-placement-proof/reproduction.json).
- All three GLBs validate with zero errors and one inherited skinned-node
  warning each. Blender 4.5.11 LTS compares 70,959 body vertices per GLB, with
  at most **1.229 µm** mesh error. Chromium 145.0.7632.6 matches 164 world
  transforms per case, including the full equipment matrix. Its captured views
  share identical camera settings across all three static GLBs. [Blender
  correspondence](../outputs/hand-capabilities/rigid-placement-proof/blender-parity.json) ·
  [Browser comparison](../outputs/hand-capabilities/rigid-placement-proof/browser-parity.json) ·
  [Visual review](../outputs/hand-capabilities/rigid-placement-proof/visual-review.json).
- **22,618 protected files** match six inventories, including the 1,139-file
  equipment baseline, recent single-index evidence, and the six user edits.
  [Preservation audit](../outputs/hand-capabilities/rigid-placement-proof/preservation.json).

## Reproduction

Use fresh names in the existing pinned local toolchain.

```powershell
python reference-library/tools/prepare_goblet.py --check
python studio/hand_index_feasibility.py --run rigid-control-new
python studio/hand_rigid_placement.py --run rigid-placement-new
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background --factory-startup -P studio/hand_contact_blender.py -- rigid-placement-new
Get-ChildItem outputs/hand-capabilities/rigid-placement-new/*.glb | ForEach-Object { node studio/validate_gltf.mjs $_.FullName }
$env:PLAYWRIGHT_BROWSERS_PATH='C:/Users/Cornw/AppData/Local/ms-playwright'
node studio/hand_contact_capture.mjs --run rigid-placement-new --capture-label contact
node studio/hand_capabilities_capture.mjs --run rigid-placement-new --capture-label context
python studio/hand_rigid_placement_review.py --run rigid-placement-new
python -m unittest discover -s tests -v
```

The build's command success records a completed experiment. The result
and each technical gate live in `validation.json`. The static viewer can be
opened after serving the repository with `python -m http.server 8765 --bind 127.0.0.1`.
[Rotatable review](http://127.0.0.1:8765/studio/hand-capabilities.html?run=rigid-placement-proof).
