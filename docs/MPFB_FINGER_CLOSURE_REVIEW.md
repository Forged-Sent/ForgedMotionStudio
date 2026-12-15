# Palm influence diagnosis and isolated finger closure

**2026-11-23 — Eight isolated articulation probes: technical PASS and bounded
contour review PASS. Convincing equipment support remains PARTIAL. Movement not
assessed; human approval pending; bilateral optimization BLOCKED.**

Continues [the cupping milestone](MPFB_FINGER_CUPPING_REVIEW.md) at `76114f4`, on
local branch `codex/mpfb-finger-closure`. No combined grip or new equipment pose
was generated. The validated −20° thumb, mesh attributes/topology, weights,
inverse binds, equipment and acceptance tolerances remain unchanged.

## References inspected first

The existing goblet packet passed `prepare_goblet.py --check`. Before implementing
the probes, the coordinator inspected the head-support contact sheet, original
cached `ref.eb00db6a14bb` photograph, and the prior combined hand render. The photo
shows palms beneath the upper head's lower corners and fingers along its outer
sides. Thumb contact remains obscured. The existing shaft packet has no matched
photograph; neither packet establishes a one-hand horizontal-shaft target or
measured middle/fingertip joint angles. These tests are generic static rig
diagnostics, not reference-approved exercise technique. Private reference media
is unchanged and excluded from Git and generated app assets.

Exact inspected input hashes and observations are recorded in
`outputs/hand-capabilities/closure-probe/reference-inspection.json`.

## Contact-region diagnosis

`studio/hand_influences.py` reads the existing `thumb-support20` and `cup-shaft`
exports without changing their poses. It independently recovers nearest palm
vertex **17123** from actual shaft triangles. Vertices **56589/56590** are the
inherited placement-envelope limiter seeds from the prior investigation, not a
newly rediscovered maximum. Coincident exported seam vertices are included in
their incident-triangle neighborhoods without welding the mesh.

| Surface sample | Existing joint weights | Local ordinary-edge range / rest |
| --- | --- | --- |
| Nearest palm vertex 17123 | Thumb root 43.108%; wrist 24.444%; index metacarpal 24.349%; middle metacarpal 8.099% | 0.970–1.418× |
| Web limiter seam vertices 56589/56590 | Thumb root 74.321%; wrist 11.326%; index metacarpal 9.424%; second thumb joint 4.929% | 0.994–1.392× |

All **16 vertices** in the union of those neighborhoods have exactly **zero
displacement** between the prior thumb and cupped shaft fixtures. Ring MCP/PIP/DIP
and all other fingers' PIP/DIP subtrees have **zero influence** throughout these
neighborhoods. Those isolated joints therefore cannot directly move this contact
patch while upstream transforms and weights stay fixed. They can still change
finger contour, collision or subsequent equipment placement indirectly.

Actual palm/shaft gaps remain **2.035412 mm** and **2.035410 mm** respectively.
The limiter seam vertices sit about **0.518 mm** from the shaft but are outside
the majority wrist/metacarpal palm mask. This explains why a close thumb-web
sample does not imply zero palm gap. Local edges and triangles do not collapse;
maximum measured L1 weight gradients are 0.08834/mm and 0.08170/mm. These are
descriptive measurements, not validated anatomical limits.

The existing hierarchy has the tested ring/distal degrees of freedom, and
independent transform/export checks pass. There is no evidence here of a missing
joint or coordinate-transform fault. The direct limitation is **which fixed
skin influences own the contact patch**. The evidence does not uniquely blame
skin weights, topology or hand proportions; no controlled weight/mesh change
was made. The prior radial-ray deformation failures remain rejected evidence.

The authoritative diagnostic is
`outputs/hand-capabilities/closure-influences-final/report.json`; its fresh
reproduction is byte-identical. The earlier `closure-influences/report.json`
remains preserved as preliminary evidence. Reports include all neighboring
triangles, edge gradients, subtree membership, source hashes and causal limits.

## Isolated closure results

Each case starts from the same reviewed thumb baseline, changing one non-thumb
joint only. None is added to the previous combined cup in this milestone.
The original six-case cupping default remains unchanged; new probes are opt-in.

| Probe | Increment | Expanded joint-boundary edge range / rest | Technical / small-contour review |
| --- | --- | --- | --- |
| Ring MCP | +15° | 0.682–1.285× | PASS / PASS |
| Index PIP | +15° | 0.620–1.123× | PASS / PASS |
| Ring PIP | +15° | 0.598–1.113× | PASS / PASS |
| Pinky PIP | +15° | 0.701–1.073× | PASS / PASS |
| Index DIP | +10° | 0.769–1.087× | PASS / PASS |
| Middle DIP | +10° | 0.728–1.067× | PASS / PASS |
| Ring DIP | +10° | 0.779–1.067× | PASS / PASS |
| Pinky DIP | +10° | 0.789–1.064× | PASS / PASS |

