# Stage 3 · Held upper-limb architecture decision

**Held Gate A BLOCKED. Stop elbow fitting and move to an isolated rig migration study.** One shoulder-to-elbow posed reference restored 75 of the 76 wider edge bounds while keeping the left wrist, dumbbell and six contact patches fixed. It left 23 proper crease crossings, introduced nine of those pairs, and collapsed one triangle to 5.34% of its bind area. The decoded static glTF reproduced the defects. The accepted articulated interval remains empty. No animation or character replacement was produced. [Endpoint report](../../../outputs/hand-capabilities/upper-limb-stage3-held/endpoint.json) · [Static glTF readback](../../../outputs/hand-capabilities/upper-limb-stage3-readback/readback.json)

## Where the current skin fails

Base commit `a621c3248f79bdb2fff9ac162a3142805e8a8361` on `codex/studio-product-20261207-to-11am`. The input was the sealed joint checkpoint from the [previous held study](STUDIO-OVERNIGHT-ELBOW.md). The two crease neighborhoods contain 32 pairs and one pair respectively. Every crossing corner blends only `upperarm02.L` and `lowerarm01.L`. The wider failures occupy different skin transitions. Counts below retain exported edge IDs, including UV seam copies, as the historical gate requires. [Per-corner influences and face IDs](../../../outputs/hand-capabilities/elbow-held-checkpoint-reviewed/witnesses.json) · [Per-edge support measurements](../../../outputs/hand-capabilities/upper-limb-stage3-held/support.json)

| Wider witnesses | Skin and geometry at the joint checkpoint |
| --- | --- |
| 27 compressed edges, 18 distinct welded edges, rings 19–22 from the crease | Both endpoints of every edge carry upper-arm and spine influence. On 13796/55964, the `upperarm02.L` fraction drops from 56.1% to 46.4% and `spine01` rises from 10.7% to 19.9%. The changing blend opposes the transformed bind edge. A 6.324 mm edge measures 1.830 mm. |
| 49 stretched edges, 46 distinct welded edges, rings 26–40 | Endpoints extend into clavicle, shoulder, breast and neck blends. Edge 24749/65336 crosses from spine/clavicle/breast to spine/clavicle/shoulder/upper arm. Applying the mean skin operator to its bind vector gives a 10.726 mm vector. The weight gradient adds a 39.583 mm vector. Their vector sum has length 49.341 mm against 11.022 mm at bind. |

That last edge needs **27.297 mm of combined endpoint travel**. At this pose, even allowing each endpoint to redistribute 0.12 total weight among any of its existing live joints gives at most 15.037 mm combined. This bound comes from each endpoint's diameter across its posed bone contributions and applies independently of the direction chosen. Changing support, joint transforms or the weight budget can change it.

## Fixed targets and strategy selection

**A · Recalibrate existing joints and regional weights.** The actual hierarchy runs from `clavicle.L` through `shoulder01.L`, `upperarm01.L`, `upperarm02.L`, `lowerarm01.L` and `lowerarm02.L` to `wrist.L`. Pinning the distal forearm's world position and orientation imposes six independent constraints on 18 rotational coordinates, leaving 12 first-order directions before anatomical limits. A finite rigid swivel about a root-to-distal chord, followed by distal counterrotation, verifies which pivots can move. The hierarchy regression recomputes the glTF world matrices, including the wrist, index and equipment. [Model](../../../studio/hand_upper_limb_support.py) · [Finite-pose regression](../../../tests/test_hand_upper_limb.py)

| Root of a 6° chord swivel | Measured elbow pivot travel | Consequence |
| --- | ---: | --- |
| Left clavicle / shoulder | 13.297 / 12.977 mm | Repositions the girdle or upper arm. Both crease sheets co-rotate and retain their relative geometry. |
| Upper arm 01 / 02 | 12.505 / 11.369 mm | Moves the elbow at fixed distal frame. Both crease bones are still inside the rotating subchain. |
| Lower arm 01 | 0 mm | Rolls this side of the elbow blend about its forearm chord. The two-bone skin supplies only one weight-transfer direction per weld. |
| Spine 01 / 02 | 12.261 / 11.872 mm | A wrist lock alone permits these rotations. They move the neck 20.366 / 37.007 mm and the opposite clavicle 14.776 / 30.124 mm. The local arm model therefore pins the axial rig. |
| Left breast | 0 mm | This leaf can move its weighted chest surface independently. It has no influence on the crease corners. |

The optimistic pose/weight screen allowed each active world rotation component ±6° and coherent per-joint log-weight biases of ±log(1.5), with unit-sum redistribution. It included the left breast and axial skin weights. With the distal frame locked, its best common first-order progress toward all wider length limits was **0.891007** of the required change. Progress on all nine corner inequalities per crease pair was **zero**, even before adding neighbor constraints. The screen used the measured nearest separating axes and a 0.12 mm generator gap. This rejects that calibration family for this trial. Nonlinear rotations, other separating directions and different weight supports remain unproved.

