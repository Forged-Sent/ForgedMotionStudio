# Apparel fit · 14 December 2026 · Cycle 001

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
