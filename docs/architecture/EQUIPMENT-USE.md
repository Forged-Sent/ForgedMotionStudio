# Equipment inspection, use and guidance

This is a separate experimental MPFB proof authorized by the equipment-use
request. It does not approve the Heatsy deformation work or supersede its gates.

## Three independent levels

1. **Inspection:** a catalog entry describes equipment geometry, supported
   configuration, named contact frames and compatible variations. Its standalone
   GLB can be loaded and rotated without loading an anatomical character.
2. **Use demonstration:** a variation combines a movement source, character rig
   adapter, equipment asset and explicit attachment/kinematic recipe. The goblet
   recipe must alter arm/hand posture; equipment substitution alone is not a
   technique definition. Its baked GLB contains the synchronized character and
   implement for playback in ordinary consumers.
3. **Guidance:** camera presets, setup text, direction indicators and optional
   form notes are presentation metadata. They do not alter skeletal motion or
   claim clinical/instructional approval. A separate MP4 page loads no 3D code.

The first proof uses the existing synthetic squat and MPFB asset. The standalone
dumbbell and demonstrated dumbbell reuse the same procedural geometry. An
exercise change does not require designing new equipment geometry. Inspection
configuration is explicitly separate from the fixed configuration of a tested
demonstration; changing dimensions cannot silently invalidate its contacts.

## Initial reusable catalog

The continuation from `ad14fa7` adds dumbbell, kettlebell and barbell inspection
assets through `studio/equipment_catalog.py`. It calls the existing procedural
builders; it does not invoke the movement or character pipeline. A generator and
asset hash cache preserves static GLBs across exercise builds. Thumbnail renders,
dimensions in metres, glTF Y-up nominal contact positions, display configuration,
MIT license and source provenance live in `equipment-catalog/1` metadata.
`compatibleVariations` is explicit: only the dumbbell offers the experimental
goblet fixture. Neither a new implement nor inspection scaling creates a technique.

The gallery requests metadata and small WebP thumbnails first, with no GLB request
until selection. The existing Three.js viewer owns a bounded two-asset cache,
one active mixer and serialized loading. Superseded loads are disposed, old
mixers are stopped and uncached, and evicted geometry/materials/textures are
released. Returning to the gallery retains that bounded cache; leaving the page
cleans it up. Camera framing uses selected geometry bounds. Quick Peek remains a
separate video-only page with no 3D dependency.

All continuation writes are restricted by `equipment_paths.py` to
`outputs/equipment-library/`, including candidate subdirectories. The previous
`outputs/equipment-use/` proof and the original 1,139-file protected manifest are
preserved. Independent catalog validation checks exported dimensions, static
structure, hashes, nominal handle targets and license files. Browser checks cover
lazy loading, races, repeated transitions, resource counts and screenshot evidence.
Integration requires current catalog, asset and viewer hashes; a stale browser
report cannot restore a technical PASS.

Executed measurements, before/after images and remaining thumb limitations are
recorded in the [library milestone review](../EQUIPMENT_LIBRARY_REVIEW.md).

## Reference-driven head-support investigation

The separate `dumbbell-goblet-head-support` preset is implemented as a **failed
static prototype**, not a new working repetition. The existing shaft preset,
`goblet-squat-experimental`, remains selectable and reproducible. Both reuse the
same fixed dumbbell bytes. `head_support.py` owns the bounded hand/palm recipes;
the existing `goblet_build.py` owns MPFB import, source motion, export and equipment
attachment. It rejects full head-support animation while the static gate is open.
No source geometry, skin weights, bind matrices or equipment dimensions changed.

`head_support_build.py` creates a new run under
`outputs/equipment-library/head-support/`, refusing to overwrite an existing run.
The static GLB has one held animation key at time zero to preserve the original
skin bind. The viewer evaluates that key but disables playback and scrubbing;
the Quick Peek page explicitly reports that no new video exists. The existing
shaft videos and catalog are unchanged. Static selection is not technical approval.

