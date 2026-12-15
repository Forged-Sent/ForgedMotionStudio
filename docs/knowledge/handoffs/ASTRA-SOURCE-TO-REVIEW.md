# Cycle 5 · From source to a local squat review

**PASS for local engineering. The synthetic air squat can be built, previewed, exported and reopened from a dependency-prepared checkout with zero generated outputs.** The original MPFB control, contact study and both timed GLBs matched their prior SHA-256 values. Movement, anatomy and public use await human review. [21.6-second walkthrough](../../../work/astra5-source/demo/air-squat-walkthrough.mp4) · [Final source-to-file browser run](../../../work/astra5-source/qualified/work/squat-build-smoke/run-cY2WTy/report.json)

Incoming HEAD was `869dc38ab6d1ea3eaaf2164a6cf1f0fbcd895d41` on `codex/astra-continuous-20261208-014109`. The external runner owns the commit. Disposable copies used local source files, the installed Blender and MPFB toolchain, local Node modules and the installed Chromium. [Source snapshot and hashes](../../../work/astra5-source/snapshot.json)

## What changed

The [original builder](../../../studio/build.py) runs the full regression discovery, regenerates the normalized motion privately, checks it against the tracked source and exports the exact checked bytes. Its ordinary CLI and the Studio use the same export, glTF, Chromium, video encoding, pose QA and provenance stages. The [timed builder](../../../studio/squat_timed_build.py) runs this pipeline when the original proof directory is absent. Before promotion it checks the technical evidence, model, three recordings and three stills. A pre-existing incomplete original is preserved for inspection. The contact and timed builds retain their own separate gates.

Cycle 4 stopped at ten test-class setup errors for four absent experimental hand fixtures. The ten affected modules now distinguish a missing historical run from a damaged installed run. Fixture-independent assertions execute on both checkouts. On the clean build, 274 of 346 Python tests ran and 72 reported their missing prerequisites. On the prepared checkout all 346 passed. Across the ten modules specifically, 14 tests ran on the empty checkout and all 48 passed after restoring 23 pinned historical files. Four incomplete run directories and a changed thumb GLB still failed their checks. [Previous failure](../../../work/astra4-bootstrap/original-control/cold-control-result.json) · [Clean log](../../../work/astra5-source/cli/outputs/bodyweight/tests.log) · [Prepared log](../../../work/astra5-source/prepared-tests.log) · [Historical fixture audit](../../../work/astra5-hand/summary.json)

The library opens the builder directly. A pending job ID stays in the page address until the asset is verified or the request fails. Reloading polls the same local job. The expired-job path offers another build. Previously a refresh cleared the displayed progress while the server continued validating geometry. [Measured refresh failure](../../../work/astra5-source/reload-before.json)

The library also accepts a downloaded **timed** ZIP through a file picker. The [loopback service](../../../studio/serve.py) and the [command-line ZIP reader](../../../studio/squat_portable.py) apply the same archive checks. The service returns byte ranges for four verified stored members. The [browser](../../../studio/open_review.js) independently hashes the selected ZIP and its model, MP4, validation and provenance slices, then displays them directly from the selected file. An optional sender fingerprint binds the review to a specific ZIP revision. The three-second front package opened at 320 CSS pixels with its original recording SHA-256 `480fa7aba4dc4da80bc6a7ea5ec3df78842dcb99213fc22eac35f3328fe97f69`. [Actual browser readback](../../../work/astra5-source/front-open.json) · [Mobile view](../../../work/astra5-source/front-open-320.png)

## Asset identity and acceptance

| Export | SHA-256 |
| --- | --- |
| Original MPFB squat | `d5338f85672114c0b0d40dfb07f4249009e8e97990800dd657775594dfc43ca7` |
| Original side MP4 | `d50d3e97ea4fa7db3885ad030d2921309d9496582980b6c901239a8da88da803` |
| Low-arm contact GLB | `f24d278caaa1268293a0612c88de342e3a83fa436e3574c02e3797eb00b23e97` |
| 3-second GLB | `38d4a2a728173515d359d2a0f1232cfbc98fed95b2bf11abb6aceca49623ef2f` |
| 4-second GLB | `d0ca2db42a084b0fd20c9a018f5def2c662f03784e48a986a6b0b7df9d83e496` |

