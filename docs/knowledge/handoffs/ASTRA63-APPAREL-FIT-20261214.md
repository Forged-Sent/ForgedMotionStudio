# Apparel fit · 14 December 2026

## Cycle 005

### Trusted replay and Studio appearance · 14 December

**Pinned replay PASS. Sampled v16 geometry PASS. Fresh hardware rendering and appearance PARTIAL.** V11 remains the default. Open the [v16 squat at depth](http://127.0.0.1:8765/studio/exercise_studio.html?athlete&fit=v16&frame=48#air-squat) for the neutral-fit correction. Work started at `f3bddbbb6274a01ec083d588840b934462ccaeed` on `codex/astra63-apparel-fit-20261214-011552`, based on `c160ebc2455bb87c50983484ec3bec7c3df60ae0`. The runner owns the next commit. This cycle changed proof, rendering and checks. No clothing, skeleton, motion, graphics, asset pins or historical reports changed.

[Unchanged v16 GLB](../../../outputs/realistic-athlete/apparel-v16/apparel.glb) · [Rebuilt private ZIP](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/Fixed-v16.zip) · [Matched MP4](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/fixed/Quick-Peek-v16.mp4) · [Fresh software MP4](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/soft-a/Quick-Peek-v16.mp4) · [Four-second GIF](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/soft-a/Quick-Peek-v16.gif) · [960 front](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/soft-a/review/clothed-front-1.25-960.png) · [960 rear](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/soft-a/review/clothed-rear-2-960.png) · [320 front](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/soft-a/review/clothed-front-2-320.png) · [320 rear](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/soft-a/review/clothed-rear-2-320.png) · [Muscle debug](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/fit-v16/muscle-320.png)

#### The four pixels

The original v11 `clothed-back-print-1.25-960.png` hashes were `5b85cbc9088d56f4510f9afc13466babe56df6fc118fff7a7eb8e4d670180611` and `fc97be99efe0fa559b4e72fe37ee832d730d4188790ed30ee52390e4b32465b7`. The [isolation report](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/isolate.json) compares the two saved images to fresh WebGL readbacks. Chromium 145.0.7632.6, Three r170, WebGL2, four samples and the RTX 2070 Max-Q produced two D3D11 floor images at a fixed camera with the athlete removed. The separate mesh pass covers two of six changed channels, at (294,271) and (462,494). All four exposed changes match the original signed differences exactly, in top-left pixel coordinates.

| x | y | channel | before → after |
| ---: | ---: | --- | --- |
| 955 | 448 | blue | 204 → 203 |
| 938 | 645 | red | 204 → 203 |
| 130 | 745 | blue | 203 → 202 |
| 785 | 943 | blue | 203 → 202 |

Decoded PNG pixels matched the vertically flipped raw readbacks. The variation exists before PNG and ZIP encoding. Only the first historical full v11 composite recurred in this sample. The floor isolation accounts for the other one. The exact driver instruction remains unknown. [D3D11](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/d3d11/journey.json), [Vulkan](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/vulkan/journey.json) and [SwiftShader](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/swiftshader/journey.json) each ran 312 draws across two contexts. Both hardware paths varied on v16. Software held one hash per scenario. The GL backend could not open a context.

#### Trust and capture

[athlete_proof.py](../../../studio/athlete_proof.py) verifies both the complete archive and its independently pinned manifest, then checks ordered inventory, lengths and SHA-256. Replay reconstructs the ZIP from the installed manifest and loose members without reading the original archive. It restores the original Windows ZIP metadata and compression, checks the resulting digest before exclusive creation and verifies disk bytes. Unexpected or reordered ZIP entries fail verification. Replay checks every listed member and ignores unrelated loose files. All five replays matched the existing pins. V11, v13, v14, v15 and v16 contain 102, 113, 115, 187 and 187 members respectively.

Re-encoding from the saved v16 PNGs reproduced all six original MP4s. The [replacement-media replay](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/fixed/zip.log) matched `c22a2b942448f37f8fd75e7b797ac9de90613e69bf98d345b041553042444795`. A fresh software take [failed as required](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/fresh-rejection.log) at `stills/clothed-back-print-0-320.png`. No replacement package was issued. Software output is separate evidence. Never substitute it for the sealed hardware take.

[athlete_stills.mjs](../../../studio/athlete_stills.mjs) selects the actual Studio outfit and uses the opt-in offline SwiftShader path in [capture_evidence.mjs](../../../studio/capture_evidence.mjs). The interactive renderer is unchanged. Repeating the comparison requires a prior receipt digest, matching device and camera metadata, and matching still hashes and bytes. Across eight views at 0, 1.25, 2, 2.75 and 4 seconds at 960 and 320, [v11](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/v11-b/journey.json) and [v16](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/v16-d/journey.json) each matched 80/80. [Mixing receipts](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/v16-c/journey.json) from two different harnesses failed because the full capture lacked a device-level Three revision. That check remains strict.

[All 38 previously varying images](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/witnesses-step/journey.json) matched the new full software capture through Studio. Two preliminary scrubber runs stopped on decimal time and camera differences. The final check uses the next-frame button for precise 24 fps seeks and exact pose comparisons. The [byte audit](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/audit.json) independently rehashed 1,880 fresh PNGs and matched 388/388 deformed buffers against cycle 004. [Print projections](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/soft-a/prints.json) passed across 1,552 views. All 80 rendered phase files and all six movie hashes differ between hardware and software. Both sets of six movies decoded to 96 frames each. The second software run covered selected stills only. **Two complete fresh software movie runs remain NOT VERIFIED.**

#### Studio and export checks

[Selection](../../../studio/athlete_preview.js) starts optional checks concurrently and displays the requested clothing without waiting for them. A failed fit tries verified v11 before offering an explicit debug selection. A slow v11 request can delay that recovery. [Appearance](../../../studio/athlete_appearance.js) and [preview loading](../../../studio/exercise_preview.js) expose the original muscle colors on the Graphite-v3 wrist control. The 70,325 retained RGB values hash to `e54812d4223057473fb46130dd323604221b5bd8b088cd81992d7a8b9450a643`. The overlay is a debug aid. It carries no anatomy verdict.

[Fit switching](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/fit-v16/journey.json) passed 24 uninterrupted selections per width on one canvas, then context recovery and six corrupt-input fallbacks per width. V16 returned to 75 buffers, 12 textures, 10 vertex arrays, nine programs and four bitmaps. The skin and muscle choices returned to 17/8/5/4/2 and 17/6/5/3/0 respectively. All nine tracked counts reached zero at teardown. This measures resource handles only. The [older v13 study](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/fit-v13/journey.json) also passed 24 changes and four refusals per width. Additional v14 and v15 switching runs were queued and have no verdict in this cycle. [Default and refusal paths](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/default/journey.json), [skin and damaged muscle data](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/appearance/journey.json) and [legacy materials](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/legacy/journey.json) passed. Independent read-only review checked the replay source, ZIP contents, fallback receipts, repeated switching and wrist comparisons. Final review also independently rehashed all 80 v16 phase images and the 38 previously varying images.

The v16 GLB remains `ee38a48ad3036c3cd7331f117fb259f7f8d740a4b3a588418716ddd9f6610fbb`. [Khronos](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/v16.glb.gltf.json) found zero errors and the inherited non-root warning. Unanimated [v11](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/bind-v11.json) still fails with 410 tee/body, 228 shorts/body and 86 tee self crossings. [V16](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/bind-v16.json) has 0/0/0. [Blender 4.5.11 LTS 4db51e9d1e1e](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/native.json) repeated 442 evaluations at 433 distinct times, zero sampled garment collisions and exact loop closure. The 163 joints, 489 original channels and source foot placement are unchanged. The same limits apply between samples.

Compare the left hand [before](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/soft-a/review/before-left-1.25-960.png) and [dressed](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/soft-a/review/clothed-left-1.25-960.png), then the right hand [before](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/soft-a/review/before-right-2-320.png) and [dressed](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/soft-a/review/clothed-right-2-320.png). Both wrists retain their taper, finger gaps, overlap and visible nail contours. A faint wrist line and right index ridge remain. The orange left-chest and cream/orange rear artwork stay oriented. Fine lettering is small at 320. Software shows tiny bright sleeve and shorts edges. Shoulder facets, a thick cuff and stiff rear corners remain.

#### Reproduction on the prepared workstation

Use a new, existing output directory as `$fresh`. Keep the supplied curl review ZIP and SHA-256 environment variables for the full suite. The prepared workstation has the original loose proof inputs. The capture and media harnesses are local research artifacts under [cycle 005](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/).

```powershell
$d = 'work/overnight/astra63-apparel-fit-20261214/cycle-005'
$prior = "$d/../cycle-004"
$m = 'outputs/realistic-athlete/apparel-v16/apparel.glb'
$b = 'work/toolchain/blender-4.5.11-windows-x64/blender.exe'
python studio/athlete_apparel.py apparel-v16 --verify
Copy-Item $m "$fresh/v16.glb"
node studio/validate_gltf.mjs "$fresh/v16.glb"
& $b -b --factory-startup -t 6 --python-exit-code 1 --python studio/athlete_apparel_bind.py -- $m "$fresh/bind-v16.json" "$prior/standalone"
& $b -b --factory-startup -t 6 --python-exit-code 1 --python studio/athlete_apparel_native.py -- $m "$fresh/native.json" 360 "$prior/review"
python studio/athlete_proof.py --fit v16
python studio/athlete_proof.py --fit v16 --replay "$fresh/Replay-v16.zip"
python studio/athlete_proof.py --fit v16 --media "$d/fixed" --replay "$fresh/Fixed-v16.zip"
node studio/athlete_stills.mjs "$fresh/first" v16
$pin = (Get-FileHash "$fresh/first/journey.json" -Algorithm SHA256).Hash.ToLowerInvariant()
node studio/athlete_stills.mjs "$fresh/second" v16 "$fresh/first" $pin
node studio/athlete_fit_smoke.mjs "$fresh/fit-v16" v16
node studio/athlete_preview_smoke.mjs "$fresh/appearance"
node studio/appearance_resources_smoke.mjs "$fresh/legacy"
python -m unittest discover -s tests -v
node --test tests/*.test.mjs
```

For another local isolation run, place each new bench folder directly under `$d` so the harness can find cycle 004. Keep the original receipts in place. The archived [comparison script](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/isolate.py) reads the original folders. The [movie encoder](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/soft-a/media.py) reads a sibling review folder and verifies 964 inputs before encoding.

```powershell
node "$d/bench.mjs" "$d/new-d3d11" d3d11
node "$d/bench.mjs" "$d/new-vulkan" vulkan
node "$d/bench.mjs" "$d/new-software" swiftshader
node "$d/witnesses-step.mjs" "$d/new-witnesses"
node "$d/full.mjs" "$fresh/review" swiftshader
python studio/athlete_print_check.py "$fresh/review" "$fresh/prints.json" --model $m
Copy-Item "$d/soft-a/media.py" "$fresh/media.py"
python "$fresh/media.py"
```

[566 Python](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/python.log) and [47 Node](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/node-final.log) passed. An earlier concurrent run timed out in a Node subprocess. Two reruns passed without changing the timeout. [Custody](../../../work/overnight/astra63-apparel-fit-20261214/cycle-005/custody-final.json) found no changes to the six owner files or backups, or to hashes and timestamps of 2,886 GLBs, 575 MP4s and 205 ZIPs.

**Next** keep v16 as the reference and address yoke01's 144.13° underarm fold and 2.060× fixed-reference stretch on 3977/4096 before integration. Inspect gusset faces 2184/5496. Curl and carry remain blocked. Human appearance, movement, artwork and redistribution approval remain pending. MPFB core assets are CC0. The screenshot-derived artwork remains owner-reserved.

## Cycle 004

### Sliding front cuff and a separate shoulder study · 14 December

**Sampled squat geometry PASS. Appearance and fresh replay PARTIAL.** The opt-in v16 shorts clear the visible side notch at depth with 26 fewer severely compressed edges than v15. The front hem still looks thick and the rear corners are stiff. A second skinned export, yoke01, substantially reduces the loaded collar fold. Keep it experimental because local stretch increased. V11 stays the default. V13–15 and the Graphite inspection path remain available.

[Play v16](http://127.0.0.1:8765/studio/exercise_studio.html?athlete&fit=v16&frame=48#air-squat) · [Rear print](http://127.0.0.1:8765/studio/exercise_studio.html?athlete=back-print&fit=v16&frame=48#air-squat) · [Compare six exports](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/compare.html) · [Scrub both shirts](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/yoke/compare.html) · [Four-second GIF](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/Quick-Peek-v16.gif) · [MP4](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/Quick-Peek-v16.mp4) · [Private review ZIP](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/Review-v16.zip)

The runner created `codex/astra63-apparel-fit-20261214-011552` at `c160ebc2455bb87c50983484ec3bec7c3df60ae0`. Checkpoints were `1959f5a7f948497572bb62b42fbbd1b8b126d65d`, `a6c5782f0313071bdcaa6e790310644e56f6c530` and now `8d2c668cc13bcba24a240230cbe1732814c3c96f`. Cycle 004 changes are unstaged for the runner. [Custody](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/custody-final.json) checked all six owner files and backups plus hashes and modification times of 2,886 prior GLBs, 575 movies and 205 ZIPs. No differences. All generated links here are local to the prepared workstation.

| Rebuilt derivative | GLB SHA-256 | Selection |
| --- | --- | --- |
| [v16](../../../outputs/realistic-athlete/apparel-v16/apparel.glb) · [provenance](../../../outputs/realistic-athlete/apparel-v16/provenance.json) | `ee38a48ad3036c3cd7331f117fb259f7f8d740a4b3a588418716ddd9f6610fbb` | Explicit `fit=v16` |
| [yoke01](../../../outputs/realistic-athlete/apparel-yoke01/apparel.glb) · [motion](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/yoke/Quick-Peek-yoke01.mp4) · [prints](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/yoke/Prints-yoke01.mp4) | `b2553f47fcd6066e8b88b0930816ab745111fed2268774ec37617f08afb4388c` | Local study only |

#### What changed at the knee

The tangent-only [arc01 study](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/pilot.html) removed most of the step but raised the compressed edge count from 336 to 341. [More diffusion](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/long.log) did not solve that tradeoff. In [construction](../../../studio/athlete_garments.py), `cuff_axes` uses neighboring surface normals to stabilize the compression direction on the front of the thigh. `settle_cuffs` lets the outer lip slide down the leg in proportion to the width consumed by the inward turn. This fades near the inseam and rear. The inner return stays fixed. The 15 mm bound remains. [Export](../../../studio/athlete_apparel.py) writes schema 9 in a new directory.

V16 keeps the v15 shirt with 21,118 triangles, 13,602 exported vertices and eight shape keys. The shorts have 11,597 triangles, 5,985 welded points, 7,681 exported vertices and 14 keys. Crease splits add 17 rows. Comparing indexed corners preserves neutral and standing shorts positions, skin, UVs and colors. 102 bind normal corners changed. Across 97 poses all 1,344 inner rows, 84 sampled rear points and 291 non-shorts buffers match. The 32 front points move at most 10.99 mm from v15. The worst face dot against v13 is +0.714 and the largest displacement is 13.93 mm.

[Side before](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/closeups/v15-2-shorts-side-960.png) · [Side after](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/closeups/v16-2-shorts-side-960.png) · [Rear 320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/closeups/v16-2-shorts-rear-320.png) · [Measured profiles](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/profile.json) · [Separate silhouette check](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/side-step.json) · [Strain](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/quality.json)

| Measurement over the exported squat | V15 | V16 |
| --- | ---: | ---: |
| Largest signed drop toward hip at depth, 960 / 320 px | 7.81 / 2.56 px | −0.013 / −0.013 px |
| Distinct edges ever below half standing length out of 17,583 | 336 | 310 |
| Frame and edge observations below half | 7,224 | 6,682 |
| Front triangles with a principal scale below half out of 1,036 | 404 | 372 |
| Peak edge ratio and distinct edges over 1.8× | 1.861× and 91 | 1.861× and 91 |
| Median front lip to return chord at depth | 12.30 mm | 14.19 mm |
| Minimum above-knee margin | 131.48 mm | 126.38 mm |

[Profile test](../../../studio/athlete_shorts_check.py) projects the side silhouette at 2 s, columns 18–35% across the viewport, with at most 4% width between samples. A nonpositive maximum means no downward step there. The lip now projects farther. Its chord does not measure skin clearance. No distinct edge newly drops below half relative to v15, though 20 individual observations are new on already affected edges. All 11 v14 regressions against v13 stay cleared. Six other edges recur against v14. The minimum ratio is 0.314 on 935/1218, peak 1.861 on 5347/5348. The [gusset](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/principal.json) still needs attention. Principal scales reach 0.073× and 4.400× on faces 2184 and 5496. Both extremes persist at frames 43 and 47 within 7 mm of the centerline. Face 5496 has a standing condition number of 29.92. Inspect its narrow cut and joint blend before moving the seam. Across the full shorts mesh, 1,594 → 1,562 faces drop below half in any direction and 476 exceed twice their standing scale in both versions. No new faces enter either set. [Recheck](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/principal.py) records actual corner positions and joint weights.

#### What changed at the collar

[Neutral 960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/standalone/v16-neutral-front-960.png) · [Neutral rear 320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/standalone/v16-neutral-rear-320.png) · [V16 chest](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/closeups/v16-2-tee-front-960.png) · [Yoke chest](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/yoke/closeups/yoke01-2-tee-front-960.png) · [Yoke rear](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/yoke/closeups/yoke01-2-tee-rear-320.png) · [Native chest](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/shading/imported-chest-2.png)

[Skin transform averaging](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/yoke.log) displaced cloth by 23.8 mm with 3.025× peak stretch. [Posed differential smoothing](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/bend.log) still reached 2.096×. The [separate solver](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/yoke_solve.py) instead fits rotated neutral edge vectors over the upper panel by sparse least squares, anchors the trim and maps back to pre-skin shape keys with a 10 mm cap. [Pilot builder](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/yoke_apparel.py) retains v16 shorts, neutral tee positions, weights and atlas. Standing changes by up to 6.73 mm, all poses by at most 9.77 mm. Reprojection changes 3,506 UV corners, 238 bind normals and the rear panel from 1,689 to 1,692 faces. The tee has 13,597 exported vertices.

The [new diagnostic](../../../studio/athlete_tee_check.py) welds split corners by bind position and compares adjoining face normals over 13,910 exterior faces in the actual 97 browser poses. A sharp fold can have outward corner normals and zero crossings. [Results](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/yoke/hinges.json) show the worst upper neck bend fell from 168.93° to 15.00°, front from 57.64° to 25.98° and shoulder from 44.87° to 19.97°. The original 943/944 pair is 1.33° in neutral and now peaks at 7.21°. Independent rays at frames 47 and 48 put both original centroids behind other cloth in front view. The visible improvement is subtler than that angle suggests. A dark collar patch and sleeve facets persist.

The sleeve peak stays at 28.82°. The underarm still reaches 144.13° with 18 hinges above 90°. Pairs 10349/10352 and 10354/10355 newly exceed 30°. [Tee peak stretch](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/yoke/quality.json) rises from 1.966× to 1.983× against each version’s standing length despite 90 → 80 edges above 1.8×. [Both standing references](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/two-shirts.json) locate the old peak on the left at faces 10362/10475, frame 51. Against fixed v16 standing the new worst edge on the right reaches 2.060× at 1.875 s, 2.071 → 4.267 mm on 3977/4096. Its endpoints differ by 10.1 percentage points in spine01 influence, with most of the balance in upperarm01.R and upperarm02.R. Check both sides as a pair. **Keep yoke01 outside Studio.** Next constrain the underarm against both standing references and retain the collar improvement. Then tackle the gusset principal strain and rear hem. Preserve both exports.

#### Motion, graphics and independent checks

The zero counts below cover garment and eye checks only. The [source Counterbalance squat](ASTRA-TIMED-CAMERA-RECOVERY.md) still has hip and knee intersections at depth. [Studio](../../../studio/exercise_studio.html) retains that warning.

- [Neutral census](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/comparison.json) and unmasked Blender [v16](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/bind-v16.json) and [pilot](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/yoke/bind-yoke01.json) checks use unanimated node transforms and zero shape weights. V11 and v12 reproduce 410 tee/body, 228 shorts/body and 86 tee self piercings. V13 through v16 and yoke01 give 0/0/0. The latter keep the separate A-pose introduced in cycle 001. Standing is the first animation key.
- [V16 native](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/native.json) and [pilot native](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/yoke/native.json) each evaluated 442 samples at 433 distinct times rounded to 12 decimal places, including off-grid descent, depth and ascent. All checked pair maxima and loop residuals were zero. Blender differed by at most 2.522 µm from decoded geometry and 1.998 µm from 97 Chromium poses. All 21 native rays were covered. [V16 corner normals](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/corners.json) and [pilot normals](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/yoke/corners.json) stayed outward, minimum dots above 0.2369 tee and 0.3723 shorts. Both [v16](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/v16.glb.gltf.json) and [yoke01](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/yoke01.glb.gltf.json) have zero Khronos errors and the inherited `NODE_SKINNED_MESH_NON_ROOT` warning on node 164.
- [Coverage](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/coverage.json) found no exposed marked pixels in 13,847 views. [V16](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/witness.json) and [pilot](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/yoke/witness.json) covered 245 witness rays each. V16 minimum waist overlap was 12.79 mm. The 120 mm normal probes still miss 13,078 torso and 90,959 hip samples. These discrete tests exclude neither unsampled crossings nor coplanar contact or containment.
- [Rig and skin](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/checked.log) retain the 8,414,336-byte wrist prefix, 8,894,576 Graphite bytes, original roughness, 70,325 body vertices, 163 joints, 489 source channels and two garment tracks. The source already had 28 wrist changes relative to the timed input. [Soles](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/sole.json) match on 5,988 vertices across 241 samples, maximum delta zero. Residual floor range −0.232 to +0.019 mm, maximum travel 0.181 mm.
- In the [left descent before](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/review/before-left-1.25-960.png) and [after](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/review/clothed-left-1.25-960.png), [right depth before](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/review/before-right-2-960.png) and [after](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/review/clothed-right-2-960.png) and [mobile before](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/review/before-left-2-320.png) and [after](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/review/clothed-left-2-320.png), wrist taper, thumb gaps, nail contours and far finger overlap match. A faint wrist band and a small right index ridge remain. No grip or motion edits.
- [V16 projections](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/prints.json) and [pilot projections](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/yoke/prints.json) passed all 1,552 samples each. The orange mark stays on the wearer’s left with minimum offsets of 40.327 and 40.310 mm respectively. The cream/orange mountain and cross read FORGED & SENT left to right from behind. [320 chest](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/review/clothed-chest-0-320.png) and [320 rear](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/review/clothed-back-print-2-320.png) show the design, tiny in the full 320 view. The 128×80 and 160×156 screenshot crops are owner-reserved for private review, separate from MPFB core CC0 and code licenses. Commercial rights and final artwork remain pending.
- [Studio 960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/fit-v16/fit-960.png) and [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/fit-v16/fit-320.png) exercised [seven changes and six invalid inputs per width](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/fit-v16/journey.json), recovery and cleanup with no tracked leaks. [Default](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/default-verified/journey.json), [v13](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/fit-v13/journey.json), [v14](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/fit-v14/journey.json) and [v15](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/fit-v15/journey.json) passed. The first default run lacked the two fixture arguments. [Comparison check](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/compare-check/journey.json) passed 480 pairs and [shirt check](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/shirt-pairs/journey.json) passed 388 pairs with mobile controls.
- Two read-only reviews independently checked the v16 seal, 187 members and 12 reports, 30 missing or corrupted cases, decoded poses including off-grid samples, and the shirt angle, fixed-reference stretch, print and hand comparisons. Native runs above were performed by the coordinator. Independent technical review confers no human approval. Appearance, movement, biomechanics and release remain pending. Curl and carry remain blocked.

#### Rebuild and replay

[Front](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/Front-v16.mp4) · [Back](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/Back-v16.mp4) · [Side](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/Side-v16.mp4) · [Print detail](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/Prints-v16.mp4) · [Albedo](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/Albedo-v16.mp4) · [Replay comparison](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/repro.json)

Both runs decoded all six four-second movies at 96 frames and 24 fps. The GIF has 48 frames. Fixed inputs reproduced the private ZIP SHA-256 `c22a2b942448f37f8fd75e7b797ac9de90613e69bf98d345b041553042444795` and [manifest](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/install.log) `ada5ab7fd52da3c3395fc4f547147debead1102a97d99c040c22a6dedc128d3f`. All 388 geometry buffers matched on fresh capture. 38 of 1,880 PNGs differed by 39 pixels total, at most 3/255 per channel. Replacing only the 80 dressed phase stills and six movies changed three stills plus Front, Back, Prints and Quick-Peek. The resulting ZIP hash was `a70cec4c81fbab126f0c345538fbd4f6690d1a34b9c4fb1fffd3ae81b1bae656`. The old four pixels coincide with floor rendering. Variation has been seen by WebGL readback. The exact rendering cause is unresolved. SHA checks remain strict.

[Python](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/python-final.log) passed 564/564 with the sealed fixture. The [first run](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/python.log) exposed a new test fixture missing the eye node 168. Fixed that expectation and retained the production normal controls from cycle 001. [Node](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/node.log) passed 47/47. The [proof installer](../../../studio/athlete_proof.py), [reader](../../../studio/athlete_evidence.js), [preview](../../../studio/athlete_preview.js), [fit views](../../../studio/athlete_fit_views.mjs), [smoke](../../../studio/athlete_fit_smoke.mjs), [Python tests](../../../tests/test_athlete_apparel.py) and [Node tests](../../../tests/athlete_evidence.test.mjs) cover the new revision and profile evidence.

Used Blender 4.5.11 LTS `4db51e9d1e1e`, Chromium 145.0.7632.6, Three r170, Playwright 1.58.2, Node 22.19.0, Python 3.13.7, NumPy 2.3.5, SciPy 1.17.0, Pillow 11.3.0 and FFmpeg 2025-10-01. Recheck in a fresh folder. The private [movie](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/media.py), [package](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/package.py) and [replay](../../../work/overnight/astra63-apparel-fit-20261214/cycle-004/repro.py) scripts pin paths for this run. Use new destinations for any repeat. The installer uses the sealed local archive.

```powershell
$d = 'work/overnight/astra63-apparel-fit-20261214'
$c = "$d/cycle-004"
$fresh = (New-Item -ItemType Directory "$c/recheck-01").FullName
$b = 'work/toolchain/blender-4.5.11-windows-x64/blender.exe'
$m = 'outputs/realistic-athlete/apparel-v16/apparel.glb'
$y = 'outputs/realistic-athlete/apparel-yoke01/apparel.glb'
$env:FMS_EVIDENCE_ROOT = $fresh
$env:CHROME_LOG_FILE = "$fresh/browser.log"
$env:OPENBLAS_NUM_THREADS = '1'
$env:FMS_CURL_REVIEW_ZIP = (Resolve-Path 'outputs/hand-capabilities/curl-path-evening-013-review/review.zip').Path
$env:FMS_CURL_REVIEW_SHA256 = '5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf'
python studio/athlete_apparel.py apparel-v16 --verify
python "$c/yoke_apparel.py" apparel-yoke01 --verify
python studio/athlete_proof.py --fit v16
Copy-Item $m "$fresh/v16.glb"
Copy-Item $y "$fresh/yoke01.glb"
node studio/validate_gltf.mjs "$fresh/v16.glb"
node studio/validate_gltf.mjs "$fresh/yoke01.glb"
node studio/athlete_fit_views.mjs "$fresh/closeups"
node "$c/review.mjs" "$fresh/review"
node "$c/yoke-review.mjs" "$fresh/shirt"
python studio/athlete_print_check.py "$fresh/review" "$fresh/prints.json" --model $m
python studio/athlete_shorts_check.py "$d/cycle-001/review" $m "$fresh/review" "$fresh/profile.json" --settled-folder "$d/cycle-002/review" --relieved-folder "$d/cycle-003/review"
python studio/athlete_tee_check.py "$fresh/review" $y "$fresh/shirt" "$fresh/hinges.json"
& $b -b --factory-startup -t 6 --python-exit-code 1 --python studio/athlete_apparel_bind.py -- $m "$fresh/bind-v16.json" "$c/standalone"
& $b -b --factory-startup -t 6 --python-exit-code 1 --python studio/athlete_apparel_native.py -- $m "$fresh/native.json" 360 "$fresh/review"
& $b -b --factory-startup -t 6 --python-exit-code 1 --python studio/athlete_apparel_native.py -- $y "$fresh/shirt-native.json" 360 "$fresh/shirt"
node studio/athlete_fit_smoke.mjs "$fresh/fit-v16" v16
$fixtures = 'work/overnight/astra63-apparel-20261212/cycle-005/builders'
node studio/athlete_selection_smoke.mjs "$fresh/default" "$fixtures/squat-320-front.zip" "$fixtures/squat-960.zip"
python -m unittest discover -s tests -v
node --test tests/*.test.mjs
```

## Cycle 003

### Loaded front panels · 14 December

**Sampled garment geometry PASS. Appearance and fresh replay PARTIAL.** V15 shares compression across the front of the shorts. Its side profile has a larger step just above the cuff at depth. V11 stays the ordinary Studio selection. V13 and v14 remain available. The separate arc01 experiment is local and unapproved.

[Compare the original images](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/compare.html) · [Watch v14, v15 and arc01 from left to right](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/Three-cuts.mp4) · [Play v15 in Studio](http://127.0.0.1:8765/studio/exercise_studio.html?athlete&fit=v15#air-squat) · [Jump to the rear graphic](http://127.0.0.1:8765/studio/exercise_studio.html?athlete=back-print&fit=v15&frame=48#air-squat)

[V15 GLB](../../../outputs/realistic-athlete/apparel-v15/apparel.glb) · [Four-view MP4](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/Quick-Peek-v15.mp4) · [GIF](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/Quick-Peek-v15.gif) · [Front](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/Front-v15.mp4) · [Side](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/Side-v15.mp4) · [Rear](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/Back-v15.mp4) · [Prints](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/Prints-v15.mp4) · [Albedo](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/Albedo-v15.mp4) · [Review ZIP](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/Review-v15.zip) · [Attribution](../../../outputs/realistic-athlete/apparel-v15/ATTRIBUTION.md)

Branch `codex/astra63-apparel-fit-20261214-011552`, base `c160ebc2455bb87c50983484ec3bec7c3df60ae0`, cycle 001 `1959f5a7f948497572bb62b42fbbd1b8b126d65d`, cycle 002 and starting HEAD `a6c5782f0313071bdcaa6e790310644e56f6c530`. The runner owns any subsequent commit. The [schema 8 record](../../../outputs/realistic-athlete/apparel-v15/provenance.json) identifies GLB SHA-256 `e0fdd2e8ceb8bf8a253ecc8666507879169d71c8bce4d4acfe7f4945696242dd` and the exact generators, materials and artwork. All evidence in work and outputs is private to the prepared workstation.

### What the exported surfaces show

The [garment fit](../../../studio/athlete_garments.py) uses a triangle's two standing material directions. It takes their rotation from the posed shorts before the lip settles, then solves for a shared displacement across the lower front panels. The loaded lip takes 46% of the available tuck, down from 50%. A first experiment letting each iteration rotate its own frame buckled the fold. Projecting the result onto local tangents also turned faces past their control orientation. Neither was exported as the reviewed fit. The fixed rotation preserved positive face agreement and the existing 15 mm bound.

The [export](../../../studio/athlete_apparel.py) keeps the neutral and standing positions, skin, UVs, shirt and 1,344 inner-return positions. The shorts have 11,597 triangles, 5,985 welded points and 14 morph keys. Their normal splits produce 7,664 exported rows, one fewer than v14. Fifteen indexed shorts corner normals differ at rest. The tee keeps 21,118 triangles, eight keys and the original atlas. The [paired browser audit](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/paired.json) compares the same 97 poses including the endpoint. All 291 body, tee and eye buffers match v13 and v14. Maximum movement from v13 is 11.919 mm and the minimum corresponding face dot is +0.714.

| Each edge relative to its own standing length | V13 | V14 | V15 |
| --- | ---: | ---: | ---: |
| Minimum ratio | 0.172 | 0.184 | 0.314 |
| Distinct edges below half out of 17,583 | 450 | 371 | 336 |
| Maximum ratio | 1.974 | 1.861 | 1.861 |
| Distinct edges above 1.8× | 467 | 91 | 91 |
| Minimum on faces 5830/5831 | 0.517 | 0.367 | 0.513 |
| Minimum on faces 2508/2509 | 0.537 | 0.381 | 0.517 |
| Median front lip-to-return chord at 2 s | 21.57 mm | 11.53 mm | 12.30 mm |

All 11 v14 regressions against v13 cleared. **Relative to v14, 41 recovered and six newly fell below half.** All six also fell below half in v13. The worst recurrence at faces 1768/1769 drops from 0.501 to 0.420. The global minimum is on faces 935/1218 at 3 s. Peak inseam stretch persists on faces 5347/5348. The [principal stretch check](../../../studio/athlete_shorts_check.py) tests all directions within 1,036 front triangles. V14 to v15, the count with any direction below half fell from 459 to 404. Minimum principal stretch improved from 0.084 to 0.295 and minimum area ratio from 0.086 to 0.323. Some directions still stretch to 2.49×. An edge maximum alone understates deformation.

| V15 instant | Left / right sewn perimeter, mm | Front chord, mm | Lower cuff above knee, mm | Waist overlap, mm |
| --- | ---: | ---: | ---: | ---: |
| Standing and loop | 600.2 / 597.5 | 21.67 | 131.99 | 49.92 |
| Descent 1.25 s and rise 2.75 s | 589.3 / 587.2 | 15.79 | 133.82 | 20.22 |
| Depth 2.00 s | 581.8 / 580.0 | 12.30 | 134.36 | 12.96 |

The chord spans the fold. The [native sweep](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/native.json) also measured every low cuff vertex relative to the knee axis, fixed standing waist stations and 2,288 points on the shirt hem band. Across the sweep the minima were 131.48 mm above the knee, 12.787 mm waist overlap and 1.222 mm hem-band distance to the shorts.

### Inspect the exact poses

The [new camera harness](../../../studio/athlete_fit_views.mjs) captured 360 [close-ups](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/journey.json) on five revisions. Each entry records the camera, PNG digest and associated skinned surface hashes. [Comparison playback](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/compare-final/journey.json) exercised all 384 pairs and a 320 px slider. Each cell below links to the 960 and 320 px originals.

| Pose | Tee front | Tee rear | Tee side | Shorts front | Shorts rear | Shorts side |
| --- | --- | --- | --- | --- | --- | --- |
| A-pose | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-neutral-tee-front-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-neutral-tee-front-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-neutral-tee-rear-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-neutral-tee-rear-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-neutral-tee-side-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-neutral-tee-side-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-neutral-shorts-front-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-neutral-shorts-front-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-neutral-shorts-rear-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-neutral-shorts-rear-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-neutral-shorts-side-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-neutral-shorts-side-320.png) |
| Standing | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-0-tee-front-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-0-tee-front-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-0-tee-rear-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-0-tee-rear-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-0-tee-side-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-0-tee-side-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-0-shorts-front-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-0-shorts-front-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-0-shorts-rear-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-0-shorts-rear-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-0-shorts-side-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-0-shorts-side-320.png) |
| Descent | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-1.25-tee-front-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-1.25-tee-front-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-1.25-tee-rear-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-1.25-tee-rear-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-1.25-tee-side-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-1.25-tee-side-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-1.25-shorts-front-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-1.25-shorts-front-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-1.25-shorts-rear-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-1.25-shorts-rear-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-1.25-shorts-side-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-1.25-shorts-side-320.png) |
| Bottom | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2-tee-front-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2-tee-front-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2-tee-rear-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2-tee-rear-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2-tee-side-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2-tee-side-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2-shorts-front-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2-shorts-front-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2-shorts-rear-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2-shorts-rear-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2-shorts-side-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2-shorts-side-320.png) |
| Rise | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2.75-tee-front-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2.75-tee-front-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2.75-tee-rear-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2.75-tee-rear-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2.75-tee-side-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2.75-tee-side-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2.75-shorts-front-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2.75-shorts-front-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2.75-shorts-rear-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2.75-shorts-rear-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2.75-shorts-side-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2.75-shorts-side-320.png) |
| Loop | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-4-tee-front-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-4-tee-front-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-4-tee-rear-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-4-tee-rear-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-4-tee-side-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-4-tee-side-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-4-shorts-front-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-4-shorts-front-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-4-shorts-rear-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-4-shorts-rear-320.png) | [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-4-shorts-side-960.png) / [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-4-shorts-side-320.png) |

