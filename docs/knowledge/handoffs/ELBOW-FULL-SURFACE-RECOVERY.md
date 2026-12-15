# Full-surface elbow recovery

**Held Gate A BLOCKED. Expanded upper-limb readiness BLOCKED.** At the fixed one-hand dumbbell target, an additional 4.755° arm swivel and a local skin-weight adjustment cleared all measured torso/arm crossings. The number of intersecting triangle pairs fell from 116 to 33. All 33 remaining pairs lie inside the elbow crease. The six grip patches and original elbow and forearm strain checks pass. The wider arm still has 27 compressed and 49 overstretched edges. The accepted articulation interval is empty. Engineering visual quality is **PARTIAL** and human approval is **pending**.

**The next milestone is one collision-free, welded reference shape for the held MPFB elbow**, with independent local displacement across the crease. Qualify the reference on exact geometry before baking it as a pose-conditioned morph. The reference and its behavior across poses remain unproved. Exercise animation, Handhold and bilateral fitting remain blocked.

[Offline comparison gallery](../../../outputs/hand-capabilities/elbow-full-surface/surface-review.html) · [Best static GLB](../../../outputs/hand-capabilities/elbow-full-surface/joint.glb) · [Machine-readable validation](../../../outputs/hand-capabilities/elbow-full-surface/validation.json)

## Measured held poses

The original and supplemental columns count nonadjacent proper intersections exceeding the inherited 0.1 mm plane-straddle margin. The supplemental column excludes duplicates from the original scope. **Raw** counts all detected proper intersections before applying that margin. Entry compares actual face-pair identities against the frozen combined pose. “Worst” is the deepest historical straddle. It measures plane piercing in millimetres. It does not measure the volume of intersecting tissue.

| Export | Original | Supplemental | Raw | Entered raw / above margin | Worst, mm | Elbow edge range | Forearm edge range | Wider short / long |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: |
| Original hold | 98 | 82 | 203 | reference only | 3.442 | 0.331573–1.622071 | 0.331573–1.622071 | 35 / 65 |
| Frozen combined | 56 | 50 | 116 | 0 / 0 | 2.929 | 0.528945–1.949476 | 0.529493–1.949476 | 31 / 57 |
| Arm placement | 37 | 0 | 40 | 0 / 0 | 2.929 | 0.528945–1.949476 | 0.529493–1.949476 | 27 / 49 |
| Weights, bend-derived planes | 51 | 50 | 109 | 0 / 0 | 1.659 | 0.501238–1.999072 | 0.525957–1.999072 | 31 / 57 |
| Weights, nearest planes | 55 | 50 | 113 | 0 / 1 | 2.708 | 0.501190–1.999072 | 0.501624–1.999072 | 31 / 57 |
| Joint trial | **32** | **0** | **33** | **0 / 0** | **1.620** | **0.501472–1.999042** | **0.522084–1.999042** | **27 / 49** |

Original elbow/forearm edge limits are 0.5–2.0× bind length, with a 0.1× triangle-area floor. From the frozen row onward all exports have zero original strain violations. All six have zero collapsed triangles in the elbow, forearm and wider boundary. The wider boundary measures 7,536 eligible edges and 4,491 triangles. Its range changes from 0.276070–4.462255× to 0.289323–4.476626×. Four short and eight long edges recover. No new edge ID crosses a limit, although the longest relative stretch worsens. The complete rows include the actual face IDs, edge IDs and residuals. [Frozen measurement](../../../outputs/hand-capabilities/elbow-full-surface/combined-measurement.json) · [Joint measurement](../../../outputs/hand-capabilities/elbow-full-surface/joint-measurement.json)

### Grip and attachment

