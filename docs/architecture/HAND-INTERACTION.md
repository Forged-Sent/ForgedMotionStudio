# Hand interaction: offline experiment boundary

**2026-11-24 — Proposed direction with a small implemented research adapter.**
No general Hand Interaction Engine or approved grasp library exists yet.
[Research](../HAND_INTERACTION_RESEARCH.md) and
[rights](../HAND_INTERACTION_LICENSES.md) govern this proposal.

## Implemented seam

`handhold_probe.mjs` pins reviewed external source in ignored research work.
`handhold_probe.ts` supplies existing geometry, detects the rig and records
twelve non-thumb finger rotations with fixed wrist, thumb and equipment.
`hand_research_build.py` checks hashes/allowlists/unit quaternions and appends
pose channels to the unchanged original GLB payload. It runs existing geometry
gates and adds full-grasp region coverage. Blender/browser checks use the export,
not the upstream solver score. The endpoint is explicitly rejected.

The procedural comparison demonstrates object-dependent endpoints, not accepted
human skin or contact-preserving motion. `hand-research.html` reuses the MPFB
viewer and loads control geometry lazily. It supports synchronized cycle review
and endpoint overlays; unsupported controls are disclosed.

The [unloaded MPFB preset](../../studio/hand_relaxed.py) bakes the validated local wrist rest into selected skeletal clips. Its optional relaxed fingers use mirrored axes from each hand's own bind geometry. It preserves the translated wrist path, the skin and the supporting body tracks. The four-second [air-squat comparison](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-CYCLE-001.md) holds the wrist basis fixed in both exports and records the remaining proximal forearm strain failure. This path produces a versioned local review candidate with pending appearance and movement review.

## Static dumbbell tool targets

The offline [MPFB grip adapter](../../studio/hand_grip_adapter.py) calibrates the
named anatomical wrist, palm, elbow, forearm and finger chains from the bound
rig. A request supplies the desired rigid world frame of the dumbbell. The
adapter uses the registered wrist-to-equipment seat to calculate the required
wrist frame and solves the arm on its calibrated forearm axis. The local wrist
and joint lengths stay fixed. Export rechecks the full tool target on the
actual seed and requires the exact base skin of the held corrective.

The frozen digit rotations and sparse position/normal field belong to the
same held reference. The right field serves neutral and supinated tool targets.
The left field has its own calibrated skin and is exercised at a held carry
station. `RELAXED_OPEN` continues through the existing unloaded wrist study.
`HIGH_BAR_SUPPORT`, finger approach and release, and independently varying
digit angles require separate evidence.

