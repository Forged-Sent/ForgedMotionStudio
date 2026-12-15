# Reference-driven upper-head support investigation

2026-11-23. **Overall PARTIAL. New static contact FAIL; visual PARTIAL; movement
NOT VERIFIED; human approval UNAPPROVED.** The reference workflow improved the
diagnosis and thumb-web shape, but did not produce an acceptable equipment hold.
No new squat animation or MP4 was generated. Full animation is blocked in code.

Continues `e1c7e66` and `eb07935` on local branch `codex/goblet-head-support`.
The original six user-modified files are preserved. Nothing pushed, merged,
published or deployed. ForgedAndSentFitness and Heatsy code/assets are untouched.

## Evidence and assumptions

Used the exact `dumbbell-goblet-head-support` and grip-only
`vertical-dumbbell-shaft` packets; their integrity check passed. Source research
observations and inspection flags were not edited. The private photographs and
comparison were inspected before implementing poses.

| Evidence class | What it establishes |
| --- | --- |
| Visible | FWW front close-up shows hands supporting the upper hex head, fingers along its sides; MCM standing/lowered views show an upper-head cradle |
| Source-described | Upper-head support is distinct from a shaft grip; source-specific thumbless options and other conflicts remain in the packet |
| Implementation inference | Elbow pole, wrist frame, finger rotation distribution and hidden thumb closure; adaptation from photographed larger hex head to existing round 110 mm diameter head |
| Unknown | Exact occluded thumb pressure/contact, underside/reverse surfaces, measured joint angles, load-bearing forces and reviewed full-cycle technique |

The shaft configuration remains an experimental engineering fixture. Weak visual
evidence does not prove it invalid; its existing technical checks remain useful.
Both configurations use the same standalone dumbbell SHA-256
`eadc1cd47bead9993cce7cee306a25cd92653b418ad7ff4760c636720295ae4d`.
No enlargement, displaced contact markers or relaxed tolerance conceals defects.

## Diagnosis and bounded strategies

MPFB `finger1-1` begins the thumb chain under the wrist. `metacarpal1` belongs to
the index finger, not the thumb CMC. The shaft pose's thumb local rotations differ
from bind rest by approximately 131°, 56° and 174°; these are rotation magnitudes,
not anatomical angle measurements. A web edge grows from 2.798 to 26.273 mm.
Across that edge, proximal-thumb influence changes from .908 to .570 and index-palm
influence from .074 to .370. Those influences disagree strongly under the old pose.

The new preset resets fingers to rest carried by the measured palm frame, then
distributes flexion about transported axes. It does not apply a universal local-X
thumb curl. Positions, normals, topology, joint names/indices, skin weights and
inverse bind matrices are byte-identical to the exported shaft character.
No weight correction, corrective shape or hand replacement was attempted: poor
contact targeting and forearm/wrist orientation remained the immediate blockers.

Three strategy families, four static poses were evaluated:

| Candidate | Geometry rationale | Result / rejection |
| --- | --- | --- |
| `tilted` | 25° tilted palms, neutral transported thumb; initial upper-head cradle | Smoother web and finger contour, but floating fingers, 4.747 mm penetration and opposing-hand crossings |
| `knuckle-rim` | 10° tilt with knuckles nearer the measured small-head rim | 27.472 mm penetration and 800 deep hand crossings; apparent contact is invalid |
| `underside-front` | Upward palms with fingers curling around the anterior rim | 15.991 mm penetration and 638 deep crossings; reject |
| `underside-rim` | Upward palms and side-rim MCP flexion, preserving equipment size | Zero equipment penetration and hand crossings, but palms 15.374 mm away, thumbs 44.128 mm away; strong wrist folding remains visible at 320 pixels |

The tilted candidate is retained as the named **review prototype**, not promoted
as a successful hold. A first static export accidentally emitted the rest pose;
it was caught in actual renders. Current static export uses one animation key at
zero with unchanged bind matrices. No full three-second animation was generated.

The actual hand has approximately 72 mm knuckle span and 107 mm wrist-to-knuckle
length, compared with the fixed 55 mm head radius. The rim candidate's closest
palm, thumb and pinky contacts require different inward shifts and opposing depth
shifts. A rigid surface snap cannot fix them together. Further angle trials were
stopped after independent visual/geometry review.

## Measured final standing prototype

Final GLB SHA-256:
`3428664d2bdb5fa10ba2e1c44570219f7964526b750c2e9a50e6e941bd38c209`.

| Metric | Result |
| --- | --- |
| Palm-to-upper-head underside gap | 0 mm; overlap/touch alone is not a passing hold |
| Index / middle / ring / pinky gaps, maximum side | 16.469 / 7.666 / 11.066 / 2.548 mm; 5 mm contact gate |
| Thumb-to-head gap | 0 mm, with penetration; not valid contact on its own |
| Maximum hand/equipment penetration | 4.7475 mm; **fails unchanged 3 mm gate** |
| Other body/equipment vertex penetration | 0 mm |
| Opposing-hand crossings with >0.1 mm margin | 101 pairs; **FAIL** |
| Palm upward alignment | About 0.379; fails head-support engineering criterion >0.7 |
| Thumb-web maximum edge ratio, same regions | Shaft 9.390× → head 2.364× |
| Web edges >2×, left/right | Shaft 201/199 → head 7/7 |
| Web edges <0.5×, left/right | Shaft 14/14 → head 0/0 |
| Web triangles below 0.1 rest area | Shaft 1/1 → head 0/0 |
| Mesh/weights/bind preservation | Identical to shaft character |
| glTF | 0 errors, 1 inherited skinned-non-root warning |