| Measurement | Frozen combined | Joint trial |
| --- | ---: | ---: |
| Qualified connected faces, palm / thumb / index / middle / ring / little | 99 / 7 / 4 / 5 / 11 / 11 | Same face IDs in every patch |
| Smallest contact-band margin, palm | 0.032251 mm | 0.032254 mm |
| Closest pair in the swept torso/arm neighborhood | 0 mm | 0.100786 mm |
| Index-to-shaft clearance | 0.073831 mm | 0.073841 mm |
| Little-finger / opposite-head clearance | 0.500140 / 1.018975 mm | 0.500149 / 1.018967 mm |
| Wrist world displacement from frozen | 0 | 0.005194 µm |
| Maximum grip vertex displacement from frozen | 0 | 0.017011 µm |
| Dumbbell displacement | 0 | 0 |
| Hand self-crossings, body/equipment crossings and penetration | 0 / 0 / 0 mm | 0 / 0 / 0 mm |

The little-finger head gap exceeds 0.500 mm by only 0.000149 mm at the joint endpoint. Segment lengths and the calibrated palm relationship survive the export. Measured attachment rotation error is below 1e-12 radians. These are held-pose measurements. The reference packet shows an underhand dumbbell orientation with a supported forearm. It supplies no elbow skin shape, load or calibrated motion path for this hold. [Grip close-up](../../../outputs/hand-capabilities/elbow-full-surface/surface-joint-fingers-960.png) · [Reference packet](../../../reference-library/exercises/wrist-curl/dumbbell-wrist-curl.md)

## How the two collision sites were separated

**A. Map the surfaces.** Start from the frozen exported skin and its actual weights. Bound all potentially changing triangle pairs in both world and co-rotating frames over ±12° of swivel and ±0.12 downstream weight fraction. Retain the original welded adjacency exclusions. Reuse the repository spatial index and exact triangle tests, then rebuild the broad phase independently on each decoded endpoint. The field covers 52,655 pairs, 5,488 faces and 3,790 vertices. At the starting hold 52,539 pairs are separated. The remaining 116 cross, including 37 historical inner-crease pairs, 19 historical torso/arm pairs, 50 supplemental torso/arm pairs and 10 shallower intersections. The archive records Euclidean separation, plane straddle, face normals, corners, welds, bone/weight assignments and movement derivatives. The visual map samples 128 separated neighbors for legibility. Every candidate is checked against the full relevant set. [Field index](../../../outputs/hand-capabilities/elbow-full-surface/collision-field.json) · [Numeric field](../../../outputs/hand-capabilities/elbow-full-surface/neighborhood.npz) · [Annotated field map](../../../outputs/hand-capabilities/elbow-full-surface/field-three-960.png)

**B. Place the arm.** Swivel around the line from the shoulder to the distal forearm, compensate the distal rotation, and leave the torso joints fixed. Test 10,899 swept pairs with torso-influenced surfaces. At +4.5° none exceed the historical margin, yet seven pairs still pierce. The +4.523438° sample still pierces and +4.546875° clears. A 0.25° reserve puts the exported candidate at +4.796875° and moves the elbow pivot 9.999 mm. It removes all 76 raw torso crossings and preserves the original strain ratios. The 40 raw crease pairs are unchanged. These angles are alternative static placements at the same elbow bend. [Placement and bracketing samples](../../../outputs/hand-capabilities/elbow-full-surface/placement-measurement.json)

**C. Test two ways to choose the side of the crease.** The influence pair is `upperarm02.L` and `lowerarm01.L`. Keep the prior weights and allow only the 124 eligible welds within two topology rings of intersecting crease faces. In both trials, bound 12,500 reachable triangle pairs, protect 12,460 initially separated pairs and constrain edge lengths and face areas. With planes derived from the last separated partial bend, 44 welds change, the largest by 0.051551 weight fraction. Seven raw crease pairs clear and none enter. Choosing the nearest separating direction instead pushes faces 80737/80811 above the existing 0.1 mm margin. All five tested step fractions introduce at least one margin crossing. This candidate is rejected. [Bend-derived trial](../../../outputs/hand-capabilities/elbow-full-surface/weights-measurement.json) · [Nearest-plane trial](../../../outputs/hand-capabilities/elbow-full-surface/nearest-measurement.json)