The model uses MPFB 2.0.16 core assets and the OpenGym3D pipeline at `ea3a60130fdcfb3c4771e44d09f84ebab4ee9bae`. The measured Windows toolchain used Blender 4.5.11 LTS, Python 3.13.7, Chromium 145.0.7632.6, Three.js 0.170.0 and FFmpeg build `2025-10-01-git-1a02412170`. The air-squat packet supplies qualitative phase evidence. This cycle changes the authoring and receiving paths. The accepted engineering fixture keeps its pose, rig, skin and stored durations. [Inputs and tools](../../../work/astra5-source/site/outputs/bodyweight-contact/provenance.json) · [Air-squat reference](../../../reference-library/exercises/squat/air-squat.md) · [Regenerated 960 px side view](../../../work/astra5-source/site/outputs/bodyweight-contact/comparison/after/side-bottom-960.png)

The regenerated original has fresh build logs, playback sample times and source fingerprints. Its `preview.json`, `provenance.json` and `bundle.json` therefore differ from the archived proof. The historical **Set up review** path requires its recorded fingerprints. Use **Build a timed air squat** for a regenerated proof. Historical archives, their pins and the six owner edits remain under their existing custody.

All three original MP4s matched byte for byte and frame for frame across independent original builds, 91 decoded frames per camera. All 32 contact comparison PNGs matched. In the timed deliveries, all 489 animation channels and 406 non-time accessors retained their established identities. The maximum sampled native surface error was 2.0103 µm against 10 µm. The 3- and 4-second browser FK maxima were 0.1172 and 0.2273 µm respectively. The 181/241-sample sole checks measured deepest penetration of 0.2342/0.2322 mm. Each timed GLB produced zero validator errors and one inherited warning. [Independent asset and gate audit](../../../work/astra5-source/reproduction-site.json)

The file picker and command-line receiver replayed the four-second side archive `9fa0f9951dbcef186a6f6d2e0b62e28cde92983c6f1b68aa259c15931dd326c6`. Chromium reported 120 presented-frame callbacks per receiver through the wrap from 3.966667 seconds to zero. The 39 sampled video frames matched at 96 × 96. At the same keyed bottom pose the complete 320-pixel viewport canvas screenshots matched. At 960 CSS pixels the picker screenshot included one additional top row due to its fractional page position. The entire 616 × 616 comparison region matched exactly after accounting for the row. Two early readback probes sampled before frame presentation or assumed identical screenshot bounds. The final comparison uses the browser's presented frames and an exact pixel crop. [Readback evidence](../../../work/astra5-source/receiver-readback-audit.json) · [320-pixel receiver](../../../work/astra5-source/final/work/squat-build-smoke/run-0NYBYG/opened-file-320.png)

A first receiver smoke stopped after six verified downloads because its file selector also matched a hidden control. Restricting the test to the file-open form let it exercise damaged-file refusal, sender-fingerprint mismatch and successful retry. The server also reported only a generic child-process failure on a Python environment without NumPy. It now identifies the missing module and interpreter. On the same open page, supplying the three documented Python packages from local installed files and retrying produced the verified three-second build. [Receiver smoke](../../../work/astra5-source/final/work/squat-build-smoke/run-0NYBYG/report.json) · [Actual missing-dependency and retry](../../../work/astra5-source/deps-retry.json)

## Reproduction

Run the ordinary control command in a disposable checkout with local dependencies and an absent output directory. For the full UI test, start a second such checkout. The source smoke requires `outputs/` to be absent at entry.

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:PLAYWRIGHT_BROWSERS_PATH = "$env:LOCALAPPDATA/ms-playwright"
python studio/build.py
# In the separate source-only checkout
node studio/squat_build_smoke.mjs --expect-source
~~~