[Left control](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/review/before-left-1.25-320.png) and [v15 on descent](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/review/clothed-left-1.25-320.png) show matching wrist taper, thumb opening and finger gaps. The [right control](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/review/before-right-2-960.png) and [v15 at depth](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/review/clothed-right-2-960.png) preserve the nail edges and overlap of the farther hand. Skin tint and the adjacent silhouette change. Independent read-only review confirmed the visible comparison and decoded correspondence. [Chest](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/review/detail-chest-320-000.png), [rear](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2-tee-rear-320.png) and [Blender import](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/shading/imported-chest-2.png) retain the orange anatomical-left badge and upright cream/orange mountain, cross and FORGED & SENT graphic. Rear shoulder facets, a dark double rim and a boxy lower rear edge remain visible. Full-body lettering is small at 320.

### Verification limits

- [Source identity](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/surfaces.json) and [geometry](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/geometry.json) retain Counterbalance JSON `9a765bff`, timed GLB `1b1e1b5c`, wrist-distal-cycle011 `60d61320` and graphite-v1 `f32405d1`. All 163 joints and 489 channels match the wrist control. Its 28 earlier wrist and finger rotations relative to the timed source remain. Only two cloth tracks are appended. [Foot check](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/sole.json) matched 5,988 vertices at 241 instants. Maximum planted travel was 0.181 mm.
- [Neutral GLBs](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/comparison.json) reproduced 410 tee/body, 228 shorts/body and 86 tee self crossings in v11 and v12. V13 through v15 had zero in all nine categories. [Blender rest](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/native-rest.json) and [independent browser geometry](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/standalone-bvh.json) check the untouched default pose. V12 starts with the first cloth morph active. An initial camera assertion incorrectly expected zero on v12. The successful run explicitly checks each historical default before creating the mixer.
- Blender 4.5.11 LTS `4db51e9d1e1e` evaluated 442 samples at 433 distinct times including off-grid poses. Zero sampled unmasked pairs in all nine categories. All four surfaces returned exactly to standing. Maximum errors were 2.522 µm against decoded glTF and 1.998 µm against Chromium. [Native corner normals](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/corners.json) stayed outward, minimum dots +0.237 tee and +0.381 shorts. [Khronos 2.0.0-dev.3.10](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/v15.glb.gltf.json) reported zero errors and the inherited NODE_SKINNED_MESH_NON_ROOT warning.
- [Standard views](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/coverage.json), [oblique and extended views](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/openings.json) and [245 previous rays](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/witness.json) cleared. There were no exposed marked pixels over 5,175 + 2,288 + 6,384 camera samples. Finite 120 mm normal rays still missed cloth 13,078 times at the torso and 90,947 at the hips. None of these tests establishes containment or continuous clearance.
- [Print verification](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/prints.json) passed 1,552 projections at both widths. The leftmost badge point stayed 40.326 mm from midline. Peak interior mean error was 1.373/255. The owner-reserved 128 × 80 and 160 × 156 crops are low-resolution prototypes. They remain outside MPFB CC0 and the code grants. Human appearance, movement, artwork and commercial distribution reviews remain pending. Hip and knee concerns remain. Curl and carry stay blocked.
- [V15 Studio](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/fit-v15/journey.json) passed seven changes at each width, loop playback, context recovery and six corrupted responses per width. Each failure offered explicit verified v11 fallback. No tracked resources remained. [V14](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/fit-v14/journey.json), [v13](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/fit-v13/journey.json) and [default v11](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/default-playback/journey.json) passed. [Studio 960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/fit-v15/fit-960.png) · [Studio 320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/fit-v15/fit-320.png).
- [Reproduction](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/repro.json) matched 388 surface buffers and all cameras. Fixed repacking repeated all 187 entries and ZIP SHA-256 `3d0e8a50965b39f6b1117d9fd5afb3ea7abd248cfc279ceb9d447b55c7a066cf`. Of 1,880 new PNGs, 65 changed at one pixel and two changed at two pixels. The worst pixel, (720, 878) in the left-hand depth view, changed from gray 71 to 82. Front, Side and Albedo repeated. Back, Prints and Quick-Peek differed. Replacing 80 phase stills and six recordings while holding other evidence fixed changed four stills and those three movies. No digest exception. Two full sets of six films decoded at 96 frames and 24 fps. The GIF decoded to 48 frames over four seconds.

