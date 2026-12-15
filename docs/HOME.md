# Forged Motion Studio | Home

> **Current focus:** Use exact visual reference packets to plan the next goblet grip correction. Equipment research and the MPFB technical proof remain independent of unresolved Heatsy deformation. [Open the one work board](knowledge/WORK.md).

## Do this next

**FMS-09: Reference integration is technically working; research remains PARTIAL.** Open the [three-grip comparison workflow](../reference-library/packets/README.md), inspect the actual cached evidence, then scope a separate grip implementation. [Integration evidence](REFERENCE_INTEGRATION_REVIEW.md).

The upstream checkpoint for this work is merged [PR #4](https://github.com/Forged-Sent/ForgedMotionStudio/pull/4), main `f59745e`. The local packet integration is a separate, unpublished continuation. Heatsy repair remains **PARTIAL**, not anatomical or movement approval; its deformation and native Blender parity failures remain open. [Original repair evidence](HEATSY_DEFORMATION_REPAIR.md) and [attachment investigation](HEATSY_ATTACHMENT_REVIEW.md).

> These are checkpoint observations, not live branch, CI or review status. Use [GitHub PRs](https://github.com/Forged-Sent/ForgedMotionStudio/pulls) for live state.

## Navigate

| Need | Note |
| --- | --- |
| Pick or resume a task | [WORK: single work board](knowledge/WORK.md) |
| Understand what is implemented | [System and boundaries](architecture/SYSTEM.md) |
| See why decisions were made | [Decision index](architecture/DECISIONS.md) |
| Know what comes after deformation | [Roadmap](plans/ROADMAP.md) |
| Understand risks | [Risks and release gates](architecture/RISKS.md) |
| Reproduce current outputs | [Studio setup and commands](../studio/README.md) |
| Inspect the full repair evidence | [Deformation repair report](HEATSY_DEFORMATION_REPAIR.md) |
| Prepare a paused Codex handoff | [Handoff template](knowledge/handoffs/TEMPLATE.md) |
| Set up the vault | [Obsidian setup](knowledge/OBSIDIAN-SETUP.md) |
| Find docs as an agent | [Knowledge index](knowledge/INDEX.md) |

## Local inspection

For internal reference comparison, run `python reference-library/tools/prepare_goblet.py`
and open [the local packet comparison](http://127.0.0.1:8765/work/reference-media/packets/goblet/comparison.html)
after starting the server below. Cached third-party images and comparisons stay private.
The separate [equipment gallery](http://127.0.0.1:8765/studio/equipment/) retains its existing technical demonstration.

From the existing prepared Windows checkout:

```powershell
Set-Location C:\ws_c\ForgedMotionStudio
python -m http.server 8765 --bind 127.0.0.1
```

Open [the local before/after viewer](http://127.0.0.1:8765/studio/heatsy-squat/?repair=final&compare=before). The link works only when that computer is serving the files and the generated output bundles exist.

**Do not confuse a good-looking neutral anatomical model with a verified moving model.** The current source squat is synthetic and the anatomy remains unapproved.
