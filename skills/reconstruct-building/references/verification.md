# Verification and handoff

## Run a saved-scene audit

Use a fresh output directory and an actual saved model. The helper requires Blender with Python and NumPy plus a C++17 compiler (set CXX to its executable when needed). Example from the skill directory on macOS or Linux, with paths adjusted to the current project.

```sh
blender -b --factory-startup --disable-autoexec /project/model.blend --python-exit-code 1 -P "$PWD/scripts/audit.py" -- /project/checks.json /project/qa
```

Create checks from the measured opening schedule, independent of the resulting mesh. Give each distinct bay, return, centred detail and previously reported fault a test. This example expects a vertical stone wall facing negative Y. A pane named Pane sits 350 mm behind an aperture one metre wide.

```json
{
  "solid":"^(Rock|Stone|Masonry|Roof)$",
  "glass":"^Glazing$",
  "yaw":0,
  "clip":[0.15,650],
  "distances":[2,10,36,54],
  "openings":[{"id":"W1","origin":[0,0,0],"right":[1,0,0],"outline":[[-0.5,0.5],[0.5,0.5],[0.5,2],[-0.5,2]],"depth":0.35}],
  "probes":[{"from":[0,-1,1.4],"to":[0,1,1.4],"hit":"Pane","distance":[1.34,1.36]}],
  "approved":[]
}
```

- Use local metres with Z up. `yaw` is the counterclockwise world rotation in degrees from the inspection frame. Apply that same frame to all points. For translated sites include the local offset. Choose a nearby origin to preserve precision. Inspect the saved frame and enabled view layer. Use an audit copy with render-equivalent modifiers, evaluated geometry, realised procedural instances where needed, visible inspection objects and no guide meshes, environment or proxies. Check the object inventory. Move animated parts through representative poses. Audit separate structures separately, then check interfaces together.
- `solid` and `glass` are disjoint case-insensitive regular expressions over material names. Match every relevant obstruction including stone, roof and metalwork. Compare to lookup.json. Deliberate reveal hardware can be checked separately. For a genuinely unglazed asset set `expect_glass` false and `glass` to `(?!)`. Never silently skip categories to clear a failure. Use material and object names stable between versions.
- Define each opening as a convex counterclockwise polygon in its right/up plane. Outward equals right cross up. Default up is [0,0,1]. Optional `stand` is 0.65 m outward. `depth` measures inward to the first expected boundary or clear back plane. `clearance` defaults to 0.015 m short of it. Adjust to the thinnest relevant feature. Split a nonconvex hole into convex cells. Check curved reveals and overhangs separately. For solid studies use equivalent clear sight corridors around negative spaces. Disclose inapplicable checks.
- `probes` check the first object on a finite segment. Use its exact object name with an optional distance interval in metres, or `null` for an empty segment. Add paired inside/outside probes around a silhouette, behind a mullion, through a passage, to a lamp socket or across a relief. Place probes on both sides of contact and from behind to catch overshoot. Run custom tests for counts, materials, relief, labelled meshes and measured surface distances. A working test should fail when the target is removed or displaced in a disposable copy.
- The helper fails on findings or absent probes or openings. Read audit.json even on failure. Match its scene and configuration hashes to the delivered files. A failed command with missing or stale output is unverified. `scan.obstructed` reports opening index, sample ID, object index, polygon, material index and hit XYZ. `lookup.json` decodes indices. Sample thousands 0–4 denote frontal, right, left, up and down. Check every intentional hit against a photograph. Only then add an approved entry such as `{"ray":["W1",1032,"Ironwork","Wrought iron"],"evidence":"F04 crop 2, retained grille"}`. Missing approved hits also fail. Revalidate exceptions when any mask, camera, pose, source or geometry changes.

## Interpret findings and correct them