### Side profile and arc01

[Interactive comparison](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/pilot.html) · [V14](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v14-2-shorts-side-960.png) · [V15](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/closeups/v15-2-shorts-side-960.png) · [Arc01](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/arc/closeups/arc01-2-shorts-side-960.png) · [Pilot GLB](../../../outputs/realistic-athlete/apparel-arc01/apparel.glb) · [Side-by-side film](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/Three-cuts.mp4)

The [outline diagnostic](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/side-step.py) projects every shorts triangle from the checked Chromium buffers into the matched side camera at 2 s. It finds the largest downward step toward the hip within 4% of the image width, searching columns 18–35% across. It records the source faces and the actual image pixels above and below. This is a local shape comparison at one pose.

| Outline step | V13 | V14 | V15 | Arc01 pilot |
| --- | ---: | ---: | ---: | ---: |
| 960 px | 6.15 | 3.09 | 7.81 | 0.47 |
| 320 px | 2.03 | 0.97 | 2.56 | 0.16 |

The [v15 crest](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/side-step.json) is near faces 5704/5707 and the low point near 5571/5572. With the revised cuff pull alone, the [construction control](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/ablation.json) measured 3.32 px at 960. Adding the front-panel correction raised that to 7.81. The fixed material frame kept a crease that the solver amplified. Sharing the direction over the whole region rotated the inner seam too far for comfort. [Arc01](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/arc_garments.py) instead projects the material axes toward a shared tangent plane only across the compressed anterior thigh, fading clear of the inner seam. It retains the same skin, lining and garment clock. The [actual export](../../../outputs/realistic-athlete/apparel-arc01/provenance.json) SHA-256 is `1af03d00c572d580bb6caf73d6206c341e377b102fe695ecca30dc465c58d172`. It rebuilt exactly. [Validator](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/arc01.glb.gltf.json) reported zero errors and the same warning.

