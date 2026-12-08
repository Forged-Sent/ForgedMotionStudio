# Cycle 3 · Exported shoulder and elbow support

**Held Gate A is BLOCKED.** A new bind-neutral MPFB skin removes all measured crease crossings and collapsed faces, brings all 7,536 wider edges within bounds, and preserves the six-region grip. Fourteen axillary hinges exceed the 10° added-fold limit. The separate Heatsy coordinate-frame derivative passes strict native parity, including an additional whole-mesh check. Anatomical deformation remains PARTIAL. Incoming HEAD was `d62cb5dee036928d6303c129a15adce608f5e05f` on `codex/astra-continuous-20261208-014109`. [MPFB geometry](../../../outputs/hand-capabilities/astra3-arm-proof/geometry.json) · [Heatsy consumer comparison](../../../outputs/heatsy-thigh-basis/dense/consumer-comparison.json)

## MPFB migration result

The starting point was the [sealed joint checkpoint](../../../outputs/hand-capabilities/elbow-held-checkpoint-reviewed/joint.glb), SHA-256 `10635f98a96f8ed0c3106006a0f3206ab0efc0d4739a8993b1343a027b582c92`. The [previous study](STUDIO-NEXT-UPPER-LIMB.md) supplied face and edge witnesses. The six-frame StrengthLog preview shows a seated supported underhand dumbbell from one angle. Finger contacts, a second view and a measured axillary surface are missing. The CrossFit grip entry supplies a pull-up orientation definition. The static hold uses the sealed fixture's contacts and does not reproduce the demonstrated exercise. The source preview stays in the private cache. [Variation packet](../../../reference-library/exercises/wrist-curl/dumbbell-wrist-curl.md)

The [lattice](../../../studio/hand_arm_lattice.py) embeds 2,904 welded rest points (3,650 exported vertices) in tetrahedra on a 45.118 mm grid. Each vertex uses up to four shared joints. The 290 additional joints attach to the left clavicle or proximal elbow frame. Rotations follow the local original skin operators. Joint translations integrate those rotations over connected surface edges, subject to the fixed collar. A second fit adjusts only the shared joint centres against the added-fold and strain guards. The exported primitive retains its original positions, indices, UVs, normals and four grip morphs. Existing inverse binds and the original binary prefix are preserved. The hold has zero animation channels. [Support mapping](../../../outputs/hand-capabilities/astra3-arm-proof/support-map.npz) · [Exporter and gates](../../../studio/hand_arm_lattice_build.py)

| Decoded static measurement | Joint checkpoint | Prior rejected reference | Lattice, strain only | Lattice, with fold constraint |
| --- | ---: | ---: | ---: | ---: |
| Proper crossings / above 0.1 mm | 33 / 32 | 23 / 21 | 0 / 0 | **0 / 0** |
| Incident faces below 0.1× bind area | 0 | 1 | 0 | **0** |
| Wider edges below 0.5× / above 2× | 27 / 49 | 0 / 1 | 0 / 0 | **0 / 0** |
| Wider edge range | 0.289–4.477× | 0.631–2.004× | 0.631–1.833× | **0.510–1.833×** |
| Worst added fold relative to joint checkpoint | baseline | 61.17° | 29.99° | **17.75°** |

The [final readback](../../../outputs/hand-capabilities/astra3-arm-proof/geometry.json) rebuilt 55,198 candidate pairs across the historical regions and all incident faces. Two independent proper-intersection tests agreed. The smallest separation among the checkpoint's 33 crossed pairs was 3.018 mm. The previously introduced 80737/80745 pair cleared 3.020 mm. Face 75521 recovered to 0.687× bind area. Edge 24749/65336 measured 1.315× bind length. Elbow edges spanned 0.585–1.172× and forearm edges 0.655–1.542×. The broader incident-face check included 6,008 triangles and 9,973 eligible edges.

All 9,083 distal-influenced vertices and all six contact patch face lists matched the checkpoint exactly. The palm, thumb, index, middle, ring and little patches retained 99, 7, 4, 5, 11 and 11 faces. Shaft and two head clearances measured 0.073841, 0.500149 and 1.018967 mm, with zero hand or equipment crossings and zero penetration. The inherited wrist-to-equipment attachment had a 0.0128 µm translation error. The maximum weld gap was zero.

