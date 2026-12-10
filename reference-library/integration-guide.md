# Using the reference library in Forged Motion Studio

## Targeted lookup

The two December 9 pending variation packets have stable paths for direct lookup.
They are research records outside the generated catalog and Studio build controls.
Their common MPFB comparison control is `outputs/bodyweight/squat-technical.glb`,
SHA-256 `d5338f85672114c0b0d40dfb07f4249009e8e97990800dd657775594dfc43ca7`.
The bundled MPFB rig and mesh carry the project's CC0 asset notice. Each new
movement needs its own source and rights record. [Pinned control](../studio/squat_contact.py) · [MPFB notices](../studio/licenses/MPFB-LICENSE.md)

- [Standing single-arm dumbbell supinated biceps curl, v1](packets/standing-single-arm-dumbbell-supinated-biceps-curl.md) is the first independent motion family after review of the air-squat visual benchmark.
- [High-bar barbell back squat, v1](packets/high-bar-barbell-back-squat.md) follows an approved lower-body squat chain and adds upper-back and bilateral hand support.

The later **fireman's-carry / buddy squat** is a separate two-character exercise. Its research needs two articulated rigs, body-to-body contacts, weight support, placement evidence and a qualified human technique review.

Run from the repository root; lookup uses Python's standard library and never downloads:

```powershell
python reference-library/tools/lookup.py --variation dumbbell-goblet-head-support
python reference-library/tools/lookup.py --variation dumbbell-goblet-head-support --format json
python reference-library/tools/lookup.py --name "goblet"
python reference-library/tools/lookup.py --equipment dumbbell
python reference-library/tools/lookup.py --grip kettlebell-horns
python reference-library/tools/lookup.py --grip-packet vertical-dumbbell-shaft
```

Name/alias, equipment and grip searches return summaries; choose an exact variation
for its self-contained Markdown or full JSON packet. Only that variation's equipment,
configurations and own/grip-owned references are returned, not the whole catalog or
other variations sharing a grip. Duplicate source/media pairs are grouped in Markdown
with all owner IDs retained; they are not independent corroboration.

Each packet retains phase descriptions, contact descriptions, observed samples,
source conflicts, excluded references, missing evidence and unreviewed status.
Original and preview hashes are checked against tracked metadata. `available` means
verified local bytes, not inspected technique. `missing` means a declared path is
absent; `unrecorded` means no verified cache entry; `hash_mismatch` or
`metadata_mismatch` means stale/corrupt evidence. Unsafe or unreadable paths are
unavailable. Source/media URLs remain available as research links without automatic
redownloads. Do not promote an uninspected image because a thumbnail opens.

The shaft grip has no catalogued exercise variation; `--grip-packet` exposes that
gap instead of fabricating phases, configurations or visual support. Use the
[three-packet comparison workflow](packets/README.md) to inspect existing demo
captures alongside cached references. Record observations separately from proposed
adjustments and inspect mismatched camera/phase labels before coding.

## Implementation boundary

1. Select the exact ID in [the variation catalog](data/exercise-variations.json). Resolve aliases deliberately; a workout is a later composition of variation IDs and prescriptions, never an exercise variation itself.
2. Follow `equipment_configuration_ids` to [configurations](data/equipment-configurations.json), then equipment IDs to [equipment](data/equipment.json). Inspect model-specific adjustments and contact surfaces. Unknown measurements are not defaults.
3. Read `grip_id` in [grips](data/grip-archetypes.json). Head-support and two-hand shaft holds are separate. Thumb opposition and web deformation require close-up evidence and rig-specific investigation.
4. Follow `reference_ids` to [references](data/references.json), open the cited source and media, and check the stated verification limits. Read the exercise page's phase table. Missing front/side/grip views remain missing.
5. Draft the body/equipment relationship: feet, seat, pads, hands, cable endpoints and moving machine parts. Label every inferred constraint. Never substitute a different manufacturer's kinematics without new evidence.
6. Reuse the existing normalized-motion, rig-adapter, Blender export and viewer paths described in [SYSTEM](../docs/architecture/SYSTEM.md). Research IDs do not automatically map to the existing `equipment-catalog/1` asset IDs or create executable pose recipes. No automatic importer is provided.
7. Render matching cameras at setup, intermediate, extreme and return phases. Compare silhouettes, contact, occlusion and equipment motion. Record the exact motion/model/tool revisions with the comparison; do not solve depth ambiguity by inventing bone coordinates.
8. Keep research sufficiency, technical export validation, visible appearance and qualified human movement/anatomy approval separate. Use the unchanged contact/parity/deformation gates. Heatsy repair exit 2 remains PARTIAL.

Current implementation context: [equipment review](../docs/EQUIPMENT_LIBRARY_REVIEW.md) at implementation commit `6c9a4a568dbf1ac18de14cdc8944c3312a3ac142`; research began from HEAD `8ea29c8dab459c306cbc5d20110ffad7584e5417`. The synthetic MPFB shaft-hold fixture is not validated by a superficially similar head-support photograph. This work changes no rig, animation, model, viewer or acceptance threshold.

Use JSON for relationships, CSV for filtering and Markdown for human review. `null` means not established. Preserve IDs across website moves; add aliases or supersession records rather than silently changing technique identity.

For a workout slot, follow `equipment_alternative_group_ids` to [equipment alternatives](EQUIPMENT-ALTERNATIVES.md). For example, the goblet-squat group offers a dumbbell head-support variation and a kettlebell horn variation. Select the exact variation for the available implement, then retrieve its own grip and configuration. Preserve the user's equipment preference; do not silently substitute loads, grips or animation tracks. A workout remains a future composition referencing these choices, not a new exercise family.

## Breadth-first handoff

The breadth target below remains a research backlog. The current milestone instead
prioritizes targeted lookup and the first goblet comparison; do not resume bulk
collection merely to fill unresolved fine-contact evidence.

Start with INDEX.md and the variation JSON/CSV. Search names and `aliases`, then follow the family, equipment alternatives and reference IDs. Current scope prioritizes approximately 300 distinct exercise families with usually 1–3 starter variations, rather than exhaustive grip permutations. Linked visuals with `visual_inspected: false` are candidates for the next model to open; they are not already confirmed poses. Before animating the chosen variation, inspect its exact equipment/support match and resolve only the detail needed for that implementation. Preserve unknown contacts and source conflicts instead of inventing them. No record is human-approved.

Local-reference update: use [local media and previews](LOCAL-MEDIA.md) and [cache policy](local-media-policy.md). Original files stay in ignored `work/reference-media`; download status is independent of visual inspection.

## Build configuration and future completion

[build-config.json](build-config.json) now declares the ordered curated batches and
their explicit research dates, plus the snapshot and grip fallback dates. Add an
intentional batch/date entry when adding research; explicit record access dates
take precedence. Source dates reflect the latest recorded access among references.
Rebuilding does not mean accessing or inspecting sources, so it never substitutes
today's clock date. Existing catalogs reproduce byte-for-byte with the current config.

The `fms-reference/1` validator deliberately accepts only `partial` and
`research_required`, requires unreviewed entities and explicit false full-cycle
flags, and rejects nonzero complete coverage. Future completed/approved records
need an explicit evidence/reviewer contract and regression fixtures before widening
these states; this change does not invent approval semantics or migrate the model.
