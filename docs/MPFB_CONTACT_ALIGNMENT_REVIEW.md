# One-hand equipment contact alignment — PARTIAL

2026-11-24. Continued from `8f95d39` on `codex/mpfb-contact-alignment`.
This is a bounded static rig experiment, not exercise instruction. No convincing
one-handed shaft hold was found. All five changed candidates are rejected;
minimal coupled refinement **C and bilateral optimization remain BLOCKED**.
No exercise animation was generated.

The [combined support fixture](MPFB_COMBINED_SUPPORT_REVIEW.md) retains its
scoped technical PASS and visual PARTIAL. Its original GLB remains byte-identical:
`518eba94b7fe5682c58b5401613309b819a7d00918aa9abb15e3adacf6aa1114`.
Mesh, weights, binds, equipment dimensions and all finger/thumb local rotations
are unchanged. A moves only the equipment node. B changes exactly one existing
held arm-joint quaternion; its 16-byte binary span is audited. No grip, anatomy,
movement or human approval follows from export or deformation checks.

## References and contact frame

The existing [grip packets](../reference-library/packets/README.md),
[head-support review](GOBLET_HEAD_SUPPORT_REVIEW.md) and
[finger closure review](MPFB_FINGER_CLOSURE_REVIEW.md) were inspected first.
Cached upper-head photo `b191d09c…a21e7` shows palms under the head and fingers
beside it, with obscured thumbs. Cached wrist-curl sheet `70bd75b9…685ef` shows
an underhand shaft and supported forearm, but is too distant to establish exact
thumb position, finger contacts or joint angles. Neither supplies a matched
one-hand shaft close-up. Reference packet integrity check PASS.

Actual exported triangles supply closest points and winding normals for palm,
thumb, index, middle, ring and little finger. Both **nearest complete equipment**
and **shaft lateral surface** are measured separately. Diagnostics show the
former, including heads. Cyan/pink normal segments have a display length of
10 mm; they are face normals, not measured pressure or guaranteed outward normals.
All points are glTF world metres; no nominal grip marker substitutes for a surface.

`artifact-audit-final.json` additionally expresses equipment, wrist/forearm
matrices, palm axes, all finger joints and both sets of witnesses in one frozen,
right-handed contact frame: origin at the original wrist; X across the hand,
Y original palm normal, Z longitudinal. It reuses the original rig/view frame
used for A fitting; equipment local +X is the shaft. The joint-derived palm
normal is reported separately, rather than silently equating a geometric palm
estimate with the rig frame. All six cameras stay fixed across cases.

The current hypothesis is generic shaft enclosure, **not** a reference-approved
per-digit contact prescription. Six gaps are reported independently; the all-six
gap flag is diagnostic, not a new acceptance rule. Exact intended thumb, fingertip,
phalange and palm contact patches remain unresolved.

## Measured results

Unsigned minimum **shaft** gaps in mm. A zero can mean intersection, not contact.

| Case | Palm | Thumb | Index | Middle | Ring | Little |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Before | 2.035 | 0.518 | 59.100 | 54.826 | 49.851 | 40.342 |
| A: original transverse axis | 8.850 | 0.000 | 17.159 | 13.342 | 12.942 | 4.070 |
| A: measured MCP line | 10.899 | 5.213 | 0.144 | 8.977 | 12.076 | 0.000 |
| A: measured PIP line | 3.107 | 0.417 | 0.000 | 3.627 | 7.599 | 3.848 |
| B: wrist −20° | 0.000 | 0.000 | 39.727 | 36.307 | 31.127 | 21.477 |
| B: forearm −10° | 0.000 | 0.000 | 49.079 | 50.621 | 45.547 | 32.827 |

| Case | Maximum body vertex penetration, mm | Body/equipment proper crossing pairs, 0.1 mm margin | Result |
| --- | ---: | ---: | --- |
| Before | 0 | 0 | Scoped technical PASS; visual PARTIAL |
| A transverse | 4.362 | 321 | Rejected |
| A MCP | 1.627 | 173 | Rejected despite depth below 3 mm |
| A PIP | 1.655 | 81 | Rejected despite close palm/most digits |
| B wrist | 15.646 | 259 | Rejected |
| B forearm | 15.492 | 210 | Rejected; transition deformation also fails |

Counts above use the entire exported body, including mixed-region triangles.
The fit-stage report uses a narrower majority-hand mask and consequently has
different crossing counts; final exported validation takes precedence.

