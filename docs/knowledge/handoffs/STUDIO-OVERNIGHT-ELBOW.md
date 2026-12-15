# Bounded held-elbow reference recovery

**FMS-11 · Held Gate A BLOCKED.** The joint checkpoint reproduced byte-for-byte. One independently movable, welded crease target preserved the cleared torso interface and the exact six grip patches. All 33 original crease crossings persisted. Its worst plane straddle increased from 1.620064 to 1.620414 mm. Both endpoints of every failing wider edge were pinned. The selected array is a rejected static diagnostic. [Raw geometry report](../../../outputs/hand-capabilities/elbow-held-reference-sealed/reference.json) · [All witness IDs, operators and separating directions](../../../outputs/hand-capabilities/elbow-held-checkpoint-reviewed/witnesses.json)

| Status | Finding |
| --- | --- |
| Technical | Historical torso clearance, original elbow/forearm strain, wrist and grip PASS. Full crease and wider strain BLOCKED. |
| Engineering visual | PARTIAL. The narrow inner notch and shallow shelf persist at 960 px. The two contours look alike at 320 px. |
| Movement | BLOCKED at the held gate. Accepted elbow interval is empty. |
| Human | Anatomy, movement accuracy and public-use readiness await review. |

## Checkpoint and reference evidence

Branch `codex/overnight-studio-20261207-001412`, parent `825298b57fc8486f7c4ec48430856e1d4456576c`. The diagnosis reran the joint fit from the sealed combined skin and measured placement/weight inputs. Both the resulting GLB and the full measurement matched the Dec 6 checkpoint. The witness table includes each crease face pair, its welded corners, two candidate separating directions, bind and posed coordinates, joint influences, inverse binds, held matrices and per-vertex skin singular values. It also contains the 76 failing wider edge IDs, endpoint graph distances and required travel. [Previous handoff](ELBOW-FULL-SURFACE-RECOVERY.md) · [Rebuilt checkpoint](../../../outputs/hand-capabilities/elbow-held-checkpoint-reviewed/joint.glb) · [Rebuilt measurements](../../../outputs/hand-capabilities/elbow-held-checkpoint-reviewed/joint-measurement.json)

| Artifact | SHA-256 |
| --- | --- |
| Frozen combined GLB | `0c1543794072a45dea24324661b15429e04b2e8be64a7b80fc0839d4413ff010` |
| Joint checkpoint, archived and rebuilt | `10635f98a96f8ed0c3106006a0f3206ab0efc0d4739a8993b1343a027b582c92` |
| Joint measurement, archived and rebuilt | `51404caabdd4b082d7769f236c6b2060b9569ab7ab994c14359460f8e3b0fdf9` |
| Checkpoint witness table | `c5ab58ffb1cb042188cdef10242042b0dd3ceabc469d7bbc56227b1a1188daf8` |
| Rejected raw target, world-space metres in GLB vertex order | `b509dd8a2ae431d8001fde07f7a49ca26daead6421a5e2a882a5241bb8507d4c` |
| Raw gate report, reviewed and independent repeat | `8a2bf8412221dc120c4e4ad6392de32a3b0405a89daf2532926308e668defbec` |

The local wrist-curl packet and cached six-frame preview show a seated, supported forearm and underhand dumbbell. The source offers one view, with no calibrated elbow surface, loading measurement, independent view or fine grip contacts. It provides no approved reference shape for this hold. Character assets are MPFB 2.0.16 core CC0 assets. OpenGym source revision is `ea3a601`, MPFB tooling revision is `f47e9a1`. The reviewed raw run carries the original notices. [Variation packet](../../../reference-library/exercises/wrist-curl/dumbbell-wrist-curl.md) · [Attribution and license paths](../../../outputs/hand-capabilities/elbow-held-reference-sealed/ATTRIBUTION.md)

## Why the local reference failed

The crease has two collision neighborhoods, using shared welded edges and crossing links. The larger has 32 pairs across 31 faces and 33 welds. The isolated pair, 75498/75525, has six welds. Their one-ring neighborhoods contain 95 and 22 faces respectively. At the joint hold the nearest separating-axis deficits span 0.045656–1.162630 mm. The bend-ordered deficits span 0.105687–1.946628 mm. The smallest linear skin singular value across the crease vertices is 0.854669. An invertible local skin operator can carry displacement, but cannot supply a suitable target surface.