| Test | What to do |
| --- | --- |
| Connectivity | Inspect `scan.gaps` for isolated groups, closest objects, distance and bounds. Follow the load path. Fit actual contact, mounting pins, joints or bases. Distinct grounded objects can be legitimate. Test each assembly independently. Mere contact or a parent relationship cannot prove support. |
| Coplanarity | `wide_flat` counts planar overlap wider than 0.1 mm above a tiny area floor. Inspect `scan.flat`. Back-to-back buried caps can trigger this conservative test. Delete duplicate internal faces or construct a shared interface. Record intentional embedded contacts separately. |
| Z-fighting | `scan.risk` lists object, polygon and material triples for each pair, offsets, area, width, exposure, position, normal and centre gap. Candidate pairs use 18 local visibility directions, ≥2 mm width, ≥25 mm² area and ≤1.6 mm centre gap. The tie simulation quantises perspective depth to 24 bits at 31 incidence angles per distance. Use actual near/far and viewing distances. It estimates risk. Check the intended renderer while moving, including runtime and distant LODs. |
| Glass and openings | `scan.panes` flags a subset of transverse wall crossings on near-vertical glass, segments ≥25 mm with 9 mm interior samples. Check smaller panes and skylights explicitly. Each opening gets up to 13×21 frontal rays plus four oblique passes. Check every new hit. Inspect reveals looking back, slit windows, adjacent floors and glazing behind projecting roofs. |
| Crossings | `scan.joint` groups crossing and through-face candidate counts by object/material pair. Inspect visible seams with sections, wireframe and obliques. Check normals, backface culling, thin shells and intersections too small for sampling. Interlocking stones can intersect deliberately. Trim to profile, recess the insert, remove the hidden surface or split a course at a pier. Avoid arbitrary offsets. |
| Materials | Check image nodes, node groups, external links, missing data, alternate shaders and engine exports manually too. The script flags image nodes in inspected material slots and the world. Check that procedural variation survives bevels and mesh repair. |

Use these thresholds as a starting inspection profile. Tighten for macro shots. Record any changes and rescan both versions before comparing counts. Keep the settings fixed within a comparison. Zero candidates cannot establish watertightness, physical support, accuracy or freedom from flicker at all scales.

## Make the evidence review

Use actual renders. Keep camera, crop, resolution, lighting, colour management and exposure identical between revisions. If correcting camera calibration, render the earlier scene again. Show separate lighting experiments. Keep an independent oblique and a moving sweep through corners, roof junctions and around openings. Watch the sweep in both directions. Review at least one full exterior and each requested street view, each centred detail and any visibly changed area.

Create a JSON array of views. Paths are relative to that manifest. Use local, correctly oriented PNG, JPEG or WebP files. Export matching aspect ratios for the model pair and registered plate. Supply a full photograph for every view. The crop can be the entire frame. Omit `before` if unavailable. Freely chosen viewpoints use `registered:false` and omit paths. Traces are arrays of polylines in normalised top-left crop coordinates. Omit them only if unavailable. Include provenance and limits in each row.

```json
[{"title":"West entrance · arch","photo":"front.jpg","crop":"arch.jpg","before":"old.png","after":"new.png","registered":true,"paths":[[[0.22,0.8],[0.22,0.45],[0.23,0.4]]],"source":"Local survey F04","credit":"Owner's field photograph, review only","date":"2025-06","notes":"Inspect the spring line and the open side passage.","limits":"Return depth inferred from F06."}]
```

Run `python3 scripts/review.py views.json review.html`. Test it offline. Confirm each view loads, full source and crop toggle, the divider never hides the reference, traces align and unsolved views have no overlay. Use crop and full source together for centring errors. Avoid huge embedded sets by making separate review files per building and retaining native originals outside the HTML.

For registered comparisons run `python3 scripts/measure.py views.json > scores.json` with NumPy and OpenCV. It rasterises frozen contours at width 1120, preserves aspect ratio, retains points within 3 px of a reference contrast edge and measures distance to the closest render edge. It flags lower match or higher median or p90. Review each flag against the actual pixels. If the tools are unavailable, keep the manual overlay check and disclose the missing measurements. Report sample count, share within 5 px, median and p90 per view. Compare regressions by eye. Incidental texture, shadows and denser decoration can inflate scores. Supplement with held-out controls, silhouettes, counts, physical dimensions and depth tests. Never turn this into an overall percentage of twin accuracy.

Deliver the editable master, requested exports, source catalogue, evidence-to-feature inventory, calibration and traces, configuration, versioned scripts or sculpt sources, hashes, QA, review and known gaps. Check a fresh copy without original absolute paths. Reopen, render and verify dependencies. For interactive use test the requested engine, scale, normals, collisions, handedness, clipping, glass and materials after conversion. If something remains blocked, name the exact absent view or measurement and its consequence.
