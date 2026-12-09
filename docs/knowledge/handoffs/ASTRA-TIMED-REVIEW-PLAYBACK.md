# Timed squat review on the recorded frame

Cycle 2 started at `1f57b3726c811df635d4ffe4de59112031330e98` on the runner's isolated continuation branch. This change concerns the four internal Low Arm and Counterbalance recipes at three and four seconds. Their model and motion parents remain the qualified contact and counterbalance studies.

## Failures reproduced and repaired

- **Wrong ZIP marked verified.** A three-second GLB and front MP4 downloaded a valid four-second front ZIP after its file and digest were substituted in the camera index. The receiver independently identified the four-second recipe. The builder now compares both ZIP payloads to their loose delivery before accepting a build or cache hit. The viewer checks the delivery receipt and holds the verified validation and provenance for its links. The loopback server checks the bytes it actually sends against the requested recipe, camera, revision and the open review's evidence hashes. Direct historical ZIP URLs still serve their own verified revision. [Original wrong download](../../../work/astra-dec9-studio-availability/before.json) · [Cache controls](../../../work/astra-dec9-studio-availability/negative/controls.json) · [Recovery in Chromium](../../../work/astra-dec9-studio-availability/negative/browser.json)
- **No WebGL context hid the entire workflow.** With Chromium's WebGL disabled, the builder, timed link and file picker each stopped at “Loading final GLB…”. The viewer now decodes and checks the clip and offers the recording, evidence and ZIP. Its interactive 3D controls stay hidden. An actual capture request with no context fails. The generator still requires a render-capable Chromium process on the build machine. [Before](../../../work/astra-dec9-studio-availability/before-no-webgl.png) · [Recording-only smoke](../../../studio/squat_recording_smoke.mjs)
- **The recording and live model could show different poses.** The side recording presented its 1.500 s bottom frame while the live GLB stayed at 0.000 s. **Inspect this frame in 3D** pauses playback, selects the recorded camera and seeks the model to the presented frame timestamp. The same action works in the timed viewer, the file picker and the command-line receiver. The reviewer can orbit the paused pose. [Before](../../../work/astra-dec9-studio-availability/before-frame-inspection.json) · [Playback implementation](../../../studio/viewer.js)
- **The command-line receiver could play a ZIP's recording but could not seek.** In Chromium the four-second MP4 reported a seekable interval of 0–0 s. A request for 2.008 s left the clock at zero. Two browser checks timed out, including a serial run. The receiver had answered the browser's byte-range request with the entire file and HTTP 200. It now serves the selected range from the verified in-memory recording. Chromium reported 0–4 s, sought to 2.008 s and presented the 2.000 s frame. The file picker already used a seekable local blob. [Before](../../../work/astra-dec9-studio-availability/cli-seek-before.json) · [After](../../../work/astra-dec9-studio-availability/cli-seek-after.json)

## Measured delivery

**PASS for internal engineering review.** A byte copy of the working sources began with zero outputs, private installed Node dependencies and the prepared Blender/MPFB toolchain. From a 320 px Chromium window with WebGL disabled, all four build requests missed the cache. All eight front/side downloads reopened with matching model, recording and ZIP identities. The four GLBs and eight MP4s matched the independent checkout and the preceding cycle byte for byte. New ZIP revisions include the new build evidence. [Cold browser report](../../../work/astra-dec9-studio-availability/release/work/squat-recording-smoke/run-4ojvQC/report.json) · [All artifact hashes, parents, tools and approval states](../../../work/astra-dec9-studio-availability/acceptance.json)

| Recipe | Build ID prefix | GLB SHA-256 prefix | Native maximum |
| --- | --- | --- | ---: |
| Low Arm, 3 s | `27a8ee6d` | `38d4a2a7` | 2.0103 µm |
| Low Arm, 4 s | `10adfd19` | `d0ca2db4` | 2.0103 µm |
| Counterbalance, 3 s | `3d1fdf43` | `7e09c37e` | 1.9697 µm |
| Counterbalance, 4 s | `c144fd81` | `1b1e1b5c` | 1.9697 µm |