The single candidate family assigned XYZ displacement to 232 welds. A smoothstep envelope tapered each component from a maximum of 4 mm at the crease to zero at ring five. All other positions, transforms and equipment were pinned. Swept boxes tested every potentially entering body triangle against the mobile patch, with only inherited welded-neighbor exclusions. The local field contained 7,102 pairs. The witness table computes the bend-ordered deficits from the joint skin. For the fit, the solver reused the previous combined skin's sheet ordering, rotated those normals into the joint hold and projected the actual held corners. Those fixed separating planes generated 41,730 potentially binding corner inequalities. Every initially separated pair retained its plane constraint. The local optimizer used edge and area tangents and minimized maximum normalized one-ring displacement curvature at the attainable common clearance. Exact nonlinear validation determined which raw arrays could be retained. [Solver](../../../studio/hand_elbow_held_reference.py)

Full common clearance would be 1. The maximum under these plane, displacement and tangent constraints was 0.180898538176, matching the dual bound to within 3e-15. The largest two plane sensitivities belonged to the existing crossing 80737/80810 and its initially separated neighbor 80737/80750. Optimizing just the existing crossings loses that neighbor constraint. This bound applies to the tested model. The geometric impossibility of repairing the wider edges with this support follows separately from their pinned endpoints.

| Fraction of the one fitted displacement | Raw / above 0.1 mm | Raw / above-margin entries | Worst straddle, mm | Local max edge ratio | Largest local fold increase |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0, checkpoint | 33 / 32 | 0 / 0 | 1.620064 | 1.999042 | 0° |
| 0.125 | 33 / 32 | 0 / 0 | 1.620389 | 1.999179 | 3.939893° |
| **0.25, retained for comparison** | **33 / 32** | **0 / 0** | **1.620414** | **1.999353** | **7.911452°** |
| 0.5 | 33 / 32 | 0 / 0 | 1.619522 | 1.999806 | 15.832546° |
| 0.75 | 33 / 32 | 0 / 0 | 1.617302 | 2.000403 | 23.539915° |
| 1 | 33 / 32 | 0 / 0 | 1.613675 | 2.001141 | 30.852072° |

All fractions are samples on one displacement. The 0.25 sample was the largest satisfying local exact strain and the additional 10° limit on increased adjacent-face fold angle. That engineering guard covered 809 two-face welded edges touching changed faces. Its strongest witness was 75526/75521. The 0.25 sample moved 261 GLB corners by at most 0.703071 mm, with exactly zero seam separation at moved welds. Similar silhouettes alone cannot resolve small or occluded intersections. [960 px crease](../../../outputs/hand-capabilities/elbow-held-reference-final/compare-crease-960.png) · [320 px crease](../../../outputs/hand-capabilities/elbow-held-reference-final/compare-crease-320.png) · [960 px profile](../../../outputs/hand-capabilities/elbow-held-reference-final/compare-side-960.png) · [320 px profile](../../../outputs/hand-capabilities/elbow-held-reference-final/compare-side-320.png) · [960 px shoulder and grip](../../../outputs/hand-capabilities/elbow-held-reference-final/compare-context-960.png) · [320 px shoulder and grip](../../../outputs/hand-capabilities/elbow-held-reference-final/compare-context-320.png)

## Exact raw endpoint

The fresh endpoint broad phase and inherited field together tested 52,658 pair IDs. Its identities matched the local swept result. The original and supplemental partitions were separately remeasured by the existing transport/calibration validator. Raw counts use the inherited noncoplanar proper-intersection test. Qualified counts retain the 0.1 mm margin. Edge eligibility starts at 0.5 mm bind length, allowable ratios span 0.5–2.0, and the area floor is 0.1× bind area.

| Measurement | Rebuilt joint | Raw diagnostic |
| --- | ---: | ---: |
| Historical original / supplemental above margin | 32 / 0 | 32 / 0 |
| Torso crossing pairs, raw | 0 | 0 |
| Crease raw / persisted / entered vs joint | 33 / 33 / 0 | 33 / 33 / 0 |
| Elbow min–max, 2,154 edges | 0.501472–1.999042 | 0.501451–1.999353 |
| Forearm min–max, 3,138 edges | 0.522084–1.999042 | 0.520684–1.999353 |
| Wider min–max, 7,536 edges | 0.289323–4.476626 | 0.289323–4.476626 |
| Wider compressed / overstretched | 27 / 49 | Same 27 / 49 edge IDs |
| Triangles below area floor, elbow / forearm / wider | 0 / 0 / 0 | 0 / 0 / 0 |
| Six patch face counts, palm through little finger | 99 / 7 / 4 / 5 / 11 / 11 | Identical face IDs and coordinates |
| Index-to-shaft / little-side head / opposite-head gap, mm | 0.073841 / 0.500149 / 1.018967 | 0.073841 / 0.500149 / 1.018967 |
| Hand self-crossings / equipment crossings / penetration, mm | 0 / 0 / 0 | 0 / 0 / 0 |
| Wrist / dumbbell frame change vs joint | 0 / 0 | 0 / 0 |

## Representation decision and work board

