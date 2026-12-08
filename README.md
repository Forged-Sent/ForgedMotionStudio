# Forged Motion Studio

Standalone anatomical exercise-animation authoring research, derived from the pinned OpenGym3D source.

**Internal reviewers** can start the local server from this folder with `python -m http.server 8765 --bind 127.0.0.1` and open the [Studio evidence library](http://127.0.0.1:8765/studio/review/). Choose a proof or equipment model to see its views, unresolved questions and local review packet.

**[Open the project home / Obsidian dashboard](docs/HOME.md)** for current work, architecture decisions and plans. The [work board](docs/knowledge/WORK.md) tracks the next action, and the [system map](docs/architecture/SYSTEM.md) distinguishes implemented tools from proposals.

For local setup, builds, viewer commands, provenance and technical limitations, start with [studio/README.md](studio/README.md). The original upstream README is preserved in [docs/UPSTREAM_README.md](docs/UPSTREAM_README.md), and its MIT LICENSE remains intact.

Current results are experimental. The MPFB and Heatsy paths can generate local synthetic squat artifacts, but the latest Heatsy skin-weight repair is **PARTIAL**: unresolved anatomical compression/attachments and a strict Blender parity failure. See [the complete deformation report](docs/HEATSY_DEFORMATION_REPAIR.md). Movement accuracy, anatomy and public redistribution are not approved.

The equipment library includes an experimental dumbbell goblet squat. Its recorded contact checks and remaining thumb-web defect are documented in the [equipment review](docs/EQUIPMENT_LIBRARY_REVIEW.md).