The [pilot readback](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/arc/side-step.json) confirms the smaller step at both widths. The more continuous upper outline is visible at 960. Rear boxiness, gathering and the double rim remain. [Measurements](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/arc/paired.json) count 341 compressed edges, five more than v15, and 406 front triangles below half in at least one direction, two more than v15. The [bind](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/arc/bind-arc01.json) and [shorter native audit](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/arc/native.json) show zero sampled crossings over the A-pose and 224 moving observations at 193 unique times. [Corner minima](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/arc/corners.json) were +0.248 tee and +0.381 shorts. The pilot passed [standard](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/arc/coverage/journey.json), [oblique](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/arc/oblique/journey.json) and [extended](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/arc/extended/journey.json) coverage plus [245 rays](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/arc/witness.json). Its first private capture had a bad relative path to the historical control. The [corrected capture](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/arc/standalone-ready/journey.json) used the original control.

The [direct arc01 versus v15 audit](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/arc/paired-v15.json) verified the 291 control buffers, bind and standing positions, and 1,344 untouched inner positions. At depth the largest change was 2.893 mm and the minimum corresponding face dot was +0.769. Five edges newly fell below half length for 3–7 samples each, with no recoveries relative to v15. Their minima were 0.491–0.499. Inspect face pairs 2381/2510, 5081/5989, 1758/2670, 2240/2649 and 5990/5991 separately from the six which recurred against v14. The first audit invocation looked for v15 in the pilot folder and rejected the model at frame zero. The [corrected paths](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/arc/compare-v15.py) use each capture's own GLB.