Web statistics use identical exported vertex influence masks for both models;
they are geometric diagnostics, not tissue strain or anatomy approval. Actual
triangles determine contact distance. Penetration uses body vertices against the
actual convex equipment components; it does not prove absence of triangle-only
body/equipment crossings. Opposite-hand triangle tests exclude coplanar contacts
and containment. No physical force or friction simulation is claimed.

## Preserved shaft and browser behavior

The shaft rebuild is byte-identical to the existing animated GLB:
`98785f00eb2a925a945b8538cf513bf62268097a885fa8f7304233a9264fd6da`.
Its 181-sample contact check passes: 0.0363 mm maximum shaft gap, 2.3920 mm maximum
penetration, zero nonhand penetration, zero loop seam and 1.281 µm lower-body
position-component error. Opposing-hand crossings remain zero at all three
tested poses. Original tolerances and validators were not changed.

Actual Chromium selection, standalone catalog, both grip presets, shaft playback,
static held-key evaluation and resource cleanup pass. The static controls are
disabled. Six matched cameras at 960 and 320 pixels produce 24 comparative PNGs;
served GLB bytes are checked against file hashes. Quick Peek explicitly reports
no new animation and loads no GLB, Three.js or video. Browser correctness does
not grant grip acceptance. Both detailed and 320-pixel screenshots were inspected.

The full `python -m unittest discover -s tests -v` run passes **139 tests in
47.881 s**. Added tests cover transformed hand frames, static-only metadata and
animation rejection, output isolation, actual triangle face/edge contact and
penetration, thumb/index segmentation and deformation diagnostics. All **2,000
protected files** (including previous baseline manifests and reference packets)
remain byte-identical. No original source research or cached photo was edited.
An independent repeat under `head-support/reproducibility/` produces the same
static GLB SHA-256. The private comparison HTML loads all 26 reference/render
images and was inspected in Chromium; it contains no animation approval claim.

Final static build took 41.43 s; actual-surface validation 2.74 s; glTF validation
0.67 s; eight Blender inspection renders 6.83 s on this workstation. Browser
resource cycles retained one mixer and stable 7 geometries, 2 textures and 3
programs; cleanup passed. These are local engineering measurements, not device
performance guarantees or visual approval.

## Open and reproduce

Run from `C:/ws_c/ForgedMotionStudio` with the prepared local Blender/Python/Node
dependencies. New run directories are required; evidence is never overwritten.

```powershell
python reference-library/tools/prepare_goblet.py --check
python studio/head_support_build.py --candidate tilted --name new-static-review
python studio/head_support_validate.py outputs/equipment-library/head-support/final/goblet.glb --report outputs/equipment-library/head-support/final/recheck.json
$env:PLAYWRIGHT_BROWSERS_PATH='C:/Users/Cornw/AppData/Local/ms-playwright'
node studio/head_support_capture.mjs --run new-browser-review
python studio/head_support_review.py --run new-browser-review
python -m unittest discover -s tests -v
```

Build/validator exit **2** is the expected PARTIAL contact result. PowerShell wrappers
may display a generic nonzero status; inspect the report and subprocess timings.
Other available bounded candidates: `knuckle-rim`, `underside-front`, `underside-rim`.

Existing review artifacts:

- Static prototype: `outputs/equipment-library/head-support/final/goblet.glb`.
- Contact/deformation: `final/contact-validation.json`, `final/deformation-comparison.json`.
- Matched screenshots and browser hashes: `outputs/equipment-library/head-support/review/final-02/`.
- Private source comparison: `work/reference-media/packets/goblet-head-support/comparison.html`.
- Preserved animated shaft: `outputs/equipment-library/goblet.glb`, `front.mp4`, `side.mp4`, `quick-front.mp4`, `quick-side.mp4`.
- New animated GLB / MP4: **NOT GENERATED**, because the static gate failed.

Serve the checkout on loopback port 8765 and open
[head prototype](http://127.0.0.1:8765/studio/equipment/?demo&grip=head-support),
[shaft demonstration](http://127.0.0.1:8765/studio/equipment/?demo&grip=shaft), or
[private comparison](http://127.0.0.1:8765/work/reference-media/packets/goblet-head-support/comparison.html).

## Decision and next investment

Continue MPFB investigation only with a separately scoped coupled palm/digit
contact fit and forearm-roll distribution, using underside/reverse grip evidence.
Do not repeat unstructured angle tuning. A local web-weight correction may become
appropriate after a feasible pose is established; these results do not show that
the entire hand mesh is incapable of the hold. Hand replacement would require new
wrist seams, topology, rig mapping, weights, provenance and export validation and
has no evidence-based advantage yet. No speculative cost/time estimate is asserted.

Strong inherited agents performed bounded diagnosis, actual-surface validation
and viewer work; coordinator owned pose integration and final claims. No cheaper
model capability headroom was established and no cost savings are claimed.