For an interactive session run `python studio/serve.py`. Open the printed local address, choose **Build a timed air squat**, select the duration and build. Choose a recorded camera and download the ZIP. From the library, choose **Open a timed review ZIP** to replay that file. [Studio instructions](../../../studio/README.md#generate-a-timed-air-squat)

## Final verification

The first cold three-second delivery took 514 seconds. The final run used a separate Python 3.13.7 environment provisioned from installed NumPy 2.3.5, SciPy 1.17.0 and Pillow 11.3.0, together with the pinned native and browser tools. Its normalized source was the LF checkout form `47ede241ae2d24036ac84dee42f6e3311ba3dd3d53216d27189ff6b7e0982b6d`. The earlier run used the CRLF form `8707ffd2547de40629f193c9667136485ba51a59b99b9212a44bcefb47c13ad9`. In each case the privately regenerated Blender input matched the checkout and its recorded provenance exactly. Some later source copies carried a Chromium diagnostic log. Concurrent captures recorded GPU readback stalls and three transient command-buffer failures on this host. [Driver log](../../../work/astra5-source/chromium-gpu.log) Each began without generated model, media, validation or hand fixtures. Blender was build `4db51e9d1e1e`, the glTF validator was `2.0.0-dev.3.10` and Node was 22.19.0. [Final source inventory](../../../work/astra5-source/qualified-snapshot.json) · [Independent frame, GLB, ZIP, input and custody audit](../../../work/astra5-source/reproduction-qualified.json)

| Final Chromium path | Observed result |
| --- | --- |
| Expired build address | Displayed the missing request and enabled retry |
| Refresh during cold generation | Same job ID, zero additional POSTs, live stage visible |
| First three-second delivery including both parent builds | 762.07 s |
| Four-second delivery from the qualified parent | 165.07 s |
| Two verified three-second cache retrievals | 3.94 and 2.77 s |
| Phase comparison with the parent | 1,793 browser joints per duration, maximum difference below 0.067 µm |
| Complete run including six downloads and both receiving paths | 975.8 s, zero page errors |

The clean receiver reopened the four-second side ZIP with SHA-256 `67fd53a70a7645f8815c105c2f1427739dc1d2d5d8e4c2c38fe8d7de4833ecb6`. The model and recording obtained through its links matched the browser download. The demo checkout has its own ZIP revision because its original evidence is the retained historical parent. [Cold download](../../../work/astra5-source/qualified/work/squat-build-smoke/run-cY2WTy/air-squat-side-67fd53a70a7645f8.zip) · [Refresh during generation](../../../work/astra5-source/qualified/work/squat-build-smoke/run-cY2WTy/resumed-build.png) · [320-pixel receiver](../../../work/astra5-source/qualified/work/squat-build-smoke/run-cY2WTy/opened-file-320.png) · [Actual demo download](../../../work/astra5-source/demo/air-squat-side-1d6d40b5625bfd69.zip)

The prepared `python -m unittest discover -s tests -v` passed all 346 tests in the isolated Python environment. `node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs` passed 10. The original archive, saved setup and library/equipment smokes passed. The live demo reproduced a four-second cache hit and reopened its download on loopback port 8005. The captioned walkthrough uses actual UI stills and playback from this cache-hit session. All 540 H.264 frames decoded. [Prepared Python](../../../work/astra5-source/prepared-final.log) · [Node](../../../work/astra5-source/node-final.log) · [Library and equipment](../../../output/playwright/studio-review/run-5kVeMr/smoke.json) · [Demo run](../../../work/astra5-source/demo/report.json) · [Walkthrough fingerprint](../../../work/astra5-source/demo/walkthrough.json)

## Next work

1. Connect the existing procedural dumbbell generator to its library entry on an empty checkout. Verify the generated equipment mesh, catalog identity, notices and actual orbit view. Keep the static grip control independent of any held motion.
2. Test a shared proximal sartorius and tensor fasciae latae attachment against the ten forced standing pairs and the rectus/adductor surfaces at depth. The [one-sided attachment](ASTRA-SARTORIUS-AND-BOOTSTRAP.md) remains rejected. Overall Heatsy deformation is PARTIAL. The held-arm Gate A remains BLOCKED by the 14 [axillary hinges](ASTRA-ARM-LATTICE.md).
