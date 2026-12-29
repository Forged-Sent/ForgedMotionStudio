# System architecture | Actual boundaries and proposed seams

**Status:** Working local generation/inspection tools, **PARTIAL** animated Heatsy anatomical quality. This page describes what the repository currently implements, not a deployed service or approved instructional catalog. See [WORK](../knowledge/WORK.md).

## Existing architecture

```mermaid
flowchart TD
    Motion["Synthetic motion JSON / opengym3d-motion/1"] --> Engine["OpenGym motion, QA and MPFB pipeline"]
    MPFB["MPFB character"] --> Engine
    Heatsy["Pinned Heatsy source GLB + attribution"] --> Import["Guarded Blender import / preserved anatomy"]
    Import --> Retarget["Heatsy squat retargeter"]
    Motion --> Retarget
    Retarget --> Correct["Experimental deterministic skin-weight derivative"]
    Engine --> GLB1["MPFB GLB and reports"]
    Correct --> GLB2["Heatsy GLB and reports"]
    GLB1 --> Viewer["Local Three.js comparison viewer"]
    GLB2 --> Viewer
    Viewer --> Media["Browser-captured frames, MP4, poster"]
    GLB2 --> QA["glTF, numerical, deformation and rights review"]
    QA --> Gate{"Human anatomy / movement approval?"}
    Gate -->|Pending| Draft["Experimental local outputs only"]
```

## Implemented ownership boundaries

| Layer | Implementation | Responsibility | Must not own |
| --- | --- | --- | --- |
| Motion / canonical rig | `pipeline/motion.py`; `motions/synthetic/squat.json` | Normalized source, timing and canonical joint conventions | Content approval or display |
| MPFB generator and QA | `pipeline/build_exercise.py`, `pipeline/qa_glb.py`, `pipeline/validate_squat.py` | Existing MakeHuman route, GLB and structural/motion checks | Heatsy-only assumptions |
| Heatsy static compatibility | `studio/heatsy_patch.py`, `heatsy_roundtrip.py`, `heatsy_normals.py`, `heatsy_validate.py` | Pinned importer workaround, geometry/anatomy/normal preservation | Exercise technique |
| Heatsy animation and repair | `studio/heatsy_squat.py`; `studio/heatsy_repair.py` | Retarget the same motion; append tracked skin-weight derivative | UI, publication, generic authoring engine |
| Build and evidence | `studio/heatsy_repair_build.py`, `heatsy_repair_validate.py`, `heatsy_repair_blender.py`, `heatsy_repair_intersections.py` | Reproduce outputs, reject defects and retain measured evidence | Claiming medical/biomechanical approval |
| Browser and previews | `studio/heatsy-squat/viewer.js`, `studio/heatsy_squat_capture.mjs` | Orbit, synchronized playback, muscle selection, captured frames | Primary source or truth of motion |

All working proofs are local; output bundles go to ignored `outputs/` and source/model toolchains to ignored `work/`. The root MIT license covers the inherited project code; Heatsy-derived anatomy follows CC BY-SA 4.0 and required notices. Use [the repair report](../HEATSY_DEFORMATION_REPAIR.md) for exact preservation and performance evidence.

The bounded `studio/heatsy_attachment.py` experiment and its verifier/capture
reuse those boundaries and write only `outputs/heatsy-attachment/`. They separate
constant-weight contraction from spatial weight-gradient effects. The viewer's
allowlisted `repair=attachment-05` route exposes an **unapproved, non-promoted**
candidate; the previous repair remains unchanged. See [the attachment
report](../HEATSY_ATTACHMENT_REVIEW.md) for tradeoffs and native rest-matrix probes.