Before alignment, nearest **whole-equipment** gaps are respectively 2.035,
0.518, 56.522, 47.943, 25.822 and 6.920 mm. The little finger's nearby head is
therefore not evidence of shaft contact. Before: only 6 palm and 24 thumb
vertices are within 5 mm of the shaft; all four finger counts are zero.
In the rejected PIP fit the counts become 50/76/180/11/0/74. These are vertex
counts, not contact area, pressure or secure support; collisions invalidate
that apparent improvement. Full per-region points, normals, indices, depths,
counts and joint positions are retained in `validation.json`.

### A: fixed hand, equipment placement

Three measured shaft directions were tested, with 55 deterministic translation
objective evaluations each. There was no angle sweep. MCP/PIP axes differ from
the original shaft by 14.613°/17.954°. World translations from the original
equipment centre are `[5.299, 0.689, 51.973]`, `[7.677, 0.620, 75.854]` and
`[7.082, -6.363, 69.864]` mm. All body joint rotations and binary geometry remain
identical. Bounds are around one MCP-based seed: ±20 mm across and ±35 mm in
longitudinal/normal directions, using fixed 16/8/4/2/1 mm search steps.

The objective uses actual polygonal shaft/hand vertices and a conservative
clearance penalty, followed by exact triangle witnesses and crossing rejection.
Closer fingers came with head/hand collisions. These raw fits are exported only
as clearly labeled **rejected collision diagnostics**, never as feasible holds.

One deterministic clearance restoration per axis, along the fixed palm normal,
also fails within the experiment's 20 mm bound. Analytic vertex-clear intervals
begin at 56.470/41.974/49.813 mm; these larger translations were **not applied**.
The limiting vertices at 20 mm belong to distal little-finger or distal-thumb
regions against the unchanged heads. Triangle clearance could require still
more. This single-seed, three-axis experiment does not prove global infeasibility.

### B: fixed equipment, wrist/forearm alignment

The existing `wrist.L` changes −20° or `lowerarm01.L` changes −10°, about the
same fixed, joint-derived across axis `[0.993615, -0.054002, -0.099063]` in world
space. Equipment stays fixed; every finger/thumb local channel stays fixed.
The rig can express both rotations without bone-length change or export drift.
This is kinematic reachability, not physiological approval.

Initial witness approach derivatives explain the conflict: negative wrist
rotation moves finger witnesses toward the shaft by about 0.995–1.099 mm/degree,
but the already-close palm/thumb also approach by 0.617/0.761 mm/degree.
Negative forearm rotation approaches the palm/thumb by 5.237/5.354 mm/degree,
faster than the four fingers' 2.786–3.094 mm/degree. These are instantaneous rigid
derivatives, not available collision-free travel or an extrapolated solution.

Wrist transition minimum edge ratio is 0.769 (passes). Forearm rotation reduces
its changed transition minimum to 0.305 (fails the unchanged 0.5 minimum).
The inherited whole-forearm diagnostic minimum is already 0.332 and remains
non-gating for unchanged cases, as previously disclosed. Whole-hand, thumb/web
and expanded changed-joint boundaries are screened separately. Finger curls
were not increased to compensate for equipment placement.

## Visual evidence and decision

Six matched front, side, three-quarter, palm, finger and wrist/forearm views are
provided at 960 and 320 pixels, both plain and with actual-contact diagnostics.
Coordinator inspection covered all cases and representative detailed/compact
views. Baseline fingers remain visibly open. A moves the shaft toward the
finger bases but the heads intersect contact regions; B bends or raises the
hand through the shaft while fingers remain open. None forms a convincing hold.
Side views can be head-occluded; wrist close-ups emphasize the transition and
can crop the hand. The other views and rotatable GLBs expose those limitations.

The measured limiter is the **relationship between the frozen open hand pose,
shaft location and head clearance**, with additional forearm deformation in B.
Actual contact-target definition is still uncertain. Export/native/browser parity
does not implicate coordinate conversion. This experiment does not establish
insufficient skeletal degrees of freedom, defective topology or a need to change
skin weights. It also does not validate the distinct goblet upper-head variation.

**Recommended next milestone: option 4 — obtain exact matched grip/contact
references before further implementation.** Record a named one-hand shaft grip,
implement dimensions, palm/finger/underhand views, thumb opposition and intended
contact patches. Then define a bounded target for the existing independent
pose/contact framework. Current results do not justify a new rig or local
corrective, and do not permit reusing a “successful” shaft hold for upper-head
support because no such hold has passed.

## Validation, preservation and reproduction