**B · One constrained global posed reference.** A connected arm field and a tapered chest/neck collar reached every failing edge and crease corner. At the hardest edge its two available displacement balls supplied 1.319 times the necessary travel. That justified one fit. The field gave 2,904 welds up to ±18 mm per world component, pinned 9,083 vertices influenced by the distal chain, and pinned everything outside the collar. The generator fitted each incident triangle's bind edges after the closest proper rotation, regularized displacement, and penalized penetration of 33 crossed and 114 nearby separated face-pair planes. The prescribed 240 iterations reached the cap. The measured endpoint tests the bounded candidate and makes no claim of optimality. [Generator](../../../studio/hand_upper_limb_reference.py) · [Independent repeat of the same candidate](../../../outputs/hand-capabilities/upper-limb-stage3-repeat/endpoint.json)

## Whole held-arm decision

| Gate | Joint checkpoint | Single raw reference |
| --- | ---: | ---: |
| Proper crossings / above 0.1 mm | 33 / 32 | 23 / 21 |
| Historical original / supplemental-only above margin | 32 / 0 | 21 / 0 |
| Torso-influenced proper crossings | 0 | 0 |
| Elbow edge range / triangles below 0.1× bind area | 0.501472–1.999042 / 0 | 0.513649–1.482036 / **1** |
| Forearm edge range / triangles below area floor | 0.522084–1.999042 / 0 | 0.573270–1.542260 / **1**, same face |
| Wider edge range / compressed / stretched | 0.289323–4.476626 / 27 / 49 | 0.631355–2.003707 / 0 / **1** |
| Wider collapsed faces / all 6,008 incident faces collapsed | 0 / 0 | 0 / **1** |
| Six patch face counts, palm through little finger | 99 / 7 / 4 / 5 / 11 / 11 | Identical IDs and contact coordinates |
| Shaft / little-side head / opposite-head clearance | 0.073841 / 0.500149 / 1.018967 mm | Same, zero hand or equipment crossings and zero penetration |

The independent triangle-plane interval test and the inherited edge/triangle test returned identical face IDs at both endpoints. A fresh body broad phase tested 55,068 pairs at the checkpoint and 54,907 at the endpoint, including the historical field. Of the original larger crease group, 13 of 32 pairs persisted. The isolated pair 75498/75525 also persisted. The once-clear neighbor 80737/80745 started 0.045656 mm apart and entered above margin. Another endpoint neighbor, 80730/80744, finished just 0.001024 mm apart. The previously measured torso pair 60913/62488 opened from 0.100786 to 0.759803 mm. These are static endpoint measurements with welded adjacency excluded. [Pair identities and neighbor distances](../../../outputs/hand-capabilities/upper-limb-stage3-held/endpoint.json)

Edge 24749/65336 still measured 22.084759 mm against an allowable 22.043906 mm. Face 75521 collapsed. The largest additional adjacent-face fold was **61.170°** at 75464/75319 against the inherited 10° guard. Maximum displacement was 20.053 mm with zero weld separation. The matched shoulder view shows a smoother clavicle outline and a fixed dumbbell. At 960 px the inner fold still has a dark pocket with a sharper upper lip. The 320 px profile retains the notch. **Engineering visual review rejects the candidate.** Human anatomy, movement and public-use review are pending. [960 px shoulder and grip](../../../outputs/hand-capabilities/upper-limb-stage3-held/compare-context-960.png) · [960 px inner crease](../../../outputs/hand-capabilities/upper-limb-stage3-held/compare-crease-960.png) · [320 px profile](../../../outputs/hand-capabilities/upper-limb-stage3-held/compare-side-320.png) · [Chromium screenshot of the static diagnostic](../../../outputs/hand-capabilities/upper-limb-stage3-readback/capture/control-0ms-context-320.png)

## Migration decision and first slice

Propose an **isolated MPFB upper-limb rig derivative**. Retain the original body topology, weld/face IDs, hand map, four existing grip targets, palm attachment and equipment frame. The shoulder transition needs authority on both sides of the chest-to-arm gradient. The two crease sheets need independent support through flexion, with explicit area and neighboring-face clearance constraints. A shoulder-only rig would leave the co-rotating sheets. An elbow-only joint would leave the remote chest edge. No replacement asset has been selected.

1. **Bind control first.** On a private derivative, record bind and held matrices, segment lengths, collar IDs and weights for spine/clavicle/shoulder through the fixed distal forearm. Prototype a girdle support parented in clavicle space and one elbow fold support in the proximal elbow frame. Give each a bind-neutral inverse bind and an explicit support mask. Reassign weights only on the named transition, preserving four normalized influences per vertex and identical seam-copy weights. Pin all distal positions. Deliver the mapping and a neutral glTF control that reproduces the original skin, hand and equipment within the existing 10 µm consumer tolerance. Reject the mapping if a protected patch, joint frame or seam changes.
2. **First held shape.** Obtain a reviewed internal shape for the inner/outer elbow sheets and shoulder collar. Calibrate girdle contribution and elbow support in local bend/roll coordinates with fixed distal IK. Use face 75521, edge 24749/65336 and incoming neighbor 80737/80745 as regression witnesses. Apply the original, supplemental, changed-face and wider gates to the entire endpoint. Require visual review and both importer checks. A failed held endpoint ends the slice.
3. **Reuse requires independent poses.** Only after the hold passes, test held-out flexion, forearm roll and shoulder elevation, including between keys. Drive the support from local joint pose and a calibrated wrist target. Rebind the palm attachment and remeasure patches and head gaps for each equipment/grip variation. Mirroring, bilateral coordination, loading and exercise movement require separate qualification.

