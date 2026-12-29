# Exercise factory preflight, December 28, 2026

The opt-in [batch CLI](../../../studio/add_exercise.py) prepares versioned
family receipts for the two existing diagnostic profiles. This slice
qualified **zero new movements**. A successful receipt is evidence of checked
inputs and reproducible policy. Both motions remain engineering **BLOCKED**
and all human approvals are pending.

## Reproduce

From the repository root, run this command with a fresh run ID, then repeat
it with the same ID to verify reuse.

```powershell
python -B studio/add_exercise.py prepare-batch recipe-proof-final push-up jumping-jack --family-recipe
$env:Path = 'C:\Program Files\nodejs;' + $env:Path
python -S tests/source_gate.py
python -B -m unittest discover -s tests -v
```

The opt-in command writes one `add-exercise.json` per variation under
`outputs/factory28-recipe-proof-final/`. A repeat compiles current inputs before
comparing receipt bytes. Changed or unavailable inputs block reuse. The
existing command without the flag continues to use the historical receipt
format and locations.

## What the two profiles require

| Exact variation ID | Floor support | Current motion blocker |
| --- | --- | --- |
| `push-up` | Left and right palms and toe patches through the action | Wrist pinch, entry and trunk posture, approximately 19.79 mm seam |
| `jumping-jack` | Left and right rolling soles during stance, released during flight | Approximately 6.79 mm landing slip, 58.53 mm seam and stock Blender source import mismatches |

The contract uses the exact Mesh2Motion actions and the installed MPFB bind.
The FNS candidates are `Push-Up` and `Jumping Jack`, each with `Bodyweight Only`.
The numbers above
are from the [December 23 diagnostic closeout](ASTRA63-MOTION-SCALE-20261223.md).
The batch exercises source intake and verifies the target bind. Retargeting,
capture and motion-quality measurements were outside this focused cycle.

## Next integration stage

1. Connect the family receipt to the existing diagnostic retarget and archive
   receiver. Bind that receiver's measured contact, ROM, deformation and
   playback evidence to one independently reopened GLB, MP4, poster and ZIP.
   Store source-specific blocker evidence alongside the artifact so another
   source can reuse the family requirements.
2. Resolve one causal movement blocker. Keep Pushup's four original support
   patches during matched wrist and entry checks. Screen Jumping Jacks for a
   licensed source with a natural narrow reset before another full build.
3. Require strict native Blender parity, recorded browser checks and fresh
   contact and deformation results before enabling another Studio Generate
   route. Keep exact FNS pairing and the human decisions separate.

The change was prepared locally on
`codex/astra63-motion-continuation-20261214-235506` at
`ef1c601e9a1feec1ef314d7501610b7fce082dc5`. The continuing PR was verified
open and draft. [PR #7](https://github.com/Forged-Sent/ForgedMotionStudio/pull/7)

## Receipt replay

The two-item batch prepared in 5.65 s and reused both receipts in 4.95 s
including process startup. Both commands exited 0, with
`status_scope=receipt_integrity` and engineering `BLOCKED`. Alias and duplicate
CLI controls each exited 2. An independent standard-library reader reopened
both saved receipts and checked the receipt, source, notice, bind and tool
hashes, action names and indices, 163 joints, support regions and pending
review flags. The complete batch timing and independent readback are in the
local [evidence folder](../../../work/overnight/exercise-factory-20261228).

| Receipt | Bytes | SHA-256 |
| --- | ---: | --- |
| `outputs/factory28-recipe-proof-final/push-up/add-exercise.json` | 10,717 | `d1c14faaa7fd955da20f927fe4676e886886079e64c128245954dcf7f3cbd7cf` |
| `outputs/factory28-recipe-proof-final/jumping-jack/add-exercise.json` | 10,609 | `8f8f6595ad6fef94e01116db157973664e96ee65fd248d0e8a3c8a9a57a4c9a3` |

Bind vertex counts identify eligible support regions. The independent readback
found 1,241 and 1,246 palm vertices, 4,233 and 4,206 toe vertices, and 5,999
and 5,989 sole vertices for left and right respectively. Qualification still
requires measured floor contact during motion.

## Verification

- **PASS** for intake and batch tests. `python -B -m unittest -v tests.test_add_exercise tests.test_add_exercise_batch`
  ran 28 tests, including rejection of modified or unknown quality, stale
  receipts, unsupported equipment and parameters, and legacy CLI replay.
- **PASS** for `python -S tests/source_gate.py` using Node 22.19.0 through the
  process-local PATH above. It ran 201 Python and 102 Node tests. The default
  launcher Node 24.22.1 rejected the existing module flag.
- **PASS** for both real receipt replays, including the existing
  `d23-authoring-proof-04` pair without the family flag. The 12 optional
  sealed-curl checks also passed with the existing pinned review ZIP.
- **NOT VERIFIED** for new Blender, Khronos glTF, Chromium or FFmpeg motion
  qualification. This cycle issued receipts and performed source and bind
  checks only.
- **PARTIAL** for full Python discovery. It ran 1,094 tests in 862.762 s,
  with one failure, one error and 12 optional curl skips. The pre-edit
  comparison had the same two carry failures. Live carry inputs were
  unavailable and the saved carry receipt pins a different
  `studio/animation_recipe.py` fingerprint. The skipped curl checks and the
  later CLI routing regression passed in separate targeted runs.

## Stopped-run recovery (December 28 evening)

- Source gate now resolves and probes the actual Node 22 binary before running
  Python, accepting an explicit absolute `FMS_NODE` override or discovering a
  supported installation. The MSI selected `C:/Program Files/nodejs/node.exe`
  (22.19.0); the bundled launcher Node was not used. The factory runner and
  its generator set the selected Node directory first in the child PATH.
  Original run state and deadline are unchanged; no factory restart.
- Recovery source gate: 204 Python tests and 102 Node tests passed, exit 0.
  Three focused runtime-selection tests cover incompatible versions, module
  flag rejection and invalid explicit overrides. Logs in the local run folder:
  `recovery-source-gate.log`, `recovery-family-replay.log`,
  `recovery-family-tests.log`. Both frozen family receipts reused byte-for-byte
  with the SHA-256 values listed above; 28 targeted intake/batch tests passed.
- Carry's 102 ordered input records had exactly one mismatched file:
  `studio/animation_recipe.py`. The reviewed bytes are SHA-256
  `ec5b6ada01f9d1664e6a18dc65620e97ba99b31e3703c7ff97ea0d0877feece3`;
  the current verifier is
  `da93069e4954912a9613b536b572cc2ae14fee89ae5e1bb76a568acd809d23d6`.
  Commit `1f15457` improved diagnostics after the sealed stride.
- Both failing Carry tests now pass: the real checkout refuses the stale
  generation and live delivery without launching a worker; an isolated
  test-only read of the exact original Git blob proves the 102-input verified
  case, changed-tool rejection, and loose-file mutation rejection. The sealed
  portable ZIP still opens independently. No source pin, archive, output, or
  production validation threshold was changed. Current live Carry generation
  is still **BLOCKED** pending a freshly qualified current-revision build;
  the test fix is not a new movement qualification.
- Full discovery rerun is tracked independently under
  `recovery-full-regression.json` and `recovery-full-regression.log`, with a
  25-minute time cap, 32 GiB floor, and owner-file checks. No human technique,
  appearance, safety, or commercial rights approval is implied.
