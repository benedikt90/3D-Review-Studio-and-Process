# 3D Building Reconstruction: Blender Workflow, AI Skill & Review Studio

Turn real-world photos and survey data into an editable, life-size Blender model. Compare each render with its reference, mark what needs fixing, and give your AI agent the feedback for the next revision.

- **[Modelling workflow](#how-the-review-loop-works)** — Start with measured building proportions, then refine openings, ornaments, materials and lighting.
- **[AI reconstruction skill v5](skills/reconstruct-building/SKILL.md)** — Give a coding agent a building name and location. The skill guides it through research, camera alignment, Blender modelling and geometry checks.
- **[Review Studio](#3-review-the-result)** — Inspect photos and renders side by side in a local web app, annotate differences and generate a revision prompt. Every previous version stays available.

![Review Studio comparing a photograph of St. Peter in Zürich with a 3D render, with matching annotations around the windows](review-studio.webp)

*Reference photo by [Diego Delso](https://commons.wikimedia.org/wiki/File:Iglesia_de_San_Pedro,_Z%C3%BArich,_Suiza,_2023-03-05,_DD_19.jpg), cropped and annotated. The screenshot is shared under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The software is MIT licensed.*

## How the review loop works

```mermaid
flowchart TD
    A["You choose a building"] --> B["Agent gathers survey data and photos<br/>and aligns the cameras"]
    B --> C["Agent builds the exterior in Blender<br/>from the silhouette to fine details"]
    C --> D["Render each view with matched lighting<br/>and audit the saved geometry"]
    D --> E{"Checks pass?"}
    E -->|No| F["Agent fixes the working copy"]
    F --> D
    E -->|Yes| G["Publish locally to Review Studio"]
    G --> H{"You compare the renders with the photos<br/>and the previous version, if any"}
    H -->|Satisfied| I["Keep this version"]
    H -->|Changes needed| J["Mark issues and optionally attach photos<br/>or select parts to borrow"]
    J --> K["Click Finish review and paste<br/>the generated prompt into the agent"]
    K --> L["Agent copies the reviewed version<br/>and applies feedback to the new copy"]
    L --> D
```

Each revision keeps its parent intact. To try a different approach, select an earlier version in Studio and start a new review from there.

## Build your first model

Use a coding agent that can read this checkout, run shell commands and operate Blender. Give it web access for research or supply your own survey data and photographs. The repository contains the workflow and tools. You provide the subject.

### 1. Prepare the workspace

From the repository root, use Node.js 22 or later, Python 3, Blender with its Python environment, and a C++17 compiler for the mesh audit. Make the Blender executable available as `blender` or tell the agent its path. On macOS or Linux run

```sh
npm ci --prefix studio --ignore-scripts
python3 -m venv .venv
source .venv/bin/activate
python -m pip install numpy opencv-python shapely mapbox-earcut fonttools scikit-image matplotlib pyproj requests
```

Use a Python version matching Blender’s embedded Python when sharing compiled dependencies. Run the v5 self-test before starting a build. From the activated environment on macOS or Linux, run

```sh
export SKILL_DEPS="$(python -c 'import sysconfig; print(sysconfig.get_path("purelib"))')"
blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  --python-expr "import os, sys; sys.path.append(os.environ['SKILL_DEPS'])" \
  -P skills/reconstruct-building/scripts/selftest.py
```

Look for **All checks passed**. If the text test is skipped, append `-- /path/to/font.ttf` with an installed font. Use the same Python path when running the modelling helpers in Blender.

### 2. Give the agent a building

Open this repository in your agent and paste the prompt below. Replace the example with a building and location. Pointing directly to the file works without installing the skill globally.

> Read AGENTS.md and the v5 workflow in skills/reconstruct-building/SKILL.md. Follow its linked guides. Recreate St. Peter in Zürich, Switzerland, as a complete present-day exterior at 1:1 scale. Create a new Review Studio workspace using the README. Collect dated references and survey measurements, register the cameras, and check the silhouette before detailing. Model the geometry and procedural materials in Blender. Save the editable scene, render each reference view with matched lighting, audit the saved model and publish locally. Return the Studio key and list anything you could not verify.

The agent should compare [survey sources](skills/reconstruct-building/references/evidence.md#choose-the-survey), [align photographs](skills/reconstruct-building/references/evidence.md), [build from large forms to fine details](skills/reconstruct-building/references/construction.md) and [check the result](skills/reconstruct-building/references/verification.md). Local publication makes the model selectable in Studio. It does not upload it to GitHub.

### 3. Review the result

Run `node studio/server.mjs` and open [Review Studio](http://127.0.0.1:4322/). On macOS you can also use `./review --open`. Select the published model and a viewpoint.

Press **N** and circle a discrepancy on the render. If the photograph differs in perspective, move the corresponding mark independently. Describe the change in observable terms, for example “The two round windows should sit closer to the wall. Reduce the projecting stone surrounds.” Attach close-ups as evidence. Use **Borrow** only when you want to transfer a component or finish from another model.

### 4. Turn feedback into another version

Choose **Finish review**, copy the generated prompt and paste it into an agent with access to this same checkout. The prompt points to the skill, the [revision workflow](studio/REVISION.md) and the exported review. The agent branches from the reviewed scene, addresses the issues, renders the same views and publishes a child. Select the child in Studio, compare it with its parent and repeat. You can branch from an earlier version at any time.

## How the skill hands a model to Studio

These are the steps the agent performs. Use them directly to bring an existing scene into the workflow.

Run all commands from the repository root. Create a workspace with `node studio/model.mjs new example "Example" "First build"`. The printed directory is called D below. Use the actual directory in each command.

1. Save a trusted Blender scene as D/scene.blend. Use metres, world-space coordinates and a camera aligned to your own photo. Put your photo in D.
2. Edit D/work.json. Set coverage to complete, detail or unverified. Add an entry to plates for each view. Provide a unique simple id, title, photo path relative to the repository root, credit, note, aspect (height divided by width), pad (normally 1) and camera. Camera fields are w and h in pixels, principal point cx and cy, focal length f in pixels and M, a nested 4 by 4 row-major Blender camera-to-world matrix. For orthographic projections set ortho true and f to pixels per metre.
   For a perspective fit from `skills/reconstruct-building/scripts/register.py`, use `blender_matrix_world` as M. Take f, cx and cy from the input intrinsics and w and h from the same undistorted image. A plane homography alone cannot supply a 3D camera.
3. Render with `blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P studio/render-plates.py -- D` or provide PNGs named D/frames/model-ID.png matching each camera.
4. For spatial picking run the mesh audit described in studio/REVISION.md. Publish with `node studio/model.mjs publish D` and reload Studio.
5. Press N to annotate. Finish review writes a local review folder. Follow studio/REVISION.md for the next iteration.

## Privacy

Only open trusted local workspaces. Keep the server on loopback. No account or remote upload is needed. Dependency installation contacts the package registry. Models, reviews, annotations, audit files, exports and prompts can reveal sensitive data. Keep them private. Distribute only audited Git archives. Never upload a working directory or its Git internals.

## License

[MIT](LICENSE) © 2026 Benedikt · [bentr.de](https://bentr.de)