Unchanged engineering thresholds: contact <5 mm, vertex penetration <3 mm,
position/matrix correspondence 10 µm / 1e-5, edge ratios 0.5–2 and area ratio
≥0.1. Existing proper-crossing checks remain separate. Regional gaps exclude
mixed/degenerate faces; whole-body crossings reduce that mask limitation but
do not establish all coplanar overlap, containment or continuous-motion clearance.

- Six GLBs pass glTF validation, zero errors and one disclosed
  `NODE_SKINNED_MESH_NON_ROOT` warning each.
- Blender 4.5.11 LTS independently evaluates all six exports: maximum symmetric
  nearest body-vertex error 1.461 µm, below 10 µm. This is geometric correspondence,
  not topology matching; exact exported binary preservation is checked separately.
  Joint origins and full world equipment vertices also pass.
- Two export runs reproduce all six GLB hashes. Fresh fit/clearance reproduction
  also matches all three matrices and exact gap records with zero difference.
  Witness audit checks 72 actual
  point pairs, face membership, winding normals, permitted binary spans and
  **4,699 protected files**, including all 1,139 original baseline files: unchanged.
- **191 tests PASS in 47.321 s**, including triangle witnesses, transform
  covariance, bounded fitting, clearance intervals, strict run names, frozen
  finger channels and nonfinite witness rejection.
- Chromium **145.0.7632.6** final reviewed capture: **151 PNGs**, no errors,
  maximum joint error **0.133 µm**. All five missing/stale review checks and three
  invalid-contact checks pass. Plain resource peaks: one asset/mixer, three
  geometries, one texture, two programs. With diagnostics: three overlay objects,
  six geometries and four programs. Cleanup returns all tracked resources to
  zero, with seven loads/seven disposals. Resource counts measure lifecycle
  bounds, not FPS or mobile performance. The review page has 72 matched image
  panes and 76 verified local links.
- Six pre-existing user-edited files remain outside the task commit. Outputs,
  cached references and original assets are not committed. No push/merge/publish.
- Strong-model geometry, independent parity review and viewer work used bounded
  disjoint ownership. Review found and fixed native equipment orientation coverage,
  stale-GLB hash checks and nonfinite witness rejection. No unproven cheaper-model
  capability margin or savings are claimed. Final integration/visual judgment
  remained with the coordinator; human approval is pending.

Local evidence root: `outputs/hand-capabilities/alignment-review/`.
Before GLB: `baseline.glb`. Rejected after GLBs: `a-across.glb`, `a-mcp-line.glb`,
`a-pip-line.glb`, `b-wrist.glb`, `b-forearm.glb`.
Use `validation.json`, `artifact-audit-final.json`, `blender-parity-verified.json`,
`visual-review.json`, `capture/reviewed/report.json` and `review.html` together.
Fit and clearance evidence remain in `outputs/hand-capabilities/alignment-fit/`.

[Matched before/after review](http://127.0.0.1:8765/outputs/hand-capabilities/alignment-review/review.html)
and [rotatable viewer](http://127.0.0.1:8765/studio/hand-capabilities.html?run=alignment-review&case=baseline).
Start a local server with `python -m http.server 8765 --bind 127.0.0.1` from
the repository root. The review page itself is lightweight image evidence.

Use fresh run names; builders refuse to overwrite existing evidence:

```powershell
python reference-library/tools/prepare_goblet.py --check
python studio/hand_contact_fit.py --run fit-new
python studio/hand_contact_fit.py --run fit-new --restore-clearance
python studio/hand_contact_alignment.py --run alignment-new --fit outputs/hand-capabilities/fit-new/placements.json
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background --factory-startup -P studio/hand_contact_blender.py -- alignment-new
python studio/hand_contact_audit.py --run alignment-new --protected outputs/hand-capabilities/alignment-protected.json
Get-ChildItem outputs/hand-capabilities/alignment-new/*.glb | ForEach-Object { node studio/validate_gltf.mjs $_.FullName }
$env:PLAYWRIGHT_BROWSERS_PATH='C:/Users/Cornw/AppData/Local/ms-playwright'
node studio/hand_contact_capture.mjs --run alignment-new
python -m unittest discover -s tests -v
```

After recording a fresh hash-bound engineering visual review, capture again
with `--capture-label reviewed`, then run
`python studio/hand_capabilities_review.py --run alignment-new --capture-label reviewed --contact-views`.
Build-command completion is not grip acceptance: aggregate `validation.json`
remains PARTIAL and every changed candidate fails its measured acceptance checks.
