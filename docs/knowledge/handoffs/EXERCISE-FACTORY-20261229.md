# December 29 exercise factory regression triage

Lane 3 regression follow-up at `024a61c0d79de1bca897211d7e4cf40cc61b7949` on `codex/astra63-motion-continuation-20261214-235506`, the branch assigned to draft PR #7. This cycle qualified zero new movements. The prior [factory handoff](EXERCISE-FACTORY-20261228.md#receipt-replay) records the two-receipt intake timings of 5.65 s to prepare and 4.95 s to reuse. This cycle measured regression replay only.

## Athlete fixture

The prior [full discovery log](../../../work/overnight/exercise-factory-20261228/recovery-full-regression.log) records 1,090 tests, nine errors and 12 skips. Eight errors were file-read or directory-entry access denials at `outputs/realistic-athlete/v1/athlete.glb`. The current process read all 7,425,948 bytes and recovered SHA-256 `41119644afd267958c8fbc11375ff7a40626b846a3f1440a70e0aebc4b118f99`, matching the [original custody record](SOL-MAX-REALISTIC-ATHLETE.md). The five affected modules passed all 15 local tests using `python -B -m unittest discover -s tests -p '<module>.py' -v` for each of `test_athlete_graphite`, `test_athlete_insets`, `test_hand_relaxed`, `test_hand_thumb_relaxation` and `test_hand_wrist_support`. The supervisor's effective read access remains **NOT VERIFIED**. Full discovery remains **PARTIAL** from the previous run.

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

Run any next full discovery from a process that can hash the canonical athlete fixture and has both thread variables set before launching Python. Check the athlete and Carry fixture digests first. An access denial in that context still leaves the affected tests **NOT VERIFIED** there. No source fix was warranted by the targeted results. Fixture bytes, pins, thresholds and ACLs were kept intact.

See the [local run evidence](../../../work/overnight/exercise-factory-20261229-continuation) for the `lane3-*.log` files and custody hashes.