`head_support_validate.py` measures decoded palm/digit triangles against the actual
upper-head mesh, convex component penetration, hand crossings and thumb-web edge
distortion. Contacts, visual assessment and human approval remain separate.
`head_support_capture.mjs` records matched 960/320-pixel views with served-byte
hashes. `head_support_review.py` creates a private cached-reference comparison;
copyrighted reference photos never enter generated app assets or Git.
See [the bounded investigation and decision](../GOBLET_HEAD_SUPPORT_REVIEW.md).

## Contracts and evidence

Before another bilateral fit, `hand_capabilities.py` builds a separate static
single-arm diagnostic lane under `outputs/hand-capabilities/`. It retains the
existing MPFB geometry, weights and binds, with neutral, wrist-only control,
distributed forearm roll and modest wrist-bend cases. A one-hand equipment
placement is generated only after hash-bound technical and engineering visual
prerequisites pass; regenerated prerequisite GLBs must match the reviewed bytes.
This gate never grants human or bilateral approval.

`hand_capabilities_validate.py` separates core rigid transport from weighted
wrist/thumb-web deformation, checks matched control endpoints, and reuses actual
equipment surface/penetration checks. `hand-capabilities.html` displays static
cases with orbit and hand-relative/arm-context cameras, releases prior resources,
and loads hash-bound technical and visual sidecars. Missing/stale review remains
unreviewed. `hand_capabilities_capture.mjs` verifies served bytes, browser parity,
320/960 captures, stale-review behavior and cleanup. The review generator only
presents recorded observations; it cannot infer approval. See [current partial
results and cause classification](../MPFB_HAND_CAPABILITIES_REVIEW.md).

The same lane now supports bounded single-thumb-root articulation. The validator
derives its axis from base joint positions and independently predicts the entire
skinned surface; only the declared root rotation may change. Non-thumb rigid
transport, thumb/web deformation, sampled intermediate angles and disjoint
thumb–palm/index crossings remain separate checks. Equipment support requires
the selected isolated thumb's current technical/visual review and identical
regenerated pose bytes. This does not loosen the original unchanged-hand checks
or grant bilateral approval. See [thumb results and the remaining proximal
contact limitation](../MPFB_THUMB_ARTICULATION_REVIEW.md).

Finger/palm cupping extends that same diagnostic lane. Each declared left-hand
joint rotation requires the reviewed −20° thumb baseline. Composition requires
hash-identical reviewed component exports; equipment placement requires the
reviewed combined pose. The validator independently predicts all joint matrices
and the full skinned mesh, freezes thumb joints/pure-thumb vertices, reports
mixed-weight web motion, and screens whole-hand plus expanded joint boundaries.
These are endpoint tests, not a continuous grasp trajectory. Body/equipment
geometry and all existing tolerances remain unchanged.

The default horizontal shaft contact is retained. `lower-head-base` is an
explicit, separate upright endcap fixture using rigid equipment placement and
the actual world-lowest outer head cap for validation. It cannot imply a valid
goblet or shaft-grip technique. Both current support fixtures remain visually
PARTIAL and bilateral work stays blocked. See [cupping evidence and causal
limits](../MPFB_FINGER_CUPPING_REVIEW.md).

Ring/distal closure probes remain opt-in isolated cases. Terminal `distal-flexion`
uses a documented preceding-phalanx proxy because glTF does not encode bone
tails; the validator independently derives the pivot/axis and retains all frozen
thumb and deformation gates. `hand_influences.py` separately reads existing
exports to report contact-region joint weights, seam-aware neighborhoods and
edge gradients; it writes only a fresh diagnostic report. Neither mechanism
promotes a combined grip or authorizes bilateral work. See [influence and closure
results](../MPFB_FINGER_CLOSURE_REVIEW.md).

Composition can read multiple reviewed runs via repeated `--cup-combine-from`.
Each required component resolves to one source with current technical/visual
evidence; every component's regenerated bytes must match before combination.
The combination then needs its own review before equipment placement. This
preserves independent pose, contact and approval stages. The fourteen-increment
candidate passes existing technical gates but remains visually PARTIAL with
unchanged palm/shaft gap; see [combined support review](../MPFB_COMBINED_SUPPORT_REVIEW.md).