**D. Fit placement and weights together.** Start from the torso-cleared placement and the first crease adjustment. Give the coupled solve ±1° and ±0.05 weight fraction locally, within the original total trust region. The two crease sheets share a rotating frame. Of 7,498 reachable pairs, 7,465 start separated and 33 pierce. The simultaneous fixed-plane, strain-constrained problem is infeasible with its 0.12 mm target gap on piercing pairs. A diagnostic minimum-deficit solution supplies a direction for one bounded line search. The full step introduces a margin crossing. The half step preserves all pairs that were clear at the frozen reference and passes the original strain limits. Exact endpoint measurements still reject it for Gate A.

The decoded joint GLB differs from the frozen candidate by the two local rotations and weight changes at 52 exported vertices representing 47 welds. Maximum absolute weight change is 0.065448. Bind position, normal and joint-index arrays retain their values. The elbow pivot moves 9.912 mm with a 4.755142° swivel, while elbow flexion remains 89.999951°. All 83 cleared raw pairs and 74 cleared margin pairs are identified by face ID. Movement packet E is ineligible. [Joint trial and rejected step sizes](../../../outputs/hand-capabilities/elbow-full-surface/joint-measurement.json)

The closest nonadjacent torso-influenced pair after placement is 60913/62488, separated by 0.119723 mm. The same faces are closest on the joint export at 0.100786 mm. An independent rebuild reproduces the distance report byte-for-byte. This is the minimum geometric gap in the 10,899-pair neighborhood at the held endpoint. [Torso clearance](../../../outputs/hand-capabilities/elbow-full-surface/torso-clearance.json)

## Architecture decision

The two sides of all 33 residual crease pairs share the swivel. A further rotation about this axis preserves their relative positions. On each eligible weld, changing two complementary weights offers only a straight line between the two posed bone contributions. The fixed separating planes, neighborhood clearances and original strain limits could not all be satisfied in the tested joint solve. An interval test over the full weight box certified zero individual pairs as unavoidable. One nearest-plane choice, faces 75498/75525, still has a −0.002656 mm optimistic gap with all other constraints removed. This bounds the tested model and leaves the possibility of different plane choices or a different rig open. [Per-pair capacity record](../../../outputs/hand-capabilities/elbow-full-surface/representation.json)

An offline comparison gave each of the same 124 welds an extra displacement of up to 1.5 mm along the welded surface normal projected across its weight line. With identical planes and linearized strain constraints on 6,223 neighboring pairs, the minimum worst separating-plane deficit fell from 1.878 to 1.169 mm. Exact endpoint geometry rejected both solutions. Weight-only had 33 raw crossings and two stretched elbow edges. The extra direction retained 33 raw crossings, moved one pair above margin, stretched one edge and collapsed one face. This quantifies the added freedom and the need for a geometrically valid reference. No target from this comparison was promoted. [Reference-space experiment](../../../outputs/hand-capabilities/elbow-full-surface/reference-space.json)

| Path | Evidence and modification | Grip, equipment and references | Portability, rights and ongoing cost |
| --- | --- | --- | --- |
| A · Improve the MPFB arm rig | The current swivel clears the torso, but both crease sheets move together. A separate flexion-dependent support joint would require new bind transforms, local weight assignment and motion calibration. A collision-free shape is unverified. | Preserve the distal chain and hand map. Requalify the shoulder, twist and both seams. The equipment frame and visual reference records can stay as authored. | A conventional glTF skin can encode a new joint. Retain MPFB notices. Both consumers, all rig adapters and each calibrated pose family need retesting. |
| **B · Pose-conditioned corrective, recommended** | Establish one collision-free posed reference with independent local displacement and exact nonpenetration, edge and area checks. The earlier elbow trial proved pre-skin morph encoding works, while this trial shows a normal offset alone can collapse a face. | Pin wrist, grip, torso boundary and distal vertices. Keep the same skeleton, equipment frame, regional IDs and reference packet. Verify the expanded shoulder transition in the same held export. | Reuse the existing sparse POSITION/NORMAL morph exporter, Blender importer and Three.js viewer. An internally authored target on the existing MPFB mesh adds no external asset. Bend/roll calibration, interpolation and held-out tests determine reuse across exercises. |
| C · Alternative upper-limb skinning | An actual DQS-derived target previously increased original crossings to 118 and produced a ridge. A different collision-aware surface solver would need a qualified reference and a demonstrably better result. | Pin the hand and equipment attachment, measure skin seams and validate any surface map. Exercise reference evidence remains applicable only to its recorded variation. | An offline result can be baked. A custom runtime would need separate Blender/browser parity work. The existing local DQS code adds no dependency. Evaluate the rights of any new solver. Calibration and numerical maintenance are substantial. |
| D · Different upper limb | The inspected MyoArm source supplies a right-arm hinge and collision primitives. Left skin, suitable crease deformation and a compatible shoulder/wrist seam remain unverified. | Requires side/scale mapping, region transfer, grip requalification and registration against the visual references. The independent equipment geometry can be reused. | An offline converted mesh and rig would need full glTF, Blender and browser checks. Model and mesh provenance need independent clearance. This option carries the largest integration and regression burden. |

