# Open-source hand articulation and grasp investigation

**2026-11-24 — Research and reversible prototype completed; reusable natural-hand
capability PARTIAL. No candidate accepted into production. Bilateral BLOCKED.**

Local branch `codex/hand-interaction-research` starts at `c2742b0` and preserves
the in-progress [hand-cycle diagnostic](MPFB_HAND_CYCLE_REVIEW.md). The repository
has advanced beyond `8f95d39`: [contact alignment](MPFB_CONTACT_ALIGNMENT_REVIEW.md)
rejected five equipment/arm alternatives, and larger bare-hand closure now
exposes a deformation failure before contact. The older combined support still
has finger/shaft gaps of 40–59 mm, but is no longer our only evidence.

**Recommendation: B + E — evaluate selected Handhold components through an
offline adapter, with FMS acceptance independent of its scores.** Use MyoSim
as a constraint reference after axis calibration. Keep LibHand as a separate
comparison model. Do not replace MPFB, introduce runtime ML/muscle simulation,
or resume bilateral fitting on the evidence available. The proposed
[hand interaction boundary and taxonomy](architecture/HAND-INTERACTION.md)
separate grasp shape, forearm orientation, equipment placement and approval.

## Executed comparison

[Interactive comparison](http://127.0.0.1:8765/studio/hand-research.html) ·
[MPFB before/after](http://127.0.0.1:8765/outputs/hand-capabilities/handhold-mpfb-final/review.html) ·
[looping 320-pixel previews](http://127.0.0.1:8765/outputs/hand-capabilities/hand-cycle/review.html).

Handhold revision `270b74ee4d5c64f8e7d7ac19aea760115d3aba59` was cloned into ignored
`work/hand-research/`. Dependencies were installed there with lifecycle scripts
disabled. No upstream installer, model-training code or downloaded pickle was
executed. The project dependencies and runtime remain unchanged. The adapter
requires the pinned revision and rejects tracked upstream modifications.

The unmodified solver generated distinct endpoint angles for cylinders of
25/28/32/40/50 mm, a 160 mm sphere, and the unchanged catalog dumbbell shaft,
dumbbell head, barbell, kettlebell handle and one horn. Targets are explicit
geometry-only experiment inputs, not new exercise variations. All eleven
procedural-control solutions receive an upstream stable **sphere-proxy** score;
11–15 segments touch. Solves took 4.11–7.89 s with concurrent local work, not a
controlled benchmark. Proxy penetration reports zero. Exact procedural skin,
anatomical quality, specified contact-component coverage and trajectories are
**NOT VERIFIED**. The dumbbell-shaft control reports no palm contact despite its
stable score, demonstrating why that score cannot certify our grip.

The same source detects two five-finger MPFB hands and maps the left phalanges
to existing bones. It incorrectly chooses `metacarpal1.L` as its hand attachment
instead of `wrist.L`; our test never uses that attachment. With wrist/equipment
fixed and thumb articulation disabled, a fresh endpoint takes about 0.31 s.
Only twelve finger rotations are transferred, using the open source's palm-ray
pose. Source meshes, weights, binds, validated thumb channels and equipment are
unchanged. Reverting palm rays from the combined baseline can move mixed-weight
web skin; fixed thumb does not mean every mixed vertex is fixed.

| Actual shaft-triangle gap | Preserved combined support | Handhold endpoint |
| --- | ---: | ---: |
| Palm | 2.035 mm | 2.035 mm |
| Thumb | 0.518 mm | 0.518 mm |
| Index | 59.100 mm | 6.712 mm |
| Middle | 54.826 mm | 1.511 mm |
| Ring | 49.851 mm | 1.947 mm |
| Pinky | 40.342 mm | 13.184 mm |

The endpoint is **rejected**. Finger closure visibly improves reach, but index
and pinky still float. Whole-hand minimum edge ratio is 0.071716; 266 edges are
below half length and 20 triangles below one-tenth area. There are no screened
body/equipment proper crossings or measured vertex penetrations, which does not
repair the deformation. The upstream fixed-wrist score itself says unstable.

FMS now explicitly rejects a proposed full shaft grasp unless every required
region is within the existing <5 mm limit. Missing/nonfinite/negative gaps also
fail. This supplements, rather than rewrites, the older palm-only support gate:
an inherited scoped technical PASS is never relabeled a complete grasp. These
are majority-weight digit regions, not validated fingertip-pad segmentation.

## Cause classification

| Hypothesis | Evidence and conclusion |
| --- | --- |
| Missing finger degrees of freedom | Existing MCP/PIP/DIP chains move; Handhold maps them. Missing DOFs are not established as the cause |
| Global coordinates/export | Independent FK/LBS and native/browser correspondence pass. This rules out the measured representation error, not anatomical axis miscalibration |
| Grasp placement/algorithm | Old fingers floated; object-aware closure substantially reduces gaps. Wrist position and fixed thumb still limit complete contact |
| Anatomical constraints | Current geometric axes and larger closure targets are inferred. Physiological limits and opposition are not calibrated for this MPFB hand |
| Skinning/joint placement/topology | Larger closure collapses weighted finger-transition edges in both the existing cycle and Handhold endpoint. The middle PIP influence diagnosis gives exact witnesses; no controlled mesh/weight intervention has separated the causes |
| Hand proportions | No controlled size/proportion comparison; not proven defective |
| Heatsy anatomy | Separate unresolved deformation/parity milestone, unchanged by these MPFB experiments |

## Candidate evidence and licensing

Read the separate [rights and dependency ledger](HAND_INTERACTION_LICENSES.md)
before integration. **E** = executed here, **S** = source inspected, **D** =
documentation/paper claim, **I** = inference, **U** = unsupported in inspected
implementation or unverified as explicitly stated. Pinned revisions and license
hashes are in [source lock](research/hand-interaction-sources.json).

| Candidate | Verified or claimed capability | Compatibility and decision |
| --- | --- | --- |
| [Handhold](https://github.com/Ozbrett/handhold) | E: rig detection, own-bone mapping, object-specific closure, headless execution and eleven geometry tests. S: per-joint closure, friction LP, two-hand pairing, attachment spans, pose/engine export. D: Unity/Blender engine verification | Best immediate algorithm candidate; early 0.1.0 project. Our MPFB export/parity works, appearance fails. Precision pinch U; full transition safety U. Its Blender bridge itself was not executed |
| [MyoSuite / MyoSim](https://github.com/MyoHub/myo_sim) | S: joint axes/ranges, muscle/tendon paths, joint-coupling machinery and posing configuration. E: parsed 38 ranged arm joints and 11 equalities. D: MyoHand 23 DOF, 39 muscles, manipulation tasks | Useful offline constraints/state reference, not a natural skin-deformation replacement. No MuJoCo policy executed or MPFB retarget accepted |
| [LibHand](https://github.com/libhand/libhand) | E: original Blender file loads in 4.5.11; 22 bones, 35,150 vertices, 70,256 polygons, no bundled action in that file. S: bend/side/twist pose interface and bone map | Separate reference model; old OGRE/OpenCV/Boost stack adds little to FMS. Original fist/relaxed screenshots inspected, but no full motion/retarget validation. No object-aware solver |
| [GraspXL](https://github.com/zdchan/GraspXL) | S: RaiSim/MANO runner, policy setup and anatomy-loss imports. D: objective-driven approach/grasp motion across many objects; dataset sequence schema distinguishes MANO means and wrist conventions | Research-only here: project/data NC restriction, RaiSim activation and MANO rights. No trained model executed |
| [GrabNet](https://github.com/otaheri/GrabNet) | S: coarse latent pose sampling and refinement using object-to-hand distances. D: diverse grasps for unseen geometry | Static MANO poses, not a complete interaction lifecycle. NC license blocks product use; no inference executed |
| [ContactPose](https://github.com/facebookresearch/ContactPose) | S: loader, intent separation, contact/object pose data and licensing split. D: measured thermal contact paired with hand pose/RGB-D | Valuable future contact-region reference, not a solver. Per-object mesh rights and MANO derivatives need review; sample data was not downloaded |
| [HOGraspNet](https://github.com/kaist-uvr-lab/HOGraspNet) | S: download/data layout and research-only terms. D: grasp classes, continuous capture, sparse annotated frames and MANO/HALO fits | Taxonomy/reference research only; not a deployable solver or commercial dataset |
| [Human Universal Grasping](https://github.com/KevinyWu/hug) | Official [project](https://grasping.io/) and [paper](https://arxiv.org/abs/2606.17054) located. S: RGB-D inference path and MANO conversion; D: diverse grasps, 1M-HUGs and robot retargeting | MIT code/weight card and CC BY data card do not remove MANO restrictions. No MPFB adapter, accepted motion or local inference |

MyoSim's thumb CMC has two oblique hinge axes, with separate MCP/IP flexion;
pronation/supination is separate from wrist flexion/deviation. The inspected
arm equality list couples shoulder variables, not a universal DIP/PIP ratio.
Shared musculotendon paths are not interchangeable with a hard finger coupling.
Source-frame ranges must not be copied into MPFB Euler channels. Exporting
joint states is feasible in principle, but coordinate calibration, pose fitting
and skin validation remain necessary. No full musculoskeletal runtime is needed
to test that idea. See [model definitions](https://github.com/MyoHub/myo_sim/tree/5cd36ee4d823bced6cbd7c02424458ed0fefb2b2/myo_sim/models/arm/assets)
and the local `myo-constraints.json` extraction.

Other alternatives were screened rather than installed:

- [ContactOpt](https://github.com/facebookresearch/ContactOpt): MIT contact-loss
  optimization code, but `optimize_pose.py` instantiates MANO. Useful contact
  objective research; restricted model dependency blocks a drop-in product path.
- [Contact-rich kinematic retargeting](https://github.com/lakshmipathyarjun6/kinematic-motion-retargeting):
  Clear BSD source, contact-area transfer and motion editing; Maya/C++20 plugins
  and separately downloaded hand/motion assets. A port is substantial; paper
  results are not proof of MPFB compatibility.
- [dex-retargeting](https://github.com/dexsuite/dex-retargeting): MIT robot-hand
  optimizers; useful retargeting patterns, not a human skin or autonomous grasp
  solution. Robot meshes/dependencies retain separate licenses.
- [Ultraleap Physical Hands](https://docs.ultraleap.com/xr-and-tabletop/xr/unity/plugin/features/physical-hands.html):
  Unity physics and tracked-hand interaction, Apache plugin source; tracking
  service/hardware and Unity make it a capture/reference option, not our offline
  Blender/Three.js solution. No Unity execution here.
- [Rigify finger rigs](https://github.com/blender/blender-addons/blob/main/rigify/rigs/limbs/super_finger.py):
  GPL finger controls/IK, not object-aware contact synthesis or automatic skin
  correction. Inspected archived source; current bundled replacement not tested.
- [GraspIt!](https://graspit-simulator.github.io/): mature robotic grasp planning,
  GPL code and Qt/Coin dependency constraints; no demonstrated MPFB skin path.
  [WebXR hand assets](https://github.com/immersive-web/webxr-input-profiles) are
  another MIT independent rig reference, not an object-aware solver. Handhold's
  installed asset package license was inspected and its real-hand tests ran.

## Weighted assessment

Weights follow the request: realism 25, compatibility 20, object awareness 15,
licensing 15, configurations 10, animation 5, efficiency 5, maintainability 5.
Scores are preliminary **engineering suitability judgments**, 0–5, not measured
quality benchmarks. `?` contributes an interval of 0–5; the resulting total is
an uncertainty range, not a ranking. D/S/I scores cannot replace execution.
Licensing remains an independent veto irrespective of total.

| Candidate | Realism 25 | Compat. 20 | Object 15 | Rights 15 | Types 10 | Motion 5 | Speed 5 | Maturity 5 | /100 | Integration gate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Handhold | 1 E | 3 E | 4 E | 5 S | 2 S | 2 S | 4 E | 2 E | 56 | Core permissive; MPFB quality FAIL |
| MyoSuite/MyoSim | ? | 1 I | 3 D | 3 S | 3 D | 4 D | 1 I | 4 S | 37–62 | Asset provenance/retarget pending |
| LibHand | 3 D | 2 E | 0 S | 4 S | 3 S | 1 S | ? | 2 S | 44–49 | Permissive with attribution; quality unverified |
| GraspXL | ? | 1 I | 4 D | 0 S | 3 D | 5 D | 1 I | 2 S | 30–55 | BLOCKED: NC + separate dependencies |
| GrabNet | ? | 1 I | 4 S | 0 S | 3 S | 1 S | 2 I | 2 S | 27–52 | BLOCKED: NC + MANO |
| ContactPose | 3 D | 1 I | 0 S | 3 S | 4 D | 1 S | ? | 3 S | 40–45 | Data/reference only; object rights pending |
| HOGraspNet | 3 D | 1 I | 0 S | 0 S | 5 D | 3 D | ? | 2 S | 34–39 | BLOCKED: research-only data |
| HUG | ? | 1 I | 4 D | 0 S | 4 D | 1 S | 2 I | 1 S | 28–53 | BLOCKED: MANO-dependent workflow |

## Experiment coverage and stopping gates

| Requested experiment | Actual result |
| --- | --- |
| A: natural articulation | Existing neutral/wrist/thumb/isolated-finger/cup evidence retained; new modest loop passes. Full fist fails. Hook, precision pinch and full thumb-wrap motion not verified |
| B: 25–50 mm cylinders | Five object-specific procedural endpoints executed. Approach, independent time-of-contact, hold stability and release are not validated |
| C: equipment geometries | Existing dumbbell shaft/head, barbell, kettlebell handle/one horn plus sphere tested on control. Weight plate and cable attachment not tested. Sphere is not an approved medicine-ball technique |
| D: MPFB integration | Reversible own-bone endpoint exported; same equipment/cameras, exact contact metrics, native/browser parity. Deformation and full contact FAIL |
| E: bilateral | BLOCKED by one-hand acceptance and human gates; no bilateral optimization executed |

The viewer exposes implemented comparisons, orbit/zoom, matched close/context
views, synchronized bare-hand time/30 fps stepping, 0.25/0.5/1× playback, object
selection and procedural skeleton/contact/collision spheres. Its open/solved
selector is explicitly an endpoint inspection, not a closure trajectory. There
is no misleading universal grip slider or unsupported wrist/right-hand control.
Back-of-hand views and full-character orbit remain available in the MPFB viewer.

## Validation, preservation and reproduction

- **208 FMS tests PASS in 64.288 s**, including frozen-channel, stale-source,
  invalid quaternion/path and floating-finger rejection regressions.
- **95/95 Handhold tests PASS** with two workers and 60-second test/hook limits,
  about 306 s total. Initial unbounded parallel run completed 73 tests but timed
  out two setup hooks; it is preserved and not called a pass. No assertion or
  geometric tolerance was weakened.
- New endpoint glTF: zero errors, inherited non-root warning. Native Blender
  maximum joint error 1.089 µm; symmetric nearest body-vertex error 1.259 µm;
  equipment vertex error 0.119 µm. All below the unchanged 10 µm correspondence
  threshold. The bare-cycle native script correctly refused equipment; the
  existing equipment-aware native checker was then used.
- Final endpoint browser capture PASS: missing/stale review checks, matched
  renders, orbit and resource cleanup. Three loads/three disposals; tracked
  assets/mixers/geometries/textures/programs return to zero. New comparison
  capture PASS includes frame stepping/play/pause, overlays, geometry changes
  and discarding a late object load. One reusable control renderer is retained
  until page exit. These are lifecycle checks, not FPS/mobile benchmarks.
- **5,077 protected files**, including all original **1,139**, remain unchanged.
  The six pre-existing user edits are excluded from task commits. Heatsy,
  equipment catalogs and previous accepted/scoped outputs are preserved.
- Current GLB `outputs/hand-capabilities/handhold-mpfb-final/handhold.glb`:
  `c46a52ba013a8b206c97a5fee9d73d5881a4d3d4a1cdc03dfe4a5d751e872902`.
  Earlier/final build bytes match. Reports and screenshots live beside it;
  solver/control evidence is in `outputs/hand-research/handhold-03/`.

Use fresh names; builders/capturers refuse existing output directories. From
the repository root, start `python -m http.server 8765 --bind 127.0.0.1` for the
comparison links. Clone the pinned Handhold source into the documented ignored
path, review its lockfile, then install with `npm ci --ignore-scripts --no-audit
--no-fund` inside that checkout. The source lock records the exact commit.

```powershell
node studio/handhold_probe.mjs handhold-new
Copy-Item work/hand-research/handhold/LICENSE outputs/hand-research/handhold-new/HANDHOLD-MIT.txt
python studio/hand_research_build.py --probe handhold-new --run handhold-mpfb-new
node studio/validate_gltf.mjs outputs/hand-capabilities/handhold-mpfb-new/handhold.glb
& work/toolchain/blender-4.5.11-windows-x64/blender.exe --background --factory-startup -P studio/hand_contact_blender.py -- handhold-mpfb-new
$env:PLAYWRIGHT_BROWSERS_PATH='C:/Users/Cornw/AppData/Local/ms-playwright'
node studio/hand_capabilities_capture.mjs --run handhold-mpfb-new
# Inspect the captures and record a separate hash-bound visual review.
# Then recapture with --capture-label reviewed to verify that review in the UI.
python studio/hand_capabilities_review.py --run handhold-mpfb-new
node studio/hand_research_capture.mjs viewer-new
python -m unittest discover -s tests -v
```

The new comparison page deliberately points at the reviewed local evidence,
not an arbitrary fresh run. Update those explicit fixture paths only after a
new review. No outputs, external source/models or dependencies are committed.
Existing subagents completed bounded hand-cycle work but hit their usage limit
before this research; the coordinator performed the new investigation directly.
No lower-cost reliability margin, savings or independent human approval is
claimed. New integration work has no independent second-agent review; native,
browser and regression evidence do not replace that review. No push, merge or
publication occurred.

## Next milestone

First isolate the middle-PIP deformation on a **new derivative**, comparing
axis/pivot calibration and LBS weight-transition behavior independently, with
the protected rig untouched. A mesh/weight change requires a separately scoped
decision under the current preservation constraint. LibHand can supply a
comparison, not an automatic replacement. Once a natural one-hand open/close
cycle passes, calibrate wrist ownership and named pad contacts in the Handhold
adapter; then validate contact-dependent approach/closure/release across the
five cylinder sizes. Bilateral and exercise promotion stay behind those gates.