The neutral control resets the source joint hierarchy to its inverse-bind frames, disables the four grip morphs, and carries the equipment through the same wrist offset. The lattice differs from that source control by at most 0.232 µm across 70,959 vertices. The lattice bind GLB is `aec148d97f94c650697fe622e13d84d34a3ad26497c4ab9d428a385394f56b18`. The held GLB is `60fa50f710fbd94c556bba26a400c6c84fa9bfec2de9d541dee3ccfe09decc3a`. Two independent builds produced those same file hashes. The original-bind, lattice-bind and held GLBs each had zero validator errors and five warnings. [Held GLB](../../../outputs/hand-capabilities/astra3-arm-proof/held.glb) · [Validator](../../../outputs/hand-capabilities/astra3-arm-bend/held.glb.gltf.json)

Blender's symmetric whole-surface distance was at most 0.956 µm at bind and 1.257 µm held. Chromium's indexed vertex errors were 0.287 and 0.278 µm respectively. Both checked all 453 joint origins and equipment geometry. Native joint rotations and native normals were outside that measurement. [Blender](../../../outputs/hand-capabilities/astra3-arm-bend/blender-parity.json) · [Chromium and captures](../../../outputs/hand-capabilities/astra3-arm-bend/capture/browser.json)

**Migration decision.** Of 9,112 inspected hinges, the strain-only lattice exceeded the fold limit at 79. The final lattice exceeded it at 14, all on fully movable faces near the axilla. Faces 62734/62733 went from 1.035° to 18.785°. The bounded solver reached its 450-iteration cap. These measurements reject the exported hold and leave the representational limit open. The 320 px view shows a larger underarm opening, and the 960 px close-up shows the inner-elbow notch has nearly vanished. This is a smoother silhouette with an unreviewed shoulder shape. Keep the accepted articulated interval empty. A reviewed axillary shape and independently movable chest-side and arm-side supports are the next arm trial. [320 px shoulder and grip](../../../outputs/hand-capabilities/astra3-arm-bend/comparison/compare-context-320.png) · [960 px crease](../../../outputs/hand-capabilities/astra3-arm-bend/comparison/compare-crease-960.png) · [Actual GLB in Chromium](../../../outputs/hand-capabilities/astra3-arm-bend/capture/control-0ms-context-960.png)

## Heatsy native parity

The [35 mm repair](../../HEATSY_DEFORMATION_REPAIR.md) and its weights were the control. The [isolated derivative](../../../studio/heatsy_thigh_basis.py) rotates both thigh coordinate systems a quarter turn around local X. It compensates the two inverse binds, thigh and child transforms, nonuniform scale axes and four rotation tracks. The original mesh, named skin influences, anatomical attributes, key times and source binaries are retained. At 181 samples across the three-second squat, the largest parent/derivative difference across all 79,674 vertices was 0.107 µm per position component, with a maximum normal component difference of 1.51e-7. Three builds reproduced GLB SHA-256 `80c5e7fe05594e542033c906b8cf0bde8fa1a057e31668245b6539d289845893`. [GLB](../../../outputs/heatsy-thigh-basis/dense/heatsy-squat.glb) · [Equivalence and changed accessors](../../../outputs/heatsy-thigh-basis/dense/equivalence.json) · [Provenance](../../../outputs/heatsy-thigh-basis/dense/provenance.json)

| Native position error, same eight phases | 35 mm parent | Two-thigh derivative | Limit |
| --- | ---: | ---: | ---: |
| Original 1,107-vertex sample, worst component | 10.0187 µm | **0.5630 µm** | <10 µm |
| Whole mesh, worst component | 10.1563 µm | **0.6732 µm** | <10 µm |
| Vertices over limit at bottom | 49 | **0** | 0 |

The dense check first qualified direct native vertex order using rest positions, named weights, part IDs, tendon values and fiber vectors. All eight derivative phases passed. The parent reached its maximum at vertex 41262, part 132, at bottom. The derivative's maximum occurred at phase 0.337. The three-way sample maxima were 0.1941 µm for Chromium against raw and 0.5632 µm for Blender against Chromium. glTF validation found zero errors and one inherited warning. [Parent full surface](../../../outputs/heatsy-thigh-basis/dense/parent-control/native-whole-surface.json) · [Derivative full surface](../../../outputs/heatsy-thigh-basis/dense/native-whole-surface.json) · [Existing viewer at bottom](../../../outputs/heatsy-thigh-basis/dense/poses/bottom-three.png)

