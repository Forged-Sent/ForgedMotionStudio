# First visual development packet

This workflow compares existing evidence without changing the goblet animation.
Research remains **PARTIAL**, human unreviewed. The three grips are not interchangeable.
Start with the [lookup guide](../integration-guide.md#targeted-lookup) and
[cache policy](../local-media-policy.md).

From the repository root:

```powershell
python reference-library/tools/validate.py --local-media
python reference-library/tools/prepare_goblet.py
python reference-library/tools/prepare_goblet.py --check
```

Requires the existing Pillow dependency for contact sheets. No network or Blender
is used. The tracked [selection and observations](goblet-development.json) choose
existing reference IDs, never executable bone coordinates. Selection is checked
against the exact variation/grip packet. Missing visuals remain labeled blanks.

Outputs are private, ignored files under `work/reference-media/packets/goblet/`:

- `dumbbell-goblet-head-support.md` and `.json`: upper-head support variation.
- `vertical-dumbbell-shaft.md` and `.json`: grip-only, anecdotal research; no catalogued variation or matched photograph.
- `kettlebell-goblet-squat.md` and `.json`: kettlebell horn variation.
- Each packet has `-references.png` and `-comparison.png` contact sheets.
- `comparison.html`: offline comparison index; `manifest.json`: input/output hashes.

Open the HTML locally, or serve the checkout on loopback and use
`http://127.0.0.1:8765/work/reference-media/packets/goblet/comparison.html`.
Never publish this cache or embed its copyrighted media in app assets.

`--check` detects changes in recorded metadata, selected media, packet files and
demo artifacts; regenerate after such changes. Existing setup, front and side
captures are read from `outputs/equipment-library`. Their current hashes are recorded;
generation stops if the capture report is missing, failed or does not match the GLB.
The old capture report's GLB hash does not independently authenticate historical
PNG pixels. Different cameras, grips, equipment and phase coverage are labeled,
not treated as registered pose targets. Original observation notes retain their
date; rebuilding does not claim a new inspection.

The first comparison shows a synthetic staggered shaft fixture, not bilateral
support under an upper dumbbell head. Horn photos establish a different implement
and contact arrangement. Occluded thumbs, reverse hand surfaces and continuous
movement remain unresolved. See the [integration review](../../docs/REFERENCE_INTEGRATION_REVIEW.md)
before proposing a separate correction; this workflow grants no movement approval.