The first deliverable for B is a held target with zero historical and newly introduced proper intersections, passing original **and wider** strain/area checks, the exact six connected patches and fixed equipment. Pin both sides of the corrective's boundary, inspect the raw silhouette for ridges, and verify the baked reference on both importers. Only a passing target qualifies for neighboring bend/roll samples. The MPFB core assets retain their CC0 notices and the build tooling retains its GPL-3.0-or-later terms. No new rig or third-party model was imported. [Corrective exporter](../../../studio/hand_elbow_recovery.py) · [Earlier DQS evidence](../../MPFB_ELBOW_RECOVERY_REVIEW.md) · [Inspected alternative arm](../../../work/hand-research/myo_sim/myo_sim/models/arm/assets/myoarm_r_chain.xml) · [Rights ledger](../../HAND_INTERACTION_LICENSES.md) · [Bundle attribution](../../../outputs/hand-capabilities/elbow-full-surface/ATTRIBUTION.md)

## Visual and technical review

All six cases use the same seven cameras at 960 and 320 pixels. At 320 px the joint hold has a rounded outer elbow and the fingers wrap the handle. The 960 px oblique view shows a pinched shelf where the proximal forearm meets the upper arm. In the matched overlays the torso cluster disappears and the small crease cluster persists. Some of those surfaces are occluded in the raw view. Overlays draw measured geometry through the visible skin so projected overlap alone carries no collision verdict. The 84 raw captures, 100 comparison/map PNGs and the individual cases are available in the offline gallery. [Raw oblique](../../../outputs/hand-capabilities/elbow-full-surface/capture/joint-0ms-three-960.png) · [Frozen overlay](../../../outputs/hand-capabilities/elbow-full-surface/surface-combined-three-320.png) · [Joint overlay](../../../outputs/hand-capabilities/elbow-full-surface/surface-joint-three-320.png) · [Full arm and dumbbell](../../../outputs/hand-capabilities/elbow-full-surface/compare-context-960.png)

- All 329 repository tests pass. Four new regressions cover an entering triangle and welded-neighbor exclusion, an interval piercing certificate, the 37/19/50 historical groups and the two conservative sweep bounds. [Tests](../../../tests/test_hand_elbow_surface.py) · [Full run](../../../work/elbow-full-surface-final-tests.log)
- All six static GLBs reproduce byte-for-byte in an independent build. The 31 duplicate artifacts include both analytical probes, geometry records and parity sample arrays. Khronos validation reports zero errors and five warnings per GLB. The joint export carries one non-root skinned mesh warning and four zero-weight joint-slot warnings. [Build and consumer seal](../../../outputs/hand-capabilities/elbow-full-surface/validation.json) · [Joint glTF report](../../../outputs/hand-capabilities/elbow-full-surface/joint.glb.gltf.json)
- Blender 4.5.11 LTS and Chromium 145.0.7632.6 verify all six holds against the existing 10 µm correspondence threshold. Joint maximum body errors are 1.240 and 0.277 µm, respectively, over 70,959 vertices. The separate sealed viewer check covers 12 case-switch resource cycles, orbit, disposal and five missing/stale evidence scenarios. [Blender](../../../outputs/hand-capabilities/elbow-full-surface/blender-parity.json) · [Chromium](../../../outputs/hand-capabilities/elbow-full-surface/capture/browser.json) · [Viewer checks](../../../outputs/hand-capabilities/elbow-full-surface/capture/sealed-review/report.json)
- All 24,612 protected files match, including six pre-existing working-tree edits and the prior reviewed, repeat and scratch runs. Frozen combined SHA-256 is `0c1543794072a45dea24324661b15429e04b2e8be64a7b80fc0839d4413ff010`. The measured joint export is `10635f98a96f8ed0c3106006a0f3206ab0efc0d4739a8993b1343a027b582c92`. [Preservation seal](../../../outputs/hand-capabilities/elbow-full-surface/preservation.json)