[Finite shaft checks](../../studio/hand_shaft_contact.py) project the three
corners and centroid of each pad triangle onto the nearest exposed equipment
triangles. The original triangle IDs and winding normals give a reproducible
witness. Three distinct welded faces sharing edges are required in each of
six regions, with both heads checked on their actual geometry. The offline
[Handhold wrench check](../../studio/handhold_grip_quality.mjs) uses those
surface witnesses, the pinned MIT implementation and explicit friction and
gap-closure assumptions. Measured grip forces and human approval remain
pending. [Cycle 007 evidence](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-EVENING.md#cycle-007--rigid-dumbbell-tool-targets)

## Proposed components

| Component | Owns | Must not assume |
| --- | --- | --- |
| Rig adapter | Units, handedness, rest frames, bones, calibrated axes/limits, skin references and named pad regions | Detected hierarchy proves correct anatomy or weights |
| Equipment | Existing mesh, dimensions, contact frames, configuration and movable parts | Equipment substitution preserves technique |
| Grasp definition | Shape family, required contacts, thumb role and permitted DOFs | Forearm rotation is a new finger topology |
| Placement request | Wrist/palm frame, forearm orientation, reach and exercise intent | Resizing equipment or relocating hands can hide defects |
| Offline solver adapter | Per-digit object-aware endpoints and later constrained trajectories | Proxy/force scores certify exact skin or anatomy |
| Export/validation | Existing GLB/Blender pipeline, contact/deformation/continuity/parity/provenance | Numerical PASS grants human/movement approval |
| Runtime/guidance | Playback, camera, overlays and reviewed metadata | Baked animation needs runtime physics or ML |

Start at these existing seams, not a new framework. Pose changes do not regenerate
equipment. Machine travel, two-hand coordination and skin correction are separate
future capabilities. MyoSim source-frame limits require calibration before MPFB
use; they must not be copied blindly into Euler channels.

## Grasp vocabulary

The [GRASP taxonomy](https://www.eng.yale.edu/grablab/research_taxonomy.html)
describes 33 stable static one-hand grasps using opposition, virtual fingers,
power/intermediate/precision and thumb position. It supplies vocabulary, not
exercise recipes or bilateral approval. See the
[paper](https://www.eng.yale.edu/grablab/pubs/Feix_THMS2016.pdf). These are proposed
definitions, not implemented presets or instruction:

| Requested family | Hand configuration | Independent placement/context |
| --- | --- | --- |
| Cylindrical power | Enclosing flexion and opposing thumb | Shaft diameter/shape and required pads |
| Pronated | Selected power/hook configuration | Forearm pronation and equipment orientation |
| Supinated | Selected power configuration | Forearm supination and equipment orientation |
| Neutral | Selected power configuration | Forearm/wrist alignment, not a new finger grasp |
| Hook-shaped | Interphalangeal flexion, task-dependent MCP/thumb | Carry/hang target and load direction |
| Olympic hook | Thumb captured beneath selected fingers | Distinct contact ordering; not ordinary hook |
| Spherical | Distributed enclosing fingers/thumb | Sphere radius and palm offset |
| Cupped support | Flexion/spread forms supporting surface | Intended head underside/support surface |
| Open palm support | Extended/relaxed digits, broad support | Nonprehensile contact normal; not forced into stable-grasp taxonomy |
| Precision pinch | Thumb opposed to selected pads | Small target and pad contacts |
| Lateral pinch | Thumb opposed toward index side | Plate thickness/edge and contact side |
| Bilateral horn | Two validated hand configurations | Distinct horn frames and coupled equipment pose |
| Bilateral support | Two validated support configurations | Shared surface, arm clearance and equipment relationship |

Hand size is an adapter measurement; object dimensions are equipment metadata.
Neither authorizes scaling a protected mesh or widening a shaft to mask gaps.

## Lifecycle and acceptance

Future lifecycle: relaxed → approach → wrist/palm alignment → preshape → initial
contact → independent digit closure → thumb opposition → hold → adjustment →
release → relaxed. A normalized closure control may index a validated
object-specific trajectory; it must not blend all digits toward an arbitrary
fist. Digits can stop/slide at different times. Exact skin, self-collision and
anatomical constraints must check intermediate states. Fixed-thumb preservation
here precludes claiming that lifecycle. No approach/release solver exists here.

Acceptance stays layered:

1. Preserved assets, valid transforms and unchanged engineering tolerances.
2. The archived Handhold comparison used a 5 mm nearest-shaft test in all six
   regions. The current transverse MPFB fixture uses the explicit face patches
   described below. Palm-only support retains its narrower meaning.
3. Exact-artifact penetration/crossing, edge/area deformation, joint compliance,
   self-intersection scope and continuity. Static proxy scores do not prove hold
   stability or full anatomical correctness.
4. Native Blender/Three.js correspondence within the existing 10 µm gate.
5. Separate agent visual assessment, named human anatomy and movement approval.

The modest curl passes its scoped checks. Larger closure and the Handhold MPFB
endpoint fail. The user subsequently authorized isolated derivative rig, weight,
topology and skinning changes. The [controlled laboratory](../HAND_DEFORMATION_REVIEW.md)
implements those changes without replacing originals: centred pivot plus wider
weights and DQS passes a middle-PIP cycle, while full-hand transfer fails.

The lab exports pose-dependent corrections as standard glTF morph targets before
LBS. A separate decoder evaluates animated morph weights before existing skin
matrices; native Blender and browser measurements check the actual export.
The 33-target bake is a diagnostic path-specific representation, not a universal
corrective rig or efficient release format. Source weights/rig derivatives,
deformation method, animation bake and acceptance remain separate. Future
Handhold poses require fresh deformation and contact validation, not reuse of a
closed-pose correction weight by assumption. No topology or baseline replacement
was adopted. Bilateral stays blocked; Heatsy remains independent.

## Implemented reusable deformation experiment

The [reusable continuation](../HAND_REUSABLE_REVIEW.md) now replaces per-animation
shape construction with a frozen angle-driven corrective library. This is an
experimental implementation, not acceptance of full-hand articulation.

- **Calibration** owns cross-section pivot estimates, rest/bind compensation and
  derivative weight transitions. The authoring reference permits eight influences;
  the standard runtime skin retains four. Neither alters protected originals.
- **Pose generation** supplies named local joint coordinates. Current construction
  bounds are engineering limits only. Thumb opposition, spread and Handhold pose
  adaptation have not been validated through this new deformation layer.
- **Deformation** maps those coordinates through fixed per-digit and MCP-coupled
  cubic RBF/SVD bases. Position/normal deltas act before LBS. Shape construction
  and held-out evaluation use different poses; changing timing does not refit shapes.
- **Export** samples the frozen driver into standard glTF morph-weight channels.
  Sparse position/normal accessors and paired positive/negative basis targets retain
  native Blender compatibility. Standalone GLBs currently duplicate fixed data;
  a shared multi-clip packaging contract remains future work.
- **Development inspection** evaluates the same frozen RBF at arbitrary angles;
  a separately labeled CPU DQS reference diagnoses approximation and source
  deformation independently. Neither procedural evaluator is embedded in glTF.

Reference approximation, export correspondence, deformation, agent appearance
assessment and human approval are independent gates. Sparse transfer does not
imply sparse resident memory. The full-hand candidate fails even though its
export matches Blender/Three within 10 µm. Preserve that distinction in status UI.
Resolve the exact reference's compression and contour before increasing fitting
complexity; do not use another solver to conceal deformation. Bilateral remains
blocked and equipment geometry/variation ownership is unchanged.

The [exact-reference contour continuation](../HAND_REFERENCE_CONTOURS_REVIEW.md)
adds optional asymmetric proximal/distal transition widths to calibration. Defaults
reproduce the previous reference. A separately selected derivative widens distal
PIP/proximal DIP support, preserving the proximal PIP/palm boundary. The exact
hybrid target clip now passes its sampled deformation/collision gates, while
isolated MCP/web poses and natural contour remain incomplete. Its development
viewer requires hashed reference-weight sidecars: skeleton GLBs alone do not
encode DQS or the corrected surface. No corrective-library refit or production
runtime replacement follows from this result. Live poses cannot inherit a clip's
PASS status; human approval and Handhold/bilateral gates remain separate.

The [MCP/web investigation](../HAND_MCP_WEB_REVIEW.md) isolates pose-axis choice
from deformation: a versioned, left-middle-MCP native-X hypothesis improves the
web while retaining the exact PIP/DIP calibration. It remains an experimental
pose change, pending anatomical trajectory review. No runtime default or frozen
library changes. Static diagnostic exports bake the exact hybrid into one standard
pre-skin morph per pose; they are portable surfaces, not reusable corrections or
validated interpolation. The viewer labels this scope and disables time controls.
Local frame-relative orientation, dihedral and sampled root-separation diagnostics
supplement the existing gates without claiming full inversion/contact coverage.

The [flexion-plane continuation](../HAND_FLEXION_CONTOURS_REVIEW.md) tests a
neutral-geometry middle-MCP plane and fuller coupled closure without changing the
selected PIP/DIP reference, mesh, weights or thumb. Its geometric frame is a proxy,
not an anatomical calibration. A shared skeleton exporter serves both static
diagnostics and a fixed-path animation bake: 65 pre-skin correction samples,
120 Hz standard glTF skeleton/morph tracks and independent decoded validation.
This does not refit the frozen arbitrary-pose library or establish safe arbitrary
joint interpolation. Isolated MCP74 still fails although the coupled cycle passes.
The viewer enables playback only for explicitly animated cases; video-only preview
remains independent of the large morph payload. A narrower transition trial is
retained for comparison but rejected for the selected path. Natural-fist visual
approval, Handhold adaptation and bilateral work remain blocked.

The [finger-specific palm continuation](../HAND_PALM_CLOSURE_REVIEW.md) reuses that
static/cycle builder with fixed reference skin and per-digit MCP endpoints. Its
neutral-geometry pad diagnostics retain sample/face identities, deduplicate seams
and report distributions and opposing normals; they are not anatomical contact
labels. Whole-surface isolation is now explicitly composed with local geometry in
the viewer-bound validation. Four inherited runtime4 influences from left middle
finger to right index cause the further-closure candidate to fail the unchanged
10 µm unaffected-region gate. No weights or corrective masks are changed. Native
parity and a local-cycle PASS cannot override that failure. Additional sampled
collision checks concentrate near closure; continuous contact remains unproven.

The [four-weight isolation derivative](../HAND_CROSS_WEIGHT_REVIEW.md) transfers
each of four stray left-middle weights into the same vertex's dominant right-index
weight. It uses a pinned source, a separate output run and byte-level edits to
`WEIGHTS_0`. Both comparison clips use the repaired skin. Validation measures
motion against the repaired control and records the absolute four-vertex shift
from the old skin separately. Exact preservation of the left surface connects the
derivative to the previous PIP/DIP and contour evidence. The pass applies to the
tested clips. Visual and human review remain open, and the Handhold and bilateral
gates stay in force.

The [pad-seating continuation](../HAND_PAD_SEATING_REVIEW.md) reuses the repair
when building both comparison clips. Small MCP rotation-vector adjustments and
ring metacarpal cupping preserve the PIP/DIP local rotations. The validator
tracks pad distributions and subtracts rigid joint motion from fixed contour
patches to expose intrinsic surface changes. Pose refinement improves seating
but leaves the rounded contours and weak creases open for visual review.

The [isolated contour test](../HAND_KNUCKLE_CREASES_REVIEW.md) adds a sparse
position and normal morph to the pinned pad-seating clip. The source binary
payload and prior morph coefficients are carried through. Pad, palm and
thumb regions and their contact neighborhoods retain the measured geometry.
The additional coefficient follows the existing closure path. This is evidence
for one fixed clip, with human review still open and Handhold and bilateral
work blocked.

The [second contour comparison](../HAND_CONTOUR_REFINEMENT_REVIEW.md) uses the
first passing morph as the control. A residual reshapes the dorsal PIP crown
and its shoulders and adds a curved palmar fold. Both passes preserve the
existing pose, corrected weights and contact neighborhoods. The report records
the incremental and cumulative surface displacement to make the two layers
reviewable. Human review remains open.

The [thumb-opposition experiment](../HAND_THUMB_OPPOSITION_REVIEW.md) carries
the rounded-knuckle GLB as a byte-preserved control. Only the three thumb
rotation tracks change. A small pre-skin residual restores the affected wrist
boundary in the same standard animation export. The independent validation
checks actual thumb clearance, finger-pad positions and web geometry. The
interactive viewer adds matched thumb, pad and wrist views for this study.
This is one bare-hand derivative with human review pending. Equipment grasp
and bilateral fitting remain gated.

The [independent fist comparison](../HAND_INDEPENDENT_FIST_REVIEW.md) reuses
the same viewer and places a static LibHand surface beside a held frame of
the byte-preserved MPFB cycle. Each pair shares the wrist alignment, palm
scale, camera and material. Blender evaluates the independent source weights
before export. Deformation and crossing checks remain separate from export
and browser parity. The authored LibHand fist fails the deformation limits.

The [late-thumb pass](../HAND_THUMB_REFINEMENT_REVIEW.md) reads the passing MPFB
closure as a byte-preserved control. It settles the three thumb rotations late
in the existing cycle and adds a sparse thumb-side web contour. The comparison
checks the visible side opening separately from pad clearance, deformation and
crossings. The revised bare-hand cycle passes the sampled technical checks and
remains an experimental visual review candidate.

The [MPFB readiness decision](../MPFB_HAND_READINESS_DECISION.md) retains the
existing rig for one isolated static index-pad engagement on the horizontal
dumbbell shaft. The traced relaxed-fist pocket borders continuous skin and
includes curled-finger surfaces beyond thumb control. Static palm, thumb and
index witnesses have their own feasibility gate, separate from bare-hand
deformation and exercise playback. Human review remains pending.

The [single-index feasibility proof](../MPFB_INDEX_CONTACT_REVIEW.md) applies
that gate to the actual static equipment export. The index-only approach
is blocked with the shaft over the palm heel. The distal reach bound grants
free PIP/DIP rotation and still requires MCP travel that fails the existing
transition-edge limits along the measured flexion plane. The evidence keeps
the fixed equipment frame and the passing bare-hand controls distinct. The
next proposed test is one independently scoped equipment frame with frozen
wrist/forearm controls and explicit palm, thumb and index witnesses.

The [rigid placement experiment](../MPFB_RIGID_PLACEMENT_REVIEW.md) holds the
complete hand and forearm fixed. Surface-derived shaft frames bring the three
regions closer and expose collisions that distance and vertex-only checks miss.
The closest tested frames penetrate skin outside index control. The next grip
definition should establish a transverse shaft frame and supporting surfaces
together before considering an index-only correction or a more general solver.

The [transverse grip study](../MPFB_TRANSVERSE_GRIP_REVIEW.md) establishes a
level shaft near the finger roots with both heads clear. A constrained chain
fit creates nonpenetrating palm and thumb patches. The four finger pads
remain outside the contact band when the sampled linear skin approaches its
deformation limits.

The [coupled grip IK study](../MPFB_COUPLED_GRIP_IK_REVIEW.md) evaluates the
existing hybrid deformation at every four-finger trial on the exact static
equipment and arm frame. The chosen surface exports through one sparse
pre-skin corrective on the repaired runtime rig. The same solved rotations
with linear skinning retain similar pad gaps and fail deformation and
self-crossing checks. The corrected fit passes those shape gates and seats
the middle and ring, with the index and little patches still missing. This
establishes one useful static export path. Grasp completion, motion, human
approval, Handhold and bilateral progress stay gated independently.

The [isolated little-finger study](../MPFB_LITTLE_FINGER_REACH_REVIEW.md)
holds the coupled pose outside three finger joints. At matched flexion,
a small inward rotation about the little-finger MCP clears the nearby
head and seats the pad on the fixed shaft. The additive static skin
corrective preserves the existing corrective and established contact
surfaces. The index patch still blocks full grip acceptance. Motion,
human review, Handhold and bilateral work retain their separate gates.

The [final index investigation](../MPFB_FINAL_INDEX_CONTACT_REVIEW.md)
uses the same hybrid surface with one isolated index chain. Every tested
grid pose that qualified at the index pad crossed the shaft. One bounded
refinement preserves both head clearances and all five original patches
while seating two connected index faces. The third-face distance still
blocks the full-grip gate. A grip-specific distal pad corrective is the
next proposed experiment. Movement and bilateral work remain gated.

The [localized index-pad corrective](../MPFB_LOCALIZED_INDEX_PAD_REVIEW.md)
retains the exact pose and uses one sparse POSITION/NORMAL target for the
distal pulp. All six static regions qualify, with consumer correspondence
and a plausible held appearance. The fixed corrective survives four of
seven nearby single-axis probes. PIP and radial clearance failures keep
movement feasibility and human approval separate from the static pass.

### Current transverse shaft acceptance

Each designated region requires a patch of at least three faces connected by
welded edges. The three corners and centroid of each face must all lie within
the exposed shaft span and the applicable surface band. Palm and thumb use
5 mm. The four finger pads use 2 mm. All samples require a hand-to-equipment
normal dot product of at most −0.5. Perturbation and motion tests also require
each accepted control face to remain qualified. Added faces elsewhere cannot
compensate for lost control faces.

The equipment gate screens whole-body vertex penetration against the existing
3 mm cap, proper triangle crossings with the existing 0.1 mm margin, and
interior entry of the changed tissue into the shaft. Both heads require positive
arm/hand clearance. The scoped hand, wrist boundary and thumb web retain the
0.5–2.0× edge band and 0.1 minimum triangle area ratio. Geometry, glTF validity
and 10 µm Blender/browser correspondence establish the technical result for a
specific export. Robustness covers independent perturbations of the pose or
equipment. Movement feasibility covers a defined trajectory and reports its
minimum measured margins. Visual assessment, human approval and exercise
movement approval are tracked independently.

The [isolated movement study](../MPFB_GRIP_MOVEMENT_FEASIBILITY_REVIEW.md)
compares index articulation on a fixed shaft with shared rigid motion of the
hand and dumbbell. A rigid transform preserves the relative geometry. It gives
no evidence about contact under wrist articulation or load. Motion acceptance
uses both rotation and corrective-weight interpolation from the exported GLB,
including times between keys. The measured envelope and its limits belong to
this hand, equipment configuration and grip only.

### Palm-relative articulated transport

The [articulated transport study](../MPFB_ARTICULATED_GRIP_TRANSPORT_REVIEW.md)
stores `wrist_from_palm` and `palm_from_equipment` from a validated grip. The
origin uses the accepted palm patch, and the axes use the calibrated hand
frame. Compose the rigid wrist world transform with the two stored frames to
place the equipment. Skin the posed arm and digits independently. This allows
the same fixture to be measured on different paths while keeping its fitted
palm relationship and geometry fixed.

The sampled MPFB elbow arc preserves all six contact patches. The forearm and
elbow transition fail the existing deformation limits, and the expanded
arm-crossing scan finds proper intersections. A contact transport pass is
separate from an arm deformation pass. Coordinated arm motion needs to satisfy
both gates before a viewer clip or exercise variation is eligible.

The [held elbow recovery study](../MPFB_ELBOW_RECOVERY_REVIEW.md) traces the
observed crossings to posed folds across the original two-bone skin transition.
Its bounded roll redistribution reduces crossing pairs but increases edge
compression. One portable local dual-quaternion morph worsens compression and
crossings. Both held exports keep the six-region grip and palm attachment.
Gate A remains blocked and the motion gates stay closed. Future elbow work
should use explicit deformation and collision constraints on the measured held
pose before calibrating a pose-corrective library or changing the hand rig.

The [overnight calibration](../knowledge/handoffs/ELBOW-RECOVERY-OVERNIGHT.md)
separates torso/upper-arm crossings from folds within the two-bone elbow skin.
A shoulder-to-distal swivel preserves the wrist target. Reusing a strain-feasible
local weight field on that pose clears the original forearm and elbow strain
limits while maintaining the same six contact patches. Both original crossing
scopes still fail. Future held solvers must account for neighboring faces
entering collision, including torso-weighted faces, and check every newly
moving joint boundary. Human review and articulated motion remain separate gates.

### Elbow reference for a held grip

The [full-surface held trial](../knowledge/handoffs/ELBOW-FULL-SURFACE-RECOVERY.md)
clears the torso interface with a bounded swivel around the shoulder-to-distal-arm
line. The wrist world target, palm attachment and six contact patches survive.
The two inner-crease sheets rotate together about that line. Each eligible
two-bone skin weight moves its welded point along one line. Their bounded joint
fit leaves a measurable crease intersection. The wider shoulder transition also
fails its independent strain gate.

The recommended next representation is a welded, collision-free posed elbow
reference with independent local surface displacement. Pin the torso and distal
boundaries, retain the measured grasp and qualify the target against exact
triangles and eligible edge/area ratios. The existing pre-skin POSITION/NORMAL
morph exporter can carry a qualified target through Blender and Three.js.
Multi-pose reuse requires held-out bend and roll samples with the same checks.
A collision-free reference and reusable range are both outstanding.

### Decision after the bounded welded reference

Retire crease-only target fitting at this fixed dumbbell hold. The welded
target kept the six grip patches and torso clearance, but retained all 33
proper crease pairs. The closest endpoint of any failing wider edge is 19
welded edges away. Even a perfect crease inside the tested collar would leave
76 wider failures. The longest overstretched witness connects a spine,
clavicle and breast blend to a shoulder and upper-arm blend. Its endpoints
need 27.297257 mm of combined travel to reach the inherited edge limit.
[Held reference, witnesses and matched views](../knowledge/handoffs/STUDIO-OVERNIGHT-ELBOW.md)

For the next representation study, retain the MPFB topology, hand and equipment
and investigate the **upper-limb rig/skin transition from the shoulder girdle
through the elbow**. First demonstrate a credible bind-to-held deformation
for those remote edges under the fixed wrist and torso contact constraints.
A reusable pose-conditioned corrective remains a possible delivery format
once a qualified held surface exists. Reuse across poses would additionally
require independent bend and roll samples, source-preserving transfer, and
exported Blender/browser correspondence. The representation study is proposed.
Movement, anatomical appearance and human release decisions remain open.

### Upper-limb migration decision

Stop fitting the held elbow on the current skin. A welded reference spanning
the chest collar, shoulder and elbow restored 75 of 76 wider edge bounds at
the fixed grip. It also introduced nine crossings and collapsed an elbow face.
The same defects survived static glTF readback. The proposed migration keeps
the MPFB topology and distal chain. Its first deliverable is an isolated bind
control with a shoulder transition and an independently driven elbow support,
followed by a qualified held shape and separate held-out bend/roll checks.
Human anatomical review and release decisions remain open.
[Stage 3 measurements, matched views and migration slice](../knowledge/handoffs/STUDIO-NEXT-UPPER-LIMB.md)

### Named MPFB wrist targets for offline grasp candidates

The offline adapter checks the names, parent hierarchy and inverse binds for
both MPFB hands. It solves the wrist position with an explicit elbow pole and
applies axial rotation through both forearm bones with a neutral wrist. The
pinned Handhold solver supplies bounded candidates in anatomical wrist space.
The exporter validates the actual palm, thumb and digit surfaces against the
shaft and both heads. A threatened palm patch can hold its influencing joints
at the control pose. The neutral and supinated static candidates remain blocked
on thumb interference and pad reach. The viewer hashes the source rig, implement,
pose, reports and notices before displaying the measured verdict.
[Calibration, exact geometry and review](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-CYCLE-002.md)

For the unloaded athlete, a welded-neighborhood step on the original two-bone
elbow weights clears the sampled strain and proper-crossing checks. It preserves
the calibrated wrist and motion tracks. Four held-out static arm orientations
also pass the regional strain check and retain identical hand/equipment geometry.
The historical six-contact hold uses its own reviewed rig and deformers.

### Frozen unloaded hand deformation on the realistic athlete

The [MPFB hand support](../../studio/hand_skin_support.py) calibrates wrist,
thumb and finger axes on each side. It smooths the existing four-slot weight
gradients on the welded rest mesh. The distal pads and the surrounding body
stay pinned. The [offline basis](../../studio/hand_skin_basis.py) projects the
mixed tissue on fixed angle grids before compression. Separate wrist, thumb
and digit fields share two adjacent MCP interaction fields. This basis is tied
to the original split vertices, inverse binds and neutral local rotations.

The [study builder](../../studio/athlete_hand_surface.py) uses the same frozen
basis in two independently timed clips. It checks the decoded skin at every
key and midpoint. The conservative triangle search includes contacts between
each wrist or hand and the rest of the body. The first timing intersected the
thigh during the opening transition. The retained timing moves the hand keys
into the middle of the four-second body track. The measured little-finger
counterexamples still fail within the construction bounds.

The [compact exporter](../../studio/hand_skin_compact.py) converts signed
target pairs to nonnegative tracks with a constant offset shape. Both exports
use standard glTF skeletal and morph-weight channels. The compact encoding
keeps the same animated skin while reducing the number of target arrays
expanded by the browser. An unloaded surface proof leaves equipment contact,
appearance and movement for their separate checks.
[Measured deformation, consumers and curl reach](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-CYCLE-003.md)

### Relaxed thumbs with fixed wrists

The [unloaded thumb preset](../../studio/hand_thumb_relaxation.py) checks the
neutral wrist and thumb hierarchy against the MPFB inverse binds. It turns each
thumb CMC toward the finger row about its calibrated palm normal. The thumb
web reuses the welded weight smoother with the palm and distal contact witnesses
pinned. The exporter writes two CMC rotation channels and one four-weight skin
accessor. The matching rotation-only control exposes web compression at the
same joint angles.

The [athlete selector](../../studio/athlete_appearance.js) opens the resulting
GLB as **Relaxed hands** and preserves the inspected camera and time. It verifies
the reviewed model, rig, poses, notices and geometry and consumer reports before
showing the sampled technical verdict. Appearance and movement remain pending.
[Measured scope and matched views](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-CYCLE-006.md)

The [distal wrist support](../../studio/hand_wrist_support.py) redistributes the existing forearm blend on that relaxed derivative. The saved athlete opens by default. Select **Wrist support** to compare the derivative. Studio checks the pinned evidence and displays the sampled wrist result alongside the **PARTIAL** engineering verdict. [Morning measurements and comparison](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-MORNING.md)

### Orientation-preserving hand folds

The [local fold projector](../../studio/hand_oriented_skin.py) transports rest
edges and face normals with the active skin operators. Its signed constraints
keep a compressed crease from turning through itself. Each displacement is
shared by a whole weld, with the palm and distal pads pinned. The authoring
stage pulls the result back into rest space and reuses the
[frozen RBF/SVD exporter](../../studio/hand_fold_basis.py). The GLB carries
sparse position and normal deltas and a standard morph-weight track.

The [thumb-web field](../../studio/athlete_fold_study.py) uses the calibrated
palm-plane CMC axis. The [little-finger field](../../studio/athlete_little_fold.py)
adds a local PIP correction after the existing frozen targets. The compound
wrist and digit regression exposed an interpolation miss in the web and
compression elsewhere in the four fingers. The
[composed candidate](../../studio/athlete_fold_composite.py) fits a denser CMC and
MCP grid and reuses the earlier four-slot digit blends on welds disjoint from
the web. Every export keeps the prescribed skeletal channels. These studies
cover unloaded skin, with human appearance and movement review pending.
[Geometry, consumer readback and matched views](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-CYCLE-008.md)

### Wrist-mounted dumbbell transport on a bounded elbow arc

The [right-arm diagnostic](../../studio/athlete_curl_diagnostic.py) replays the
named wrist IK target and the archived grip on the retained smoothed-elbow
MPFB skin. The catalog dumbbell becomes a rigid glTF child of the wrist with
one palm-relative transform. A single elbow channel drives the lift and return.
The parent transform follows the wrist between keys as well as at the keys.
The decoded checks cover exact pad patches, implement intersections, the
moving arm against the body and the fixed left arm and lower body.

The bounded geometry passes. Contact and full-range curl progression remain
blocked. The [recipe archive](../../studio/animation_recipe_archive.py) binds
the exact rig, pose, reports, notices, GLB, MP4 and poster to the local recipe.
It can verify the ZIP members independently of the checkout while preserving
the engineering and contact verdicts and the pending human decisions.
[Motion, measured failures and ZIP readback](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-CYCLE-004.md)

### Fixed-shaft thumb contact on the default MPFB hand

The [offline thumb refinement](../../studio/hand_thumb_contact.py) starts from
the guarded Handhold candidate and calibrates CMC adduction, opposition and
twist alongside MCP and IP flexion. It evaluates the original skin against the
catalog shaft and both heads while keeping the wrist, implement and other
digit rotations fixed. The fitted thumb adds a connected distal pad patch.
Every original palm and little-finger face remains qualified. The same-angle
control shows why the existing mixed thumb-web weight support is required.
The exported surface must pass exact convex triangle clipping, deformation
limits and whole-body crossings incident to the changed thumb.

The [motion adapter](../../studio/athlete_curl_thumb.py) transfers only those
thumb rotations and weights onto the existing right-arm arc. The rigid mount
and original animation bytes are preserved. All three patches persist in the
sampled arc. At the fixed shaft placement, the current short flexion ranges
exclude the remaining three distal pads. Continue with one independently
qualified digit before closing the hand. Appearance and exercise review
remain pending. [Static and moving evidence](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-CYCLE-007.md)

### Rounded bend support for a loaded ring finger and moving elbow

The [offline hinge skin method](../../studio/hand_hinge_skin.py) uses the
actual bind pivot and two bone operators. It carries rest cross-sections through
a circular bend between the rigid rays and keeps contributions from neighboring
weights. Welded support, a tapered boundary and pinned pad vertices bound the
edit. The [ring calibration](../../studio/athlete_curl_ring.py) applies the
existing signed projector to the residual, then stores the fixed articulation
as a standard sparse position and normal shape. The same calibrated wrist and
dumbbell mount retain four connected patches through the sampled arc.

The [elbow field](../../studio/athlete_curl_elbow.py) constructs additional
shapes from a fixed elbow angle grid and interpolates their weights over the
exported motion. The ring target stays fixed. Only the named elbow joint moves,
and the decoded checks measure the original bind, equipment clearance, skin
outside the correction, loop closure and the same four patch lists. The two
missing pads and the inherited shoulder problem at deeper extension keep the
full exercise blocked. Both outputs are synthetic engineering review clips.
[Cycle 009 evidence and matched captures](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-CYCLE-009.md)

### Bilateral neutral mounts during a forward stride

The [carry mount adapter](../../studio/carry_grip.py) uses the same named wrist
calibration, bounded digit seeds and palm attachment. It tests level shaft
placements against the posed MPFB skin and instances the one catalog mesh
under two wrist parents. The decoded measurements check both implement solids,
their clearance from the legs, hand surface drift and neutral wrist angles
through a traveling stride. The thumbs approach the shafts while the palm and
four fingers on each side still miss their contact bands. The review exposes
this contact failure separately from the exported mount and planted sole
checks. [Bilateral geometry and portable review](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-CYCLE-005.md)

The [mounted grip adapter](../../studio/hand_mounted_grip.py) takes a held
pose with a matching MPFB bind and explicit patch faces. It retains the static
shaft in wrist space and transfers just the thumb support weights and held
digit rotations. Both neutral carry sides use the same rounded ring hinge
from the right-arm lift. Because each ring holds one angle through the stride,
its local position and normal support can be stored as sparse overrides of the
original GLB attributes. The body skeleton, idle digits, and the original arm,
wrist and sole paths stay fixed relative to the matched carry control.

For each decoded sample the [transport audit](../../studio/carry_loaded_geometry.py)
rechecks the archived palm, thumb, ring and little-finger faces and tests the
three convex components of each dumbbell against every nearby skin triangle.
The exact wrist names, contact IDs, support widths, rotation values and
source hashes accompany the trace. The missing index and middle contacts keep
both complete grips blocked. [Bilateral measurements and Studio review](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-CYCLE-010.md)

The [carry ZIP receiver](../../studio/carry_review.py) requires the packaged provenance and both consumers' validation records. It binds the readbacks to the capture plan and the recorded views to the reviewed bytes before presenting the diagnostic verdict. [Morning archive checks](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-MORNING.md)

### Fixed-angle index support at the named wrist

The [held pad adapter](../../studio/hand_loaded_pad.py) takes an explicit MPFB
side, a prescribed MCP/PIP/DIP pose, the attached shaft and the retained contact
faces. It preserves the wrist and uses welded distance from the existing patches
to keep the palm seated as the MCP bends. A dual-quaternion authoring reference
and the signed skin projector support the fold. A separate distal field seats an
opposed three-face patch against the actual shaft polygon.

The [curl builder](../../studio/athlete_curl_pad.py) pins the source recipe and
stores the held correction as one sparse position and normal target. The original
elbow motion and morph weights drive the lift and return alongside this fixed
index support. The exporter checks the five retained patches, both heads and skin
at the keys, midpoints and off-grid times. The same method also seats the index at
the measured right neutral station when graded against the original carry bind.
Its calibrated pose applies to those measured holds. Independent finger angles,
left-hand transport and the loaded stride need their own checks. The middle PIP
and MCP surface still fail at a reachable contact pose.
[Evening measurements and review](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-EVENING.md)

### Registered surface for a held transverse grip

The [grip adapter](../../studio/hand_equipment_grip.py) registers the reviewed
left MPFB hold to the right athlete using reciprocal welded rest points and
matching oriented triangles. The wrist skin operator sets the registration
frame. The fit adjusts the orientation of the named metacarpals and phalanges
with their original local translations and bind matrices. The residual bakes
into a sparse position and normal target for that held pose. The catalog shaft
and both heads keep their geometry. The source hand supplies the wrist-local
seat, and the wrist transform comes from the receiving motion.

The [static builder](../../studio/athlete_grip_reference.py) qualifies two
right-hand wrist stations with the actual six connected pad regions. The
[motion transport](../../studio/athlete_curl_grip.py) applies the frozen shape
at those same local finger angles and retains the elbow corrective grid. Each
export reads back shaft facets, head clearance, welded seams and unaffected
skin. A [separate palm field](../../studio/hand_palm_seat.py) seats an opposed
patch through a bounded surface displacement. The pinned Handhold solver
supplies a conditional friction-cone check from exported triangle witnesses.
Finger-angle interpolation, measured forces and new equipment shapes require
separate evidence. [Cycle 002 review](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-EVENING.md#cycle-002--registered-neutral-and-supinated-grips)

### Full-range curl diagnostic with seated finger trajectories

The [loaded trajectory](../../studio/hand_grip_trajectory.py) decodes signed
MCP, PIP, DIP and thumb rotations on the original calibrated axes. Its small
angle range comes from the sealed right supinated seat and two rejected
extensions of the same trial. The closed hand corrective keeps its original
reference and coefficient. Its demonstrated reuse covers this coupled angle
path. A different seat, wider angles, independent combinations and unloading
need their own measurements.

The [curl exporter](../../studio/athlete_curl_rep.py) seeds the arm from the
unloaded standing rotation. A forward lift, modest shoulder motion and axial
roll through both forearm joints retain the local wrist and implement mount.
The exporter freezes a separate welded arm correction on an angle grid and
samples it into sparse position and normal targets with nonnegative weights.
Readback checks the original body, 15 digit joints, six connected contact
regions, equipment triangle entry, both head clearances, the three arm
transitions and incident body crossings throughout the lift and return.

The loaded hand reaches the shaft across the recorded arm range. Elbow
compression and proper skin crossings still block the full exercise. The
[diagnostic recorder](../../studio/hand_grip_diagnostic_video.mjs) records
rejected playback with its watermark. The [review seal](../../studio/athlete_curl_rep_review.py)
binds the recording, measured geometry and source rights for portable review.
The exercise-generation gate remains tied to the arm result. [Cycle 003 review](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-EVENING.md#cycle-003--full-range-curl-and-seated-digit-tracks)

### Bilateral neutral grip diagnostics at held carry stations

The [paired station builder](../../studio/athlete_carry_grip_station.py) reuses
the sealed right neutral grip and registers the reviewed left transverse grip
to the calibrated left wrist. Each side retains its own palm-to-implement
transform, digit rotations and sparse position and normal target. The paired
export checks both named wrist parents, the embedded catalog triangles and
the exact six pad regions against the original MPFB bind. The older carry
export already stores a bent ring in its base positions. Strain relative to
that surface accompanies the original-bind result as a diagnostic comparison.

The [weight repair](../../studio/hand_cross_weight.py) recognizes the same four
fingerprint-matched rows at their carry vertex indices. Transferring each
stray left-middle influence to its existing dominant right-index slot keeps
the two hand corrections local. The two held poses pass their bilateral grip
checks. The traveling carry still fails hip and knee deformation. The
reference scope is neutral shaft seating on this rig and these held stations.
[Paired readback and loaded gait audit](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-EVENING.md#cycle-005--bilateral-neutral-grip-diagnostic)

The [holdout exporter](../../studio/athlete_carry_grip_holdout.py) verifies the
paired receipt, then reads the sealed corrective arrays, digit rotations and
two wrist-local mount transforms directly from the held reference. It applies
them at two off-grid times from the same carry clip. The matched controls keep
the original carry grips. The holdout receipt binds the exact pose times,
calibration, finite-wall pad witnesses, materials and consumer samples. Both
static exports retain six patches per hand. Hip and knee strain still veto
loaded gait. [Holdout measurements and visible comparison](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-EVENING.md#cycle-010--bilateral-neutral-grip-holdouts)

### Welded shoulder transition for the seated curl

The [shoulder transition](../../studio/athlete_shoulder_transition.py) diffuses
the proximal influence field over the welded bind surface. Its screened
cotangent solve holds the outer collar and uses the actual shoulder-to-elbow
bind length to set the support. Distal and opposite-arm influence masses stay
fixed. The difference between the two dual-quaternion evaluations becomes
three frozen position and normal targets on the original four-influence skin.
The [curl derivative](../../studio/athlete_curl_shoulder.py) reuses the seated
grip, right wrist driver, animation clock, and literal dumbbell mesh.

The shoulder field carries separate edge-length, area, intersection and fold
checks. A control with the same joint motion and only the held-grip morph
reproduces the elbow crossings. A second collar field qualifies the added
shoulder-fold check while pinning the hand and elbow.
[Cycle 006 geometry and visible comparison](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-EVENING.md#cycle-006--right-shoulder-bind-transition)

### Material coordinates for the deep curl

The [elbow reference](../../studio/hand_elbow_material.py) measures the bent
bind from the original proximal and forearm pivots. It carries cross-sections
between the posed bone rays, distributes axial twist separately, and translates
whole sections to give the inner elbow more room. A welded edge relaxation
distributes the remaining compression. The corrected shoulder and the
calibrated wrist and hand are fixed boundaries.

The [curl bake](../../studio/athlete_curl_material.py) stores that reference in
16 frozen position and normal targets along the measured right-arm motion.
The original first 20 morph targets, 18 animated rotation channels, bind,
skin weights, textures and equipment mesh are retained. Readback checks
all six finite-shaft patches, both head gaps, arm edge and area bounds,
proper incident crossings and opposed corners through lift and return. The
new shape clears the sampled strain and crossing failures. Its proximal
elbow fold still exceeds the 10° added-fold limit from the held reference.
Curl generation remains **BLOCKED**.
[Cycle 008 export and fold witness](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-EVENING.md#cycle-008--deep-elbow-material-reference)

At peak flexion the full material target is smooth at the worst exported
fold pair. The gain transition into the pinned shoulder creates the fold.
A harmonic proximal blend moves the residual to another part of the collar
and still exceeds the fold limit. [Transition diagnosis](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-EVENING.md#curl-transition-follow-up)

### Fold relaxation across a baked curl

The [fold solver](../../studio/hand_elbow_fold.py) fits the welded elbow
neighborhood to dihedral, area and edge-length targets with the outer collar
pinned. The [exporter](../../studio/athlete_curl_fold.py) appends sparse position
and normal targets to the existing clock. It fits the interpolation through the
original skinning matrices and reads back the actual GLB at the main poses and a
finer set of between-key times. The exported hand and shaft retain their six
connected regions and both head clearances. The measured fold and strain gates
pass. The peak elbow still has a deep pocket and an enlarged outer contour.

The [review seal](../../studio/athlete_curl_rep_review.py) binds the recording
to the exact model, geometry and consumer receipt. Studio reports the sampled
arm result and the blocked exercise verdict. [Cycle 011 evidence](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-CYCLE-011.md)

### Bilateral palm targets on the calibrated forearm

[PalmRoll](../../studio/hand_grip_orientation.py) projects an explicit world
palm direction onto the plane perpendicular to the forearm. It applies the
signed roll about the elbow-to-wrist rail and composes the registered
wrist-to-dumbbell transform. The rigid reach solver supplies the proximal
and distal forearm rotations at the original neutral wrist. The source pose
provides the shoulder and elbow station. Each side keeps its own finger
rotations and one position and normal field at the registered held pose.

The [static study](../../studio/athlete_grip_orientation.py) uses the same
adapter for neutral and palm-forward targets on both sides. Each export
contains one original dumbbell. The seal requires the exact source notices,
decoded measurements, native and browser model agreement, the complete
320/960 capture set and the pinned Handhold wrench probes. The latter use
assumed closure and friction. All four held profiles pass their sampled
contact and distal deformation gates. Static appearance remains partial.
The roll-and-return diagnostic exposes an intervening right head collision
and inherited proximal arm compression. [Cycle 012 evidence](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-CYCLE-012.md)

### Profile correction on the separated elbow

The [profile objective](../../studio/hand_elbow_profile.py) guides the central
elbow section inward during deep flexion. It uses the existing separated
material support and the welded fold, edge and area constraints. The
[exporter](../../studio/athlete_curl_profile.py) adds sparse position and
normal targets on the original clock. The seated hand and wrist, joint
paths, prior morphs and unrelated skin retain their original values.

The decoded curl clears the sampled strain, fold and contact checks. The
matched peak views show less outward overhang and a shallower inner
pocket. The remaining contour keeps appearance rejected and exercise
generation blocked. The same Studio receiver opens the diagnostic ZIP.
[Profile measurements and matched views](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-CYCLE-012.md#full-curl-elbow-profile-diagnostic)

### Shoulder transport for a narrower curl path

The [path exporter](../../studio/athlete_curl_path.py) verifies the exact
sealed profile archive and applies a constant turn to the animated shoulder
in its parent frame. The other joint tracks and all existing corrective
targets and coefficients retain their source bytes. The mesh defaults give
the new targets zero weight. The complete distal arm moves in the same
rigid frame as the dumbbell.

The [welded shoulder transport](../../studio/hand_shoulder_transport.py)
follows the measured boundary between fixed and moving skin. It relaxes
the proximal surface under the fold and strain limits for both shoulder
references. Its new targets pin the mixed weights across the torso
midplane and above the base of the neck. The decoded export checks the
fixed body, the rigid arm, all six finite shaft patches, both heads, and
proper intersections with the surrounding skin. Additional poses check
the interpolated shoulder and elbow strain and fold limits.

The [Studio receiver](../../studio/curl_review.py) requires the shoulder
readings, the measured tool span and the corresponding GLB metadata when
opening this derivative. The portable review keeps the exercise veto
while the peak elbow appearance awaits a qualified reference.
[Cycle 013 evidence](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-CYCLE-013.md)
