---
name: reconstruct-building
description: Reconstruct or refine an existing real building, landmark, façade or architectural detail as a faithful 1:1 Blender model or digital twin. Use for photo and survey based modelling, cinematic exteriors, street and flight views, traced ornament, procedural materials, geometry QA and reference comparisons. Applies to a named building even when the user supplies no photos.
---

# Reconstruct a building

Deliver the working model, evidence and verification. When the brief is simply “recreate building X”, identify it, gather the references yourself and build the whole visible exterior at real scale. Default to an editable Blender scene, metres, current permanent state, daylight, walk and fly viewpoints and no speculative interior beyond visible thresholds. Honour a requested era, engine or narrower scope. Keep a cinematic master before optimising a separate runtime version.

Use a single photographic and survey coordinate system throughout. **Every photo that centres a detail creates a modelling and inspection task.** A recognisable silhouette, a plausible ornament or correct spelling alone cannot close it. Use only geometry and procedural materials. Keep photographs, video frames and scans as evidence. Never project, bake, sample or attach photographic textures, including image-based colour, normal, roughness or displacement maps. Allow photos as non-rendering camera guides.

## Work from the outside in

1. **Establish scope and preserve history.** Resolve location, namesakes, orientation, time period, surroundings, elevations and target camera distances. Inspect existing assets, source records and review comments first. Ask only about a consequential ambiguity that evidence cannot resolve. Freeze the prior scene, cameras, original images and measurements. Work in a new version. For a first build save the registered blockout for comparison. Keep one owner for shared dimensions, level datums and materials.
2. **Collect and inspect.** Follow [evidence and alignment](references/evidence.md). Combine actual public survey geometry with photographs, plans and useful video frames from several dates and directions. Examine originals at native scale. Record which surfaces each source can establish. Maintain a coverage inventory by side, height and feature. Fill gaps with targeted searches. Reserve an independent view where possible.
3. **Lock major forms first.** Place survey geometry near a local origin. Register cameras and guide images. Trace the footprint, skyline, setbacks, roof planes, ridges, corner turns, annexes and negative spaces. Render plain geometry from each source and from above. Count volumes and bays, check ratios, heights and silhouettes. Resolve systematic drift before detail. Never distort a roof to compensate for the wrong camera.
4. **Build openings and depth.** Use [construction and materials](references/construction.md). Establish every horizontal level in photographic order. Trace openings, cut the shell, build jambs, sills, soffits, back faces and glass seats. Verify adjacent faces, recess depth and the view through each opening. Track missing features separately from geometric defects. A clean mesh can still omit an entire wing.
5. **Trace signature details.** Work from the most visible and best documented surfaces to the smallest. Include doors, windows, clocks, inscriptions, logos, lamps, statues, grilles and ornaments. Give each centred subject a full source, close crop, traced edges and voids, an actual geometry test and its own review view. Use multiple angles for depth. Model permanent asymmetry. Reuse only corroborated motifs. Mark transferred or inferred parts explicitly.
6. **Develop materials during each pass.** Use stable variation by material and physical piece, then fine surface response. Compare neutral, direct and grazing light. Check street level, the nearest requested close-up and a moving oblique. Keep surveyed interfaces and clearances fixed.
7. **Inspect and repair.** Follow [checks and delivery](references/verification.md) on every affected saved scene. Reopen from disk. Check attachments, projected overshoot, crossings, missing geometry, normals, sightlines, near-coplanarity, depth precision and motion. Convert each complaint into a repeatable test. Repair geometry at its source, rerender the affected and neighbouring views, then rerun the full set. Never suppress a failed test with an unreviewed baseline change.
8. **Review and deliver.** Compare actual renders with every relevant reference. Keep the photograph visible alongside the earlier and current versions at every slider position. Include the full photo, crop, source, author, date, evidence limits, overlays where registered and independent angles. Inspect regressions even when other scores rise. Deliver editable files, evidence index, reproducible steps, inspection results and review. Test from a clean extraction. State missing areas, estimates and actual verification scope. Continue through feasible corrections before handing over.

## Tools included

Run these from the skill directory, with explicit paths to the working project. Keep outputs in the project. Read the linked guides for formats, dependencies and failure modes.

- `scripts/register.py` fits a plane or perspective camera and reports control residuals.
- `scripts/audit.py` and `scripts/mesh.cpp` inspect a Blender scene, including angled sightlines, finite depth precision and feature probes.
- `scripts/measure.py` compares traced photographic edges against the matched renders and flags regressions.
- `scripts/review.py` builds a self-contained photographic comparison for a first build or a revision.

Adapt the checks for other engines. If a tool is unavailable, use a documented equivalent and disclose missing coverage. Scripts support direct sculpting and procedural modelling equally. They cannot decide likeness. Never certify accuracy or completeness on counts alone.

## Working with Review Studio

When the repository includes studio/model.mjs, follow the [repository workflow](../../README.md) from the repository root. For a fresh build create one workspace before gathering evidence. If the user supplies a workspace, use it. For a review follow studio/REVISION.md and branch exactly once from the reviewed model. Never overwrite a published scene.

Apply [survey selection](references/survey.md) before locking the envelope. Match lighting per photograph as described in studio/REVISION.md. Keep scripts, measurements, reference records and outputs inside the workspace. Register the actual saved scene, cameras and final renders in work.json. Run the mesh audit, verify picking and publish locally. Return the key, uncertainties and review URL. The static HTML comparison is an optional supplement when Studio is available.