## Local checkpoints and reproduction

Branch `codex/mpfb-elbow-full-surface` starts at `64c6ec8`. Local engineering checkpoints are `e936067` (collision field), `019e4a8` (placement), `4611e41` (weight trials), `5184e3d` (joint trial), `62345e6` (capacity, reference comparison, tests and review tools) and `ba3951f` (closest torso surfaces). The evidence lives in the local output directories. The offline gallery opens directly from disk.

Use unused run names in this checkout with the archived source assets and toolchain present. Execute from the repository root. The preservation check uses the original start snapshot. On an identical checkout without that snapshot, run `python studio/hand_elbow_surface_preserve.py start` before generating candidates.

```powershell
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$env:OPENBLAS_NUM_THREADS='1'
$env:PLAYWRIGHT_BROWSERS_PATH='C:/Users/Cornw/AppData/Local/ms-playwright'
$run='elbow-surface-fresh'
$repeat='elbow-surface-fresh-repeat'
foreach ($name in @($run,$repeat)) {
    python studio/hand_elbow_surface.py --run $name
    python studio/hand_elbow_surface_trial.py --run $name
    foreach ($policy in 'ordered','nearest','joint') {
        python studio/hand_elbow_surface_weights.py --run $name --policy $policy
    }
    python studio/hand_elbow_surface_review.py bundle --run $name
    python studio/hand_elbow_surface_review.py torso-clearance --run $name
    python studio/hand_elbow_surface_capacity.py --run $name
    python studio/hand_elbow_surface_reference.py --run $name
}
if ((Get-FileHash "outputs/hand-capabilities/$run/torso-clearance.json").Hash -ne
    (Get-FileHash "outputs/hand-capabilities/$repeat/torso-clearance.json").Hash) {
    throw 'Torso clearance differs between builds'
}
$folder="outputs/hand-capabilities/$run"
Get-ChildItem $folder -Filter '*.glb' | ForEach-Object {
    node studio/validate_gltf.mjs $_.FullName
}
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background -t 2 --python-exit-code 1 --python studio/hand_grip_motion_native.py -- $run
node studio/hand_grip_motion_capture.mjs $run
node studio/hand_elbow_static_capture.mjs $run
python studio/hand_elbow_surface_gallery.py --run $run
python studio/hand_elbow_surface_preserve.py seal --run $run
python -m unittest discover -s tests -v
```

Inspect the fresh raw images and overlays. Supply the actual observation to the review seal, then run the viewer checks.

```powershell
$observation=Read-Host 'Engineering observations on the matched images'
python studio/hand_elbow_surface_review.py seal --run $run --repeat $repeat --preservation "$folder/preservation.json" --notes $observation
node studio/hand_capabilities_capture.mjs --run $run --capture-label sealed-review
```

For interactive rotation, serve the repository with `python -m http.server 8765 --bind 127.0.0.1` and open the [held comparison viewer](http://127.0.0.1:8765/studio/hand-capabilities.html?run=elbow-full-surface). Select **Joint clearance trial**. Human, bilateral and movement gates remain separate from its technical evidence.
