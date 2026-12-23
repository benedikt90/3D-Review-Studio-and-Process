---
name: reconstruct-building
description: Reconstruct or refine an existing real building, landmark, façade or architectural detail as a faithful 1:1 Blender model or digital twin. Use for photo and survey based modelling, cinematic exteriors, street and flight views, traced ornament, procedural materials, geometry QA and reference comparisons. Applies to a named building even when the user supplies no photos.
---

# Reconstruct a building

Deliver the working model, evidence and verification. When the brief is simply “recreate building X”, identify it, gather the references yourself and build the whole visible exterior at real scale. Default to an editable Blender scene, metres, current permanent state, daylight, walk and fly viewpoints and no speculative interior beyond visible thresholds. Honour a requested era, engine or narrower scope. Keep a cinematic master before optimising a separate runtime version.

Use a single photographic and survey coordinate system throughout. **Every photo that centres a detail creates a modelling and inspection task.** A recognisable silhouette, a plausible ornament or correct spelling alone cannot close it. Use only geometry and procedural materials. Keep photographs, video frames and scans as evidence. Never project, bake, sample or attach photographic textures, including image-based colour, normal, roughness or displacement maps. Allow photos as non-rendering camera guides.

**Measure, build everything coarsely right, then correct in rounds against numbers and pictures.** If the instructions, project rules or skill versions conflict about what to run, ask before a long build.

## Work from the outside in

1. **Establish scope and preserve history.** Resolve location, namesakes, orientation, time period, surroundings, elevations and target camera distances. Inspect existing assets, source records and review comments first. Turn every past comment into a requirement with a test. Freeze the prior scene, cameras, original images and measurements. Work in a new version.
2. **Collect, then read metres.** Follow [evidence and alignment](references/evidence.md). Combine public survey geometry with photographs, plans and video frames from several dates and directions. Search again by named feature for close-ups. Set one view aside that you will not measure or fit. Register the cameras, rectify each façade plane and write the **schedule**: every level, bay axis, opening, projection and free-standing object, with its source and a second source that agrees. Resolve disagreements now.
3. **Lock major forms.** Build walls, roof planes, setbacks, terraces and annexes from the schedule. Save this blockout. Compare it with the survey using `survey_diff.py` and with every registered photograph. Fix whole-form errors here. Never distort a roof to compensate for the wrong camera.
4. **Build the whole exterior at medium detail.** Use [construction and materials](references/construction.md). Give all sides their openings with real depth, courses, orders, cornices, stairs, roofs, fittings and base materials before polishing any one part. Drive repeated and mirrored parts from the schedule, so one correction reaches every instance. Save this second checkpoint.
5. **Trace signature details.** Work from the most visible and best documented surfaces to the smallest: doors, clocks, inscriptions, lamps, statues, capitals, grilles. Take pose, outline and voids from two angles where available. Look at each one alone, close up. Model permanent asymmetry. Mark transferred or inferred parts explicitly.
6. **Finish the materials.** Vary tone by physical piece, add fine surface response, then wear tied to real ledges, grade and shelter. Render the wear off and on and compare both with a photograph.
7. **Correct in rounds.** Run the loop below until it stops finding visible faults.
8. **Review and deliver.** Follow [checks and delivery](references/verification.md). Open the view you set aside only now and report what it shows. Deliver the editable files, schedule, sources, reproducible steps, checks and photo comparison. Test from a clean extraction.

## The correction round

Do this after the blockout, after the medium pass and after each batch of fixes. Use cheap renders until the last round.

1. Save the scene and run the audit. Read it with `findings.py`, largest group first.
2. Run `survey_diff.py`. Explain or fix each broad patch of colour.
3. Render every registered view. Make side-by-side sheets with `compare.py`, then **open them** at full frame and at crops.
4. Write one list of faults across all three, ordered by how visible they are. Say what is wrong and which dimension or rule causes it.
5. Fix causes, not instances. Rebuild. Confirm each fault is gone at the scale where it was seen, and that neighbours did not get worse.

Always crop to these. They hide faults at full frame:

- every inscription, in every mirrored part
- every inside and outside corner of the masonry, from close range and at 45 degrees
- where walls, plinths, stairs and doors meet the ground
- the underside of each cornice, balcony and canopy
- the attachment of each statue, lamp, flagpole and railing
- the rear, the roof and any side with only one photograph

## Evidence rules

- A check counts only if you ran it on the saved scene and looked at the result. Name the image or the number.
- Never fill a record in bulk to satisfy a form. Leave it out and list the step as skipped.
- A photograph or survey you fitted to can show consistency. Only a source you kept back can show accuracy. Keep the two apart in every report.
- Do not call a hole closed, a group attached or a finding harmless from a distant render or a small sample. Probe it, or say how many you looked at.
- Settings carried over from an earlier version are assumptions until rechecked.
- End with three lists: done with evidence, partial or inferred, and skipped.

## Tools included

Run from the skill directory with explicit paths to the working project. Keep outputs in the project. Start with `python3 scripts/selftest.py`, which breaks a test wall on purpose and must report every fault. Without a Blender install, `pip install bpy` and use `scripts/with_scene.py`.

- `scripts/register.py` fits a plane or perspective camera and reports control residuals.
- `scripts/ortho.py` rectifies façade planes to a metric grid and locates free-standing objects from two views.
- `scripts/survey_diff.py` maps signed distance from the survey, from above and four sides.
- `scripts/zurich_mesh.py` extracts local survey geometry from Zürich's 2025 city mesh.
- `scripts/audit.py` and `scripts/mesh.cpp` inspect a saved scene, including angled sightlines, depth precision and feature probes. `scripts/findings.py` groups the result.
- `scripts/compare.py` makes photo and render sheets. `scripts/measure.py` scores traced edges. `scripts/review.py` builds the offline comparison.
- `scripts/kit.py`, `scripts/figures.py` and `scripts/materials.py` are optional starting points for masonry and mouldings, figure sculpture and finishes. They hold no dimensions of your building.

Adapt the checks for other engines. If a tool is unavailable, use a documented equivalent and disclose missing coverage. Direct sculpting and procedural modelling are equally valid. Tools cannot decide likeness. Never certify accuracy or completeness on counts alone.