The separate static contact-alignment diagnostic reads that preserved exported
fixture. A alters only rigid equipment placement; B alters one existing held
arm-joint quaternion while preserving finger/thumb local transforms and all
mesh/weight/bind data. Exact triangle witnesses distinguish the nearest complete
implement from the intended shaft surface. A shared contact frame, whole-body
crossings, changed-joint deformation, native Blender correspondence and browser
overlays remain independent evidence. Viewer overlays are optional and disposed
with their owning case; ordinary captures retain their previous behavior.

Neither proximity nor the original scoped palm check constitutes full-grip
acceptance. All five new candidates were rejected; no coupled refinement or
exercise recipe is promoted. The report records its matched-reference gate;
subsequent authorized experiments are documented below.
See [contact alignment evidence and limits](../MPFB_CONTACT_ALIGNMENT_REVIEW.md).

The [bare-hand cycle](../MPFB_HAND_CYCLE_REVIEW.md) adds deterministic quaternion
tracks and independent sampled deformation checks. Modest curl passes; larger
closure fails before equipment contact. The [open-source hand investigation](../HAND_INTERACTION_RESEARCH.md)
adds a pinned offline Handhold adapter and comparison viewer. It reuses existing
equipment without rebuilding animations, preserves asset payloads and rejects
the resulting MPFB endpoint despite improved reach. Full shaft-grasp coverage
requires all declared digit regions, not just the nearest palm point. This does
not retroactively broaden the old scoped support PASS. The proposed reusable
[hand interaction boundary](HAND-INTERACTION.md) remains independent of movement,
equipment geometry and guidance. Bilateral work remains blocked.

The subsequent [deformation laboratory](../HAND_DEFORMATION_REVIEW.md) creates
authorized, separately named MPFB pivot/weight/skinning derivatives. A corrected
PIP exports through standard animated morph targets and retains 10 µm parity;
full-hand acceptance still fails. It does not change equipment geometry, the
goblet proof, Handhold attachment ownership or contact tolerances. New equipment
fitting is deferred until complete-hand prerequisites pass.

- Equipment owns dimensions, geometry, contact frames and configuration limits.
- Movement owns source motion and timing, not which implement is compatible.
- Variation owns pose/attachment constraints and compatible equipment setup.
- Rig adaptation owns character-specific joint and hand alignment.
- Guidance owns labels, views, setup and optional indicators.
- Validation owns exported-artifact contact/orientation/stability evidence,
  collision scope and provenance. A self-defined contact marker is insufficient
  evidence of visible surface contact on its own.

Technical, visual, movement and human-approval statuses stay separate. A
technically synchronized synthetic repetition is not approved exercise guidance.
Preserve all previous baselines, expose unresolved penetration or grip defects,
and retain source/asset license notices alongside generated artifacts.

## Future capabilities, not implemented by this proof

Cable machines need cable endpoints, pulley paths and synchronized travel.
Leg presses need foot-platform contacts and carriage constraints. Benches need
support/contact regions and clearance checks. Smith machines need constrained
bar travel and grip relationships. These require articulated equipment joints,
body-to-equipment constraints and variation-specific kinematics. They do not
justify a general machine physics engine in this milestone.

Future configuration changes must revalidate reach, grip and clearances. A
dumbbell goblet recipe must not be reused automatically for a barbell, cable,
machine or differently sized handle.

The [reusable hand deformation experiment](../HAND_REUSABLE_REVIEW.md) is an
independent rig/deformation component. Its frozen correction library can accept
new joint poses, but full closure still fails. It neither rebuilds equipment nor
approves a grip variation. Handhold-generated contact and bilateral fitting remain
gated on natural articulation and review; the existing goblet evidence is unchanged.

The later [hand reliability checkpoint](../HAND_OVERNIGHT_RELIABILITY_REVIEW.md)
tests a narrower open/close path on the repaired MPFB skin. A local surface
target changes the finger contours while keeping the existing pad, palm and
thumb neighborhoods fixed. Each export has an independent deformation and
parity report. Denser key-interval sampling uses the same narrow-phase
intersection test and can compare its grouped prefilter with the original.
Repeated browser playback tests loop timing and renderer resource counts.
These checks apply to the exported path. Natural fist approval and equipment
contact remain open.
