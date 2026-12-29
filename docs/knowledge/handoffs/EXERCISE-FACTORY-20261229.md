# December 29 exercise factory

## Independent family acceptance

The [read-only acceptance CLI](../../../studio/exercise_family_acceptance.py)
reopens the existing Pushup and Jumping Jacks diagnostics at
`outputs/factory29-receipt-retarget-01/retarget/`. It regenerates the exact
CC0 source receipt, verifies the MPFB skin and FNS candidate, and replays
key and off-grid geometry, full-body strain, dense material slip and the
decoded seam. The source pack SHA-256 is
`a0d64d555e0d492026b72d58bf8e16c5e86779295f9093e376dcc001915c2c95`.
The CC0 notice is
`52fec1c484df708c16b4c27b2bf0d7f0d3994105c57adc4b9e6f95bcfd9de65f`.
The MPFB bind is
`3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da`.

| Diagnostic | Target contacts | Target skin | ROM evidence | Loop seam | Native target receipt |
| --- | --- | --- | --- | --- | --- |
| Pushup | PASS | FAIL, 602 of 602 probes | NOT VERIFIED, measured trunk offset without an accepted limit | FAIL, 19.715 mm | PASS |
| Jumping Jacks | FAIL | FAIL, 498 of 498 probes | FAIL, both endpoints lack lowered arms | FAIL, 58.529 mm | PASS |

Both source contact gates fail. Engineering remains **BLOCKED** for both.
Zero new movements qualified. All human reviews are pending. The current
checker verifies pinned Blender 4.5 evidence under the strict sub-10 µm limit.
Browser and Khronos ran in the earlier retarget cycle. They remain separate
from this replay. No exercise MP4 or ZIP was available for either diagnostic.
The optional canonical ZIP reader was exercised with an independent synthetic
37-frame, 24 fps format control and its matching PNG. FFprobe measured every
presentation timestamp, and FFmpeg decoded the complete film and poster.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$w='work/overnight/exercise-factory-20261229-continuation'
python -B studio/exercise_family_acceptance.py receipt-retarget-01 push-up --sha256 6b0cc36163b4ed00be984fdf833631cec72aaacbaf40fe13c6443318a5343658 --native-sha256 7f287973d32a2d18d014b879b3cc1676d20636813c1fd6bc7d51bc4a5d074ee6
python -B studio/exercise_family_acceptance.py receipt-retarget-01 jumping-jack --sha256 96e0c328ccf9c9983dbaee8bb7e252aa1c6b96a56c897f39aae97c76b8cd754e --native-sha256 697042d8b7d823e8c86017a86cda4bb5a513fd6a6634f1197d82867635da77a6
python -B -m unittest -v tests.test_exercise_family_acceptance tests.test_add_exercise tests.test_add_exercise_batch tests.test_consumer_bundle tests.test_consumer_download
python -S tests/source_gate.py
```

The targeted suite passed 72 tests. The strict source gate passed 205 Python
and 102 Node tests. Full discovery was last run by the earlier Carry preflight
cycle. Supervisor-context fixture access remains unverified. The receipt-only
pair remains the fastest measured intake path at 5.65 s to prepare and
4.95 s to reuse.

Local HEAD is `c25aab2d8bd096b6d179e4782d23ce2b95dc67d4`, the latest
supervisor-logged draft PR #7 checkpoint. The changes are unstaged.
Next, screen for an exact source whose full cycle meets family contacts and
ROM, then record a candidate in a fresh factory29 scope and reopen its
GLB, MP4, poster and ZIP. Keep the existing trials as failing controls.
The trial supplies no Astra readiness evidence.

## Fresh Carry input preflight

The standalone [Carry preflight](../../../studio/carry_preflight.py) checks
the exact planted parent, two neutral-grip seeds, the CC0 Walk source, the
163-joint MPFB rig, the dumbbell asset, rights notices and the installed
tool set. The receipt records the historical verifier and archiver
identities separately. The current verifier and installed generator are
checked against their own pins. A changed input or unknown version fails
closed. The command emits JSON to stdout and creates no build.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
python -B studio/carry_preflight.py --version fms-carry-preflight/1 --duration 1.6
python -B -m unittest -v tests.test_carry_preflight tests.test_carry_loaded tests.test_exercise_variations.VariationContractTests.test_changed_carry_tool_cannot_reissue_its_own_input_hash tests.test_exercise_variations.VariationContractTests.test_current_carry_needs_the_loose_exports_but_portable_review_does_not
python -S tests/source_gate.py
```

The 1.6 s selection returned input-integrity **PASS** in 2.30 s. A
standard-library reader reopened the receipt and checked all 103 file
hashes, Walk action index 80, the MPFB skin's 163 joints, the dumbbell
mesh and the historical verifier Git blob. It also checked all 30 ZIP
members for CRC errors and verified the unchanged archive SHA-256
`4d22685551956ba7749949ef45a446127fa007ef2f3d01a1b75902472e4e6b44`.
The ten targeted tests passed, including the historical sealed reopen,
stale live-tool rejection, current preflight and mutated-input controls.
The strict source gate passed 205 Python and 102 Node tests with zero skips.
With the same thread settings, `python -B -m unittest discover -s tests -v`
ran 1,102 tests in 612.094 s with 1,090 passes and 12 optional curl skips.
The prior athlete fixture and held Carry errors did not recur locally.
Supervisor-context fixture access remains **NOT VERIFIED**.
See the local [evidence](../../../work/overnight/exercise-factory-20261229-continuation)
in `lane7-carry-preflight.json`, `lane7-carry-readback.json` and
`lane7-carry-tests.log`.

| Input | SHA-256 |
| --- | --- |
| Version 1 ordered input records | `e3373d7a786b2cf932bd31e9862a8c97fa7b7a277ddf91e244a4fcb2b737cdb6` |
| CC0 Mesh2Motion Walk pack | `406eb0a8dc4ab366e623b79b6e3005a4951392e1bda78ae39c1099d31147733c` |
| CC0 notice | `52fec1c484df708c16b4c27b2bf0d7f0d3994105c57adc4b9e6f95bcfd9de65f` |
| MPFB rig | `3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da` |
| Dumbbell GLB | `eadc1cd47bead9993cce7cee306a25cd92653b418ad7ff4760c636720295ae4d` |
| Planted parent motion | `0d6f79234665cd891949c02cf73f2a2a0db7de62918bf19264c8d2467761f530` |

The [variation packet](../../../reference-library/packets/farmers-carry-two-dumbbells.md)
still lacks matched dumbbell footage. The related farmer-walk preview shows
pickup and gait with frame handles. It does not establish dumbbell grip,
clearance or stopping posture. Live Carry remains **BLOCKED**. This cycle
qualified **zero new movements** and generated no motion for Blender,
Khronos, Chromium or FFmpeg to verify. Human decisions remain pending.

The next Carry implementation should bind this preflight to a fresh explicit
`outputs/factory29-*` scope through build, capture and readers, then independently
verify contact and deformation along with native parity and media. The legacy
reader and generation gate are intact. The working tree remains unstaged on
the existing draft PR #7 branch at `f53a5f573e55fdfef1044a9c065c02cf86c429ff`
as confirmed by the GitHub readback and local HEAD.

## Family receipt to MPFB retarget