**FMS-11 next action:** study the MPFB shoulder-girdle-to-elbow rig and skin transition at the fixed wrist. First establish which shoulder, clavicle and torso influences can meet the wider edge bounds while keeping the torso and grip intact. Retain the current hand, equipment frame and original character. The architecture note records this decision. [Hand interaction architecture](../../architecture/HAND-INTERACTION.md#decision-after-the-bounded-welded-reference)

The compressed witnesses are 19–22 welded edges from the crease. Stretched witnesses are 26–40 edges away. Edge 24749/65336 measures 11.021953 mm at bind and 49.341163 mm at the checkpoint. To meet 2× bind length, the sum of its endpoint travels must reach at least 27.297257 mm. Even sharing that travel equally requires one endpoint to move at least 13.648628 mm. The endpoints sit at rings 33 and 32, with spine, breast, clavicle and shoulder influences. This support leaves both fixed. A second crease-only family could not change that necessary condition. Work stopped after one family.

A pose-conditioned POSITION/NORMAL morph remains portable if a qualified raw shape is eventually obtained. A new shoulder/elbow rig or skin transition can act on the failing edges that a crease morph cannot reach, but needs bind, surface, grip, importer and multi-pose requalification. The experiment supplies a representation decision for this held fixture. A replacement rig, reusable corrective library, derivative GLB and articulated interval remain unverified.

## Reproduction and preservation

Use unused run names from the repository root. The locally available toolchain was Python 3.13.7, NumPy 2.3.5, SciPy 1.17.0, Blender 4.5.11 LTS, Chromium 145.0.7632.6, Three.js 0.170.0 and Khronos validator 2.0.0-dev.3.10. For this sealed input the solver exits **2** after writing the rejected raw measurements. The downstream consumer commands operate on the rebuilt joint checkpoint. Raw posed positions have no exported consumer parity claim.

~~~powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:PLAYWRIGHT_BROWSERS_PATH='C:/Users/Cornw/AppData/Local/ms-playwright'
$checkpoint='elbow-held-checkpoint-fresh'
$trial='elbow-held-reference-fresh'
$folder="outputs/hand-capabilities/$trial"
python reference-library/tools/lookup.py --variation dumbbell-wrist-curl
python studio/hand_elbow_held_diagnose.py --run $checkpoint
if ($LASTEXITCODE -ne 0) { throw 'Checkpoint reproduction failed' }
python studio/hand_elbow_held_reference.py --run $trial
if ($LASTEXITCODE -ne 2) { throw 'The sealed blocked decision did not reproduce' }
python studio/hand_elbow_held_compare.py "$folder/raw-world-m.npy" --output $folder
node studio/validate_gltf.mjs "outputs/hand-capabilities/$checkpoint/joint.glb"
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background -t 2 --python-exit-code 1 --python studio/hand_grip_motion_native.py -- $checkpoint
node studio/hand_grip_motion_capture.mjs $checkpoint
python -m unittest discover -s tests -v
python studio/hand_elbow_held_audit.py check --start-sha256 b995cc5f110e1eb95c7045455bf64c9d7a6019f24e089448f43393c320e35b1d
~~~

| Verification | Result |
| --- | --- |
| Repository tests | 332 PASS. Three new regressions cover a simultaneous entering, clearing and persisting collision, independent raw gates, and reachability of the exact wider witnesses. [Test log](../../../work/elbow-held-reference-final-tests.log) |
| Rebuilt joint GLB | glTF PASS, zero errors and five inherited warnings. [Validator report](../../../outputs/hand-capabilities/elbow-held-checkpoint-reviewed/joint.glb.gltf.json) |
| Blender / Chromium body correspondence | PASS, 1.239666 / 0.277318 µm maximum across 70,959 vertices at the held frame. Historical limit 10 µm. [Blender](../../../outputs/hand-capabilities/elbow-held-checkpoint-reviewed/blender-parity.json) · [Chromium](../../../outputs/hand-capabilities/elbow-held-checkpoint-reviewed/capture/browser.json) |
| Raw comparison repeat | The [independent repeat](../../../outputs/hand-capabilities/elbow-held-reference-repeat/reference.json) returned exit 2 and matched the entire raw array and gate report byte-for-byte. All six comparison PNGs also matched on re-render. |
| Protected-file audit | PASS across 25,010 unique files, including the 24,612 inherited files and all 22 packet-start working-tree paths. Zero missing or changed files. [Seal](../../../work/elbow-held-audit-packet2-seal.json) |

The checkout's Git metadata was read-only. The [local commit bundle](../../../work/elbow-held-reference-packet2.bundle) carries the packet-2 source, tests, architecture, handoff and the FMS-11 work-board row against the packet-start parent. The pre-existing working copy of WORK.md and packet 1 files were protected by the hash audit. Generated evidence lives in the ignored output and work directories.