The parent-relative thigh Y component changed from −0.99487 to −0.09840. The maximum intended/native rest-matrix discrepancy for the left thigh fell from 2.45e-5 to 3.86e-7. The right fell from 2.46e-5 to 3.13e-7. This establishes sensitivity to the chosen joint basis in the pinned importer. The specific Blender internal arithmetic operation remains unverified. The original repair retains its expected PARTIAL exit 2. The new precision control reproduces the parent's deformed surfaces and has no movement, anatomy or public-use approval. The derivative carries the Heatsy / DDDEV LTD, Z-Anatomy and BodyParts3D notices and CC BY-SA 4.0. [Native matrices](../../../outputs/heatsy-thigh-basis/dense/native-rest.json) · [Control matrices](../../../outputs/heatsy-thigh-basis/dense/parent-control/native-rest.json) · [Notices](../../../outputs/heatsy-thigh-basis/dense/NOTICE.md)

## Reproduce and continue

From the checkout root, choose fresh run names. The MPFB build returns 2 after recording the rejected held geometry. The Heatsy verifier returns 0 when the independent consumer gates pass. It uses a temporary local copy of the existing viewer to load the identified derivative. Tools were Python 3.13.7, NumPy 2.3.5, SciPy 1.17.0, Blender 4.5.11 LTS build `4db51e9d1e1e`, glTF importer 4.5.51, validator 2.0.0-dev.3.10, Three.js 0.170.0 and Chromium 145.0.7632.6. The MPFB inputs trace to OpenGym3D `ea3a601`, MPFB 2.0.16 tooling `f47e9a1`, and the CC0 core character assets. [MPFB attribution](../../../outputs/hand-capabilities/astra3-arm-bend/ATTRIBUTION.md)

~~~powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:PLAYWRIGHT_BROWSERS_PATH='C:/Users/Cornw/AppData/Local/ms-playwright'
python reference-library/tools/lookup.py --variation dumbbell-wrist-curl
$armRun='arm-lattice-local'
python studio/hand_arm_lattice_build.py --run $armRun
if ($LASTEXITCODE -ne 2) { throw 'Expected the recorded blocked hold' }
$armDir="outputs/hand-capabilities/$armRun"
foreach ($file in 'source-bind','bind','held') { node studio/validate_gltf.mjs "$armDir/$file.glb" }
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background --factory-startup -t 2 --python-exit-code 1 --python studio/hand_grip_motion_native.py -- $armRun
node studio/hand_grip_motion_capture.mjs $armRun
python studio/hand_elbow_held_compare.py "$armDir/held-world-m.npy" --output "$armDir/comparison"
python studio/heatsy_thigh_basis.py --run local
python studio/heatsy_thigh_verify.py --run local
python -m unittest discover -s tests -v
node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs
node studio/squat_build_smoke.mjs --expect-warm
~~~

The strain-only ablation uses `--strain-only` and a separate fresh name. The original ablation had one additional zero-weight joint-slot warning. The final writer clears that unused index. [Ablation geometry](../../../outputs/hand-capabilities/astra3-arm-lattice/geometry.json)

The top-level MPFB `geometry_pass=false` includes the fold guard. The nested historical `geometry.full_pass=true` records the inherited grip, contact and strain checks. The native Heatsy verifier also refused a second write to the confirmed derivative directory. The byte hash of its original Blender report stayed identical. [Native overwrite guard](../../../work/astra3-native-overwrite-guard.log)

The Python suite passed 342 tests and the JavaScript suite passed 10. The Studio smoke retrieved the 3 s and 4 s air squats, checked six real downloads, exercised a mismatched receipt and reopened the downloaded 4 s review package. The live local entry uses port 8000. [Smoke report](../../../work/squat-build-smoke/run-9NJFDp/report.json) · [Final Python log](../../../work/astra3-final-python-tests.log) · [JavaScript log](../../../work/astra3-node-tests.log)

The next independent deformation task can use the verified Heatsy basis as a control for one identified attachment, with isolated joint motion, regional strain and collision measurements. The prior attachment study identifies a compressed sartorius edge, 62895/63075, suitable for a focused comparison. [Attachment witnesses](../../HEATSY_ATTACHMENT_REVIEW.md)