All [216 pilot comparison pairs](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/pilot-check/journey.json) and the mobile divider passed. The [film capture](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/three-cuts/journey.json) checked all four skinned surface hashes at 97 instants on each cut. The [96 decoded frames](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/three-decoded.json) matched the three 640 px views to within 1.223/255 peak frame mean absolute RGB error. The camera follows the same trajectory for all three.

**Next work.** Preserve v15 as the verified comparison. Arc01 is an isolated pilot with [local exporter](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/arc_apparel.py) and a shorter native clock. It is outside the Studio list and the sealed ZIP. Before integrating it, check the six recurrent compressions against v14, run the 360-interval native and corner sweeps, full print and package checks, and compare the front and rear cuff outline throughout travel. Keep the shoulder patch separate. The same-session independent reviewer verified v15's 187 ZIP entries, 13 installed files, surface measurements, paired captures and fallback. The later overnight review and human sign-off remain separate.

### Run the cycle 003 checks

[Python](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/python-sealed.log) passed all 560 tests with the sealed curl fixture. The [first run](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/python.log) skipped its 11 archive tests. [Node](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/node.log) passed 46/46. Python 3.13.7, NumPy 2.3.5, SciPy 1.17.0, Pillow 11.3.0, Node 22.19.0, Chromium 145.0.7632.6 and Three r170. [Proof installer](../../../studio/athlete_proof.py) and [evidence reader](../../../studio/athlete_evidence.js) require the new paired measurements and the existing native corner checks. The [preview](../../../studio/athlete_preview.js) exposes v15 only through the matching query. The [smoke check](../../../studio/athlete_fit_smoke.mjs) rejects corruption in either additional report. The [Node controls](../../../tests/athlete_evidence.test.mjs) exercise missing, duplicated and inconsistent compression evidence. Independent read-only review also substituted v14 records into v15. The reader rejected the substitutions and still loaded intact v11.

Use a fresh evidence directory. `$d` points to the private scripts that pinned this revision. [Capture](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/review.mjs), [geometry](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/comparisons.py), [package](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/package.py), [replay](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/repro.py) and [pilot experiment](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/arc.py) keep their own exclusive paths. For a new production export choose a fresh `apparel-*` name. The v15 build command here verifies the existing model. The [test suite](../../../tests/test_athlete_apparel.py) now checks the real `local_normals` transform and runs with the added rotated-panel, support, shear and invalid-triangle controls.

```powershell
$d = 'work/overnight/astra63-apparel-fit-20261214/cycle-003'
$fresh = (New-Item -ItemType Directory "$d/recheck-01").FullName
$b = 'work/toolchain/blender-4.5.11-windows-x64/blender.exe'
$m = 'outputs/realistic-athlete/apparel-v15/apparel.glb'
$env:FMS_EVIDENCE_ROOT = $fresh
$env:CHROME_LOG_FILE = "$fresh/browser.log"
$env:OPENBLAS_NUM_THREADS = '1'
$env:FMS_CURL_REVIEW_ZIP = (Resolve-Path 'outputs/hand-capabilities/curl-path-evening-013-review/review.zip').Path
$env:FMS_CURL_REVIEW_SHA256 = '5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf'
python studio/athlete_apparel.py apparel-v15 --verify
python studio/athlete_proof.py --fit v15
Copy-Item $m "$fresh/v15.glb"
node studio/validate_gltf.mjs "$fresh/v15.glb"
node studio/athlete_fit_views.mjs "$fresh/closeups"
node "$d/review.mjs" "$fresh/review"
python studio/athlete_print_check.py "$fresh/review" "$fresh/prints.json" --model $m
python studio/athlete_shorts_check.py "$d/../cycle-001/review" $m "$fresh/review" "$fresh/paired.json" --settled-folder "$d/../cycle-002/review"
& $b -b --factory-startup -t 6 --python-exit-code 1 --python studio/athlete_apparel_bind.py -- $m "$fresh/bind-v15.json" "$d/standalone"
& $b -b --factory-startup -t 6 --python-exit-code 1 --python studio/athlete_apparel_native.py -- $m "$fresh/native.json" 360 "$fresh/review"
Copy-Item "$d/corners.py" "$fresh/corners.py"
& $b -b --factory-startup -t 6 --python-exit-code 1 --python "$fresh/corners.py"
node "$d/coverage.mjs" "$fresh/coverage"
node "$d/coverage.mjs" "$fresh/oblique" --oblique
node "$d/coverage.mjs" "$fresh/extended" --extended
Copy-Item "$d/media.py" "$fresh/media.py"
python "$fresh/media.py"
node studio/athlete_fit_smoke.mjs "$fresh/fit-v15" v15
python -m unittest discover -s tests -v
node --test tests/*.test.mjs
```

[Custody](../../../work/overnight/astra63-apparel-fit-20261214/cycle-003/custody-final.json) found zero differences to the six owner files or backups. The historical set of 2,886 GLBs, 575 MP4s and 205 ZIPs matched hashes and timestamps. The installed studies and v11 are intact. No staging, commit, push, merge or publication by this session.

## Cycle 002 · Shorts under load

[Compare matched captures](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/compare.html) in a local browser. Choose a control, camera, pose and resolution. **Slide to compare** overlays the two original captures. The [browser test](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/compare-final/journey.json) checked all 144 pairs and the 320 px slider.