The [batch CLI](../../../studio/add_exercise.py) connected both registered
family receipts to the existing diagnostic solver. It built two skinned
163-joint MPFB GLBs and qualified **zero new movements**. Both profiles remain
engineering **BLOCKED**, and technique, appearance, safety, rights and brand
review remain pending. The batch's PASS applies to diagnostic integrity.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
python -B studio/add_exercise.py prepare-batch receipt-retarget-01 push-up jumping-jack --family-recipe --retarget
python -B -m unittest -v tests.test_add_exercise tests.test_add_exercise_batch
python -S tests/source_gate.py
```

Use a fresh run ID for another build. This run took 285.24 s including both
retargets and geometry audits. Repeating the exact run rechecked and reused
both receipts, refused to overwrite both builds and exited 1 in 3.49 s. The
two receipts, two manifests and two GLBs retained their original hashes.
To resume an interrupted batch, select only variations without an existing
retarget directory. Use a fresh ID for a variation with incomplete output.
The preceding receipt-only benchmark remains 5.65 s prepare and 4.95 s reuse
for two variations.

The CLI emitted the batch JSON separately from progress on stderr. Each
`outputs/factory29-receipt-retarget-01/retarget/<variation>/family-retarget.json`
binds the original receipt to normalized motion, source and target reports,
baked motion, parity plans and GLB. The new mode samples the uncorrected
registered diagnostic controls. The corrected historical diagnostics remain
separate evidence.

| Variation | Target geometry samples + holdouts | Contact | Skin | Loop seam | Blender target skin / joint maximum |
| --- | ---: | --- | --- | ---: | ---: |
| Pushup, source action 50 | 593 + 9 | PASS, 0.080 mm max continuous slip | FAIL | 19.715 mm, FAIL | 3.301 / 2.971 µm, 19 samples |
| Jumping Jacks, source action 40 | 481 + 17 | FAIL, 7.935 mm sampled drift and 1.093 mm continuous slip | FAIL | 58.529 mm, FAIL | 2.743 / 2.346 µm, 35 samples |

Both target imports passed the existing strict <10 µm gate in Blender 4.5.11
LTS `4db51e9d1e1e`. This exercised the MPFB exports. The original jumping
source import remains blocked. Khronos glTF Validator `2.0.0-dev.3.10`
reported zero errors and one `NODE_SKINNED_MESH_NON_ROOT` warning per file.
Readback outside Studio checked source, bind, notice, tool, manifest and GLB
hashes and all 108 referenced surface witnesses. It retained the exact source
action names and indices, and confirmed 163 skin joints in each output.

Offline Chromium 145.0.7632.6 reopened both target GLBs at 320 and 960 px
through the existing diagnostic viewer. The readback mounted the two scoped
output folders at the viewer's test URLs without changing the viewer. All 108
probes passed the strict <10 µm check. Pushup's worst skin and joint differences
were 0.241 and 0.123 µm. Jumping Jacks measured 0.436 and 0.231 µm. Four side
posters were reopened and hashed. The test harness first omitted an existing
`.mjs` dependency and then required exact equality at Pushup's float32 end
time. The corrected run uses the existing 1 µs clock tolerance and keeps
the original geometry tolerances. MP4 recording, FFmpeg verification and
ZIP sealing are **NOT VERIFIED** for these diagnostics.

| Input or output | SHA-256 |
| --- | --- |
| CC0 Mesh2Motion add-on pack | `a0d64d555e0d492026b72d58bf8e16c5e86779295f9093e376dcc001915c2c95` |
| Mesh2Motion rights notice | `52fec1c484df708c16b4c27b2bf0d7f0d3994105c57adc4b9e6f95bcfd9de65f` |
| MPFB bind | `3620573923f19e560884720f02e548ac8e8144b8b49e84775eeaaedc298175da` |
| MPFB CC0 notice | `f6089cba01cb570a24712b41ab8a586ccd3cc5ef53dc266ca50b95c288956d2c` |
| Pushup normalized motion | `a376b734a8b077a585328a418245aa83c403509a6daa00ddae082a96dd42dcca` |
| Jumping Jacks normalized motion | `38ac0c1c4792da1b581d965f27aefa8b395c9dae67313edfa025c656689de44c` |
| Pushup target GLB | `2c1df25976e9ebdcb268323bf662781d9b7573463bb22747d0691fc9bf5e8a97` |
| Jumping Jacks target GLB | `8b12483820f7d88ebd40b63773d91fe3ca330b1427b622ddd20f3fe19bfdd85c` |

### Reopen and next stage

The [local evidence folder](../../../work/overnight/exercise-factory-20261229-continuation)
contains the independent `lane5-readback.py` reader and `lane5-readback.jsonl`
results. Run it with the original `lane5-retarget.json` batch report. For each
variation, run `node studio/validate_gltf.mjs <diagnostic.glb>` and
`blender -b --factory-startup --python-exit-code 1 -P studio/motion_clip_native.py -- <retarget-variation-folder> --factory29`
before the reader. Use the installed Blender 4.5.11 executable.
The same evidence folder contains `lane5-browser.mjs`, the Chromium harness
with an explicit variation argument. Its retained posters require a fresh
diagnostic destination for another run.

Next, bind independently verified capture media and the existing archive
receiver to the family manifest. Keep archive and playback integrity separate
from the failed motion measurements. Then test a causal wrist and entry
correction against Pushup and a held-out source before seeking a second
qualification. Jumping Jacks requires source screening for a natural reset
before another corrective build.

The local branch and [draft PR #7](https://github.com/Forged-Sent/ForgedMotionStudio/pull/7)
were both at `6fc4f341e948f47486930066b28ea30c917bca63` during this work.
The retarget changes are unstaged. The targeted suite passed 29 tests, and
the source gate passed 205 Python plus 102 Node tests. With the single-thread
environment used above, `python -B -m unittest discover -s tests -v` completed
1,099 local tests in 639.135 s with 1,087 passes, 12 optional sealed-curl
skips and zero failures or errors. The prior athlete and held Carry errors
did not reproduce in this run. Effective fixture access under the supervisor's
separate context remains **NOT VERIFIED**, and live Carry stays **BLOCKED**.

## Earlier regression triage

Lane 3 regression follow-up at `024a61c0d79de1bca897211d7e4cf40cc61b7949` on `codex/astra63-motion-continuation-20261214-235506`, the branch assigned to draft PR #7. This cycle qualified zero new movements. The prior [factory handoff](EXERCISE-FACTORY-20261228.md#receipt-replay) records the two-receipt intake timings of 5.65 s to prepare and 4.95 s to reuse. This cycle measured regression replay only.

## Athlete fixture

The prior [full discovery log](../../../work/overnight/exercise-factory-20261228/recovery-full-regression.log) records 1,090 tests, nine errors and 12 skips. Eight errors were file-read or directory-entry access denials at `outputs/realistic-athlete/v1/athlete.glb`. The triage process read all 7,425,948 bytes and recovered SHA-256 `41119644afd267958c8fbc11375ff7a40626b846a3f1440a70e0aebc4b118f99`, matching the [original custody record](SOL-MAX-REALISTIC-ATHLETE.md). The five affected modules passed all 15 local tests using `python -B -m unittest discover -s tests -p '<module>.py' -v` for each of `test_athlete_graphite`, `test_athlete_insets`, `test_hand_relaxed`, `test_hand_thumb_relaxation` and `test_hand_wrist_support`. The supervisor's effective read access remains **NOT VERIFIED**.

## Held Carry

With both thread variables unset before Python startup, `python -B -m unittest -v tests.test_carry_upper.WalkTests` reproduced `Unregistered held correction` in class setup. A read-only recomputation on Python 3.13.7, NumPy 2.3.5 and SciPy 1.17.0 hashed to `60f9e0d3c3054367edb608c1229144132e9111459f8c4bc62d5f58ab2c7c697c`. The encoded fields that differed from the frozen receipt were `offsets_m` and `normals`. With both thread variables set to 1 before Python startup, the recomputation matched the frozen and registered digest `e0e95468b7b446ae0d7d48fcb13d385a1960bec5e59a3e728640be2c7f57f6c5`. This reproduces the [existing numerical environment requirement](ASTRA63-FNS-CONSUMER-READY.md#motion-controls-and-regression).

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
python -B -m unittest -v tests.test_carry_upper
python -B -m unittest -v tests.test_exercise_variations.VariationContractTests.test_changed_carry_tool_cannot_reissue_its_own_input_hash tests.test_exercise_variations.VariationContractTests.test_current_carry_needs_the_loose_exports_but_portable_review_does_not
python -S tests/source_gate.py
```

All nine held Carry tests passed with the single-thread environment. The original stale-tool and portable-reopen regressions both passed. The strict source gate passed 204 Python tests and 102 Node tests with zero skips. Live Carry remains **BLOCKED**. The regression checks confer no motion or human approval.