MCP/PIP tests retain the existing current-joint-to-child direction crossed with
the fixed palm normal. glTF contains no terminal bone tail, so DIP tests use an
explicit `distal-flexion` proxy: preceding PIP origin toward DIP origin crossed
with that normal, pivoting at the DIP. This is a reproducible geometric axis,
not measured anatomical calibration. The producer and independent validator
derive it separately; wrong joint/axis pairs and reversed ancestry are rejected.

All thumb joint matrices, 777 pure-thumb vertices and 604 mixed-thumb vertices
remain exactly unchanged in all eight probes. Maximum full-mesh prediction
error is **0.223 µm**. Whole-hand edge range remains 0.587–1.802×; per-joint,
expanded-boundary, palm, thumb/web and disjoint digit/palm crossing checks pass.
The fixed screens remain 0.5–2.0× edges, minimum 0.1× triangle area, 10 µm
position parity, <5 mm equipment contact and <3 mm vertex penetration.

The coordinator inspected every new three-quarter render at 960 pixels and
three-quarter/side views at 320 pixels. Small bends retain continuous contours;
index PIP shows a shallow crease and fingertip changes remain subtle. This is
not a closed grasp or a claim that larger angles will preserve quality. Region
masks are based on skin weights; mixed-face self-intersection, coplanar overlap,
containment and continuous motion are not fully tested. Equipment contact was
not reapproved for a new combined pose because no such pose was produced.

## Validation and handoff

- All **13 GLBs** (eight probes plus five preserved cases) pass glTF validation
  with zero errors, in **7.956 s**. Existing non-root skinned-node warning
  disposition remains; unused/empty node messages are informational.
- Fresh `closure-reproduce` build matches all 13 GLB hashes. The five prior
  neutral/wrist/thumb cases also match their previous bytes exactly.
- Chromium **145.0.7632.6** capture: 144 PNGs per pass, five views at 960/320,
  maximum 163-node parity error **0.997 µm**, peak one asset/mixer/geometry/
  texture/program, all zero after disposal; 14 loads and 14 disposals.
  Final reviewed capture passes all five missing/stale sidecar checks.
- **3,946 protected files** remain byte-identical, including the original
  baseline and previous hand/equipment evidence. Six pre-existing user edits
  remain outside this task. No generated outputs are committed.
- **175 unit tests PASS in 50.974 s**, recorded in
  `outputs/hand-capabilities/closure-final-tests.log`.
  Added coverage checks terminal axis/pivot/scope, original case defaults,
  duplicate skin slots, exported seams, gradient units, changed-input rejection
  and fresh output guards. Independent strong-model review found no material
  issues; no lower-cost capability margin or savings are claimed.

The deliberate wrist-only failing control is retained. Aggregate validation is
therefore **PARTIAL**, with exit **2** expected even though all eight new cases
pass. Technical, isolated visual, support visual, movement and human statuses
remain separate. No anatomical or exercise approval is inferred.

Next bounded milestone: combine only reviewed increments into a fresh one-hand
candidate, then independently test its deformation, self-contact and actual
equipment contact. Ring/distal closure alone is not expected to repair the
unchanged palm/web patch. Do not increase angles, edit weights/geometry or resume
bilateral optimization merely because these isolated probes pass.

## Reproduction and local views

Pinned Blender **4.5.11 LTS** and its NumPy **1.26.4** are unchanged. Manifests
bind exact source/producer hashes; input source and equipment hashes are recorded
in the [preceding review](MPFB_FINGER_CUPPING_REVIEW.md). Use fresh run names:

```powershell
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background --factory-startup -P studio/hand_capabilities.py -- --run closure-new --support-from final --thumb-support-from thumb-refine --thumb-pose thumb-plane-m20 --cup-tests --cup-test-pose close-ring-mcp --cup-test-pose close-index-pip --cup-test-pose close-ring-pip --cup-test-pose close-pinky-pip --cup-test-pose close-index-dip --cup-test-pose close-middle-dip --cup-test-pose close-ring-dip --cup-test-pose close-pinky-dip
python studio/hand_capabilities_validate.py outputs/hand-capabilities/closure-new/manifest.json
$env:PLAYWRIGHT_BROWSERS_PATH='C:/Users/Cornw/AppData/Local/ms-playwright'
node studio/hand_capabilities_capture.mjs --run closure-new
python studio/hand_influences.py --run closure-influences-new
python -m unittest discover -s tests -v
```

[Reviewed images](http://127.0.0.1:8765/outputs/hand-capabilities/closure-probe/review.html)
and [rotatable static GLBs](http://127.0.0.1:8765/studio/hand-capabilities.html?run=closure-probe)
remain local. Individual GLBs live in `outputs/hand-capabilities/closure-probe/`;
reviewed images in its `capture/reviewed/` directory. No new MP4 or exercise
animation was generated; the existing goblet assets remain unchanged.