**Sampled clearance PASS. Appearance and fresh render reproducibility PARTIAL.** [Play the four-second squat](http://127.0.0.1:8765/studio/exercise_studio.html?athlete&fit=v14#air-squat) or [inspect the rear print at depth](http://127.0.0.1:8765/studio/exercise_studio.html?athlete=back-print&fit=v14&frame=48#air-squat). V14 is an opt-in comparison. Ordinary Studio keeps v11. V13 remains the separate neutral-fit control. All files linked under work and outputs are local, private evidence.

[Skinned GLB](../../../outputs/realistic-athlete/apparel-v14/apparel.glb) · [Quick-Peek MP4](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/Quick-Peek-v14.mp4) · [Front MP4](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/Front-v14.mp4) · [Side MP4](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/Side-v14.mp4) · [Back MP4](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/Back-v14.mp4) · [Prints MP4](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/Prints-v14.mp4) · [Albedo MP4](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/Albedo-v14.mp4) · [Loop GIF](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/Quick-Peek-v14.gif) · [Review ZIP](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/Review-v14.zip)

| Matched view | Original | Moving normals | Separate bind | Revised shorts |
| --- | --- | --- | --- | --- |
| Neutral A-pose front, 960 | [v11](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/standalone/v11-neutral-front-960.png) | [v12](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/standalone/v12-neutral-front-960.png) | [v13](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/standalone/v13-neutral-front-960.png) | [v14](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/standalone/v14-neutral-front-960.png) |
| Neutral A-pose rear, 320 | [v11](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/standalone/v11-neutral-rear-320.png) | [v12](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/standalone/v12-neutral-rear-320.png) | [v13](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/standalone/v13-neutral-rear-320.png) | [v14](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/standalone/v14-neutral-rear-320.png) |
| Standing, 960 | [v11](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/standalone/v11-0-front-960.png) | [v12](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/standalone/v12-0-front-960.png) | [v13](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/standalone/v13-0-front-960.png) | [v14](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/standalone/v14-0-front-960.png) |
| Bottom front, 960 | [v11](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/standalone/v11-2-front-960.png) | [v12](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/standalone/v12-2-front-960.png) | [v13](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/standalone/v13-2-front-960.png) | [v14](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/standalone/v14-2-front-960.png) |
| Bottom rear, 320 | [v11](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/standalone/v11-2-rear-320.png) | [v12](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/standalone/v12-2-rear-320.png) | [v13](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/standalone/v13-2-rear-320.png) | [v14](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/standalone/v14-2-rear-320.png) |
| Cuff front, 320 | [v11](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/details/v11-2-front-320.png) | [v12](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/details/v12-2-front-320.png) | [v13](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/details/v13-2-front-320.png) | [v14](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/details/v14-2-front-320.png) |
| Cuff side, 960 | [v11](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/details/v11-2-side-960.png) | [v12](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/details/v12-2-side-960.png) | [v13](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/details/v13-2-side-960.png) | [v14](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/details/v14-2-side-960.png) |

[Descent](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/review/clothed-side-1.25-960.png) · [Depth](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/review/clothed-front-2-960.png) · [Rear](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/review/clothed-rear-2-320.png) · [Ascent](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/review/clothed-three-2.75-320.png) · [Loop](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/review/clothed-front-4-320.png) · [Chest](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/review/clothed-chest-0-320.png) · [Back print](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/review/clothed-back-print-2-320.png) · [Studio 960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/fit-v14/fit-960.png) · [Studio 320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/fit-v14/fit-320.png)

### What changed

Branch `codex/astra63-apparel-fit-20261214-011552`, base `c160ebc2455bb87c50983484ec3bec7c3df60ae0`, starting runner checkpoint `1959f5a7f948497572bb62b42fbbd1b8b126d65d`. The runner owns the next commit. [Provenance](../../../outputs/realistic-athlete/apparel-v14/provenance.json) identifies the schema 7 build. GLB SHA-256 `4abcdab00866dd04ccdf7a2dc617dbffcaf515ac61f56b8c1a6cda33512fada6`. [Input identities](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/geometry.json) retain Counterbalance JSON `9a765bff`, timed GLB `1b1e1b5c`, wrist-distal-cycle011 `60d61320` and graphite-v1 `f32405d1`. All 489 channels agree with the wrist control. Its earlier 28 wrist and finger changes relative to the timed source are inherited. The two cloth tracks keep the existing keys and duration.

V13 already cleared the neutral crossings. I preserved its cut, four-slot skin attachment and shirt. The 21,118 tee triangles, eight shape keys, normal keys, print UVs, chest and back images and atlas remain unchanged. The 11,597 shorts triangles still have 5,985 welded positions and 14 keys. Normal splits changed the exported row count from 7,692 to 7,665. Corresponding bind and standing positions and UVs remain exact by corner.

[Garment generation](../../../studio/athlete_garments.py) now redistributes tension across adjacent edges at the existing posed keys. A local triangle-distance estimate increases support near skin. It only guides the solve. The [unsupported trial](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/trials.log) produced 71 shorts/body pairs at depth. The supported solve keeps the lining fixed, settles the upturned outer cuff toward the thigh using the blended skin transforms and diffuses the change into the panel. Displacements above 15 mm or panel reversals fail the build. No new key times or body edits.

### Measured result

The [paired audit](../../../studio/athlete_shorts_check.py) read [97 matched browser poses](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/panel.json). All 291 body, tee and eye buffers and 1,344 inner return positions matched v13. Maximum shorts displacement was 12.955 mm. The minimum dot between corresponding posed triangle normals was +0.613.

| Metric relative to standing | v13 | v14 |
| --- | ---: | ---: |
| Peak shorts edge stretch | 1.974× | 1.861× |
| Distinct edges above 1.8× out of 17,583 | 467 | 91 |
| Above 1.9× | 74 | 0 |
| Below half length | 450 | 371 |
| Faces 5208/5211 at 1.583 s, standing 3.572 mm | 7.049 mm | 6.156 mm |
| Median front lip to inner return at standing | 21.667 mm | 21.667 mm |
| Same chord at 1.25 s | 21.599 mm | 15.276 mm |
| Same chord at 2 s | 21.573 mm | 11.529 mm |

The chord measures the fold itself. The [new peak](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/strain-witness.json) is on faces 5347/5348 at 2 s. No new edge exceeded 1.8×, but **11 newly compressed below half**. The independent readback identified faces 5830/5831 and 2508/2509 above the front cuffs. At 960 the upper lip sits closer to the thigh. A double rim and a small step along the upper edge are still visible. At full-body 320 the difference is subtle. Shoulder facets remain, with a 1.966× peak tee edge. Next distribute compression further up both front panels while holding the lining and inspect the shoulder patch. Preserve v14 as a control.

- [Neutral pairs and regions](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/comparison.json) reproduce 410 tee/body, 228 shorts/body and 86 tee self contacts in both v11 and v12. V13 and v14 have **0/0/0**. [Native rest](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/native-rest.json) and [browser readback](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/standalone-bvh.json) distinguish unanimated A-pose from standing. The separate [close-up cameras](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/details/journey.json) use identical parameters across revisions at each phase.
- [Blender 4.5.11 LTS](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/native.json) evaluated 442 poses at 433 distinct times including off-grid witnesses. All nine unmasked pair categories were clear in the sampled rep. All four surfaces closed the loop. Worst position errors were 2.522 µm against decoded data and 1.998 µm against Chromium or less. [Native corner normals](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/corners.json) stayed outward with minimum dots +0.237 tee and +0.373 shorts. [Khronos](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/v14.glb.gltf.json) reported zero errors and one inherited NODE_SKINNED_MESH_NON_ROOT warning on node 164.
- [Geometry](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/geometry.json) measured at least 131.48 mm above knee and 12.78 mm waist overlap. [Foot samples](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/sole.json) matched exactly over 241 instants with 0.181 mm or less planted travel. [Coverage](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/coverage.json) and [supplemental witnesses](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/witness.json) passed 13,847 screen views and 245 previous rays. [Finite rays](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/openings.json) still miss some surfaces. Sampled clearance establishes neither full containment nor continuous collision freedom.
- [Print checks](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/prints.json) covered 1,552 projections at both widths. The orange left badge and orange/cream mountain, cross and lettering are readable in detail. Full-body 320 text remains small. [Side rays](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/side-rays.json) trace the light sliver below the forearm to exposed thigh below the cut. The MPFB core is CC0. Code licenses are separate. The low-resolution owner graphics remain reserved, outside CC0 and MIT. No commercial or redistribution clearance.
- **Hands and wrists.** Compare the [left control](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/review/before-left-1.25-320.png) with [v14 on descent](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/review/clothed-left-1.25-320.png), then the [right control](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/review/before-right-2-960.png) with [v14 at depth](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/review/clothed-right-2-960.png). The grayscale skin replaces the warm control tint. Taper, separated little finger, spacing and nail edges match. The farther hand still partly overlaps. Independent source and readback review agreed and found outward shorts corners across 160 additional decoded samples. This cycle grants no human appearance, biomechanics or release approval. Curl and carry remain blocked.

The [compression map](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/compression.json) uses the same 97 SHA-checked poses. Six new short edges are in the main panel and five in the folded return. Their endpoints are two to four welded edges from the lip. All 11 reach minimum length at frame 48. The two worst edges reach 0.367× and 0.381× and spend 33 samples each below half. Their incident medians remain 0.888× and 0.883×. Target these local differences first. The lower rear edge also remains boxy.

### Verification and reproducibility

[Python](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/python.log) passed 557 tests including the production normal controls repaired in cycle 001. [Node](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/node.log) passed 45. Chromium 145.0.7632.6 with Three r170 passed [v14](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/fit-v14/journey.json), [v13](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/fit-v13/journey.json) and [ordinary playback](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/default-playback/journey.json) at 960 and 320. The fit checks include missing or corrupted evidence, switching, clock and resource teardown. The new selection requires the pinned local file hashes for both the paired audit and corner report in addition to existing checks. [Custody](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/custody-final.json) verified all six owner edits and backups plus the historical baseline of 2,886 GLBs, 575 movies and 205 ZIPs including timestamps.

[Fresh replay](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/repro.json) repeated all 388 geometry buffers, camera parameters and times. Of 1,880 PNGs, 54 changed one pixel and three changed two, up to 3/255 per channel. Both runs decoded six 96-frame movies at 24 fps. Front, Side and Albedo repeated byte-for-byte. Back, Prints and Quick-Peek changed. The GIF covers four seconds at 12 fps. Repacking 115 fixed entries repeated SHA-256 `1f8f12761b1e9ab9c4dbbd446b6f695eafe2742079d036a29997a2a6a36b667f`. Replacing the 80 dressed phase stills and six movies changed five stills and three movies, yielding `529c5d9cb884739bdb03dbe701218b3b6d90da65be6430c2f4a23154d0103a38`.

[Framebuffer control](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/pixel-summary.json) compared 432 draws of nine matched cases across two pages per condition. All 97 retained raw RGBA buffers matched their decoded PNGs after vertical reversal. Within-page variation occurred for 8/9 cases with normal rendering, 7/9 with dithering disabled and 4/9 with antialiasing disabled. At the rear print endpoint the raw blue channel at (788,478) alternated between 7 and 8. Variation is already present in WebGL readback. The underlying cause and the historical v11 four floor pixels remain unresolved. No production render settings or hash requirements changed.

Independent cycle review checked all 115 ZIP entries, the installed reports, the completed native sweep and the shorter front lip. Both fit routes completed seven changes at each width with zero tracked resources left. The original [default smoke invocation](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/default.log) lacked the required two video ZIP arguments. The [corrected run](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/default-playback/journey.json) passed with both supplied. The proof test now checks the pinned v13 digest even on a v14-only installation and checks local v13 bytes whenever present. The new source file [athlete_shorts_check.py](../../../studio/athlete_shorts_check.py) belongs with the exporter, installer, Studio selection, smoke checks and tests in the runner checkpoint. The independent overnight final review is separate.

[Live Studio playback](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/live/journey.json) on port 8765 loaded the pinned 163-joint version at time zero in [960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/live/standing-960.png) and [320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/live/standing-320.png) and wrapped the playback clock at both widths. The 960 polling samples crossed a loop early, so use the recorded frame series for phase measurements. The original Studio warning about hip and knee intersections at depth remains applicable. The garment checks do not assess body self-intersection. [Final Python rerun](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/python-final.log) passed all 557 tests after the proof test change.

### Recheck on the prepared workstation

The [private scripts](../../../work/overnight/astra63-apparel-fit-20261214/cycle-002/.) use exclusive outputs. Choose an unused sibling for `$next`. The current exporter reserves v13 and older folders. Use checkpoint `1959f5a` for the historical v13 generator verification below. The current proof installer still accepts bare `--fit` for v13.

```powershell
$d = 'work/overnight/astra63-apparel-fit-20261214/cycle-002'
$next = "$d-recheck-01"
$b = 'work/toolchain/blender-4.5.11-windows-x64/blender.exe'
$m = 'outputs/realistic-athlete/apparel-v14/apparel.glb'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:FMS_CURL_REVIEW_ZIP = (Resolve-Path 'outputs/hand-capabilities/curl-path-evening-013-review/review.zip').Path
$env:FMS_CURL_REVIEW_SHA256 = '5a9a9aa7979d1b839f4ef653af5e72d6ff5706dd0b02fe401d37fca9bf8b2fbf'
python studio/athlete_apparel.py apparel-v14 --verify
python studio/athlete_proof.py --fit v14
New-Item -ItemType Directory -Path $next -ErrorAction Stop
Copy-Item $m "$next/v14.glb"
node studio/validate_gltf.mjs "$next/v14.glb"
node "$d/neutral.mjs" "$next/standalone"
& $b -b --factory-startup -t 6 --python-exit-code 1 --python studio/athlete_apparel_bind.py -- $m "$next/bind-v14.json" "$next/standalone"
node "$d/review.mjs" "$next/review"
& $b -b --factory-startup -t 6 --python-exit-code 1 --python studio/athlete_apparel_native.py -- $m "$next/native.json" 360 "$next/review"
python studio/athlete_shorts_check.py "$d/../cycle-001/review" $m "$next/review" "$next/panel.json"
python studio/athlete_print_check.py "$next/review" "$next/prints.json" --model $m
node studio/athlete_fit_smoke.mjs "$next/fit" v14
$builders = 'work/overnight/astra63-apparel-20261212/cycle-005/builders'
node studio/athlete_selection_smoke.mjs "$next/default-playback" "$builders/squat-320-front.zip" "$builders/squat-960.zip"
Copy-Item "$d/media.py" "$next/media.py"
python "$next/media.py"
python -m unittest discover -s tests -v
node --test tests/*.test.mjs
```

---

## Cycle 001 · Separate neutral cut

**Sampled squat and neutral clearance PASS. Appearance PARTIAL.** [Play the v13 study in Studio](http://127.0.0.1:8765/studio/exercise_studio.html?athlete&fit=v13#air-squat) or [inspect the back at depth](http://127.0.0.1:8765/studio/exercise_studio.html?athlete=back-print&fit=v13&frame=48#air-squat). The ordinary [v11 preview](http://127.0.0.1:8765/studio/exercise_studio.html?athlete#air-squat) stays the default. The comparison offers both outfits, Graphite-v3 and the wrist control. All evidence links below are private workstation files.

[Skinned GLB](../../../outputs/realistic-athlete/apparel-v13/apparel.glb) · [Four-camera MP4](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/Quick-Peek-v13.mp4) · [Loop GIF](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/Quick-Peek-v13.gif) · [Front](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/Front-v13.mp4) · [Side](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/Side-v13.mp4) · [Back](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/Back-v13.mp4) · [Print detail](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/Prints-v13.mp4) · [Albedo](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/Albedo-v13.mp4) · [Private review ZIP](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/Review-v13.zip)

| Same camera | v11 | v12 | v13 |
| --- | --- | --- | --- |
| Unanimated front, 960 | [v11](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/standalone/v11-neutral-front-960.png) | [v12](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/standalone/v12-neutral-front-960.png) | [v13](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/standalone/v13-neutral-front-960.png) |
| Unanimated rear, 320 | [v11](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/standalone/v11-neutral-rear-320.png) | [v12](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/standalone/v12-neutral-rear-320.png) | [v13](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/standalone/v13-neutral-rear-320.png) |
| Squat start, 960 | [v11](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/standalone/v11-0-front-960.png) | [v12](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/standalone/v12-0-front-960.png) | [v13](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/standalone/v13-0-front-960.png) |
| Depth, 320 | [v11](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/standalone/v11-2-rear-320.png) | [v12](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/standalone/v12-2-rear-320.png) | [v13](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/standalone/v13-2-rear-320.png) |

[Descent](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/review/clothed-side-1.25-960.png) · [Depth front](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/review/clothed-front-2-960.png) · [Rear](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/review/clothed-rear-2-960.png) · [Rise](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/review/clothed-three-2.75-320.png) · [Loop](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/review/clothed-front-4-320.png) · [Studio 960](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/fit-final/fit-960.png) · [Studio 320](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/fit-final/fit-320.png)

## Source and cause

Branch `codex/astra63-apparel-fit-20261214-011552`, starting HEAD `c160ebc2455bb87c50983484ec3bec7c3df60ae0`. No commit by the agent. The guarded runner owns checkpoints. [Input and animation identities](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/geometry.json) cover Counterbalance JSON `9a765bff`, timed GLB `1b1e1b5c`, wrist-distal-cycle011 `60d61320`, graphite-v1 `f32405d1` and graphite-v3 `d8adfbb7`. V11 `1d862733` and v12 `e9444872` remain intact. [V13 provenance](../../../outputs/realistic-athlete/apparel-v13/provenance.json) pins source, code, textures and notices. GLB SHA-256 `a5a43da7988a58f65c3fcac4b4e63720671f2175797742acaefb60676322cfe7`.

The original focused run gave 27 passes and one AttributeError at line 145. The [test](../../../tests/test_athlete_apparel.py) now exercises the same [normal solve](../../../studio/athlete_fabric.py) as export. Per-corner shear, scale and translation produce a known tilted plane. Stale bind and uncorrected posed normals both miss it. Degenerate and inward fans must fail. A separate mutation removes the first shirt key and must fail print projection.

The old exporter reused the inverse-skinned **standing** cloth for the default **A-pose**. At the inner facings, the sewn rim supplies four weights, while nearby body triangles supply the surface to follow. The two supports can move differently. A neutral contact at the lateral collar separated by up to 6.95 mm after applying the standing skin. Upper chest self-contact points separated by up to 35.13 mm. These are separations between corresponding material points, not penetration depths.

The [cut](../../../studio/athlete_garments.py) now also runs once against the unanimated node hierarchy. The [exporter](../../../studio/athlete_apparel.py) checks corresponding rim, edge and skin rows, retains the animated triangulation, computes smoothing fans across the new reference and all motion keys, and stores zero default morph weights. The first key selects standing with both position and normal deltas. [Print verification](../../../studio/athlete_prints.py) reads that sampler. No new bone, body edits, masking, individual frame fixes or extra motion keys. The largest neutral changes are 14.67 mm on the tee and 9.93 mm on the shorts. The folded cut has the original 21,118 and 11,597 triangles. V13 uses 13,602 and 7,692 exported rows. Fewer normal splits change 132 tee corners per key relative to v12. Per-corner UV, color and skin match. Independent decoded review found at most 0.118 µm animated pre-skin position difference.

## Exact neutral diagnosis

The [bind audit](../../../studio/athlete_apparel_bind.py) reports zero-based face IDs, vertex rows, weld IDs, per-corner joint weights, bind and standing operators, strict barycentric intersections and occlusion rays. Components connect through a pierced weld edge and the receiving face. Self pairs exclude shared welded vertices. Even a nonadjacent BVH candidate without a strict witness blocks clearance.

| Proper pairs | v11 and v12 each | Connected components | v13 |
| --- | ---: | --- | ---: |
| Tee / body | 410 | Underarm 4 + 4, sleeve facings 49 + 55, collar facings 34 + 36 + 160 + 68 | 0 |
| Shorts / body | 228 | Inner leg facings 113 + 8 + 107. No gusset piercing | 0 |
| Tee / tee | 86 | Upper chest 3 + 4 + 2, collar 40 + 37 | 0 |

[All v11 pairs](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/bind-v11.json) · [v12](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/bind-v12.json) · [v13](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/bind-v13.json) · [Cluster weights and IDs](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/comparison.json) · [Native rest](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/native-rest.json). All 724 pairs exactly match the earlier v11 list and the new v12 list. Mesh 0 is the complete 105,776-face body, 1 the tee, 2 the shorts, 3 the eye inserts. All share skin 0. Examples include tee 15518 / body 10938 near upperarm02.R, tee 17573 / body 9033 at neck01 and clavicle.R, shorts 10260 / body 32904 near upperleg02.R, and tee 216 / 223 above the chest. The front camera had a nearer surface by over 10 µm at 402, 228 and 80 respective segment midpoints. The rear had one at all 724. Visibility never removed a pair. Blender rest versus Chromium differed by at most 1.882 µm.

## Moving evidence and visual limits

- [Native](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/native.json) used Blender 4.5.11 LTS, 442 evaluations at 433 distinct times, zero hits in all nine categories, four exact endpoint closures and all 21 witnesses covered. Worst native-to-glTF error 2.522 µm, native-to-Chromium 1.998 µm at 97 instants, both below 10 µm. [Independent buffers](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/standalone-bvh.json) include neutral, 0, 0.137, 1.25, 1.6123, 2, 2.3877, 2.75, 3.863 and 4 seconds. [Khronos](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/v13.glb.gltf.json) 2.0.0-dev.3.10 returned zero errors and one inherited non-root skin warning.
- [Body and rig](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/surfaces.json) retain the 8,894,576-byte graphite prefix, 163 joints, all 489 wrist-control channels and two clothing tracks. The 28 earlier finger and wrist changes predate clothing. [Soles](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/sole.json) matched 5,988 timed-source vertices at 241 instants. Lowest floor samples ranged from −0.232 to +0.019 mm, maximum horizontal travel of initially planted vertices 0.181 mm.
- [Left wrist control](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/review/before-left-1.25-320.png) and [v13](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/review/clothed-left-1.25-320.png) at descent retain the taper and thumb gap. [Right hand control](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/review/before-right-2-960.png) and [v13](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/review/clothed-right-2-960.png) at depth show the same finger spacing, nail edges and partly overlapping far hand. Skin color and adjacent clothing change. All 97 body buffers match the wrist control.
- [Native normals](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/corners.json) stayed outward at all 442 samples, minimum dots +0.2370 tee and +0.1966 shorts. The [old Blender chest flecks](../../../work/overnight/astra63-apparel-20261212/independent-final-4dab98a-0600/shading/imported-chest-0.png) are absent in [v13 standing](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/shading/imported-chest-0.png) and [at depth](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/shading/imported-chest-2.png). Shoulder and lower chest facets, a dark neckline and stiff cuff rings remain.
- [Measured coverage](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/geometry.json) passed 5,175 standard, 2,288 oblique and 6,384 extended views, plus [245 replayed rays](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/witness.json). Waist overlap stayed at least 12.787 mm and cuffs 130.645 mm above the knee. [Quality](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/quality.json) still shows 1.966× peak tee stretch and 1.974× shorts stretch near the inseam. Some 120 mm normal rays missed cloth (13,078 torso, 91,177 hip). Screen tests cannot establish containment, continuous clearance or biomechanics.
- [Print audit](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/prints.json) passed 1,552 projections at 960 and 320. Orange ink stays on the physical left, at least 40.326 mm from midline. The rear mountain, cross and cream/orange lettering read left to right. [Chest detail](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/review/detail-chest-320-000.png) and [rear detail](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/review/clothed-back-print-2-320.png) show why full-body lettering is small at 320. Peak interior mean error 1.373/255. [Notices](../../../outputs/realistic-athlete/apparel-v13/ATTRIBUTION.md) keep the 128 × 80 and 160 × 156 screenshot crops owner-reserved. CC0 MPFB assets, GPL authoring code and MIT components are separate. Commercial redistribution, anatomy, movement and appearance await review.

## Playback and checks

[Opt-in selection](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/fit-final/journey.json) switched both outfits and debug controls at both widths, wrapped the rep, recovered from graphics loss, withheld corrupted bind, print, native and GLB responses and explicitly offered v11. [Default regression](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/selection-final/journey.json) retained the existing three modes. Zero tracked resources remained after teardown. The first private harness sampled four textures before context disposal finished. The [successful capture](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/review/journey.json) used Studio's asynchronous teardown check without relaxing it.

[Python](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/python-final.log) 551/551 and [Node](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/node-sealed.log) 44/44 passed. Python 3.13.7, NumPy 2.3.5, SciPy 1.17.0, Pillow 11.3.0, Node 22.19.0, Playwright 1.58.2, Chromium 145.0.7632.6, Three r170, FFmpeg 2025-10-01 git 1a02412170. [Custody](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/custody-first.json) checked six protected files and backups, plus hashes and timestamps for 2,886 historical GLBs, 575 movies and 205 ZIPs. No differences. No push or publication.

### Recheck on the prepared workstation

Use a new evidence directory. The first two historical bind controls return 2 for intersections. The v13 checks return 0. Use `python studio/athlete_apparel.py apparel-<fresh-name>` for a new export, never overwrite an earlier folder.

```powershell
$d = 'work/overnight/astra63-apparel-fit-20261214/cycle-001'
$next = (New-Item -ItemType Directory "$d/recheck-01").FullName
$b = 'work/toolchain/blender-4.5.11-windows-x64/blender.exe'
$m = 'outputs/realistic-athlete/apparel-v13/apparel.glb'
$env:FMS_EVIDENCE_ROOT = $next
python studio/athlete_apparel.py apparel-v13 --verify
python studio/athlete_proof.py --fit
Copy-Item $m "$next/v13.glb"
node studio/validate_gltf.mjs "$next/v13.glb"
foreach ($rev in 'v11','v12','v13') {
  & $b -b --factory-startup --python-exit-code 1 --python studio/athlete_apparel_bind.py -- "outputs/realistic-athlete/apparel-$rev/apparel.glb" "$next/bind-$rev.json" "$d/standalone"
}
node "$d/review.mjs" "$next/review"
python studio/athlete_print_check.py "$next/review" "$next/prints.json" --model $m
& $b -b --factory-startup -t 6 --python-exit-code 1 --python studio/athlete_apparel_native.py -- $m "$next/native.json" 360 "$next/review"
node studio/athlete_fit_smoke.mjs "$next/fit"
Copy-Item "$d/media.py" "$next/media.py"
python "$next/media.py"
python -m unittest discover -s tests -v
node --test tests/*.test.mjs
```

[Private capture tools](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001) also include `neutral.mjs`, `native-rest.py`, `coverage.mjs`, `witness.py`, `quality.py`, `corners.py`, `comparisons.py`, `shading.py`, `package.py` and `repro.py`. These pin local inputs and exclusive output names. The product loader, audit and [selection test](../../../studio/athlete_fit_smoke.mjs) are source files. The [previous report](ASTRA63-ATHLETE-APPAREL.md) remains the v11 history.

## Reproduction limits

[Second run and pixel measurements](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/repro.json) · [WebGL control](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/background/journey.json)

The old v11 rear print differences at 1.25 s were one level in one channel at each of (955,448), (938,645), (130,745) and (785,943). All four points matched a floor-only control. Across three fresh pages, 36 floor and 36 dressed renders each gave one unique raw hash per scene. PNG decoding matched vertically flipped WebGL readback. The four changes did not recur in that control. It does not establish a specific GPU or sampling cause.

V13 reproduced all 388 surface buffers at 97 samples, with identical capture times and camera parameters. Of 1,880 PNGs, 52 differed at one pixel each by at most 3/255 per channel. Each run decoded six full 96-frame, 24 fps movies. Side and Albedo repeated exactly. Front, Back, Prints and Quick-Peek changed. The GIF spans 48 frames over four seconds. Repacking the same 113 entries reproduced SHA-256 `f041da8b9f595df0a70ed5ecff62a4047b3e06352f8655041031ae45abeb64a7`. Replacing 80 dressed phase views and all six movies while holding measurements fixed gave `a369b64862b359ab8cdb55432e89dd7e3aba90db239a02d18647bfb1a9d715cd`. Only those four movies differed among the replaced entries. Fresh render reproducibility remains **PARTIAL**. The original package and strict hash checks stand.

Independent cycle review checked the decoded geometry and flagged gaps in the neutral and first-key print checks. Both checks were tightened and retested. The overnight final review and human sign-off remain separate.

## Next fit targets

[Edge trajectories, adjacent faces and weights](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/strain-witness.json) were recomputed from the SHA-checked 97 browser samples using [the diagnostic](../../../work/overnight/astra63-apparel-fit-20261214/cycle-001/strain-witness.py). Both peak edges are interior. Ratios compare lengths to the same edge at standing. The neighborhood includes all edges incident on either endpoint.

| V13 region | Zero-based faces | Representative GLB rows | Peak | Neighborhood median at peak | Samples above 1.5× |
| --- | --- | --- | --- | --- | --- |
| Left upper arm and torso | 10362, 10475 | 7753, 7811 | 1.966× at 2.125 s | 1.162× | 53/97 |
| Shorts inseam | 5208, 5211 | 2291, 2332 | 1.974× at 1.583 s | 1.769× | 49/97 |

Even the least stretched incident edge at the inseam reached 1.413× at that instant. Both endpoints have more than 68% spine05 influence and different thigh weights. Investigate the cut and transport across the patch separately from cuff stiffness. These observations alone do not isolate skinning from the authored morph.

**Next work.** Keep v13 as the neutral control. Prioritize the stiff leg return and the 3.57 → 7.05 mm inseam edge near 1.583 s, then shoulder faceting. Preserve the animated and neutral gates together. No curl or carry transfer this cycle. Existing movement and clothing failures keep those previews blocked.