Blender 4.5.11 LTS and Chromium 145.0.7632.6 retained the parent motion. Each export had 489 animation channels, zero glTF validator errors and one inherited warning. Low Arm retained 406 non-time accessors and Counterbalance retained 408. Each interactive smoke compared 1,793 phase-matched joint positions per duration, crossed the playback seam and inspected the 2.000 s side frame in both receiving modes. The final receiver-only byte-range correction was exercised on these cold-generated ZIPs. [Counterbalance](../../../work/astra-dec9-studio-availability/release/work/squat-build-smoke/run-kpwmxp/report.json) · [Low Arm](../../../work/astra-dec9-studio-availability/release/work/squat-build-smoke/run-XtcfX0/report.json)

Across 16 frame inspections, the live canvas matched an explicit camera-and-time render with zero pixel difference at the actual 320 or 960 px viewport. At the MP4's native 512 px size, comparisons above the text footer measured 42.55–44.72 dB. An initial comparison across different raster sizes measured up to 13.90 RGB levels of subject RMSE in the four-case preflight. The final report retains the rescaled measurements alongside the native-size comparisons. Physical-phone behavior and human movement, appearance and redistribution approval remain unverified. The four recipes continue to use their original parents. [Pixel comparisons and opposite-camera controls](../../../work/astra-dec9-studio-availability/frames/pixel-check.json) · [320 px receiver](../../../work/astra-dec9-studio-availability/frames/counterbalance-4-side-file-320-receiver.png) · [Exact frame timestamps](../../../work/astra-dec9-studio-availability/frames/frames.json)

## Reproduction

The [20-second local walkthrough](../../../work/astra-dec9-studio-availability/walkthrough/timed-squat-review.mp4) follows Counterbalance at four seconds from the library through the side recording, export, sender SHA-256 check and orbit of the reopened bottom pose. It uses a verified cache hit. The edit removes waiting time and preserves playback speed. All 503 H.264 frames decoded. [Uncut recording and action times](../../../work/astra-dec9-studio-availability/walkthrough/journey.json) · [Actual camera ZIP](../../../work/astra-dec9-studio-availability/walkthrough/air-squat-side-af1dd743d8f8499d.zip)

Use a dependency-prepared source checkout with no `outputs/` for the first command. The build worker uses Blender, MPFB, Chromium and FFmpeg. The first smoke disables WebGL in the reviewer's browser only. The subsequent interactive checks reopen actual downloads.

```powershell
node studio/squat_recording_smoke.mjs --expect-source
node studio/squat_build_smoke.mjs --expect-warm --counterbalance
node studio/squat_build_smoke.mjs --expect-warm
python -m unittest discover -s tests -v
node --test tests/studio_review.test.mjs tests/studio_setup.test.mjs
```

The prepared regression checkout and the cold checkout have different optional historical fixtures. The local browser tests use Playwright 1.58.2 and Three.js 0.170.0. [Source inventory for the final build](../../../work/astra-dec9-studio-availability/release-inventory.json) · [Operator instructions](../../../studio/README.md#generate-a-timed-air-squat)

The prepared checkout passed all 352 Python and 11 Node tests. Source-only discovery reported 75 skipped historical-fixture tests out of 352. The original contact archive browser smoke also passed. [Prepared Python](../../../work/astra-dec9-studio-availability/python-ranges-final.log) · [Node](../../../work/astra-dec9-studio-availability/node-final.log) · [Source-only discovery](../../../work/astra-dec9-studio-availability/release/outputs/bodyweight/tests.log) · [Contact archive](../../../work/astra-dec9-studio-availability/contact-archive-smoke.log)

## Next work

1. Use the matched frame and complete loop to review the posterior knee before testing independent thigh and calf support against all incident faces. The separate pelvis derivative moved tissue by up to 54 mm and needs named anatomy review. [Residual witnesses and controls](ASTRA-SQUAT-RESIDUALS.md)
2. Test independent chest-side and arm-side support for the 14 axillary fold failures. Preserve the six grip regions, fixed targets, collision and strain gates before any articulated trial. [Held-arm evidence](ASTRA-ARM-LATTICE.md)
