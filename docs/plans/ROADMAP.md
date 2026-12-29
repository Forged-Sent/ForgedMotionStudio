# Roadmap | Quality before editor

This is the **sequence of capabilities**, not a promise of dates. Only [WORK](../knowledge/WORK.md) tracks next actions; live PR state is on GitHub.

| Stage | Status | Observable result | Go/no-go |
| --- | --- | --- | --- |
| 0. Reproducible MPFB bodyweight proof | **Engineering proof completed** | Synthetic GLB/MP4, viewer, QA and deterministic rebuild | Retain as regression baseline |
| 1. Heatsy static anatomy compatibility | **Engineering proof completed** | Preserved geometry, 56 joints, anatomy attributes and static selection | Keep model provenance |
| 2. Animated Heatsy squat and deformation | **PARTIAL** | Local tendon crossings clear, but the two-muscle interface exceeds the source-centered adjustment budget | A reviewed alternative for the source attachment is needed. [Export and separation bound](../knowledge/handoffs/ASTRA-INTERFACE-CLEARANCE.md) |
| Independent equipment foundation | **Technical PASS; visual PARTIAL; movement unapproved** | [Three-item inspection library and refined MPFB goblet fixture](../EQUIPMENT_LIBRARY_REVIEW.md), with bounded resource lifecycle and lightweight preview | Resolve remaining thumb-web issue; preserve Heatsy gates; each new technique requires its own contacts and approval |
| Reference-driven grip experiment | **PARTIAL; bilateral work blocked** | [Separate head-support preset and matched review](../GOBLET_HEAD_SUPPORT_REVIEW.md); floating digits/intersections remain | Complete individual hand gates first; retain the shaft proof and original contact tolerances |
| Individual MPFB hand capabilities | **Held and sampled 3° swivel PASS. Reopened Blender review scene passes normal parity.** | The [forearm collar and axillary drivers](../knowledge/handoffs/ASTRA-FOREARM-COLLAR.md) preserve six grip patches through a fixed-wrist arc | Review the corrected shading and arm contour through the [complete native swivel](../knowledge/handoffs/ASTRA-KNEE-BISECTOR.md#native-arm-appearance). Human movement and appearance review remain open. |
| Reusable object-aware hand interaction | **PARTIAL. Six MPFB patches pass in the static right holds and throughout the sampled 15°–126° curl with small local finger movements.** | [Full-range diagnostic and before/after review](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-EVENING.md#cycle-003--full-range-curl-and-seated-digit-tracks) | Validate independently varying finger angles, approach, closure and release. Bilateral and exercise review remain gated. |
| Reusable MPFB hand deformation | **PARTIAL. Scoped unloaded and loaded folds measured.** | [Orientation-preserving web and PIP fields](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-CYCLE-008.md) and [rounded two-bone hinge support](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-CYCLE-009.md) bake local corrections on the existing rig | Test additional joint angles and measure shoulder strain and clearance at the lower curl endpoint. |
| 3. Correctness and approved source motion | **Waiting** | Rights-cleared input and explicitly reviewed technique/anatomical appearance | Separate review records; do not infer from QA |
| 4. Three approved squat variations | **Deferred** | Bodyweight, goblet and dual-dumbbell have distinct grips and props, each reviewed | The separately authorized MPFB goblet fixture is technical evidence, not technique approval |
| 5. Portable release contract | **Private offline film implemented. Release deferred.** | [Equipment-scoped catalog, MP4, poster, optional GLB and offline player](../architecture/FNS-CONSUMER.md) | Require confirmed mapping, human technique and appearance review, safety review, distribution rights and a trusted release catalog |
| 6. Small nontechnical Studio authoring flow | **Internal build, preview, ZIP reopen and recovery implemented** | [Exercise Studio](../../studio/README.md#exercise-studio) generates four squat settings and two diagnostic carry timings. Switch cameras and reopen a downloaded ZIP at a saved frame. | Carry remains **BLOCKED** on grip and lower-body shape. Broader technique authoring follows movement evidence and human review. [Two-builder verification](../knowledge/handoffs/ASTRA63-EXERCISE-CAMERAS.md) · [Squat recovery](../knowledge/handoffs/ASTRA-SQUAT-RESIDUALS.md#studio-recovery) |

## MPFB production milestones

Retain the CC0 MPFB athlete, MIT Handhold solver and existing local export and review tools. Use the [overnight recovery](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-MORNING.md) as the regression baseline. Each milestone keeps the existing export and evidence gates and records a separate human review decision.

| Priority | Reusable capability | Acceptance evidence |
| --- | --- | --- |
| 1. Reusable grip | Retain the registered six-pad reference for the measured right wrist stations. Extend coverage to independent finger angles, other shaft diameters and approach and release. | Six connected patches meet their configured gap and coverage limits with joint angles in bounds and zero new proper digit crossings or entry into the shaft or heads. The current bands are 2 mm for digits and 5 mm for palm and thumb. Recheck keys, midpoints and off-grid times through the curl and carry regressions. Qualify each side, orientation and equipment geometry separately. [Contact checks](../../studio/hand_transverse_grip.py) |
| 2. Pose-driven anatomy | Extend the wrist weight transfer and local web, digit and elbow fields to forearm, shoulder, hip and knee. Isolate the carry lower-body failure with the pinned sole path and short-stride control. | Regional strain and clearance gates pass at full-cycle keys, midpoints and holdouts. Neighboring regions gain zero new proper crossings. Grip, sole support and loop endpoints stay within their existing gates. Compare matched renders at the failure angles and retain Blender and Chromium position agreement within 10 µm. |
| 3. Exercise recipe engine | Introduce a versioned executable input and reuse the normalized motion, timing, equipment catalog, contact checks, correction layers, capture and archive code through a shared build sequence. | The input specifies exact exercise and equipment IDs, grip profiles, body and equipment constraints, motion path, timing, ROM, required contacts, correction layers, validation, cameras and formats. Squat, curl and carry each build and reopen at least two supported configurations through one entry point. Identical inputs reproduce model identity and measurements in fresh run folders. Invalid combinations and missing evidence fail closed. |
| 4. Six-exercise scale proof | Extend the shared input and constraints to the six movements below. | Each variation has an exact reference packet, a measured full-cycle export, matched camera views, a verified portable reopen and an explicit human review record. New constraint code gets a regression in another variation where it applies. |

| Variation | Current evidence | Reusable capability to prove |
| --- | --- | --- |
| Air squat | Timed Counterbalance authoring **PASS**. Sampled distal wrist geometry **PASS**. Hip and knee appearance remain open. [Matched review](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-MORNING.md#measured-and-visible-results) | Root and foot support, configurable arm path and timing, pose-driven lower-body correction |
| Standing single-arm dumbbell supinated biceps curl | Sampled arm deformation, six pads, both head clearances and portable reopen **PASS**. The elbow appearance keeps generation **BLOCKED**. [Curl packet](../../reference-library/packets/standing-single-arm-dumbbell-supinated-biceps-curl.md) · [Measured diagnostic](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-CYCLE-011.md) | Qualify a credible elbow contour and lift path with the seated grip preserved |
| Farmer’s carry with two dumbbells | Diagnostic authoring and ZIP reopen **PASS**. Six patches pass at one static right neutral station. Loaded stride remains **BLOCKED** on bilateral contact and hip and knee strain. [Exact packet](../../reference-library/packets/farmers-carry-two-dumbbells.md) · [Static right hand](../knowledge/handoffs/SOL-MAX-HAND-SYSTEM-EVENING.md#cycle-002--registered-neutral-and-supinated-grips) | Paired independent attachments, alternating support and stride-relative repeat |
| High-bar barbell back squat | **PENDING** on compatible lower-body motion and synchronized upper-back and hand evidence. [High-bar packet](../../reference-library/packets/high-bar-barbell-back-squat.md) | One rigid implement constrained by an upper-trapezius support surface and two hands |
| Dumbbell shoulder press | **PENDING**. A seated dumbbell variant is catalogued. Verify the exact bench, back support and overhead trajectory with matched visuals before choosing the recipe. [Seated reference](../../reference-library/exercises/overhead-press/seated-dumbbell-shoulder-press.md) | Two independent overhead paths, bilateral shoulder and elbow corrections and bench support if seated |
| Deadlift | **PENDING**. Select the exact variation and establish its source and matched views. The reference library has related dumbbell, sumo and block-pull records. [Deadlift family](../../reference-library/exercises/deadlift/INDEX.md) | Shared two-hand grip, floor contact at setup and return, hinge-driven body and implement clearance |

### Coverage at recovery

These are approximate shares of the capabilities needed for a local production workflow. The estimates give partial credit for a scoped diagnostic or a tested subset. Exercise approval is tracked per variation.

| Subsystem | Estimate | Basis |
| --- | ---: | --- |
| Athlete, rig and retargeting | 70% | Pinned athlete and rig, normalized motion and reproducible GLB exports. Retargeting covers pinned squat and gait sources. General source and rig adaptation remain open. |
| Equipment and attachments | 60% | Three catalog assets, single wrist mount and independent paired mounts are evidenced. Shared implement constraints and reusable support surfaces remain open. |
| Universal grip | 30% | Four loaded patches persist and older fixed-pose work supports six in a narrow envelope. Complete moving grips, pronation and geometry coverage remain open. |
| Anatomical corrections | 40% | Unloaded wrist passes its gate. Thumb and digits, elbow and upper arm have scoped evidence. Hip and knee have unresolved failures. |
| Exercise recipe engine | 40% | Review receipts and timing inputs work. General path and constraint composition, correction selection and shared generation remain open. |
| Validation and provenance | 75% | Hashing, schema checks, sampled consumer parity and fail-closed evidence checks are established. Broader pose and consumer coverage and release validation remain open. |
| Viewer and portable export | 75% | Local replay, camera selection and portable squat, carry and curl diagnostic round trips work. Curl generation and a shared release receiver remain open. |
| Six-exercise coverage | 25% | Three exercises have reviewable proofs with open movement or anatomy gates. The other three are pending. |
| Release preparation | 25% | Local source notices and provenance are recorded. Named movement and appearance approval, redistribution review and a release artifact remain open. Zero exercises have production approval. |

## Product rule
A **variation** changes movement technique or equipment. A **workout** composes variation IDs with sets/reps/rest and is a different later concern.

## Work principle
Invest in the smallest reproducible test of visual quality. Defer broad UI, cloud, accounts, mass exercise generation, Flutter integration and speculative cross-device optimization until a single accepted anatomical animation exists.

Source reports: [bodyweight](../HEATSY_BODYWEIGHT_REVIEW.md) · [repair](../HEATSY_DEFORMATION_REPAIR.md).

The independent equipment lane is explicitly authorized alongside unresolved
deformation. It prioritizes reusable inspection and one measured interaction,
not additional unreviewed exercises, articulated-machine physics or publication.
