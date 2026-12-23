# Building reconstruction

Use [reconstruct-building v5](skills/reconstruct-building/SKILL.md) for new models and revisions. Follow its linked guides and run its self-test before building. The skill directory contains the modelling tools. Run Studio commands from the repository root.

For a new model follow the [README handoff](README.md#how-the-skill-hands-a-model-to-studio). Create one workspace with `node studio/model.mjs new` unless one is already supplied. Keep all project data in that workspace. Preserve the blockout and medium-detail checkpoints. Hold back an independent view until final inspection.

For an exported review follow [the revision instructions](studio/REVISION.md). Branch only once and keep all published versions immutable. Retain every reference and match the light per photograph.

Publish locally after inspecting the saved scene, survey differences and matched renders. Return the Studio key and report verified, partial and skipped checks separately. Do not commit model data or review exports.