## Next verification

For supervisor verification, run discovery from a process that can hash the canonical athlete fixture and has both thread variables set before launching Python. Check the athlete and Carry fixture digests first. An access denial in that context still leaves the affected tests **NOT VERIFIED** there. The retarget cycle's local discovery results are recorded above.

See the [local run evidence](../../../work/overnight/exercise-factory-20261229-continuation) for the `lane3-*.log` files and custody hashes.
## Studio authoring and receipt resume

This cycle added a [factory29 receipt CLI](../../../studio/exercise_factory_batch.py)
and a recorded-assessment filter to [Exercise Studio](../../../studio/exercise_studio.html).
The dropdowns narrow the research library by family, equipment and evidence.
The diagnostic cards identify the exact CC0 asset and clip, bodyweight scope,
contact patches, motion and rights fingerprints, and recorded assessment
availability. Original-clip and source-direction results are visible
separately from MPFB floor, skin and loop results. Recorded assessments refer
to their own pinned historical reports. See [independent family acceptance](#independent-family-acceptance)
for the later measurements. The cards provide the receipt command and keep
both motions engineering **BLOCKED** with human review pending.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
python -B studio/exercise_factory_batch.py list
python -B studio/exercise_factory_batch.py prepare-batch authoring-final-328f41b push-up jumping-jack
python -B studio/exercise_factory_batch.py prepare-batch authoring-final-328f41b push-up jumping-jack
node studio/exercise_research_smoke.mjs outputs/factory29-authoring-browser
```

For a fresh preparation or browser run, substitute new output IDs. The
timed pair took **3.762 s** to prepare and **3.646 s** to recheck and reuse.
Both returned receipt integrity PASS, engineering BLOCKED and zero errors.
The exact FNS candidates are `Push-Up` and `Jumping Jack`, each with
`Bodyweight Only`. Aliases, duplicate selections and stale receipts are
refused. Resume rechecks current inputs and reuses matching receipts.
Diagnostic retargeting still uses the existing separate entrypoint.

| Saved receipt under `outputs/factory29-authoring-final-328f41b/` | SHA-256 |
| --- | --- |
| `push-up/add-exercise.json` | `5299ef99ffe96e85ec419a38022956a921d86d182e79d4974d9061f65a64098c` |
| `jumping-jack/add-exercise.json` | `73951d3aad43c1188c6bcdc6acc6ff0fee19200817b1c237719ef13d1909ec1c` |

An independent standard-library readback verified 58 referenced files per
receipt, including the CC0 pack, license and 163-joint MPFB bind listed above.
Source and rig checks passed. Six other quality gates remain NOT VERIFIED
and all five human decisions remain pending.

Chromium 145.0.7632.6 passed at 320 and 960 px. Each viewport checked 139
research entries, both recorded diagnostics, exact family and equipment
filter intersections, 23 altered projections, and all four existing authoring
routes. Neither candidate offered a playable review or Generate action.
Air squat had 60 checked inputs. Live Carry's Studio build files failed their
input check and its Generate control was disabled. Curl offered its ZIP review
control and the high-bar squat remained planned. There were zero UI build
POSTs, motion fetches and page errors. The [browser receipt](../../../outputs/factory29-authoring-browser/journey.json)
has SHA-256 `b9a19122805afbc41adf216be27cdb4b07248ff7b8b6f182ede5d0d8e5c66794`.
Independent readback checked all 22 screenshot headers and dimensions.

The strict source gate passed 208 Python and 102 Node tests with zero skips.
The first run exposed an eager NumPy import in the CLI tests. Moving the
scientific import behind the execution boundary restored the standard-library
gate. Twelve batch tests passed under `python -S`, 32 targeted tests passed
with scientific dependencies, and all 133 Node tests passed.

Full local discovery started before the import-boundary fix. With both
thread variables set to 1, `python -B -m unittest discover -s tests -v`
finished 1,110 tests in 632.101 s, with 1,098 passes, 12 optional curl
skips and zero failures or errors. The final strict gate and targeted suite
cover the corrected CLI. The prior athlete access and held Carry errors
did not recur locally. Supervisor-context access remains NOT VERIFIED.

Zero newly qualified movements and zero new human approvals. The fastest
measured path above produces input receipts. No exercise retarget, GLB,
recording, poster or ZIP was produced in this cycle. Keep live Carry blocked
until a fresh build is qualified. Next, establish a source-compatible exact
variation or a causal correction on a held-out motion, then require native
Blender, Khronos glTF, contact, deformation and decoded media verification
before exposing another playable review.

GitHub readback confirmed [PR #7](https://github.com/Forged-Sent/ForgedMotionStudio/pull/7)
open and draft at `328f41b5c2acd85e02b44f955154eb4e28557ce0`. Local changes
were prepared unstaged on its existing branch for the guarded supervisor.
## Historical assessment attribution

Studio now labels the Pushup and Jumping Jack assessments as historical and
displays the measured target GLB SHA-256. The factory receipt command verifies
current source inputs. The research projection suppresses assessments with
missing or malformed target identities, and the browser rejects invalid
assessment projections even when their projection digest has been recomputed.

Independent file readback matched both historical receipts to the existing
GLBs and confirmed distinct factory exports.

| Motion | Historical GLB SHA-256 | Factory GLB SHA-256 |
| --- | --- | --- |
| Pushup | `394643026c12d7f595151e861be7d52a367ac16f15873b9673c65206d12379f3` | `2c1df25976e9ebdcb268323bf662781d9b7573463bb22747d0691fc9bf5e8a97` |
| Jumping Jack | `2c44b2261e64ecd2c09461fe58ecf56ff87054d1060d02a33bfa8c977caaed34` | `8b12483820f7d88ebd40b63773d91fe3ca330b1427b622ddd20f3fe19bfdd85c` |

Run from the repository root, with `OPENBLAS_NUM_THREADS=1` and
`OMP_NUM_THREADS=1` for the source gate and browser server.

```powershell
python -B -m unittest -v tests.test_exercise_research tests.test_add_exercise
python -S tests/source_gate.py
node studio/exercise_research_smoke.mjs outputs/factory29-audit-assessment-scope
```

Targeted Python passed 25 tests. The strict source gate passed 208 Python and
102 Node tests with zero skips. Chromium 145.0.7632.6 passed at 320 and 960 px,
with 25 invalid projections rejected at each width, zero build requests and
zero motion fetches. Independent readback checked all 22 PNG headers. The
browser receipt is
`outputs/factory29-audit-assessment-scope/journey.json` with SHA-256
`b6e9efb733ab51ca467302108e290c9fd145501f28725bcf788dc0d9f4f9bb9d`.

Full local discovery (`python -B -m unittest discover -s tests -v`, both thread
variables set to 1) ran 1,111 tests in 600.874 s. It passed 1,098, skipped 12
optional curl tests, and recorded one error from the older assessment fixture
that omitted the now-required GLB pin. The updated fixture passed in the
25-test focused rerun. Full discovery on the final diff is NOT VERIFIED.

Zero movements qualified. Pushup, Jumping Jack and live Carry remain engineering
BLOCKED. Human approval is pending. For a future Pushup correction, first
obtain matched wrist, trunk and toe references and a palm-supported holdout
with comparable wrist extension. The factory export also needs a separate
causal explanation for strain outside the wrist field. The fastest observed
receipt-only run remains 3.762 s to prepare two sources and 3.646 s to verify
and reuse both.

Draft PR #7 and the local branch were verified at
`0249f577126d05c42f71147281227b26fb9196e9`. This update is unstaged.

## Hard trial 2 decision

**BLOCKED at `6dfd895b3a0ed79f931820d945618e53a2f7a517`.** A read-only Carry
replay reproduced 16 hand observations across two pinned 163-joint MPFB GLBs.
The frozen grip exceeds the shaft's transverse contact bound by at least
8.103977 mm. Translation or roll about that axis preserves the offending
span. The earlier palm, ring and little contact faces still fail. The short
stride is a regression control from the same unloaded Walk. The available
reference depicts long carry handles and supplies no matched dumbbell grasp
or loaded stop. [Decision, commands and acceptance criteria](../../../work/overnight/exercise-factory-20261229-continuation/trial2-decision.md)

The 103-input Carry preflight and eight focused tests passed. Khronos reopened
both GLBs with zero errors and five warnings per file. No new native, browser
or media build was run. Zero additional movements qualified, live Carry stays
blocked and human review is pending. No Astra readiness record was issued.
Before fitting, obtain a rights-documented exact two-dumbbell take, bilateral
grip views and a separately captured loaded holdout. Test transverse
feasibility with the original wrist seats before spending on a new export.
## Shared receiver replay

The [shared review batch receiver](../../../studio/exercise_review_check.py)
accepts the existing factory29 family diagnostics by exact variation, run,
retarget manifest SHA-256 and source receipt SHA-256. Each row can also take
an independent Blender report or media ZIP digest. A dash omits that optional
evidence. Source intake is regenerated before the measured gates are returned.
The archived package CLI was kept byte-identical because the family receipts
pin it as an input.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$push = @('push-up', 'receipt-retarget-01', '6b0cc36163b4ed00be984fdf833631cec72aaacbaf40fe13c6443318a5343658', '5299ef99ffe96e85ec419a38022956a921d86d182e79d4974d9061f65a64098c', '7f287973d32a2d18d014b879b3cc1676d20636813c1fd6bc7d51bc4a5d074ee6', '-')
$jump = @('jumping-jack', 'receipt-retarget-01', '96e0c328ccf9c9983dbaee8bb7e252aa1c6b96a56c897f39aae97c76b8cd754e', '73951d3aad43c1188c6bcdc6acc6ff0fee19200817b1c237719ef13d1909ec1c', '697042d8b7d823e8c86017a86cda4bb5a513fd6a6634f1197d82867635da77a6', '-')
python -B studio/exercise_review_check.py --family @push --family @jump
```

Using the Jumping Jack receipt digest with the Pushup manifest returned exit 1
with zero verified rows. Independent binary readback checked both GLB hashes,
163 joints per skin, and the hashes, dimensions and chunk CRCs of four
existing 320/960 px diagnostic PNGs. The exercise MP4 and ZIP remain
**NOT VERIFIED**.
The exact two-row replay took 188.171 s and exited 2 with two verified
diagnostics and two blocked movements. Source, rig, timing and pinned Blender
parity passed for both. The 19 Pushup and 35 Jumping Jack native samples stayed
within the strict sub-10 µm limit, with maxima of 3.301 and 2.744 µm.
Pushup target contacts passed, while all 602 skin probes failed and the loop
seam measured 19.715 mm. Jumping Jack failed contacts and ROM, all 498 skin
probes, and the 58.529 mm loop seam. Source contacts failed for both.
Human review remains pending and zero new movements qualified.

Run `python -B -m unittest -v tests.test_exercise_family_acceptance tests.test_exercise_review_check tests.test_animation_recipe_archive`
for the focused regression (12 passed, one optional curl skip).
`python -S tests/source_gate.py` passed 208 Python and 102 Node tests.
Full local discovery with `python -B -m unittest discover -s tests -v`
passed 1,100 of 1,112 tests in 623.198 s with 12 optional curl skips.
The earlier athlete access and held Carry errors did not recur locally.
Supervisor-context fixture access remains **NOT VERIFIED**.
Both logs and the exact source SHA-256 values are recorded in the
[continuation ledger](../../../work/overnight/exercise-factory-20261229-continuation/LIVE-LEDGER.md).
Draft PR #7 was open at `ef07a96e20092571818aa6abd4caed5ba7d107fa` at readback.
The receiver changes are unstaged. The fastest measured source intake is
3.762 s for two receipts and 3.646 s for verified reuse.

## Consumer bundle and exact equipment audit

At `6bb56a3909389fd8e58e9e9d1260efc3588b71f0`, the registered
[model-inclusive ZIP](../../../outputs/fns-consumer/20261216-c16/48649900454d6e69bc13831f56d208d6c789887f5efdeb4ffa858fbd00d73ec2.zip)
and [five-film cache](../../../outputs/fns-consumer/20261216-c15/cache.json)
passed integrity and fresh FFmpeg decode. The ZIP contains ten CRC-clean
members and one 163-joint MPFB skin. The side film has 120 frames at 30 fps
with a registered decoded timeline and 39.23 dB poster PSNR at frame 60.
Cache decode returned three 120-frame and two 90-frame films, all of one variation.

| Exact movement ID | Exact setup | FNS display name | Association |
| --- | --- | --- | --- |
| Goblet Squat | Bodyweight Only | Bodyweight Squat | Candidate with private preview |
| Goblet Squat | Dumbbells Only | Dumbbell Goblet Squat | Unmapped |
| Calf Raise | Bodyweight Only | Bodyweight Single-Leg Calf Raise | Unmapped |
| Calf Raise | Dumbbells Only | Dumbbell Single-Leg Calf Raise | Unmapped |

The pinned FNS catalog has 218 movement IDs, 872 pairs, 861 unmapped,
11 candidates, ten blocked candidates, zero confirmed and zero approved.
Python and JavaScript agreed on 17,528 workout contexts, 140 film selections
and 1,260 payloads. Bodyweight Only has eight eligible positions with fourth
day off and 20 with it on. The other three setups have zero.

Independent ZIP readback checked the original Studio review hash
`7fab4865d03f6fae03ca8fb79b1d96e08e38f761680bbf2eefab1af34439e0e1`,
all 12 evidence digests, and byte equality for the model, video and notices.
The registered source projection hashes to
`3900264556ce14edc9a1d1eb98af55f352f2909dbc406656c9bc5cd1910d77eb`.
The embedded synthetic MIT motion hashes to
`9a765bff2ceccef48b7f616ba58b560fa27f11c09482f4f42f2b09a444ec9ca7`.
The review identifies MPFB 2.0.16 core assets as CC0-1.0 and the addon as
GPL-3.0-or-later. Reference media are absent and redistribution review is pending.

The [independent check](../../../work/overnight/exercise-factory-20261229-continuation/consumer-audit-readback.py)
rejected 12 controls, including wrong setup and variation, stale pins,
a repinned confirmation and repinned motion provenance. The latest pin is
required on each cache reopen. The focused suite also verified that a
previously opened snapshot retains its checked bytes and that a new open
rejects modified or missing members.

```powershell
$base = 'outputs/fns-consumer/20261216-c16'
$cache = 'outputs/fns-consumer/20261216-c15'
$pin = '0f2c7510d7333017a6d67edadb5e26e2ac8d2c4681b57a19a710de64a2abd6a3'
$content = 'C:/ws_c/ForgedAndSent/ForgedAndSentFitness-main/mobile/assets/content'
python -S studio/consumer_bundle.py verify "$base/48649900454d6e69bc13831f56d208d6c789887f5efdeb4ffa858fbd00d73ec2.zip" --catalog "$base/catalog.json" --catalog-sha256 deb1aa4f41967f9ae933dc9beda2c375996e39fa8d52d0352b1497ebce2e3a7c --movement-id 'Goblet Squat' --equipment 'Bodyweight Only' --probe
python -S studio/consumer_cache.py verify $cache --cache-sha256 $pin --probe
node tests/consumer_cache_parity.mjs $cache $pin $content
python -B -S work/overnight/exercise-factory-20261229-continuation/consumer-audit-readback.py
python -B -m unittest -v tests.test_fns_crosswalk tests.test_consumer_bundle tests.test_consumer_cache tests.test_consumer_authoring tests.test_consumer_studio_batch
python -S tests/source_gate.py
```

Focused tests passed 66. The source gate passed 208 Python and 102 Node tests
with zero skips. No new native, browser or full discovery run in this audit.
No application or gate changes. Zero new qualified movements. Squat remains
a private preview with hip and knee intersections and human review pending.
Live Carry remains blocked. The next motion stage requires exact sources and
matched technique evidence before a new variation can enter consumer verification.

## Forearm plank source compatibility

The continuation quality queue lists Plank as its first distinct candidate.
The advisory inventory ranked Glute Bridge ahead of Plank but had no
compatible source for either. The
[exact plank packet](../../../reference-library/exercises/plank/plank.md)
and its cached oblique still show forearm and toe support. The still supplies
no full-duration hold evidence. The FNS Plank setup remains unresolved.

```powershell
python -B studio/exercise_factory_batch.py screen-source plank Plank
python -B studio/exercise_factory_batch.py screen-source plank Pushup
python -B studio/exercise_factory_batch.py screen-source plank pushup
python -B -S work/overnight/exercise-factory-20261229-continuation/cycle20-source-readback.py
python -B -m unittest -v tests.test_exercise_source_compatibility tests.test_add_exercise_batch tests.test_add_exercise
```

All three screenings exited 2 with engineering BLOCKED. The verified base
and add-on packs contained 87 and 75 actions. `Plank` and `pushup` returned
zero exact matches. `Pushup` found add-on action 50 with 198 channels at
24 fps. Its structural validity does not establish a forearm hold.
The readback script parsed the GLB JSON chunks, checked the CC0 and
MPFB notices, matched the target's 163 joints and rehashed the reports. See
the [local evidence folder](../../../work/overnight/exercise-factory-20261229-continuation)
for the three JSON files and the readback log. Focused Python verification
passed 34 tests. `python -B -S tests/source_gate.py` passed 208 Python and
102 Node tests with zero skips. The no-match screen took 1.680 s including
process startup.

Full local discovery with single-thread BLAS/OpenMP
(`python -B -m unittest discover -s tests -v`) ran 1,114 tests in 653.839 s.
It passed 1,102 with 12 optional skips and no errors. The run loaded the
initial version of the new negative test. The focused run passed its final
CLI-level version. The historical athlete access and held Carry errors
did not recur locally. Supervisor-context fixture access remains unverified.

Zero new movements qualified. Existing receipt preparation remains the
fastest measured path, 3.762 s for two diagnostic receipts and 3.646 s
for verified reuse. Next obtain a rights-cleared full-duration forearm hold
with matched technique evidence and establish the exact FNS pairing.
Only then evaluate bilateral forearm and toe contacts and body line,
followed by native parity, skin, browser and media checks. No new motion
exports or archive candidates were produced. GitHub readback confirmed
draft PR #7 open at the local base HEAD
`486c4324cb8d63a94ba4fe2f3ea89aa2ee43f23f`. This cycle's changes are local
and unstaged. [PR #7](https://github.com/Forged-Sent/ForgedMotionStudio/pull/7)

## Factory receipt dry run and failed-row retry

The [Factory CLI](../../../studio/exercise_factory_batch.py) adds
`--dry-run` and a retry mode bound to the SHA-256 of a prior write
report. A dry run resolves the same source, rights, normalized motion
and rig inputs as a write and reports which receipts it could prepare
or reuse. A retry with the same run and ordered IDs sends failed rows
to the existing exclusive-create writer. It recompiles the successful
rows to validate receipt freshness and compares the resulting digests to
the prior report and current files. Progress goes to stderr. Stdout
keeps the full ordered report, including previously successful rows.
An interrupted write without a complete JSON report can use the regular
prepare command to verify and reuse the receipts already present.

```powershell
$evidencePath = 'work/overnight/exercise-factory-20261229-continuation'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
python -B studio/exercise_factory_batch.py prepare-batch cycle21-batch push-up jumping-jack --dry-run
python -B studio/exercise_factory_batch.py prepare-batch cycle21-batch push-up jumping-jack > "$evidencePath/cycle21-prepare.json"
$reportPin = (Get-FileHash "$evidencePath/cycle21-prepare.json").Hash.ToLowerInvariant()
python -B studio/exercise_factory_batch.py prepare-batch cycle21-batch push-up jumping-jack --retry-report "$evidencePath/cycle21-prepare.json" --retry-sha256 $reportPin
python -B -S "$evidencePath/cycle21-readback.py"
python -B -m unittest -v tests.test_add_exercise_batch tests.test_add_exercise tests.test_exercise_source_compatibility
python -S tests/source_gate.py
```

All three receipt commands exited 0. Dry run took 4.204 s and left the
selected output folder absent. Prepare took 3.982 s and wrote two receipts
to `outputs/factory29-cycle21-batch/`. Replay took 4.166 s and reused both
receipts. The previous 3.762 s preparation and 3.646 s verified reuse remain
the fastest observed two-receipt timings. The standard-library readback
decoded the original source action and 163-joint bind GLB headers and JSON,
and matched the SHA-256 values of the two receipts, both notices and the
source and rig. Exact pins are in the ignored `cycle21-readback.log`.

Focused verification passed 38 Python tests. Controls covered missing and
corrupt source bytes, stale receipt contents, partial batch recovery,
changed report pins, selection order and revalidation of a previously
successful row. The strict source gate passed 211 Python and 102 Node tests
with zero skips.

Full local discovery (`python -B -m unittest discover -s tests -v`) ran
1,118 tests in 634.053 s with single-thread BLAS/OpenMP. It passed 1,106
with 12 optional curl skips and zero errors. The earlier fixture
permission and held Carry errors did not recur locally.
Supervisor-context access remains unverified. See `cycle21-full.log`.

Zero newly qualified movements. The two outputs are diagnostic receipts
with engineering BLOCKED and human review pending. Retarget, contacts,
deformation, media and motion approval are outside this cycle. Live Carry
remains BLOCKED. The next movement qualification stage requires exact
licensed source and technique evidence, then movement-specific retarget,
contact, deformation and independent media QA. No new archive candidates
or Astra readiness evidence. The six owner file hashes were verified and
the index is empty. GitHub confirmed the open draft PR at the checkout
head `adf4758f86fbd76c3e89c3af213fdf2e583d74b5`. The cycle changes are
local and unstaged. [PR #7](https://github.com/Forged-Sent/ForgedMotionStudio/pull/7)

## Cross-component regression at b0e94fb

The family acceptance receiver now requires a lowercase SHA-256 for every
evidence file and replays geometry
from the same verified GLB bytes used for its report. Before the fix, a null
digest accepted the 96,871-byte Pushup `source-plan.json`. The independent
readback reissued that manifest in memory with the null digest. The shared
receiver rejected it with exit 1 and zero verified rows. A Pushup request with
the Jumping Jack source receipt pin also exited 1 with zero verified rows.
[Receiver implementation](../../../studio/exercise_family_acceptance.py)

The pinned retry reused both diagnostic receipts without generating motion.
Readback matched all eight artifact pins per retarget, both source receipts,
CC0 action identities, original source and rights bytes, and the 163-joint
MPFB bind. The fastest measured two-receipt intake remains 3.762 s to prepare
and 3.646 s for verified reuse from the earlier cycle.

The two-row receiver command exited 2 with both
diagnostics verified and both movements BLOCKED. The report is byte-identical
to the prior replay, SHA-256
`59c7e89d808d9bbebeb3a864898362b8a74340c8575e5b02d6d4f9b1eb1d835f`.
Pinned Blender parity passed at 19 Pushup and 35 Jumping Jack times. Target
contacts passed for Pushup and failed for Jumping Jack. Source contacts
failed for both. Skin failed on 602/602 Pushup and 498/498 Jumping Jack probes.
The respective surface seams were 19.715 mm and 58.529 mm. Independent
readback counted 163 joints per GLB and verified the four existing diagnostic
posters. Exercise media are still **NOT VERIFIED**. No motion or media was
rebuilt and human approval is pending. [Replay command and pins](#shared-receiver-replay)

Chromium 145.0.7632.6 passed at 320 and 960 px. Each width rejected 25 invalid
research payloads. Across both widths, the UI made zero build POSTs, fetched
no motion assets and logged zero page errors. A separate reader checked all
22 PNGs through their final chunk CRC. Air squat reported 60 checked inputs.
Live Carry reported missing or changed Studio build files and remains BLOCKED.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$w = 'work/overnight/exercise-factory-20261229-continuation'
python -B studio/exercise_factory_batch.py prepare-batch cycle21-batch push-up jumping-jack --retry-report "$w/cycle21-prepare.json" --retry-sha256 9e95f10691bb2102f6c6386d41857c8a01b6ec2ced4ae31894481880a0d2f4cc
node studio/exercise_research_smoke.mjs outputs/factory29-cycle22-browser
node --experimental-default-type=module --test (Get-ChildItem tests -Filter '*.test.mjs' | ForEach-Object FullName)
python -B "$w/cycle22-integrity-readback.py"
python -B -S "$w/lane17-readback.py"
python -B -m unittest -v tests.test_add_exercise tests.test_add_exercise_batch tests.test_exercise_source_compatibility tests.test_exercise_research tests.test_exercise_family_acceptance tests.test_exercise_review_check tests.test_animation_recipe tests.test_animation_recipe_archive tests.test_fns_crosswalk tests.test_consumer_authoring tests.test_consumer_studio_batch tests.test_consumer_bundle tests.test_consumer_cache tests.test_carry_preflight
python -B -S tests/source_gate.py
python -B -m unittest discover -s tests -v
```

Focused Python passed 131 with one optional curl skip. All 133 Node tests
passed. The strict source gate passed 211 Python and 102 Node with zero
skips. Final full discovery passed 1,108 of 1,120 tests with 12 optional
curl skips and zero errors in 768.344 s.
[Full regression log](../../../work/overnight/exercise-factory-20261229-continuation/cycle22-full-final.log)

The earlier athlete fixture was readable in this worker, 7,425,948
bytes with its registered digest, and its five affected modules passed.
Clearing the thread variables reproduced the held Carry setup error.
With both set to `1`, the recomputed correction matched the registered
`e0e95468b7b446ae0d7d48fcb13d385a1960bec5e59a3e728640be2c7f57f6c5`
and all nine held Carry tests passed. The default-thread recomputation
produced `60f9e0d3c3054367edb608c1229144132e9111459f8c4bc62d5f58ab2c7c697c`.
Supervisor-context access to the athlete fixture remains **NOT VERIFIED**.

Zero new technically qualified movements. Next, bind independently reopened
diagnostic media to the exact existing Pushup retarget. Movement qualification
still requires a viable licensed source with exact technique evidence, then
motion-specific contact, skin, native, browser and media checks. The six owner
files retain their opening SHA-256 values. The index is empty and the changes
are local and unstaged. GitHub returned the open draft at
`b0e94fb629ea4637c3d508e1020796efbf23d6a7`. [PR #7](https://github.com/Forged-Sent/ForgedMotionStudio/pull/7)

## Diagnostic media manifest binding at 3754ef2

The family receiver requires `capture.json.manifest_sha256` to match the
independent retarget manifest pin. A canonical ZIP with an absent or different
manifest digest is refused before video decode, even if the GLB, motion and
source receipt still match.

The local readback command
`python -B work/overnight/exercise-factory-20261229-continuation/cycle24-media-readback.py`
checked all four ZIP members and their CRCs, decoded 37 frames at 24 fps,
checked the poster and rejected a changed manifest. The synthetic control ZIP
digest is `f5349c348690777c5da73e116f15a6415317b6176a1594c94f88f4bc1c5b8644`.
The existing Pushup manifest and GLB hashes were independently read back as
`6b0cc36163b4ed00be984fdf833631cec72aaacbaf40fe13c6443318a5343658`
and `2c1df25976e9ebdcb268323bf662781d9b7573463bb22747d0691fc9bf5e8a97`.
Exercise recording and ZIP reopen remain **NOT VERIFIED**. The next media
step is to record the exact diagnostic GLB clock in a fresh scope and reopen
the matching MP4, poster and ZIP with independently captured pins.

Zero newly qualified movements. Pushup, Jumping Jack and live Carry remain
**BLOCKED**. Human reviews are pending. The fastest recorded two-receipt
intake remains 3.762 s to prepare and 3.646 s to verify and reuse. The local
branch and origin tracking ref are at `3754ef22598e87e2bf9747af1eb924d506efd7ca`.
The preceding checkpoint records PR #7 as draft.

Verification passed with 11 focused tests and one optional curl skip, plus
211 Python and 102 Node tests in `python -B -S tests/source_gate.py`.
Full `python -B -m unittest discover -s tests -v` with both BLAS/OpenMP
thread counts set to one passed 1,108 tests with 12 skips in 636.776 s.
Supervisor-context fixture access remains unverified. GitHub confirmed
[PR #7](https://github.com/Forged-Sent/ForgedMotionStudio/pull/7) is open
and draft. The four changed files are unstaged and all six owner hashes match.

## Independent intake and receiver negative tests at 2e3a7be

The [family receiver tests](../../../tests/test_exercise_family_acceptance.py)
now exercise the batch entry point with a rehashed stale registry revision,
an incomplete artifact table, a missing pinned artifact, and an old manifest
digest. The receiver reports exit 1 and zero verified rows. Reissuing the
manifest with an approval claim in any of the five human review domains,
or with export or public readiness enabled, also fails. A ZIP payload mutation
trips the member CRC, and a truncated ZIP trips the footer check. Both stop
before media decode.

Run the existing [pinned family replay](#shared-receiver-replay) and
[consumer archive and cache probes](#consumer-bundle-and-exact-equipment-audit)
for the old contracts. The [cycle logs](../../../outputs/factory29-cycle26-verification/)
also include independent binary readbacks and the focused regression.

```powershell
python -B -m unittest -v tests.test_exercise_family_acceptance tests.test_exercise_review_check tests.test_add_exercise tests.test_add_exercise_batch tests.test_exercise_source_compatibility tests.test_animation_recipe_archive tests.test_fns_crosswalk tests.test_consumer_authoring tests.test_consumer_studio_batch tests.test_consumer_bundle tests.test_consumer_cache
python -S tests/source_gate.py
python -B work/overnight/exercise-factory-20261229-continuation/cycle22-integrity-readback.py
python -B -S work/overnight/exercise-factory-20261229-continuation/consumer-audit-readback.py
```

The focused run passed 119 of 120 with one optional curl skip. The final
family test file passed 9 of 9 after adding the missing-file and old-pin
controls. The strict source gate passed 211 Python and 102 Node tests.
With single-thread BLAS and OpenMP, the five affected athlete modules,
held Carry and both stale-tool and portable-reopen regressions passed all
26 tests locally. Full discovery was outside this focused rerun.
Supervisor-context access remains **NOT VERIFIED**.

The pinned family replay returned exit 2 with two verified and two blocked.
Its report SHA-256 is
`59c7e89d808d9bbebeb3a864898362b8a74340c8575e5b02d6d4f9b1eb1d835f`.
Independent readback checked 16 artifact pins, source notices and rig
identity. The registered consumer ZIP and five-film cache passed fresh decode.
GitHub showed [PR #7](https://github.com/Forged-Sent/ForgedMotionStudio/pull/7)
open and draft at `2e3a7be771bae45afa18b6a705b0be46e1a24e67`. The six owner
files matched their starting hashes and the index remained empty.

Zero new movements qualified. Pushup and Jumping Jack diagnostic media
remain **NOT VERIFIED**, live Carry remains **BLOCKED**, and the registered
air squat remains a private technical preview with human review pending.
The next queued step is an independently reopened diagnostic recording and
ZIP bound to the exact Pushup manifest. The fastest measured source intake
remains 2.936 s for two receipts and 2.996 s for verified retry.

## Developer intake benchmark

Cycle 25 measured exact `push-up` and `jumping-jack` receipt intake at
`eee090ab5b44c7cf366c18ad7ec80113462b8d62`. With BLAS and OpenMP thread
overrides unset, the median of three cold-process batches was 3.097 s for
fresh preparation and 3.090 s for verified retry. Two separate invocations
for the same pair took 4.350 s and 4.437 s respectively, using the median
of the three paired totals. One batch saved 28.8% and 30.4%. The fastest
measured batch took 2.936 s to prepare and 2.996 s to retry, in different
trials. Each timing includes child process startup and report emission.
The filesystem cache was uncontrolled. Three additional one-thread batch
trials showed no consistent gain.

A profiled fresh batch spent 1.532 s cumulatively in the import loader
and 1.443 s in two normalizations. Use a single ordered batch to amortize
startup across the selected IDs. This workflow uses the existing CLI and
retains normalization, rights, rig and receipt validation on every row.
The corresponding architecture change is documentation only.

```powershell
$run = 'bench25-next'
$report = "work/overnight/exercise-factory-20261229-continuation/$run-fresh.json"
python -B studio/exercise_factory_batch.py prepare-batch $run push-up jumping-jack > $report
$pin = (Get-FileHash $report -Algorithm SHA256).Hash.ToLowerInvariant()
python -B studio/exercise_factory_batch.py prepare-batch $run push-up jumping-jack --retry-report $report --retry-sha256 $pin
```

Use a fresh run ID for another cold measurement. The recorded run used
Python subprocess capture to retain stdout bytes exactly. The capture
and pin for that run are in the ignored
`work/overnight/exercise-factory-20261229-continuation/` directory.
`bench25.py`, `bench25-split.py`, and `bench25-readback.py` record the exact
commands, measurements, and independent standard-library verification.
A wrong report hash and a reversed retry selection each exited 2.

| Exact ID | Source action | Receipt bytes | Receipt SHA-256 |
| --- | --- | ---: | --- |
| `push-up` | 50, Pushup | 10,717 | `5299ef99ffe96e85ec419a38022956a921d86d182e79d4974d9061f65a64098c` |
| `jumping-jack` | 40, Jumping Jacks | 10,609 | `73951d3aad43c1188c6bcdc6acc6ff0fee19200817b1c237719ef13d1909ec1c` |

One pair writes 21,326 bytes of receipts in `outputs/factory29-bench25-1/`.
Independent readback checked 24 timed reports and 36 receipt references
covering 18 distinct receipt files. Both binary actions, normalized motion
pins, source and rig notices, 163-joint MPFB bind, and current tool hashes
matched. Full hashes appear in `bench25-readback.log`. The runs produced zero
new technically qualified exercises and zero new human approvals. Retarget,
native Blender, glTF, Chromium, and media checks were outside this
receipt-only cycle. Pushup, Jumping Jack and live Carry remain BLOCKED.

The next development stage is exact diagnostic media binding and
independent reopen for the existing Pushup retarget, followed by
source/technique compatibility for a distinct movement before any
qualification run. No benchmark outputs warrant archiving. Draft
[PR #7](https://github.com/Forged-Sent/ForgedMotionStudio/pull/7) was open
at the benchmark commit. The architecture and handoff edits are unstaged.

Targeted intake, batch and compatibility tests passed 38. The strict
`python -B -S tests/source_gate.py` passed 211 Python and 102 Node tests.
Full discovery was not rerun for this documentation-only change. The
historical athlete GLB was readable in this process with SHA-256
`41119644afd267958c8fbc11375ff7a40626b846a3f1440a70e0aebc4b118f99`.
Supervisor-context access remains unverified. Six owner-file hashes
matched the opening snapshot and the index was empty.

## Push-Up diagnostic recording at f2154ec

One Chromium capture recorded the existing 163-joint MPFB GLB from
`outputs/factory29-receipt-retarget-01/retarget/push-up/`. The capture
uses the existing Studio diagnostic view, the side camera, and the recipe's
24 Hz clock. The only code change is the standalone receiver's optional
`--media-run` lookup. The original manifest, source receipt, GLB and
native evidence stay in the original run.

The new files are under
`outputs/factory29-push-up-review-01/push-up/`. The canonical
`family-review.zip` is 6,408,102 bytes. Independent readback checked all
four ZIP member CRCs and hashes against the separate files and verified the
source action, matching CC0 notice, MPFB bind, and rig notice. The model is
Mesh2Motion action 50 (`Pushup`) retargeted to MPFB. The receipt records
`Push-Up + Bodyweight Only` as the exact FNS candidate.

| Evidence | SHA-256 |
| --- | --- |
| Original manifest | `6b0cc36163b4ed00be984fdf833631cec72aaacbaf40fe13c6443318a5343658` |
| Original source receipt | `5299ef99ffe96e85ec419a38022956a921d86d182e79d4974d9061f65a64098c` |
| Original Blender parity | `7f287973d32a2d18d014b879b3cc1676d20636813c1fd6bc7d51bc4a5d074ee6` |
| ZIP | `792665982caf148dccf215281ab5ef13ce9f0369e63a264699628ca3190236bb` |
| `diagnostic.glb` | `2c1df25976e9ebdcb268323bf662781d9b7573463bb22747d0691fc9bf5e8a97` |
| `recording.mp4` | `3bfdea224fe688b1db21d328db5eae096b5e03c133584affad4f63978c301dcb` |
| `poster.png` | `df22736dda791cf894c7180b022af9b961ab7e6205d4fc017246d332b8b7a385` |
| `capture.json` | `1090bec43feccfbf18a7351f3f26e33c4335cfd6c9fef9058f4a7b086ee45c33` |

The 960 px H.264 recording has 37 frames over 37/24 s. Exact presentation
timestamps run from 0 to 18,432 in a 1/12,288 s time base with 512 ticks
per frame. Two opening capture frames match, giving 36 distinct PNGs.
The decoded 960 px poster matches recording frame 18 at 0.75 s with
44.95 dB RGB PSNR. Across the 37 capture-to-video comparisons, the
minimum PSNR was 56.96 dB.

Chromium 145.0.7632.6 played the SHA-pinned GLB to its endpoint at both
320 and 960 px. It passed all 38 skin/joint comparisons, with worst errors
of 0.241/0.123 µm. The existing Blender 4.5.11 LTS evidence binds the same
GLB, motion, and 19-sample schedule. Its worst errors are 3.301/2.971 µm
against the strict 10 µm limit. Fresh Khronos validation of the byte-identical
copy matched the old report with zero errors and one
`NODE_SKINNED_MESH_NON_ROOT` warning.

The single capture invocation and its package and independent replay were:

```powershell
$work = 'work/overnight/exercise-factory-20261229-continuation'
$out = 'outputs/factory29-push-up-review-01'
node --check "$work/cycle29-capture.mjs"
node "$work/cycle29-capture.mjs"
python -B "$work/cycle29-package.py"
node studio/validate_gltf.mjs "$out/push-up/diagnostic.glb"
python -B -S "$work/cycle29-readback.py"
```

Reopen uses the four SHA-256 values from the first four table rows:

```powershell
python -B studio/exercise_family_acceptance.py receipt-retarget-01 push-up --sha256 6b0cc36163b4ed00be984fdf833631cec72aaacbaf40fe13c6443318a5343658 --source-receipt-sha256 5299ef99ffe96e85ec419a38022956a921d86d182e79d4974d9061f65a64098c --native-sha256 7f287973d32a2d18d014b879b3cc1676d20636813c1fd6bc7d51bc4a5d074ee6 --media-sha256 792665982caf148dccf215281ab5ef13ce9f0369e63a264699628ca3190236bb --media-run push-up-review-01
```

The receiver returned **2** with integrity and media **PASS** and engineering
**BLOCKED**. The decoded timeline SHA-256 is
`941dad1f1cf1be9942f9c895846ed8761098cc32d2fb73b854e18d04768c97af`.
Supplying 64 zeroes for `--sha256` exited 1 with a
`family-retarget.json` fingerprint mismatch. A one-byte ZIP mutation in
`outputs/factory29-push-up-review-changed/push-up/`, read with
`--media-run push-up-review-changed` and the intact ZIP pin, exited 1
with a `family-review.zip` fingerprint mismatch. A missing ZIP pin or
traversal in the media run ID each exited 1. The original package was used
for the positive replay. Logs, the independent report and starting hashes
are in the review output folder.

Zero newly qualified movements. The decoded seam remains 19.715 mm, the
skin predicate failed at 602 of 602 probes, source contacts failed, and
wrist, entry and hip posture still require review. Target contacts passed.
All five human reviews remain pending. The next Push-Up engineering step
requires a source-backed wrist and entry hypothesis with a held-out control.
Any distinct movement first needs exact licensed local source and technique
compatibility. The fastest recorded two-receipt intake remains 2.936 s
fresh and 2.996 s on verified retry.

The focused receiver suite passed all nine tests. The strict
`python -B -S tests/source_gate.py` passed 211 Python and 102 Node tests
with zero skips. The existing draft stayed open at
`f2154ec8e23f7d6e2c8f06c52ba28b6a8de99f82`. [PR #7](https://github.com/Forged-Sent/ForgedMotionStudio/pull/7)

Full local discovery passed 1,109 of 1,121 tests with 12 optional curl
skips and zero errors. It ran `python -B -m unittest discover -s tests -v`
with `OPENBLAS_NUM_THREADS=1` and `OMP_NUM_THREADS=1` in 809.655 s.
The earlier athlete access and held Carry errors did not recur in this
shell. Supervisor-context access remains unverified. The full log SHA-256
is `c9a84c2844862bb23384e7cf9ce5b839d0c09ebe6f4f82f258a59a1ea43632da`.
The owner files and protected Push-Up inputs matched their opening hashes.
The index was empty and C: had 44.51 GiB free at the final check.

## Opt-in Chromium parity replay at d67dc38

The [family receiver](../../../studio/exercise_family_acceptance.py) accepts an
independently pinned Chromium report. The capture run can be selected separately
from the source run and the media ZIP. The receiver binds the report to the
exact retarget GLB and parity plan, checks every scheduled observation at 320
and 960 px, and compares each reported playback endpoint to the decoded GLB
clock. The browser gate rejects invalid evidence with exit 1. Omitting the
browser pin preserves browser `NOT VERIFIED`. Khronos remains `NOT VERIFIED`
in this receiver and all five human review decisions remain pending.

From the repository root, replay the existing Push-Up ZIP and browser report.

```powershell
python -B studio/exercise_family_acceptance.py receipt-retarget-01 push-up --sha256 6b0cc36163b4ed00be984fdf833631cec72aaacbaf40fe13c6443318a5343658 --source-receipt-sha256 5299ef99ffe96e85ec419a38022956a921d86d182e79d4974d9061f65a64098c --native-sha256 7f287973d32a2d18d014b879b3cc1676d20636813c1fd6bc7d51bc4a5d074ee6 --media-sha256 792665982caf148dccf215281ab5ef13ce9f0369e63a264699628ca3190236bb --media-run push-up-review-01 --browser-run push-up-review-01 --browser-sha256 4d7a143b874cb0a0c0ac869d555a03a4f5de5afe4f0515fa4ebc61e53473064f
python -B -m unittest discover -s tests -p test_exercise_family_acceptance.py -v
python -S tests/source_gate.py
```

The replay exited 2 with integrity, native parity, media and browser PASS,
and engineering BLOCKED. Chromium 145.0.7632.6 supplied 38 probes, 19 at each
width, with peak skin and joint differences of 0.241 µm and 0.123 µm.
Both playback endpoints were 1.5416666269302368 s. The receiver rejected
an all-zero browser pin with exit 1 and a report fingerprint error.
The focused suite passed 11 tests. The strict source gate exited 0.

The [receiver report](../../../outputs/factory29-browser-receiver-01/receiver.json)
has SHA-256 `12e5904077da1b1f879a4039e69374be5d5c03823f9d7996130739d6992691d4`.
A separate run of
`python -B -S work/overnight/exercise-factory-20261229-continuation/cycle29-readback.py`
reproduced the [independent readback](../../../outputs/factory29-browser-receiver-01/independent-readback.json)
byte for byte. Only browser evidence changed in the receiver report compared
with the prior replay. The source-contact, skin and playback gates still fail,
including the 19.715 mm seam. This cycle used existing artifacts and qualified
zero new movements. The next Push-Up stage requires a source-backed hypothesis
for wrist and entry correction and a held-out control. The changes are local
and unstaged on the existing draft PR branch at `d67dc3874e9963a09b5d05f149cc94385ecff2e4`.

Full local discovery via `python -B -m unittest discover -s tests -v` with OpenBLAS and OpenMP each limited to one thread passed 1,111 of 1,123 tests in 1,110.031 s, with 12 optional skips and zero failures or errors. The log at `outputs/factory29-browser-receiver-01/full-regression.log` has SHA-256 `564f7b357ac565b4cb67dee2f40429f2b205ea6d269accb70e5a6d3137699738`. The strict source gate passed 211 Python and 102 Node tests.

## Opt-in Khronos report replay at 53694a9

The [standalone receiver](../../../studio/exercise_family_acceptance.py) accepts
`--khronos-sha256` for the existing report beside the retarget GLB. It checks
the report bytes against the independent pin and the report's GLB digest against
the decoded model bytes. It reconciles every issue severity with the four
reported counts, rejects errors and truncation, and preserves each warning with
its recorded disposition. Omitting the pin leaves Khronos `NOT VERIFIED`.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
python -B studio/exercise_family_acceptance.py receipt-retarget-01 push-up --sha256 6b0cc36163b4ed00be984fdf833631cec72aaacbaf40fe13c6443318a5343658 --source-receipt-sha256 5299ef99ffe96e85ec419a38022956a921d86d182e79d4974d9061f65a64098c --native-sha256 7f287973d32a2d18d014b879b3cc1676d20636813c1fd6bc7d51bc4a5d074ee6 --media-sha256 792665982caf148dccf215281ab5ef13ce9f0369e63a264699628ca3190236bb --media-run push-up-review-01 --browser-run push-up-review-01 --browser-sha256 4d7a143b874cb0a0c0ac869d555a03a4f5de5afe4f0515fa4ebc61e53473064f --khronos-sha256 847e2866f8165300ba074ae982fafb7e9e954f543cd4411fa2e23bbe35482274
python -B -S outputs/factory29-khronos-receiver-01/independent-readback.py
python -B -m unittest discover -s tests -p test_exercise_family_acceptance.py -v
python -S tests/source_gate.py
```

The single replay exited **2** with integrity, native parity, media, browser,
and Khronos **PASS**. Khronos 2.0.0-dev.3.10 reported zero errors, one warning,
two informational issues and zero hints. The receiver preserves
`NODE_SKINNED_MESH_NON_ROOT` at `/nodes/164` and its local-preview disposition.
The GLB SHA-256 is
`2c1df25976e9ebdcb268323bf662781d9b7573463bb22747d0691fc9bf5e8a97`.
The [receiver JSON](../../../outputs/factory29-khronos-receiver-01/receiver.json)
has SHA-256 `0a377ac7a6e29fe5e23f103b72b10119927592a02e0f54c7fa6c833aa11d7ac6`.
The [independent readback](../../../outputs/factory29-khronos-receiver-01/independent-readback.json)
rehashes the original source, notices, rig, GLB, ZIP members and report. It
confirms that only `gates.khronos` and `measurements.khronos` differ from
cycle 33.

Push-Up engineering is **BLOCKED** on source contacts, skin and playback.
All five human reviews are pending. Zero movements qualified and no motion
or media was rebuilt. The fastest previously measured two-receipt intake is
2.936 s fresh and 2.996 s on verified retry. A further Push-Up correction
requires source evidence for a wrist and entry hypothesis and a held-out
control.

The focused receiver suite passed 14 tests, including wrong report and GLB
pins, truncation, errors, malformed or inconsistent counts, and missing
warning dispositions. The strict source gate passed 211 Python and 102 Node
tests. Full discovery was outside this replay. The four tracked changes are
unstaged on the existing PR #7 branch at `53694a92ba5c19649a1ee00014b1ffe1a55f0989`.
All six owner file hashes matched and the index was empty.