The exact wrist-curl packet's six-frame preview shows a seated, supported, underhand hold from one view. It supplies no calibrated elbow surface, independently matched view or measured contact locations. Its external image rights remain with the source. This fixture supplies engineering constraints only. OpenGym source revision `ea3a601`, MPFB tooling `f47e9a1`, MPFB 2.0.16 core CC0 assets and the GPL tooling notices carry forward. [Variation](../../../reference-library/exercises/wrist-curl/dumbbell-wrist-curl.md) · [Copied notices](../../../outputs/hand-capabilities/upper-limb-stage3-readback/ATTRIBUTION.md)

## Reproduction and fingerprints

Use fresh run names from the checkout root. The raw solver exits **2** for the rejected hold. The static diagnostic exporter encodes the same raw array in one sparse POSITION/NORMAL target with zero animation clips. The parity input is the raw surface before export. Both the original checkpoint and diagnostic GLBs passed glTF validation with zero errors and five warnings each. The diagnostic decoded within 0.000867 µm of raw. Blender 4.5.11 and Chromium 145.0.7632.6 measured maximum position errors of 1.239666 and 0.277318 µm across 70,959 body vertices. Those are position/joint/equipment checks at the held frame. [Validator](../../../outputs/hand-capabilities/upper-limb-stage3-readback/rejected.glb.gltf.json) · [Blender](../../../outputs/hand-capabilities/upper-limb-stage3-readback/blender-parity.json) · [Chromium](../../../outputs/hand-capabilities/upper-limb-stage3-readback/capture/browser.json)

~~~powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:PLAYWRIGHT_BROWSERS_PATH='C:/Users/Cornw/AppData/Local/ms-playwright'
$raw='upper-limb-local-held'
$check='upper-limb-local-static'
python reference-library/tools/lookup.py --variation dumbbell-wrist-curl
python studio/hand_upper_limb_reference.py --run $raw
if ($LASTEXITCODE -ne 2) { throw 'Expected blocked held decision' }
python studio/hand_elbow_held_compare.py "outputs/hand-capabilities/$raw/raw-world-m.npy" --output "outputs/hand-capabilities/$raw"
python studio/hand_upper_limb_parity.py $raw $check
if ($LASTEXITCODE -ne 0) { throw 'Static readback failed' }
node studio/validate_gltf.mjs "outputs/hand-capabilities/$check/rejected.glb"
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background -t 2 --python-exit-code 1 --python studio/hand_grip_motion_native.py -- $check
node studio/hand_grip_motion_capture.mjs $check
python -m unittest discover -s tests -v
~~~

| Input or output | SHA-256 |
| --- | --- |
| Joint GLB | `10635f98a96f8ed0c3106006a0f3206ab0efc0d4739a8993b1343a027b582c92` |
| Joint measurement | `51404caabdd4b082d7769f236c6b2060b9569ab7ab994c14359460f8e3b0fdf9` |
| Combined crease and wider witnesses | `c5ab58ffb1cb042188cdef10242042b0dd3ceabc469d7bbc56227b1a1188daf8` |
| Support report | `9cf207660fca3dfdffec4d92e911cca4e047d578cc68ccd5a6d10eea347f27fb` |
| Rejected raw surface | `dbfb71da0807143c2cc022b4361f9cb218e9fce4418e94b5890b809e1928d3e1` |
| Raw endpoint report | `61b906da220c6312fbca5514b19eff61fea23c3a8fbc9560dc6685e0f705c90e` |
| Rejected static GLB | `c20076ecf9d47c18352482c5ef585734f3c81a1e577e8a0d6be65a3417e9e334` |

Python 3.13.7, NumPy 2.3.5 and SciPy 1.17.0 produced identical raw arrays, support reports and gate reports in the two runs. The validation tool was Khronos 2.0.0-dev.3.10. The repository suite passed 336 tests. The launcher owns the local commit after worker exit. Stage 1 and 2 reviewer workflows are documented separately. [Test log](../../../work/upper-limb-stage3-final-tests.log) · [Stage 1](STUDIO-NEXT-PRODUCT.md) · [Stage 2](STUDIO-NEXT-AUTHORING.md)

**Preservation PASS.** Stage 3 verified 27,259 pre-existing output files, six owner edits against the launcher's hashes, and 74 additional archived work/review files. One live viewer access log had gained a single line at 18:35:11 before the 18:36:50 stage launch. Its preceding bytes matched the stage 2 hash and its stage 3 hash stayed fixed. All additions under `outputs/` belong to the four new study directories. The local inventory includes SHA-256 for all 81 new evidence files, including every screenshot and both importer reports. [Preservation and output hashes](../../../work/upper-limb-stage3-final-preservation.json)
