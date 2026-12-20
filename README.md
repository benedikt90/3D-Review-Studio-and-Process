# Review Studio

Compare rendered views against photographs, annotate either side, inspect mesh locations and hand off revisions locally. Bring your own scenes and reference material.

![Review Studio comparing a photograph of St. Peter in Zürich with a 3D render, with matching annotations around the windows](review-studio.webp)

*Reference photo by [Diego Delso](https://commons.wikimedia.org/wiki/File:Iglesia_de_San_Pedro,_Z%C3%BArich,_Suiza,_2023-03-05,_DD_19.jpg), cropped and annotated. The screenshot is shared under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The software is MIT licensed.*

## Run

Use Node.js 22 or later. Run `npm ci --prefix studio --ignore-scripts` and then `node studio/server.mjs`. Open http://127.0.0.1:4322/ after publishing a model. On macOS use `./review --open` instead for automatic dependency installation and launch. Run `npm test --prefix studio` for the workflow and input tests.

## First scene

Run all commands from the repository root. Create a workspace with `node studio/model.mjs new example "Example" "First build"`. The printed directory is called D below. Use the actual directory in each command.

1. Save a trusted Blender scene as D/scene.blend. Use metres, world-space coordinates and a camera aligned to your own photo. Put your photo in D.
2. Edit D/work.json. Set coverage to complete, detail or unverified. Add an entry to plates for each view. Provide a unique simple id, title, photo path relative to the repository root, credit, note, aspect (height divided by width), pad (normally 1) and camera. Camera fields are w and h in pixels, principal point cx and cy, focal length f in pixels and M, a nested 4 by 4 row-major Blender camera-to-world matrix. For orthographic projections set ortho true and f to pixels per metre.
3. Render with `blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P studio/render-plates.py -- D` or provide PNGs named D/frames/model-ID.png matching each camera.
4. For spatial picking run the mesh audit described in studio/REVISION.md. Publish with `node studio/model.mjs publish D` and reload Studio.
5. Press N to annotate. Finish review writes a local review folder. Follow studio/REVISION.md for the next iteration.

## Privacy

Only open trusted local workspaces. Keep the server on loopback. No account or remote upload is needed. Dependency installation contacts the package registry. Models, reviews, annotations, audit files, exports and prompts can reveal sensitive data. Keep them private. Distribute only audited Git archives. Never upload a working directory or its Git internals.

## License

[MIT](LICENSE) © 2026 Benedikt · [bentr.de](https://bentr.de)