Two isolated rig experiments operate on pinned GLBs. The [MPFB arm lattice](../../studio/hand_arm_lattice_build.py)
binds a shoulder and elbow collar to auxiliary skin joints and verifies a separate neutral GLB before the held endpoint.
The [axillary refit](../../studio/hand_axillary_support.py) redistributes four existing influences on local welded skin rows. The
[held readback](../../studio/hand_axillary_check.py) verifies both fold controls, shader corners, shared-corner piercings and consumer identities.
The [held viewer](../../studio/hand_review_evidence.mjs) checks the selected manifest and the geometry, native and browser reports, glTF assets and sampled surfaces referenced by each receipt. Missing or changed evidence invalidates the current verdict until the exact inputs are restored and a case is selected again.
The [small swivel study](../../studio/hand_arm_swivel.py) starts from the qualified held GLB and measures interpolated poses at a fixed wrist target.
The [forearm collar](../../studio/hand_forearm_collar.py) duplicates one skin operator for the mixed distal rows
and verifies its bind and held exports against the original rig. The [material-driven swivel](../../studio/hand_collar_swivel.py)
requires the held geometry, native and browser receipts before adding animation channels. The moving audit keeps the
original collision neighborhood, distal pins and six grip patches. Native corner-normal appearance has its own
[matched evidence](../knowledge/handoffs/ASTRA-FOREARM-COLLAR.md#appearance-remains-partial).
The local Blender review scene skins a hidden copy of the material-normal endpoints with the same armature and fixed grip morphs. A Geometry Nodes modifier subtracts the visible surface position and sets the normal after deformation. A fresh Blender process checks the reopened scene against the source GLB. [Native review and scope](../knowledge/handoffs/ASTRA-KNEE-BISECTOR.md#native-arm-appearance)
The [Heatsy thigh derivative](../../studio/heatsy_thigh_basis.py)
re-expresses two joint frames and compensates their inverse binds and child animation. Its
[verifier](../../studio/heatsy_thigh_verify.py) reads both the parent and derivative in Blender and the derivative in the existing Chromium viewer.
Deformation and release decisions stay independent of consumer parity. [Cycle 3 evidence](../knowledge/handoffs/ASTRA-ARM-LATTICE.md)

The [sartorius builder](../../studio/heatsy_sartorius.py) consumes that precision
control and the source skin to isolate a pelvic tendon attachment. Its
[collision readback](../../studio/heatsy_sartorius_crossings.py) compares
individual triangle pairs and reconstructs the rigid tip independently.
The fixture stays experimental. [Cycle 4 decision](../knowledge/handoffs/ASTRA-SARTORIUS-AND-BOOTSTRAP.md)

The shared pelvic-origin study couples the left sartorius and tensor fasciae latae at their source interface. The collision checker enumerates overlapping face boxes against the whole body before testing proper and shared-corner piercings. Its decision pairs the exported measurements with exact rest-geometry certificates and the original native parity check. The rigid tendon contains crossings that its surrounding weights cannot resolve. [Shared attachment evidence](../knowledge/handoffs/ASTRA-SHARED-PELVIC-ORIGIN.md)

The [interface clearance fixture](../knowledge/handoffs/ASTRA-INTERFACE-CLEARANCE.md) appends one position accessor to an isolated copy of that shared model. It measures each corner from its original posed pelvic attachment. The segment–triangle separation bound, the complete pair sets and the thigh control’s per-pose native extrema all enter the decision. The exact rigid-cap gate remains a separate reported requirement.

The separately authorized MPFB equipment-use proof introduces the bounded
[equipment-use contracts](EQUIPMENT-USE.md): standalone inspection, explicit
variation attachments and presentation guidance. It does not resolve Heatsy
deformation or approve exercise instruction. General articulated machines and
physics remain future work.

The loopback Studio builds two synthetic air-squat arm paths at 3 or 4 seconds per rep. Each path identifies its own Blender parent and normalized pose source. The timing transform places the first standing key at zero and preserves every pose accessor. The builder checks the resulting mesh, contacts, native playback and camera recordings. Each camera ZIP records the selected arm path, parent and timed clip identities. Existing low-arm recipe IDs and version 1 ZIPs remain readable. [Recipes](../../studio/squat_timing.py) · [Build and receiver workflow](../../studio/README.md#generate-a-timed-air-squat)

The library's file picker and command-line ZIP receiver use the same [portable reader](../../studio/squat_portable.py). It checks the known model, stored timestamps, member hashes, provenance and recorded verdict. The same-origin loopback file picker validates the selected ZIP in memory and returns the verified byte ranges for the model, recording and evidence links. The browser independently hashes the selected file and its slices before displaying them. A supplied full ZIP digest identifies the sender's revision. Movement, appearance and redistribution decisions remain with their reviewers.

New timed deliveries include a [decoded recording check](../../studio/squat_recorded_body.py) that projects the timed rig's segment midpoints into each camera at every recorded frame. The portable reader verifies the recorded visibility result against the selected media hashes. Raw validator and FFprobe reports retain their source locations in the local build directory. Delivered copies identify their input files by delivery-relative names. [Reproduction and failed controls](../knowledge/handoffs/ASTRA-FOREARM-COLLAR.md#studio-camera-recordings-and-portable-evidence)

During initial generation, a missing body landmark in a decoded recording identifies the camera to recapture. The builder retains the rejected frames and media report in the private run, renders each affected view once from the same GLB, then verifies every camera before promotion. A second visibility failure leaves any earlier delivery available. [Camera recovery](../knowledge/handoffs/ASTRA-INTERFACE-CLEARANCE.md#studio-camera-recovery)

The timed builder reads both camera ZIPs back against the loose delivery before issuing or accepting its receipt. The authoring viewer binds the model, recording, archive index and evidence links to that receipt. The loopback server verifies the actual ZIP on download, including its recipe, camera and revision. An open review also supplies its recording, validation and provenance hashes. A saved ZIP URL can still identify an earlier revision. [Builder](../../studio/squat_timed_build.py) · [Download checks](../../studio/squat_archive.js)

Camera recovery first uses redundant bytes from the indexed ZIP or the loose delivery. An intact camera ZIP can also restore the timed GLB. If one camera loses both its recording and its ZIP, the builder verifies the shared evidence against the surviving ZIP, renders that camera from the identified GLB, and checks the encoded bytes against the original recording hash. It checks the complete staged delivery and re-reads the live input revision before installing individual files. Saved timed links can use the verified recording when Three.js is unavailable. [Recovery and receiver evidence](../knowledge/handoffs/ASTRA-TIMED-CAMERA-RECOVERY.md)

Interactive playback and recorded review share the qualified model. When WebGL initialization fails, the user can generate, inspect the recording and reopen a ZIP. Capture still requires a working renderer. When 3D is available, the viewer can pause the GLB on the camera and presented MP4 timestamp selected by the reviewer. [Playback](../../studio/viewer.js) · [Recording-only browser check](../../studio/squat_recording_smoke.mjs)

Athlete comparison, Exercise Studio and curl review share the embedded GLB
loader. A failed texture decode invalidates the candidate even when Three.js
returns a scene. The appearance selector stages its download before replacing
the current model. [Browser checks](../knowledge/handoffs/ASTRA63-EXERCISE-RESOURCES.md)
measure live WebGL objects, bitmaps and URLs across changes and faults.

The [air-squat athlete preview](../knowledge/handoffs/ASTRA63-ATHLETE-APPAREL.md)
loads an optional hash-pinned local comparison inside Exercise Studio.
[Graphite](../../studio/athlete_graphite.py) appends a neutral albedo to the
distal wrist benchmark. The [apparel exporter](../../studio/athlete_apparel.py)
adds two meshes on the same skin and two fabric-only weight channels to the
four-second Counterbalance clip. The [garment cut](../../studio/athlete_garments.py)
keeps the shorts' MPFB UV seams while welding positions, then stitches in a
turned cuff on each leg. The tee uses the cut UVs outside two [print panels](../../studio/athlete_prints.py)
laid out once on the standing skinned surface. Export checks unique texel
coverage, orientation, vertex colour and embedded albedo. The owner-reserved
atlas stays local. The exporter relaxes stretched seams, samples lateral
support across the back and seat and folds the lower tee into a separate
UV strip. It fits garment normals on each posed surface and solves them
back into the pre-skin morph keys. The [presentation exporter](../../studio/athlete_insets.py)
appends a separate neutral eye mesh bound to the existing head joint for
graphite-v3. The v11 garment exporter verifies the same eye payload and
adds inner facings at the collar, sleeves and leg openings. Orbital cups block oblique sight lines through
the hollow head. Verification reconstructs the additions from the pinned
parent and checks every original buffer byte, the complete glTF document,
the final file hash, notices and provenance. The [native audit](../../studio/athlete_apparel_native.py)
checks unmasked triangles, cuff height, standing waistband pairs, distances
along the turned shirt hem, the original depth rays and print orientation.
With the [Studio loop capture](../../studio/athlete_preview_smoke.mjs) it
also [compares indexed world positions](../../studio/athlete_frame_check.py)
from the same 96 recording instants and the closed endpoint. The capture
reads the Three.js objects drawn on the live canvas, checks every body
buffer against the wrist control and retains four clothed surfaces and
two graphite surfaces. Blender and decoded glTF verify the same posed
geometry. The [browser coverage check](../../studio/athlete_coverage_smoke.mjs) compares
the marked body alone against the fully dressed model with eye inserts,
including under the sleeves and through oblique views from above. The oblique
and extended runs keep the eyes on both sides of the comparison.
These pixel comparisons complement the unmasked triangle checks.
The [v13 fit study](../knowledge/handoffs/ASTRA63-APPAREL-FIT-20261214.md)
fits the same welded cut twice. The unanimated skeleton supplies base positions
and normals with zero default morph weights. The symmetric cloth tracks select
the standing fit at time zero. Print verification reads that first sampler row.
The [bind audit](../../studio/athlete_apparel_bind.py) independently decodes
default transforms and can compare them with a pre-action browser capture.
It groups strict crossings by the pierced welded edge and receiving triangle.
Every nonadjacent BVH hit blocks clearance even without a strict witness.
Only an explicit `fit=v13`, `fit=v14` or `fit=v15` loads that revision's pinned review.
All require the squat gates, neutral report and complete two-width print capture.
V14 keeps the v13 rest cut, standing fit and four-weight attachment. At the existing
shorts keys a clearance-weighted edge solve redistributes inseam tension. The
folded front cuff settles toward the thigh as it turns upward. The inner return
stays fixed. The clearance estimate guides the solve. Unmasked triangle tests
on the exported asset remain mandatory. The [shorts comparison](../../studio/athlete_shorts_check.py)
checks welded seams, matched control surfaces, edge lengths and cuff motion
against the v13 playback. V14 also requires this report and the native corner
normal audit. The ordinary preview still uses v11.

V15 takes the rotation of each triangle from the loaded shorts before cuff
settlement. A sparse fit shares compression across the lower front panels in
those material directions. Guard rows, standing positions and the default
cut stay fixed. The [three-cut measurement](../../studio/athlete_shorts_check.py)
compares the candidate with v13 and v14 at every captured frame. It checks
principal stretches within each triangle as well as edge lengths, affected
faces and the two sewn perimeters. Studio requires that report and the native
corner audit for v15. The [matched camera check](../../studio/athlete_fit_views.mjs)
reads each pinned model before playback and records actual posed surface
hashes alongside the two-width close-ups. Historical v12 loads with its first
cloth morph active. V15 improved compression but enlarged the side notch.
The [separate arc pilot](../knowledge/handoffs/ASTRA63-APPAREL-FIT-20261214.md#cycle-003)
remains outside the Studio selector.

The [v16 comparison](../knowledge/handoffs/ASTRA63-APPAREL-FIT-20261214.md#cycle-004)
uses the local thigh tangent for the compressed front panel and trades
inward tuck for sliding along the leg. The outer lip moves while the inside
return stays fixed. Its proof includes the earlier checks and a comparison
with v15 at both side-camera widths. The default remains v11.
The [tee diagnostic](../../studio/athlete_tee_check.py) pairs edges by
welded bind positions, then measures facing changes between adjacent
triangles from the browser buffers. This detects a folded panel even when
both corner normals point out of their own triangles. The yoke experiment
uses the v16 shorts and the same cut, with a new moving shirt and print UVs.
It has no Studio selector or approval.

[Shirt strain](../../studio/athlete_tee_strain.py) compares the two principal
scales of each exterior triangle against both its own standing shape and a
fixed v16 reference. It also checks the shortest altitude against the same
posed control. Matching skin, topology, retained surfaces and camera times
are prerequisites. The [experimental upper panel](../../studio/athlete_yoke.py)
can reduce seam stretch while shrinking an adjacent triangle. See the
[underarm evidence](../knowledge/handoffs/ASTRA63-APPAREL-FIT-20261214.md#cycle-006)
before changing the Studio selection. Browser proof checks require the
native and playback time grids and distinct occlusion probes with valid
receiving triangles, layer identities and distances.

The [armhole pilot](../../studio/athlete_armhole.py) reuses upper-panel
transport and the rear seam solver. It replaces the independent crease lift
with a bounded fit over the complete set of triangles touching the moving
vertices. Both standing references constrain stretch. The fit checks projected
area, altitude and orientation after reconstructing the pre-skin morph between
descent keys. The [export audit](../knowledge/handoffs/ASTRA63-APPAREL-FIT-20261214.md#cycle-007)
also samples ascent, compares the same faces with v16 and tests the complete
unmasked meshes. These local bounds do not establish whole-shirt quality.
The pilot has no Studio selector or release approval.

The [inseam study](../knowledge/handoffs/ASTRA63-APPAREL-FIT-20261214.md#cycle-008)
pins the yoke03 model and receipt. Its [solver](../../studio/athlete_gusset.py)
uses the two principal directions of each loaded shorts triangle relative
to standing. One sparse displacement field reconciles strain, stitch length
and local travel requests across the welded medial panel. Nearby body
triangles inform the travel request. The [exporter](../../studio/athlete_gusset_export.py)
maps back to every UV and shading split, fits normals on the quantized result
and edits only existing shorts morph values and their bounds in a new file.
The unanimated cut and first key stay fixed. Independent checks cover incident
triangles, both directions of playback and full unmasked meshes. The private
review uses the existing Studio renderer on loopback. Its hash check does
not grant entry to the Exercise Studio appearance selector.

The [native knee clearance check](../../studio/athlete_apparel_native.py)
uses [all sewn cuff rows](../../studio/athlete_frame_check.py) together with
the lower shell. The 6,557 shell faces precede the roll and lining on both
84-station openings. The audit checks the strip count and fabric UV boundary
before following every indexed corner, including split normals. Some lining
vertices sit above 0.75 m at rest. Their height alone cannot identify the cuff.
The [independent review](../knowledge/handoffs/ASTRA63-APPAREL-FIT-20261214.md#morning-review)
separates that axial measurement from collision pairs and visible coverage.

The athlete comparison uses a 50 mm near plane for depth precision and has
its own clock, camera and resource lifetime. The clothed-only chest and rear
print cameras follow the spine and neck. The [shirt inspector](../../studio/athlete_shirt.js)
checks the actual decoded RGBA texture before mounting a replacement.
Detail mode (`detail=1`) targets a UV texel on the morphed, skinned triangle.
The optional unlit material shares the same map, vertex colors and geometry.
Both materials retire on context loss or replacement. The [print audit](../../studio/athlete_print_check.py)
projects the private source samples through the captured mesh and cameras
at both widths. The [Cycles comparison](../../studio/athlete_shirt_blender.py)
isolates custom tee normals in an unsaved Blender scene after the standard
native audit. Technical skin comparisons return
to the corresponding full-body view. Direct athlete links accept a camera
name and a 24 fps frame index from 0 through 96. Stepping and phase selection
share the preview clock. Frame 96 is the endpoint, outside the MP4.
**Preview athlete** opens the comparison on demand. The [local installer](../../studio/athlete_proof.py)
checks the private v11 archive and installed files and copies only the manifest
and eight reports to a separate proof folder. [Appearance selection](../../studio/athlete_evidence.js)
checks the exact source, motion, model, notices and linked measurements at
open and on each selection. A hash cache lasts one operation. Only a complete
render with the expected textures and skinned layers can become the clothed
default. A requested fit can render while optional checks run. Graphite skin and
its original muscle colors require an explicit debug choice. Both use the
same verified wrist geometry. The overlay checks the retained color attribute
before releasing unused textures. A failed switch removes
the stale option and retains a working comparison where possible.

[Archive replay](../knowledge/handoffs/ASTRA63-APPAREL-FIT-20261214.md#cycle-005)
uses the pinned installed manifest, ordered loose members and original ZIP digest.
Fresh [software stills](../../studio/athlete_stills.mjs) have a separate receipt.
A repeat needs the same renderer, pose, encoded bytes and hashes.

For the exact timed Counterbalance parent, **Preview athlete at this frame**
pauses the recording and opens the comparison at the same seconds. It keeps
the recording's own model, camera and clock. A hand view uses the current
knuckle plus a saved orbit offset so repeated seeks have the same target.
Graphics loss retires the old GPU bindings and keeps decoded images for
redraw. Closing the preview aborts pending work and releases owned resources.
The [selection check](../../studio/athlete_selection_smoke.mjs) exercises
corrupt inputs, recovery, return to the ZIP and delayed scene disposal.
Generated ZIPs and loaded exercise verdicts stay separate.

The [athlete viewer](../../studio/viewer.js) checks for graphics loss on both
sides of a candidate's first draw. An interruption pauses the clock and keeps
the previous model and download together. Restoration redraws the stored pose
before enabling controls. Only a permanent page exit retires the shared context.
On that exit the ZIP viewers cancel pending media work and release any model
that finishes decoding late. The [lifetime checks](../knowledge/handoffs/ASTRA63-EXERCISE-LIFETIME.md)
separate explicit WebGL deletions from invalidation by context loss.

The [squat recorder](../../studio/capture.mjs) claims fresh frame directories
and writes each image exclusively. A single-camera retry can only use an
unoccupied directory. It leaves the full preview receipt alone. The recorder
publishes completed JSON with the [capture helper](../../studio/capture_evidence.mjs)
after Chromium closes. The direct original and contact commands reserve the
study destination before writing validation state. The first-squat readback
checks installed parent models and both progress counters independently of
the four-run authoring check.

Each new timed timeline records left hip height relative to the knee, sagittal trunk inclination and wrist reach at four poses read back from the exported GLB. The validation record binds the timeline hash. The viewer matches its samples to the presented recording frames and carries a paused frame across camera changes. A local reopen link binds a zero-based frame index to the full digest of the downloaded camera ZIP. Both ZIP readers open the packaged timeline, including earlier timelines with timing evidence only. [Timed readback](../../studio/squat_timing.py) · [Pose selection](../../studio/squat_pose_review.js)

The command-line ZIP receiver serves single HTTP byte ranges for the selected in-memory MP4 so the video player can seek throughout the rep. A bounded, suffix or open-ended request returns the corresponding bytes from the verified member. [Loopback receiver](../../studio/serve.py)

Timed generation projects the posed MPFB triangles into each of the three capture cameras and compares them with the decoded video at 30 fps. A coherent patch of missing skin or extra foreground beyond the raster tolerance sends that camera through the existing bounded retry. The full sequence must also fit its authored sample times better than either one-frame shift. The ZIP receiver verifies the measurements declared by the build and exposes the packaged media report. Older ZIPs retain their original evidence scope. The 3D scrubber and single-frame buttons select the recording timestamp used by the local reopen link. [Shape check](../../studio/squat_recorded_shape.py) · [Decoded recording](../../studio/squat_recorded_body.py) · [Frame controller](../../studio/squat_pose_review.js)

Recording evidence version 5 measures the signed change in decoded pixels along the moving silhouette over intervals of one to four frames, including the loop seam. Intervals with fewer than 64 predicted changed pixels are counted separately. Identical adjacent source images above the caption trigger a fresh browser read of the WebGL canvas at both authored timestamps. A failed comparison identifies the camera for recapture. The original Low Arm contact study also supports recording and ZIP export when the local Three.js module is missing. That path checks the qualified model hash, the indexed validation and the selected recording. [Recording scope, controls and limits](../knowledge/handoffs/ASTRA-KNEE-BISECTOR.md#studio-recording-and-recovery)

Version 6 also encodes each camera twice. The second FFmpeg process receives the numbered PNGs in order through a pipe. Its MP4 must reproduce the delivery SHA-256, and its input digest must match the PNG sequence inspected for stale captures. A missing or different MP4 gets one encode retry from the retained images. A failed pose check still calls for a fresh camera capture. If a reviewer loses WebGL after opening a timed build or ZIP, the viewer pauses 3D and keeps the verified recording available. On restoration it redraws the selected pose. [Encode replay](../../studio/squat_encoded_captures.py) · [Measured failures and recovery](../knowledge/handoffs/ASTRA-TIMED-ENCODE-REPLAY.md)

When a receiver's media decoder rejects a verified timed recording, the reviewer can download those MP4 bytes and continue using 3D. The sender checks the archive on download. Confirmed video presentation determines whether the viewer can issue a saved-frame link. [Receiver behavior](../knowledge/handoffs/ASTRA-TIMED-ENCODE-REPLAY.md#reviewing-without-an-h264-decoder)

If the contact study directory is absent, a shared parent-build lock serializes
generation from the original MPFB proof. A missing original directory triggers
the same regression, generation, Blender export, capture and QA pipeline as
`studio/build.py`. Its private export must match the historical GLB, three
recordings and three stills before promotion. Regression tests tied to archived
hand runs report an explicit skip on an unprepared checkout. Installed runs
retain their fixture and integrity assertions. The contact builder stages
the full study under `work/squat-builds/`. The timed builder verifies the parent
and promotes the directory before producing a timed export. When an existing
study lacks only the model, it can recover the pinned bytes from a verified
camera archive and validate the remaining local evidence before restoring them.
The authoring page keeps the active job ID in its address and resumes polling on
reload. A completed request opens the asset through its validated build ID.
[Source-to-review verification](../knowledge/handoffs/ASTRA-SOURCE-TO-REVIEW.md)

The equipment continuation reuses the same viewer and procedural builders for a
three-item inspection catalog. `equipment_catalog.py` can rebuild its static
assets and thumbnails without invoking an exercise build. `equipment_paths.py`
keeps continuation artifacts under `outputs/equipment-library/`; the checkpoint
proof remains read-only. Catalog and browser lifecycle gates complement the
existing exported-mesh contact validator. See the
[equipment architecture](EQUIPMENT-USE.md#initial-reusable-catalog) for ownership.

The loopback Studio can also prepare the standalone dumbbell from a source-only
checkout. Its fixed-item builder reuses the catalog mesh exporter, verifies the
reviewed GLB, dimensions, nominal contact sites and license, then supplies a
fingerprinted inspection receipt. The equipment viewer reads that receipt
before opening the model. [Builder](../../studio/dumbbell_inspection.py)

The [athlete appearance benchmark](../../studio/athlete_appearance.js) loads pinned four-second Counterbalance GLBs into the same Studio scene. The saved athlete is the default and the relaxed and distal wrist versions are selectable comparisons. The [material derivative](../../studio/athlete_material.py) retains the source geometry and animation bytes and keeps the original highlight attribute as `_MUSCLE_HEAT`. A local [review recipe](../../studio/animation_recipe.py) binds exact variation, rig, normalized input, contacts, rights, outputs and review evidence to file hashes. Its engineering verdict applies to its recorded scope and human decisions stay pending. [Benchmark evidence](../knowledge/handoffs/SOL-MAX-REALISTIC-ATHLETE.md)

The [animation authoring page](../../studio/animation_authoring.html) uses the local Studio build worker and the existing animation recipe ZIP verifier for a traveling carry diagnostic. The [walking adapter](../../studio/locomotion.py) reads normalized Mesh2Motion leg directions and the same clip’s ankle trajectory, solves alternating heel-to-toe support on the MPFB sole, and writes standard local TRS tracks. The GLB records forward translation over one stride. Its start and end poses match after applying the stride’s translation. The [carry builder](../../studio/athlete_carry.py) binds the two dumbbell instances, sampled geometry, native and browser readbacks, two recordings and a poster to the recipe. The browser scrubs each recording at its presentation timestamps and verifies the portable archive before playing it. [Observed gates and reproduction](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-CYCLE-005.md)

The [animation recipe verifier](../../studio/animation_recipe.py) lists unsatisfied prerequisites when a recipe claims an engineering pass. Missing local evidence reports its recipe field and repository-relative path. A blocked draft may leave its rig and motion unset while its declared evidence still requires valid file bindings.

The authoring worker now [loads the pinned planted stride](../../studio/athlete_carry_loaded.py)
and transports two independently calibrated neutral grips by their named wrist
attachments. The builder changes cadence by replacing the key times and keeps
the original pose accessors. It uses the same grip hinge, carry geometry checks,
consumer probes, encoders and archive reader. The [transport check](../../studio/carry_loaded_geometry.py)
records retained patch faces and convex solid entry at each key and midpoint.
The archive carries the attachment provenance and the complete-grip failure
alongside the successful contact groups. The earlier carry ZIP remains readable.
[Loaded carry review](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-CYCLE-010.md)

The opt-in [Carry preflight](../../studio/carry_preflight.py) verifies the
planted parent's pinned motion and recipe, the partial bilateral grip study,
and a versioned set of current input hashes. It records the parent's verifier
and archiver identities separately from the installed tools. Its PASS covers
input integrity. The live builder still requires the sealed input set and
remains BLOCKED pending a new scoped build and measured qualification.

The [bilateral transport study](../../studio/carry_grip_stride.py) is a separate,
blocked derivative of the pinned Walk stride and its shorter control. It reuses
the two registered neutral hands, the reviewed four-row cross-hand repair and
the original wrist parents. Only the eight existing root, torso and leg nodes
may animate. Reopening reconstructs the document and payload before
[contact sampling](../../studio/carry_grip_contacts.py). Each side has two
independent references. The registered hand must keep the same finite wall
faces and analytic patches. The [qualification](../../studio/carry_grip_audit.py)
also replays the earlier four-patch attachment against its own original face
IDs. A pass on one reference cannot override loss on the other. Off-grid probes
supplement the original stance intervals. Neither derivative writes an
exercise recipe or enters Studio's worker or the consumer catalog.
[Measured transfer failure](../knowledge/handoffs/ASTRA63-CARRY-GRIP-20261216.md)

The private [carry skin study](../../studio/carry_leg_study.py) authenticates
those two grip exports. It fits one [bounded weight exchange](../../studio/carry_leg.py)
to alternate keys of the longer stride and applies the same field to the shorter
stride. This solver can transport bind tangents to orient the area penalty
where spatially varying skin weights have already inverted the posed face.
Existing flank fits keep their original reference. Only a new weight accessor
and diagnostic metadata change. The original slots, welds, sole witnesses,
hand shapes, joints, implements and motion remain fixed.

The [audit](../../studio/carry_leg_audit.py) checks the original and revised
regional masks, every incident edge and face, crossings, ground support,
consumer evidence and both grip references. Optional reuse of a pinned hand
inspection requires unchanged arm and hand positions, transforms and finite
pad scores, plus conservative separation of all moving triangles from both
implements before and after. It rejects any remaining incident crossing.
Neither path can clear the earlier face loss. The field is specific to these
two private derivatives. [Whole-body and transfer failures](../knowledge/handoffs/ASTRA63-CARRY-LEGS-20261216.md)
exclude it from the base MPFB skin and Studio.

The [held upper-body study](../../studio/carry_upper_study.py) adds a single
static position and normal target to those two reconstructed leg exports.
The [solver](../../studio/carry_upper.py) requires the same local pose below
`spine05` on every contributing joint path and a separate hand support.
It integrates midpoint skin transforms over welded edges, then restores
signed area and adjacent face constraints. The longer stride supplies the
field once. The shorter stride uses the same target bytes.

The audit's `--held` option accepts two pinned studies with fixed consumer
probes. It requires fresh hand measurements, preserves the earlier face
veto and reports whole-body strain separately from regional results.
Crossing tests include all triangles affected by either correction against
the body. [Both strides clear sampled strain](../knowledge/handoffs/ASTRA63-CARRY-UPPER-20261216.md).
The earlier contact loss, lack of a loaded take and failed moving-arm
controls keep the correction out of Studio, apparel and the consumer catalog.

### Authoring inputs and review receipts

The shared `fms-animation-recipe/1` contract binds local review inputs, contacts, outputs and approvals to file hashes after generation. The timed squat recipe is an executable timing input for a pinned parent. Carry and curl diagnostics consume prior sealed receipts as parent checks. [Recipe verifier](../../studio/animation_recipe.py) · [Squat timing](../../studio/squat_timing.py) · [Production milestones](../plans/ROADMAP.md#mpfb-production-milestones)

### Offline exercise films

The [private consumer contract](FNS-CONSUMER.md) joins a read-only FNS
`movementId` and equipment setup to an explicit Studio variation. The
[crosswalk](../../studio/fns_crosswalk.py) requires the exact source revision
and preserves unmapped slots. The [source adapter](../../studio/consumer_source.py)
checks the timed camera review, matching poster, contact and rights evidence.
The [bundle reader](../../studio/consumer_bundle.py) reconstructs the catalog
and manifest before issuing a self-contained playback page. The page uses
the existing frame transport and hashes the local ZIP and every member before
opening the recording. No Studio job, server, FNS checkout or WebGL is needed
for playback. This private export has no production selection or release path.

For a [complete Studio download](FNS-CONSUMER.md#receive-a-studio-download),
`receive` checks the trusted whole ZIP digest and both archive layouts, then
compares the included page with one generated by this checkout. It can publish
the three verified files together to a fresh folder. No archive-selected path
or executable is used. A missing decoded timeline registration vetoes the
recipe even when the caller requests no media probe.

The [decoded frame verifier](../../studio/consumer_decode.py) checks a separate
SHA-256 timeline for every registered MP4 at export and on explicit probe.
The [manual Chromium comparison](../../studio/consumer_planes.mjs) checks
the native decoded planes against the same timeline before RGB conversion.
The single-film and library pages share [independent continuous and paused
checks](FNS-CONSUMER.md#three-timing-checks). Only actual presentation callbacks
supply observations. Neither a frame count nor an archive digest qualifies playback.

An optional [inspection page](FNS-CONSUMER.md#inspect-decoded-frames-on-the-playback-device)
combines the existing ZIP reader with the native plane comparison. It uses a
freshly probed timeline and the same verified archive. Paused pixels, timestamps,
continuous submissions and decoder drops remain separate observations. The
local diagnostic download has no authority over selection or release.

The [authoring inventory](../../studio/consumer_inventory.py) separates local
source checks, sealed diagnostics and planned contact requirements. A
[recipe catalog](../../studio/consumer_recipes.py) can bind several verified
films to one workout key. Selection requires the exact key and film ID and
rechecks every catalog entry. The [plan coverage check](FNS-CONSUMER.md#authoring-and-exact-film-selection)
counts planned slots separately for each setup. Only the existing Studio
capabilities control Generate.

The [authoring catalog](FNS-CONSUMER.md#browse-variations-and-choose-a-private-batch)
joins the union of reference IDs and registered profiles. The offline page offers
checked Studio settings separately from exact workout film choices. Export
reconstructs the snapshot against the original inputs, verifies the selected
movement, setup, variation, film and model flag, then uses the ordinary batch
writer and receiver. A sealed diagnostic contributes evidence only.

The [optional film library](../../studio/consumer_studio.py) serves those
registered recipes on the authoring server. [Studio](../../studio/exercise_films.js)
checks the selected camera ZIP separately from export inputs. A saved place
selects the exact film and paused frame after a restart. If the installed ZIP
is missing or changed, a matching local copy can enter the existing review
receiver. Export still rereads the installed originals. The CLI and Studio
share the same export, readback and exact film checks. The browser offers
one [offline download](FNS-CONSUMER.md#studio-download-and-recovery) containing
the unchanged player, catalog and media ZIP. Missing evidence stops export
while the open recording remains available.

The [offline plan library](FNS-CONSUMER.md#offline-plan-library) groups the
unchanged media ZIPs for a complete recipe catalog. Its independent reader
reconstructs the whole set and checks the FNS lookup against a pinned digest.
An active day, one-based position, exact movement ID and setup, and explicit
film ID must agree. The [offline selector](../../studio/consumer_lookup.js)
resets playback when the selection changes. The original plan coverage
report still counts all source rows, including rest and optional days.

The [batch exporter](../../studio/consumer_batch.py) streams verified source
reviews into [bounded libraries](FNS-CONSUMER.md#export-a-complete-recipe-catalog).
It shares Studio's installed lookup or accepts a complete set of explicit
review and poster paths from the developer. It checks all parts against the
original recipe book and compares the reopened media measurements before
making the new directory available. An exact selection verifies every part,
then uses the ordinary plan selector and page writer. The complete book
counts each eligible workout position once across cameras and parts.

The [single workout export](FNS-CONSUMER.md#one-offline-workout) reuses this
selection and the v1 writer to produce a standalone page for one slot. It
keeps the verified movie, poster and notices. The rest of the plan and all
model bytes stay outside the page. A reviewer can save actual callback times
locally, including incomplete runs. The reader never accepts these reports as
evidence of eligibility.

The [installed workout files](FNS-CONSUMER.md#installed-workout-files) expose
plain MP4, poster and notice bytes to an offline reader. A pinned batch is
checked in full before publishing the video-only snapshot. Python and
JavaScript resolve the same original plan row and equipment, require an
explicit film ID and return checked bytes. Preserve text and logging if
the row, trusted pin or playback is unavailable. Production delivery and
human approvals remain outside this development path.

The [private session reader](FNS-CONSUMER.md#resuming-a-private-workout)
retains one original row, prescription, film choice and cache identity.
The host keeps the session digest and supplies independent current trust.
Each host resume reopens the installation. Withdrawal or a changed library
leaves only the workout text and draft field. The browser separately
releases the recording when hidden and requires a new presented frame on
return. Static copies have no remote withdrawal mechanism. This path does
not create a workout in the app or change either Studio builder.

The [local workout host](FNS-CONSUMER.md#persistent-local-withdrawal) keeps
one independent cache decision outside the media. It checks the host record
and marker on every launch, reopens the installation on each film request and
serves the session through a loopback page without embedded recordings.
Withdrawal replaces the active value. Reusing that host folder then returns
text only, including after a restart. Restoring old trusted storage or
opening a separate copy remains outside this control.

The optional [workout day view](FNS-CONSUMER.md#workout-day-view) adds the
ordered exercise prescriptions to a separately pinned host record. It keeps
one film decision. The browser opens the recording on request and keeps
each draft with its original position through close or withdrawal.
The offline session writer and day dialog share the [same controls](../../studio/consumer_session_panel.html).

### Exercise Studio on loopback

The optional [workout export page](../../studio/exercise_export.html) restores
catalog selections separately from build settings. The
[batch service](../../studio/consumer_studio_batch.py) shares the original
film locator, lock, selection compiler and measured batch exporter. It rechecks
the installed sources before releasing a download. The page plays the checked
MP4 and still directly from those bytes through the Studio recording controls.
See [the transfer and recovery contract](FNS-CONSUMER.md#studio-workout-exports).

The [research index](../../studio/exercise_research.py) joins the curated
variation, family, equipment and reference records for `GET /api/exercise-research`.
The [read-only source projection](../../studio/exercise_research_sources.py)
joins variation-owned references to publishers by source ID and URL. The
same checks apply to inventory, direct sampling and developer recipes. The
catalog builder's ID and inspection rules, tracked cache metadata and reverse
family and grip membership constrain the join. The browser checks separate
digests for source records and the displayed rows and labels. The API omits
media paths and remote links. A separate optional list resolves exact motion
profiles against the local packs and rights notices. The
[browser](../../studio/exercise_research.js) checks the combined source digest
and matches the candidate's exact reference IDs and hashes to the variation.
It rejects repeated assets, clip names or indices within a pack. A shared
family alone cannot attach push-up evidence to a kneeling variation.
The panel shows inspection depth, evidence gaps and pinned historical measurements.
It reloads on open. A failed motion check leaves reference search available.
Only the separately checked capabilities below authorize generation.

[Add Exercise](../../studio/README.md#add-exercise) compiles a source-only
`fms-add-exercise/1` recipe. Preparation checks the registered contact policy
and required surfaces before sampling. Source pack and rights notice failures
identify the affected input. A failed preflight produces no recipe receipt.
The [checker](../../studio/add_exercise.py) requires
both an independent diagnostic ZIP hash and an original Blender report hash.
It invokes the existing replay and archive checks, matches the selected source
and its rotation control to the pack, and reads measured gates from the
hash-checked reports. Its `fms-exercise-assessment/1` record keeps technical
integrity, blocked exercise status and pending human decisions separate.
The browser never reads an arbitrary run or promotes a diagnostic.

The [batch checker](../../studio/exercise_review_check.py) dispatches by exact
variation to the timed squat, carry or curl reader. A clip requires a separately
pinned assessment and full replay. The generic ZIP manifest alone cannot
establish movement identity. The checker reports per-review integrity, source
evidence and technical gates, counting distinct verified IDs separately.
It has no registration, publication or human approval path.

Direct source builds, inventory and Add Exercise use the same research
validation, unique reverse lookup and pinned pack-index and asset records.
The [Add Exercise workflow](../../studio/README.md#add-exercise) lists exact
diagnostic profiles, their source clips and contact and grip policies before
opening motion packs. Its batch command checks each selected profile and
reports preparation or reuse with its recipe SHA-256. Numbered progress goes
to stderr, and failed rows in the JSON manifest identify the source or
receipt phase.
A rerun compares the saved bytes with a freshly compiled recipe. A changed
receipt remains intact and that row fails independently.
The evidence check returns exit 1 on rejected or unavailable evidence and
reports the affected variation. Exit 2 from a completed check indicates
verified diagnostic integrity with exercise eligibility blocked.
The timed squat builder and receiver compare the same inherited provenance
against the selected parent. The carry receiver verifies the motion, Walk
reference, geometry and actual recordings for all four stride versions.
The v1 control has four poses and the later controls have five. Only v3
and v4 open in Exercise Studio. [Regression evidence](../knowledge/handoffs/ASTRA63-MOTION-SCALE-20261214.md#cycle-06)

The [clip intake](../../studio/motion_clips.py) resolves named assets against
the existing asset library, checks the local CC0 notice, pack, rig and selected
channels. The decoder and the filename-based `pipeline/motion.from_m2m`
consume the same verified bytes via a private snapshot. Intake checks the
original root convention, heading, 16 directions and projected roll before
restoring measured world pelvis travel. A bake replays the named clip and
its contact samples against the pinned target bind and patch indices. The
[MPFB adapter](../../studio/motion_clip_rig.py) starts at the frozen skin bind,
aims all 16 segments and bakes local TRS via the existing pose and export code.
The [decoded comparison](../../studio/motion_clip_geometry.py) measures separate
support patches, shape and loop errors. The [diagnostic receiver](../../studio/motion_clip_review.py)
binds schema, native and browser readbacks to a local recipe and ZIP. It always
keeps the exercise blocked. [Developer workflow](../../studio/README.md#add-a-source-clip-for-internal-review)
and [two-source results](../knowledge/handoffs/ASTRA63-MOTION-SCALE-20261214.md).

An optional [shoulder calibration](../../studio/motion_clip_shoulder.py) follows
the wrist fit. It checks the complete control GLB before editing two skin
accessors. The receiver reconstructs the expected field and replays the
original solve when sealing or reopening. The [edge diagnostic](../../studio/motion_clip_strain.py)
uses the original position accessor to recover historical edge IDs, then
separates rotation blending from changes in weight across each edge. The
existing geometry gate still measures edge lengths and triangle areas against
the reconstructed bind. A further opt-in [surface fit](../../studio/motion_clip_surface.py)
changes weights on the checked shoulder control. It uses Crawl for calibration
and fails to transfer cleanly to Jog. The [stress controls](../../studio/motion_clip_holdout.py)
remain outside exercise profiles and support policies. The direct solve also
supports Walk, Sprint and Meditate for transfer tests.
[Measured limits and commands](../knowledge/handoffs/ASTRA63-MOTION-CONTINUATION-20261215.md).

The [gait audit](../../studio/motion_clip_gait.py) compares a held-out
unloaded stride with the same direct MPFB export used by the skin controls.
It tracks each sole independently through flight, first touch and release.
Penetration fails support and keeps the whole-stance drift anchor until
the foot clears the floor. The original and exported skins share a clock
for signed floor crossings and fractional probes. A lower bound on drift
can rule out constant horizontal root velocity for a fixed stance. It
cannot certify a different trajectory or foot articulation. The
[Jog result](../knowledge/handoffs/ASTRA63-MOTION-SCALE-20261223.md#cycle-005--held-out-jog)
is a single-play engineering diagnostic outside the exercise catalog.

The source-only path measures the original skin before loading MPFB. The
isolated viewer can replay that exact action from the pinned pack, using a
separate 66-joint consumer plan and the same time and camera selection. The
163-joint export retains its own Blender and browser plan. Each plan includes
both sides of observed takeoff and landing boundaries and independent
quarter-key probes. The original whole-stance drift and adjacent-step limits
still apply. A second, denser trace follows each measured support vertex
from entry to exit of the floor band. Sparse snapshots can miss the entry
of a point that slides later in the same stance.

The separate [Blender source action comparison](../../studio/motion_clip_source_curve.py)
captures stock playback first. It adapts scalar rotation curves, checks the
imported keys after saving and reopening the scene, and compares both
evaluations to the untouched source. On the pinned unmerged sources it checks
vertex indices as well as bidirectional surface distances. The support clock
includes the exact float32 accessor times, nominal frames and off-grid probes.
The adapted scene is ineligible for the original-source assessment.

[Dense readback](../../studio/motion_clip_dense.py) requires the GLB and
source-curve report digests. The [Chromium runner](../../studio/motion_clip_dense.mjs)
seeks the actual viewer at both widths and checks that all world-space vertex
and sorted joint coordinates reproduce. The receiver compares these buffers
directly with Blender and the CPU decoder, retaining separate stock, adapted
and MPFB results. The diagnostic uses Three.js CPU skinning. Rendered checks,
video and the existing source assessment keep their own gates.

The optional [playback copy](../../studio/motion_clip_playback.py) starts
from that same isolated source and its pinned full clock. It retains the
binary prefix and all authored keys. Only LINEAR rotation intervals whose
ideal normalized chord exceeds a local angular target get extra keys. Each
added rotation follows the shorter arc at the stored float32 second. The
copy has a separate viewer mode, no assessment entry point and a distinct
receipt. Blender imports the same bytes at 24 and 192 fps before seeking
identical seconds. Near-key queries expose native frame snapping that the
support sweep misses. Skin and joint gates remain strictly below 10 µm.
The [review scene](../../studio/motion_clip_scene.py) carries the faster
timeline and must reproduce the entire measured position stream on reopen.
The original Blender comparison remains binding for source qualification.

The [floor audit](../../studio/motion_clip_contacts.py) also retains each
patch's signed minimum at every slip sample on both rigs. The reader
reconstructs the sample ranges from those minima. A jump needs bilateral
support around both flights. A stationary support must stay in band at
every tick. Neither an inactive patch nor an in-band vertex above a
penetrated minimum can count as a pass. The full-body grid and additional
probes independently test the remaining skin for incidental contact. A
stationary contact needs a whole in-band triangle with positive projected
area. These witnesses cannot establish pressure or load distribution.

The supplemental [event probe](../../studio/motion_clip_events.py) brackets
changes in the signed minimum of each patch, then decodes both rigs between
neighboring crossings inside a tick. A single coarse tick can hide a unilateral
phase. Tangencies and pairs of crossings within one interval can still go
undetected. These observations never certify continuous support.

The [source screen](../../studio/motion_clip_screen.py) checks the original
indexed surfaces at time zero and the authored end for each surviving take.
A seam at or above 10 µm rules out a direct repeat. Smaller gaps still need
review. A two-flight candidate incurs a second decode at 3,072 Hz, retaining
separate left and right clearance crossings, bilateral windows, penetration
and material slip. A coarse match never authorizes registration.

The experimental [rolling refinement](../../studio/motion_clip_landing.py)
requires an exact surface-fitted parent. It changes leg rotations and root
translation on the existing clock, using a material point's displacement
since contact entry and separate original left and right crossing times.
The recipe replays the initial control before reconstructing the derivative.
The [excursion check](../../studio/motion_clip_excursion.py) independently
measures the largest separation between any two samples of one uninterrupted
contact. A reversal can worsen that distance while entry drift improves.
The first fit exhibits this regression and stays out of the default solve.
[Landing evidence](../knowledge/handoffs/ASTRA63-MOTION-CONTINUATION-20261215.md#cycle-4--two-flight-landing)

After direct transfer, the checked profile selects a contact solver. The
[stationary solve](../../studio/motion_clip_support.py) fixes four endpoints
using bilateral reach and one root displacement. The [rolling solve](../../studio/motion_clip_flight.py)
integrates stance about the moving sole, preserves knee bend, and fades
corrections out by each flight apex. A measured landing between regular keys
can add a vertical root correction without retiming the source. Both solvers
use [distal cues](../../studio/motion_clip_distal.py) from the pinned rig
alongside the canonical 16 directions. Finger rays apply only to unloaded
hands. Reports retain the direct and solved direction errors separately.
Sampled geometry cannot certify load distribution, anatomy or technique.

The opt-in [stationary source path](../../studio/motion_clip_planted.py)
requires the authenticated planted, shaped and distal controls.
`--source-path` and `--ease-repeat` are mutually exclusive. Single play keeps
the opening hold and final extension at their source times. At every bake
key the solver matches the signed height of the hip midpoint relative to
the shoulder-to-ankle line. Near extension it uses both arm directions to
choose the elbow plane and shares a bounded fraction of axial roll with
the distal forearm. Each wrist keeps its original world orientation.
The geometry reader requires the same in-band vertex IDs as the four
original support patches at every slip tick. Replays regenerate those IDs
from the pinned parent. Source direction, strain, footprint, loop and
human review still have separate verdicts.

Sealing and rechecking rebuild the source and target geometry, including
all consumer input buffers, and compare the recording with a fresh encode.
The main diagnostic archive includes both rigs' 320 px views. Its recipe
binds a second stored ZIP containing the 960 px views and every recording
input. Both keep the 32 MiB per-archive limit. The dedicated reader rebuilds
the capture ZIP, compares the loose recipe and requires a trusted main ZIP
digest. The generic recipe reader alone checks only the main envelope.

The optional [wrist study](../../studio/motion_clip_wrist_fit.py) fits one
four-influence weight field to the two pinned control GLBs. It welds split
positions for calibration, holds neighboring vertices fixed and penalizes
edge strain, projected face collapse and sharp bends. The normal retargeter
still uses the original skin. Opting in reconstructs the complete control
GLB before replacing only its weight accessor in a fresh buffer. A changed
control, calibration, joint assignment or contact mask fails closed. The
dedicated replay applies the sealed fit and checks the resulting bytes.
Re-running the offline optimizer is a separate reproducibility check.
The wrist boundary, whole hand and full-body checks cover different
triangles. [Measured limitations](../knowledge/handoffs/ASTRA63-MOTION-SCALE-20261214.md#cycle-07)

The separate [source Blender probe](../../studio/motion_clip_source_native.py)
selects one original animation without changing its binary buffer. It
compares that action and a rotation-subdivided control with the same
source plan. Each gets its own verdict. Success of the control or MPFB
export cannot override a failed original. Version 2 stores Blender's evaluated
skin and joint heads for both actions. The receiver recomputes the errors
from those coordinates and reproduces a separate component interpolation
prediction from the original pack. Only the authored pose comparison sets
the original verdict. [Measured differences](../knowledge/handoffs/ASTRA63-MOTION-SCALE-20261214.md#cycle-08)

The [variation registry](../../studio/exercise_variations.py) supplies
`GET /api/exercises` and `GET /api/exercises/{variation_id}`. Its revision digest
binds the catalog and request versions, variation, action, exact equipment, settings,
source revision and review limits. It detects stale selections. The server authorizes
operations from its own registry and two explicit adapters. No client digest, path
or approval field can select a third builder.

Before showing controls the browser checks the four supported actions against
their exact server rows. For the two builders, `GET /api/exercises/{variation_id}/sources`
returns `fms-exercise-sources/1` with one check per squat arm path or one for
the carry. It reads the same parent records as the builders without preparing
assets or queueing work. A checked snapshot includes a count and SHA-256 of
the sorted compact JSON input record. A missing squat parent can require
preparation. An unavailable source disables generation for that selection.
The capability digest and saved settings remain independent of installation state.
An unavailable check can carry a fixed `problem` code for the first failed group.
The [client](../../studio/exercise_sources.js) owns the recovery text. A separate
`missing_tools` list reports observed absences of Blender, Node, the local Three.js
module, FFmpeg and ffprobe. This probe runs no commands. The worker checks tool
availability before a new shared build. ZIP playback and source comparison
remain independent of that probe. The cold squat counter counts only installed
base models whose bytes match the original, planted and selected arm path pins.

The [shared page](../../studio/exercise_studio.html) submits
`fms-exercise-request/1` to `POST /api/exercise-runs`. The [server](../../studio/serve.py)
serializes the timed squat and loaded carry through its existing worker.
`GET /api/exercise-runs/{run}` returns the request and current stage. On completion
it returns a review bound to the isolated delivery and verified archive. The browser
retains only a run reference, settings and fingerprints in the tab history. Returning
to a run rechecks the live job and delivery. Failure hides prior results.
The [tab history](../../studio/exercise_runs.js) separates a pending reference per
builder from the last completed reference per setting. A failed attempt drops
its pending reference and refreshes local checks. An expired ID is discarded
on a 404. Detailed build errors stay in the local server log. The page reports
the failed stage and the run prefix. [Recovery evidence](../knowledge/handoffs/ASTRA63-EXERCISE-RECOVERY.md)

Saved settings use the same five request fields as generation.
`POST /api/exercise-requests` validates the original JSON bytes and returns the
canonical request without scheduling work. The legacy `/api/squat-builds` and
`/api/animation-builds` handlers translate their fixed variation and historical
options through the same registry and queue. The timed cache keys, carry run
names and CLI arguments stay unchanged. The server owns the output location.
Completed Exercise Studio polls recheck the local sources, builder receipt and
delivery against the original job. A portable review checks its own packaged
evidence independently of the installed build inputs.

For a prepared generation or a [rebuild](../../studio/README.md#rebuild-and-compare),
the client adds `X-Exercise-Inputs-SHA256` to the same five-field request.
This optional precondition can only restrict a build. The server checks the
selected arm path or stride before queueing, again when the worker starts
and against the actual receipt on completion and later polls. A first squat
can still prepare a missing parent without that header. The original URLs
and settings files keep their existing formats.

Local reviews require the loose exports as well as the sealed ZIPs. Squat
checks the timed builder's file list and provenance. Carry checks the local
recipe and every referenced file against its verified archive. The browser
retains the original fingerprints during a rebuild. Its downloadable
`fms-exercise-comparison/1` records which model, recordings and poster were
present in the original view and which of those files changed. The two ZIPs
can contain different run records. The comparison is evidence only. Only
the ordinary request can launch a builder.

The [browser comparison](../../studio/exercise_sources.js) derives the input
digest from the verified provenance member. The timed squat adds its derived
motion and recipe to the input map. The comparison excludes those two entries
and retains the parent entries. Carry preserves the ordered motion input list.
A generated result requires a match. A historical ZIP can play with a separate
**Local match NOT VERIFIED** notice. [Input and action checks](../knowledge/handoffs/ASTRA63-EXERCISE-INPUTS.md)

The [loaded carry](../../studio/athlete_carry_loaded.py) stores the grip
transport filename relative to the motion file in `fms-carry-stride/4`.
The outer recipe retains the full run-specific member path. [Both carry
readers](../../studio/carry_review.py) bind the role map, external inputs,
notices and review limits to the measured recipe. Version 4 checks the complete
motion, model and geometry hashes. Only earlier version 3 studies need the
historical run-path comparison. [Rebuild checks and limits](../knowledge/handoffs/ASTRA63-EXERCISE-REBUILDS.md)

During a build, optional progress counts describe only the current stage.
The server counts numbered camera frames and the carry builder's comparison
poses with all three surface files in that run. Missing counters leave the
worker's stage in place. A file count never qualifies an export.

The catalog's `camera_archives` field distinguishes separate timed squat ZIPs
from the shared carry ZIP. Generated squat reviews check every member of both
camera packages against one receipt. Carry reviews check the two MP4 references
against the recipe and the recorded capture. The review's `alternate` field
identifies the second recording and its ZIP digest. Only a separate generated
ZIP needs a second download path. A single reopened squat exposes its own camera.
The [saved file picker](../../studio/exercise_downloads.js) accepts one carry
and one or both squat recordings. It matches actual ZIP bytes to separately
selected checksums before any upload. Each goes through the existing portable
receiver. For a squat the receiver returns `shared_files_sha256` over the
sorted compact JSON table of all validated members except the camera MP4.
The table includes the model, motion, notices, measurements and the media report
for both cameras. It excludes the manifest itself. Only matching evidence can
share a player. The browser checks the returned member ranges before offering
the selection and checks file hashes again when opening a review. The selection
lives only in the page. Neither history nor the server stores a collection.
The [recording player](../../studio/exercise_recording.js) drives one 3D model
from the presented frame. Its local frame link carries the variation, ZIP digest,
camera, zero-based index and optionally the athlete's left or right hand. The
[3D viewer](../../studio/exercise_preview.js) translates the camera and orbit
target by the displacement of the selected MPFB middle-finger base joint. It
uses the existing renderer, mixer and model. A fresh view resets the orbit.
Reopening requires a user-selected ZIP and a matching camera and frame within
the verified duration. A saved checksum supplies one digest and a display name.
It never resolves a path or replaces a frame link's expected digest.

`POST /api/exercise-reviews` checks stored squat and loaded carry ZIPs against a
separately supplied SHA-256 and exact variation. It returns verified member byte
ranges without extracting files. The optional [fresh receiver check](../../studio/exercise_downloads_smoke.mjs)
compares the two-camera frame samples, joint positions and re-downloaded files with
the original authoring journey. Exercise Studio, the timed viewer and the
standalone CLI use the same [portable squat checks](../../studio/squat_portable.py)
for attribution, marked poses, eight native samples, measured errors, browser
coverage, camera pixel gates and reviewed study hashes. Only recognized legacy
builders may omit a frame report. [Journey readback](../../studio/exercise_journey_check.py)
reopens the actual downloads, decodes both MP4s and compares browser samples
with the exported skeleton. Carry exit 2 requires a sealed **BLOCKED**
diagnostic. Curl uses its own read-only receiver. High-bar has no build or media
path. [Operations and limits](../../studio/README.md#exercise-studio)

The [curl receiver](../../studio/curl_review.py) reopens the measured right-arm
diagnostic using the existing recipe ZIP verifier and a separately supplied
archive SHA-256. It cross-checks the archived rig, implement, component notices,
geometry, consumer reports and media. The [review page](../../studio/curl_review.html)
checks the ZIP digest and member byte ranges. Before playback, the
[browser](../../studio/curl_review.js) checks the study table against its own
pinned digest, selects the study by model SHA and compares the local recipe,
media, motion, camera and capture with that study. Older replies without
`fms-curl-playback/1` fail closed. Qualifying another study requires updating
the browser pin as well as the Python table and testing both receivers.
Reviewers can upload from the evidence library or
launch a loopback read-only session that verifies the ZIP before listening and
serves that snapshot. Both paths use the same receiver and
playback code. The material-elbow archive links the measured fold to its motion
record and the nearest recorded frame. Curl generation stays blocked by the arm
gate in the build API.
[Loopback server](../../studio/serve.py) · [Verified read-only and file-picker replay](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-EVENING.md#cycle-009--read-only-studio-curl-review)

Six shaft patches remain seated through the sampled full-range right curl.
Studio's traveling carry still uses four patches per wrist. The separate
six-patch stride loses earlier contact faces. The unloaded distal wrist uses
localized weight transfer. The loaded curl adds an elbow surface that preserves
the wrist and shoulder while clearing sampled edge compression and proper
crossings. The fold relaxation passes the finer sampled elbow checks. The
portable receiver binds the updated recording to its exact GLB and report.
Generation remains blocked while the peak elbow contour and movement path
await resolution.
[Hand interaction](HAND-INTERACTION.md#fold-relaxation-across-a-baked-curl) · [Cycle 011 evidence](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-CYCLE-011.md)

## Current limitations and non-goals

The local [evidence library](../../studio/review/index.html) selects existing MPFB proofs and standalone equipment. The repository root opens this static page. Saved renders, videos and interactive views have independent availability checks. Reference notes open as text. The page labels the recorded check while local file verification is pending. **Save packet** hashes the selected source and outputs on demand, checks the recorded verdict and model identity, and displays the result recorded in the downloaded metadata-only JSON. Equipment fragments open the matching implement through the gallery’s existing selection and disposal logic. The packet includes the generated metadata required by the viewer, the local route for the selected example and any affected file paths. Changed or unavailable evidence yields **NOT VERIFIED**. The browser loads ES modules through ordinary JavaScript URLs on the local HTTP server. [Packet exporter](../../studio/review/packet.js) · [Reviewed fingerprints](../../studio/review/reviewed-files.json) · [Verified reviewer workflow](../knowledge/handoffs/STUDIO-NEXT-PRODUCT.md)

Both squat proofs also offer a [review setup](../../studio/review/setup.html). A reviewer selects a stored camera recording and playback rate. The browser displays the verified MP4 bytes, then rereads the evidence before downloading a metadata-only `fms-review-setup/1` manifest. Its SHA-256 revision covers the presentation, nested review packet, ID mapping, licensing and additional evidence. A failed check clears the preview and blocks the manifest. The original asset generators and technical/human approval gates own their respective results. [Manifest implementation](../../studio/review/setup-manifest.js) · [Stage 2 verification](../knowledge/handoffs/STUDIO-NEXT-AUTHORING.md)

The bodyweight viewer also opens an isolated [low-arm contact study](../../studio/?fixture=bodyweight-contact).
Its [builder](../../studio/squat_contact_build.py) calibrates a normalized motion against the original MPFB export and runs the same Blender exporter, glTF, motion, browser and media checks. The additional gates measure both feet, the standing reversal and distal-arm clearance on the exported skin. Selecting Front or Side chooses the recording packaged with the same pose and model. The local ZIP includes the GLB, normalized motion, recipe, review evidence, component notices and a member hash manifest. Movement, anatomy and redistribution remain unapproved. [Measured comparison and reproduction](../knowledge/handoffs/ASTRA-SQUAT-CONTACT.md)

The [counterbalance builder](../../studio/squat_counterbalance_build.py) reads
the verified low-arm pose source and changes the shallow upper-arm swing and
forearm reach. It checks the resulting Blender export against the parent at
matched phases, including individual proximal skin crossings. The contact view
links to the comparison once a qualified local bundle exists. The timed builder
can generate this parent locally from the contact study. [Evidence and limits](../knowledge/handoffs/ASTRA-SQUAT-COUNTERBALANCE.md)

The experimental pelvis derivative reads the pinned counterbalance GLB and refits four existing skeletal influences per changed vertex. Its bind geometry, animation accessors and skeleton retain the original IDs. Indexed native and browser readbacks and fixed-plane sections identify the result by GLB hash. [Generator](../../studio/squat_pelvis_skin.py) · [Verification and review](../knowledge/handoffs/ASTRA-PELVIS-SUPPORT.md)

Residual skin studies start from that verified pelvis export. An incident face has at least one edited skin row. The residual audit tests every incident face against both its edited neighbors and the rest of the body, including pairs with both faces outside the original proximal mask. It separately reconstructs the fixed-mask counts from the hash-pinned pelvis pair history and checks exact positions on every untouched row at every sample. The retained abdominal derivative also checks individual shading corners and crease flattenings against both controls. [Collision audit](../../studio/squat_residual_audit.py) · [Abdominal and knee results](../knowledge/handoffs/ASTRA-SQUAT-RESIDUALS.md)

The posterior knee study uses the retained abdominal derivative as a control. Its two independent material fields preserve the femoral and tibial weight totals at each weld. At a fixed pose this makes position affine in the two support strengths before float32 packing, so a strict triangle piercing can be bounded over a whole rectangle of strengths. [Field implementation](../../studio/squat_knee_support.py) · [Bound and exported evidence](../knowledge/handoffs/ASTRA-POSTERIOR-KNEE.md)

The flexion-bisector experiment adds two leaf joints to the original hierarchy. For collision and dense-shape comparison the verifier adds the same unused leaves to a copy of each control, checks the original bytes and skin, then applies the same-rig gates to both exports. The retained abdominal control and production recipe parents keep their original rigs. [Measured rejection and strength bounds](../knowledge/handoffs/ASTRA-KNEE-BISECTOR.md#knee-support-rejected)

Each **Save packet** reads the current fingerprint list. If that list disappears after the page opens, the downloaded packet identifies it and records the files with unknown expectations. Saving again after restoration refreshes the verdict. When a gallery selection changes, its address and evidence link follow the request immediately. The canvas, item controls, guidance and approval details become visible once that model loads. [Integration checks and downloads](../knowledge/handoffs/STUDIO-NEXT-MORNING.md)

The separate [visual reference library](../../reference-library/INDEX.md) stores
internal research as JSON, CSV and Markdown with source links, explicit visual
inspection limits and unreviewed status. Its equipment configurations and grip
IDs are research entities, not executable pose recipes or automatic mappings to
`equipment-catalog/1`. Downloaded media remains in the ignored local cache; no
animation importer or new runtime framework is introduced. See the [integration guide](../../reference-library/integration-guide.md)
for the boundary between research, technical validation and human approval.
Curated equipment-alternative groups preserve available choices for a future
workout slot while keeping each variation's grip and configuration distinct.
Sampled visual evidence carries frame/page locators; rejected media matches are
retained as exclusions rather than promoted to animation input.
Complementary references can carry a limited evidence scope, such as chair-seat
support from a sit-to-stand with different arms. Their observations do not
silently replace the catalog variation's setup or establish a complete cycle;
see the [batch 03 review](../../reference-library/batches/batch-03-review.md).
The [batch 04 review](../../reference-library/batches/batch-04-review.md) adds
matched chair phase samples while separating decoded-frame alignment from a
player's reported seek time. Sample coverage still does not imply continuous
motion review or executable timing.

- Synthetic squat is an engineering fixture, **not** approved exercise instruction.
- Heatsy shoulder/back attachment, hip compression and knee attachments remain visually unacceptable. The historical 35 mm repair exits **2** and fails its strict Blender parity check. The two-thigh basis and isolated sartorius derivatives pass native parity. New surface crossings reject the sartorius attachment.
- The standard GLB does **not** encode Blender's preserve-volume modifier; its diagnostic improvement is not an exported fix.
- Browser GPU profiling does not validate Android/iOS performance.
- There is no nontechnical exercise editor, workout composer, production publication pipeline, versioned release contract or Flutter consumer.

## Proposed future seams (not implemented)

```mermaid
flowchart LR
    Catalog["Exercise family + variation recipe"] --> Build["Existing local render worker"]
    Build --> Review["Rights, QA and human signoff"]
    Review --> Bundle["Versioned asset bundle"]
    Bundle --> Peek["Quick Peek video"]
    Bundle --> Detail["Detailed GLB viewer"]
    Workout["Workout: ordered variation references + prescription"] -. references .-> Catalog
```

**Exercise family** = squat; **variation** = bodyweight/goblet/dual-dumbbell technique; **workout** = a schedule or set/rep composition referencing variation IDs, not a new animation. Camera/muscle colors are presentation presets, not new techniques.

The private film format covers variation and model identity, timing, equipment,
file hashes, provenance, QA and outstanding approvals. A production release
format, signed distribution, character muscle selection and Flutter playback
remain proposed.

## Change rules

Change one boundary at a time. Keep OpenGym/MPFB and Heatsy paths separate, never degrade canonical assets to improve one experimental model, never remove anatomical identifiers for convenience, and retain failed evidence. For long-lived design choices create a short [ADR](DECISIONS.md); for the next experiment use [NEXT-SLICE](../plans/NEXT-SLICE.md).

The user-approved [batch 05 scope](../../reference-library/batches/batch-05-review.md) prioritizes broad exercise-family coverage with a few variations and linked visuals for Codex retrieval. Fine-contact investigation is demand-driven; entity separation and human approval gates are unchanged.

The [local reference cache](../../reference-library/local-media-policy.md) now stores user-requested third-party originals and automatic frame previews under ignored `work/reference-media/`. Tracked manifests preserve attribution, hashes and paths; cache availability never promotes movement/visual approval. No model pipeline is changed.

The read-only `reference-library/tools/lookup.py` adapter emits one exact variation
packet or an explicitly grip-only research packet. It resolves configuration and
source ownership, verifies local original/preview hashes, and retains inspection,
conflict and approval metadata. Name/equipment/grip searches return bounded summaries
for deliberate selection. It does not map research IDs into executable techniques.
`prepare_goblet.py` reads the preserved equipment screenshots and verified cache;
its private contact sheets and comparison JSON record input/output hashes and
camera/phase mismatches. Observations and proposed adjustments remain separate;
there is no pose generation or animation write path. See the
[workflow](../../reference-library/packets/README.md) and [review](../REFERENCE_INTEGRATION_REVIEW.md).

## Diagnostic motion boundaries

The [flank study](../../studio/motion_clip_flank_review.py) consumes four pinned MPFB parents outside the exercise build. Its [pose function](../../studio/motion_clip_flank.py) shares six sparse position and normal fields across clips. Only Jump and Pushup enter calibration. Victory and Swim are unqualified skin controls. The copy retains the skeleton, skin, TRS tracks, four elbow targets and every original weight key. The [local audit](../../studio/motion_clip_flank_audit.py) reconstructs the derivative and tests every incident edge and face against its parent at the same instant. A smaller union of failures can hide new tears. Keep the [failed transfer](../knowledge/handoffs/ASTRA63-MPFB-FLANK-20261216.md) out of exercise profiles, sealed archives, consumer recipes and default playback.

The separate `fms-flank-parity/1` browser job requires a blocked study receipt and permits only the MPFB lane. It cannot supply source parity or replace the two-lane diagnostic. The ordinary builder and multi-asset preflight now require the exact frozen shape fit before starting toe roll or digit projection. Historical archives still require their own tool revisions.

The [leg study](../../studio/motion_clip_leg_review.py) replays the original diagnostic parents and the frozen flank fit. The [lower-body solver](../../studio/motion_clip_leg.py) reuses the welded surface objective with either a scalar foot-to-shin weight exchange or three-component displacements driven by hip and knee bend. It preserves toe weights, skin slots and support membership. A row in the foot mask can be above the ankle crease, so independent checks must still compare actual contact trajectories and floor-band membership. Each pose field stays off for the entire take if either side exceeds its calibration coverage. The fixed ankle skin is always stress-tested, with extrapolation recorded explicitly. No control has qualified exercise contacts.

The study retains all parent elbow knots, spaces crowded additions within each original interval, and rechecks the original and revised skin operators separately. The `fms-leg-parity/1` browser job requires its own blocked receipt and fit digest. [Cycle 13 evidence](../knowledge/handoffs/ASTRA63-MPFB-LEGS-20261216.md) separates the continuous driver, the exported GLB, each native import and the surface at matched times. An improvement in total edge counts cannot clear a new local failure. Keep this path outside Generate, sealed archives, apparel and consumer registration.

The optional [directional ankle study](../../studio/motion_clip_ankle.py) keeps the pinned parent weights. It fits five sparse position and normal fields per side to synthetic rotations about the bind pivot. The objective uses transported bind tangents to detect a fold that was already inverted. The signed driver uses foot rotation relative to the distal shin. Preserve both the previous exercise coverage report and the separate synthetic rotation limits. An outlying pose can be measured as a stress test only. No stress control has a qualified contact policy.

Use `calibrate-ankle` and the explicit `--ankle` fit on both export and audit. The [leg replay](../../studio/motion_clip_leg_review.py) retains the existing packed leg keys and appends the directional channels. The `fms-ankle-parity/1` reader requires a matching blocked `fms-ankle-study/1` receipt. Check actual morph displacements before skinning the complete foot mask, including the instep. Keep interpolation error against the continuous driver separate from disagreement between readers of the packed file. The [Cycle 20 measurements](../knowledge/handoffs/ASTRA63-MPFB-ANKLE-20261216.md) retain both failures and the whole-body and support vetoes.

The optional [knee study](../../studio/motion_clip_knee.py) calibrates both sides against the MPFB bind mesh and inverse-bind pivots. Use `calibrate-knee` and pass `--knee` with `--ankle` on replay. Retain parent knots, replace the legacy bend contribution and keep the adaptive subdivisions for the new field. The blocked `fms-knee-study/1` and `fms-knee-parity/1` receipts distinguish this experiment from the ankle baseline. Keep the original exercise coverage and the synthetic rotation bounds visible. Check new intersections with the thigh, calf and surrounding body independently of surface stretch.

The [Blender comparison](../../studio/motion_clip_sampled.py) records stock 24 fps playback before testing [direct sampling](../../studio/motion_clip_sampler.py) on an isolated, unsaved import. It evaluates local bone keys in the imported basis at the authored seconds and reads shape weights from the glTF sampler. Blender evaluates the armature and mesh for both passes. Retain the strict stock gate, scalar key losses and full indexed maxima even when the second pass agrees. [December 23 evidence and limitations](../knowledge/handoffs/ASTRA63-MOTION-SCALE-20261223.md)

Body-key probes cap the near-key offset at one eighth of each accessor
interval. Closely packed timestamps therefore receive samples on the
intended side of both keys without changing the authored clock or error limit.

With `--timeline`, the comparison also drives a factory Blender scene in
reverse seek order through `frame_change_pre`. It reads the integer frame
and subframe separately at 24 fps, interpolates the imported local rotation
keys on the quaternion arc and reads the original scalar sampler. The
armature modifier evaluates the resulting skin. Detaching restores the
stock actions, slots and NLA flags. A pinned passing timeline receipt can
reopen that unapproved preview in a fresh process. The handler is transient.
The stock import and any missing keys remain separate release checks.

The [wrist study](../../studio/motion_clip_wrist.py) measures the hand turn
relative to the forearm in the inverse-bind palm frame. Three sparse
position and normal targets per side separate extension, flexion and
off-axis contraction. Jump and Pushup supply the fit. Walk tests transfer
with its own wrist weights. Recheck the welded crease and adjacent
triangles, the existing palm and toe patches, and the rendered hands at
both widths. The study has no Generate route or contact qualification.

The [landing study](../../studio/motion_clip_touchdown.py) reads each foot
independently from the original CC0 skin. It transfers heel and forefoot
height differences to the pinned wrist study, then refines pitch against
the first contacting region after float32 packing. Root translation and
existing ankle weights follow the change on the original key times. The
audit reopens the GLB, compares the independently bisected clearance
brackets and records the original penetration, complete sole faces,
rolling contact, whole-stance drift and loop gap separately. A matching
crossing establishes neither pressure distribution nor a usable loop.

The [indexed reader](../../studio/motion_clip_sampled.py) applies the
original shape sampler before skinning selected material rows. The
stationary wrist audit uses it to check both palms and both toes against
the original planted vertex IDs, complete projected faces and initial
horizontal anchors. A replacement vertex invalidates the patch even if
the number of vertices stays constant. Both studies remain private and
single-play. See the [contact results](../knowledge/handoffs/ASTRA63-MOTION-SCALE-20261223.md#cycle-009--landing-order-and-planted-support).

The optional [digit projection](../../studio/motion_clip_distal_fit.py) authenticates each complete, shaped control before removing remote shin or forearm weights from digit-majority vertices. It keeps the local proportions, welds, measured support sets and original wrist witnesses. A changed threshold membership remains visible in the receipt. Geometry reconstructs the expected skin independently from the parent fits. The optional stationary entry integrates a smooth speed ramp only in the source hold, re-solves reach from the earlier four-anchor control and recomputes the elbow driver. Replay derives both options from the receipt. Compare velocity on both sides of every transition key as well as across the wrap. [Measured limitations](../knowledge/handoffs/ASTRA63-MOTION-CONTINUATION-20261215.md#cycle-11--digit-weights-and-pushup-entry)

The [rolling toe derivative](../../studio/motion_clip_toe_roll.py) scales the rising stance cue from measured source and target lever arms. The [review reel](../../studio/motion_clip_reel.py) shows short support events omitted by normal playback. The [scene comparison](../../studio/motion_clip_scene.py) checks both the armature action and shape action after reopening. These are diagnostic options. Keep stock reader failures, brief contacts, whole-stance drift and entry slip separate.

The shared motion review preserves its default solve. The optional [planted derivative](../../studio/motion_clip_planted.py) checks its exact four-contact parent, retains source times and inserts keys only in the initial hold and final interval. The stationary support solve is shared with the parent. Review replays the selected flags and records new measurements independently of source floor and stock Blender results. A closed position does not imply matched velocity or acceptable skin. The [forearm experiment](../../studio/motion_clip_forearm.py) consumes matched control and planted exports outside packaging.

For two-flight motion, crossing transfer can run separately from the rejected horizontal fit. Keep per-foot order, whole stance, entry displacement and pairwise excursion distinct. [Cycle 5 evidence and limits](../knowledge/handoffs/ASTRA63-MOTION-CONTINUATION-20261215.md#cycle-5--planted-repeat) include off-grid disagreements and independent wrist and elbow regressions. Both paths remain blocked for authoring.

The [source screen](../../studio/motion_clip_screen.py) authenticates the inventory and samples the two original skins. It can rule out a contact pattern at a key, then checks every bake interval for remaining bilateral candidates. A null exclusion leaves an action for review. Penetration, anatomical interpretation, contact stability, exact reference and rights evidence remain separate. Screening cannot create a profile or dispatch a build.

The [elbow experiment](../../studio/motion_clip_elbow.py) runs after the pinned contact controls. A scalar per welded point shifts weight between the two existing bones on each side of the joint. The objective includes edge length, area and orientation relative to a constant-weight tangent frame. Replay checks the exact parent and calibrated rows. A stress test compares the same transfer against the directly transported surface control. The separate [intersection audit](../../studio/motion_clip_intersections.py) checks incident triangles against the whole skin, retains disagreements between the two proper intersection tests and tracks newly intersecting pairs at each time. A clean sampled area result cannot establish clearance. [Cycle 6 rejection](../knowledge/handoffs/ASTRA63-MOTION-CONTINUATION-20261215.md#cycle-6--third-source-screen-and-elbow-transfer)

The [second elbow fit](../../studio/motion_clip_crease.py) also reaches points on either side of the fold that have only one hinge influence. It may fill a vacant skin slot with the missing same-side hinge bone. It preserves other influences, bind geometry and animation. Calibration penalizes abrupt changes of surface direction and brings the two sides apart in deep flexion. Sprint now contributes to calibration. Swim_Fwd is a held-out stress control. Both fit versions require their own exact receipts. Neither is a default.

The [local feasibility check](../../studio/motion_clip_crease_limits.py) bounds each endpoint's static transfer using neighbor lengths that currently pass. It bounds the largest possible remaining edge length at each sampled pose over an enclosing rectangle. An upper bound below half length excludes that isolated repair with fixed neighbors. Other edges are undecided. This test cannot certify clearance, pose quality or a coordinated change to several vertices. [Cycle 7 evidence](../knowledge/handoffs/ASTRA63-MOTION-CONTINUATION-20261215.md#cycle-7--elbow-clearance-across-motions)

The experimental [pose corrective](../../studio/motion_clip_corrective.py) retains the second fit’s skin. It solves neighboring elbow displacements together in bind coordinates. Each arm has two sparse glTF targets for opposite bend directions. A single weight channel samples the signed relative bend at every original key. Bind weights are zero. [Playback](../../studio/motion_clip_shapes.py) interpolates those stored values and applies position deltas before skinning. Verification reconstructs the extension on a copy of the parent and checks the original controls and appended bytes. The contact audit excludes any overlap with affected points. The default export and the strict checks for ordinary clips remain in place.

Fresh corrective exports also locate sign changes by bisecting the decoded hinge turn. The weight sampler alone gains a clock when a reversal needs extra keys. Nearly simultaneous left and right changes share a sample evaluated at its stored float32 second. Old shared-clock files retain their own reconstruction. Dense readback includes the new seconds, adjacent midpoints and nearby support ticks. Sealing still requires byte-for-byte replay of the current producer.

The [separate driver audit](../../studio/motion_clip_driver.py) measures the skinned difference between the continuous pose function and the sampled weights. It can add keys where the bend changes sign in a research copy. This is a different question from agreement among readers of the same GLB. The copy cannot replace a sealed export. [Cycle 8 measurements and adoption blockers](../knowledge/handoffs/ASTRA63-MOTION-CONTINUATION-20261215.md#cycle-8--pose-driven-elbow-correction)

## Versioned movement-family preflight

The [family acceptance CLI](../../studio/exercise_family_acceptance.py) reopens a
factory29 diagnostic using an independently recorded retarget manifest digest.
It regenerates source intake, checks the exact FNS candidate and artifacts,
and requires a lowercase SHA-256 for every evidence file it reads. It decodes
the MPFB mesh and animation clock directly from the verified GLB bytes. It
replays body strain, support geometry, anatomical landmarks, material slip
and the surface seam.
An optional pinned Blender report is checked against the full sample schedule
and the strict sub-10 µm bound.

The optional local media review is a canonical stored ZIP containing
`capture.json`, `diagnostic.glb`, `recording.mp4` and `poster.png`. Its capture
record binds the exact independently pinned retarget manifest, GLB, motion and
source receipt, plus the recording and poster hashes and presentation view.
The standalone receiver accepts `--media-run` with `--media-sha256` to read
`outputs/factory29-<media-run>/<variation>/family-review.zip`. Source,
manifest, GLB and native report paths still come from the original run.
Without `--media-run`, the receiver reads the ZIP from the original retarget
directory.
Reopen checks the complete video clock,
decoded frames and poster correspondence. Capture provenance depends on the
independently recorded ZIP digest. This diagnostic checker returns exit 2 for
an intact review with engineering still blocked and exit 1 for invalid evidence.
The standalone receiver can also verify an existing Chromium report with
`--browser-sha256`. By default it reads `browser.json` from the retarget
directory. With `--browser-run` it reads the report from the named factory29
capture run. It checks the GLB and parity-plan hashes, the full scheduled
skin and joint measurements at 320 and 960 px, and both playback endpoints
against the decoded GLB clock. Each distance must be finite, nonnegative and
strictly below 10 µm. With `--khronos-sha256`, the standalone receiver reads
`diagnostic.glb.gltf.json` from the retarget directory and binds it to the
decoded GLB bytes. It checks that the issue list is untruncated, all four
severity counts match the list, there are zero errors, and every warning has
an explicit disposition. The report exposes each warning and its disposition.
Omitting the pin leaves Khronos `NOT VERIFIED`. Khronos conformance, browser
parity and human approvals remain separate. The
[shared review batch receiver](../../studio/exercise_review_check.py) accepts
family diagnostics alongside its existing ZIP and assessment inputs. The
family input requires independent manifest and source receipt hashes. Each
verified row returns the exact source revision and independently replayed
gates. A verified blocked row counts toward both the verified and blocked
totals, and a rejected row makes the batch exit 1.

The [exercise intake CLI](../../studio/add_exercise.py) compiles an exact source
profile and its family policy before export. Its opt-in batch mode binds the
checked source, normalized clock and motion, CC0 notices, MPFB bind and mapping,
and the support rules the diagnostic adapter expects. A receipt can be reused
only after current input checks reproduce its bytes. It records the checks
that still need measured contact, skin and export evidence and leaves human
review pending.

The read-only `screen-source` route checks one exact action name against the
pinned Mesh2Motion packs before family intake. Its report binds the reference
packet, source and rights identities, exact match structure when available,
and verified MPFB bind. It exits 2 with a movement compatibility blocker
even when the action is structurally readable. Integrity errors exit 1.
Forearm plank is the first reference and support policy for this screen.

The [Exercise Factory receipt CLI](../../studio/exercise_factory_batch.py)
lists the exact diagnostic source, family and equipment choices and prepares
receipts under `outputs/factory29-<run>/`. Repeating a run rechecks current
source, rights and rig inputs before reusing byte-identical receipts.
For a multi-exercise intake, pass the exact IDs together in one invocation.
This shares process startup and dependency imports across the rows while
running the same validators for each receipt. The
[December 29 benchmark](../knowledge/handoffs/EXERCISE-FACTORY-20261229.md#developer-intake-benchmark)
measured the fresh and verified retry paths against separate invocations.
`prepare-batch <run> <exact IDs...> --dry-run` compiles and checks the same
inputs in temporary scratch space and reports which rows would be prepared,
reused or blocked before writing any receipts. Save the stdout JSON from a
write run and record its file SHA-256 to resume with the same run and ordered
IDs plus `--retry-report <file> --retry-sha256 <digest>`. Resume sends only
previously failed rows to the writer. It revalidates successful rows against
current inputs, the previous report and the on-disk receipt. Stale or missing
successful receipts surface as row errors. Progress goes to stderr, and the
stdout report preserves selection order with counts and a scoped
`PASS`, `PARTIAL` or `FAIL`. These statuses cover receipt integrity or preflight.
Engineering stays `BLOCKED` with human review pending. The
Studio research drawer lets authors filter for recorded diagnostic
assessments and displays source checks separately from MPFB geometry checks.
Each historical assessment identifies the measured GLB by SHA-256. The
factory receipt command checks current source inputs, and Generate remains
unavailable for the two source candidates.

The `prepare-batch --family-recipe --retarget` mode accepts Pushup and
Jumping Jacks and writes to `outputs/factory29-<run>/`. The batch checks each
family receipt before dispatching the existing MPFB solver. A separate retarget
manifest binds the original receipt, decoded GLB, sampled geometry and source
evidence. Diagnostic integrity can pass while the measured contact, strain
and loop gates fail. A retarget manifest has no authority to qualify a
movement or supply media to Studio Generate or the FNS consumer catalog.
See the [retarget handoff](../knowledge/handoffs/EXERCISE-FACTORY-20261229.md)
for reproduction and the shared receiver command.


The December 28 diagnostic family receipt and recovery notes distinguish
receipt integrity from engineering qualification. The source gate selects and
checks Node 22 explicitly; an older sealed Carry review is portable, but
live generation/delivery requires the original exact input revision or
fresh requalification. See the [factory recovery handoff](../knowledge/handoffs/EXERCISE-FACTORY-20261228.md#stopped-run-recovery-december-28-evening).
