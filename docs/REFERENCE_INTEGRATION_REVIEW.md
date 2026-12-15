# Reference lookup and first goblet visual packet

2026-11-23. **Workflow PASS; evidence PARTIAL; movement and human approval unreviewed.**
Continues merged PR #4, main `f59745e7e36c7794483643fe5da3bc418cf27a38`, on
local branch `codex/reference-packets`. No animation, geometry, grip pose or source
inspection attestation was changed. No push, merge, deployment or publication.

## Delivered workflow

The [lookup tool](../reference-library/tools/lookup.py) returns an exact variation
with its equipment/configuration, grip, phases, source ownership, cached originals
and previews, hashes, inspection limits, conflicts and missing evidence. It also
supports name/alias, equipment and grip searches. Markdown groups duplicate media
without treating duplicate reference IDs as corroboration; JSON retains full records.

The [comparison generator](../reference-library/tools/prepare_goblet.py) reads the
existing equipment screenshots and verified cached images. Its selection plan is
[goblet-development.json](../reference-library/packets/goblet-development.json).
The [workflow](../reference-library/packets/README.md) documents commands and private
output locations; the [integration guide](../reference-library/integration-guide.md)
documents lookup and its limits. No automatic pose extraction or pose changes.

Private outputs under `C:/ws_c/ForgedMotionStudio/work/reference-media/packets/goblet/`:

| Packet | Scope |
| --- | --- |
| `dumbbell-goblet-head-support.md` / `.json` | Exact upper-head support variation; own and grip-owned evidence |
| `vertical-dumbbell-shaft.md` / `.json` | Grip-only research; no catalogued exercise variation or visual reference |
| `kettlebell-goblet-squat.md` / `.json` | Exact horn-grip variation; distinct implement and contact arrangement |

Each has reference and comparison PNGs. `comparison.html` opens offline or through
the loopback server at `/work/reference-media/packets/goblet/comparison.html`.
`manifest.json` records input/output SHA-256 values; `--check` rejects stale files.
Third-party originals and contact sheets remain ignored, internal-use files.

## Cache and actual visual evidence

193 reference records include 137 cached records sharing **129 unique originals**
and **125 unique previews**, all locally available with matching hashes. No declared
cached original or preview was missing/corrupt. The remaining 56 records comprise
28 with no direct media, 16 external-player references, 10 source restrictions and
2 failed direct-video downloads (TLS certificate failure). These are unavailable
locally, not corrupt cached files. 23 of 139 variations have no local media.
No download was attempted in this milestone; no source restriction was bypassed.

Actual cached photographs, sampled preview images and existing demo screenshots
were inspected. Upper-head references show bilateral support at the upper head;
the synthetic fixture instead has staggered shaft contacts. Side views are
side-oblique or unmatched, not registered to the synthetic camera. Kettlebell
photos show a different implement and horn contacts. The selected StrongFirst
image is a collage, and the automatic GIF preview is sampled evidence, not a
reviewed continuous cycle. Duplicate source/media records are not additional views.
The cached NSCA PDF has paired side-oblique poses but no generated image preview;
its locator remains in the packet rather than implying a matched side photograph.

The shaft packet deliberately presents blank source panels: one staff anecdote
does not establish visual contact, phases, configuration or technique. Hidden
thumb surfaces, exact finger pressure/contact and joint angles remain unresolved
for the other grips. Source conflicts and exclusions remain visible in each packet.
Observations are dated development notes, separate from proposed future adjustments
and from existing source inspection metadata.

## Preservation and validation

Validation results and timings are recorded in `outputs/reference-integration/`:

- `python -m unittest discover -s tests -v`: **127 tests PASS, 41.068 s**.
- `python reference-library/tools/validate.py`: **PASS**.
- `python reference-library/tools/validate.py --local-media`: **PASS**.
- `python reference-library/tools/prepare_goblet.py` and `--check`: **PASS**.
- SHA-256 preservation audit: **1,986/1,986 unchanged**; no protected file missing.
- The first suite run caught the not-yet-created review link; the completed documentation and full rerun pass.

Single warm-cache lookup measurements on this workstation, including media hashes:

| Packet | Time | Markdown bytes | Reference records |
| --- | --- | --- | --- |
| Upper-head support | 48.9 ms | 21,843 | 15 |
| Vertical shaft | 7.3 ms | 2,985 | 1 |
| Kettlebell horns | 50.6 ms | 18,740 | 12 |

Packet integrity check: 120.1 ms. These are local observations, not performance
guarantees. Detailed observed samples and caveats are retained rather than trimmed
to a misleadingly short packet. No entire catalog is sent to an agent for one lookup.

The preservation manifest covers 1,986 existing model, motion, evidence and equipment
files, including the earlier 1,139 protected baseline set. The selected goblet GLB
remains SHA-256 `98785f00eb2a925a945b8538cf513bf62268097a885fa8f7304233a9264fd6da`.
Generation rejects a missing/failed capture report or mismatched GLB. Comparison
checks hash the current saved screenshots; the historical capture report
binds a GLB hash but cannot independently authenticate its PNG pixels.

The full applicable Python suite, default/local-media validators and packet integrity
check are the acceptance commands for this change. Focused tests cover exact-owner
resolution, known source mapping, missing/corrupt media, unsafe paths, conflicts,
uninspected evidence, grip-only gaps, comparison ownership, output boundaries and
stale evidence. Existing animation/Heatsy tests remain included. No Blender build or
glTF re-export is needed: all existing animation outputs are preserved byte-for-byte.

## Narrow maintenance changes

[build-config.json](../reference-library/build-config.json) replaces a hardcoded
batch list and global fallback date with explicit ordered batches and attested
dates. A temporary-copy rebuild proves existing generated catalogs/pages remain
byte-identical. Rebuilding never implies a new source visit. The validator retains
the existing closed `fms-reference/1` completion/approval boundary and rejects
nonboolean full-cycle flags or unjustified complete coverage. No broad migration.

AGENTS now requires applicable packet consultation before movement/grip/equipment
implementation. HOME, WORK, knowledge navigation and SYSTEM point to this workflow;
the old HOME claim that PR #1 was the latest upstream checkpoint is corrected.
The earlier user edits are preserved. Git remains the source of truth for Obsidian.

Independent lookup/testing and build-maintenance work used the already available
strong agents; grip interpretation and integration retained strong-model ownership.
No cheaper model's reliability on these exact tasks was established, and no token
or cost saving is claimed. The coordinator reviewed and ran the integrated checks.

## Next bounded implementation

Plan a separately identified **upper-head support** goblet variation from its exact
packet. First obtain or review reverse/underside grip evidence, then define palm
support surfaces and test MPFB thumb opposition without changing equipment size.
Retain the shaft fixture as an experimental technical proof. If improving that
specific technique instead, obtain exact shaft-hold visual evidence first.
Neither route inherits movement approval from engineering contact checks. Heatsy
deformation, strict native parity and human approval remain independent open gates.
