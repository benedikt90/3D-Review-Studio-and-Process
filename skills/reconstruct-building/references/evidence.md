# Evidence and alignment

## Build a usable dataset

- Confirm the address, side names, orientation, construction phases and target appearance. Search local spellings, historic names, street and square names. Verify against adjoining buildings and skyline. A nearby clock tower can be the wrong church.
- Look for municipal building and roof models, cadastral footprints, terrain, scans, orthophotos, preservation inventories, measured sections and renovation drawings. For Switzerland check city open data such as [Zürich Bauten Dachmodell](https://data.stadt-zuerich.ch/dataset/geo_bauten___dachmodell), swisstopo and OpenStreetMap. In another country prefer local equivalents. Inspect dataset dates, licence, units, level of detail and elevation datum. Use open geometry for size and topology wherever available. Validate it against current photographs.
- Gather wide frontal views, opposing obliques, corner returns, uphill and downhill sides, aerial roof junctions, street-level walks and close-ups. Use original Commons files, architects, restorers, trades, archives and operators. For video use accessible footage with permission to process it. Record timecodes, capture period and camera motion. Select sharp frames with actual translation and different lines of sight. Repeated frames from a stationary pan give no stereo baseline.
- Compare contact sheets, then open originals. Mark shadows, trees, trams, wires, banners, scaffolding, temporary signs and renovations. Separate capture date from upload date. Group sources by consistent construction state. Resolve conflicts feature by feature. A newer cropped image may hide permanent details shown in an older image. Retain old evidence only where continuity is justified. Never infer an absent window from a closed blind.
- Save allowed originals unchanged. Store working crops separately with crop box, EXIF orientation, resize, rectification, lens correction and source ID. Keep provenance for every image and frame. For restricted redistribution give links, credits and timecodes and use permitted review images. Keep model exports free of photographic content.

Create two linked records. A CSV, JSON or equivalent is fine.

| Record | Required information |
| --- | --- |
| Source | ID, origin URL or local path, author, terms, capture date and confidence, video timestamp, pixel dimensions, direction, era, affected features, occlusions, interpretation |
| Feature | ID, elevation and bay, expected count and contour, supporting source IDs and pixel regions, measurement or inference, asset object names, view IDs, specific test, status and uncertainty |

Assign one of measured, traced, transferred, inferred or unseen to each claim. A traced outline can still have inferred depth. Cover every requested exterior side and roof. For each photo scan left to right, ground to roof and again by gaps and projections. Include small things outside the mass, such as a pair of freestanding lanterns. Give centred items and distinctive street details individual rows. Search each unknown using the feature, side and renovation year. Only estimate after available evidence is exhausted. Mark a partial study as partial.

## Choose the survey

Look for both the newest dense surface (mesh, point cloud) and the current structured building model. The dense one shows levels, stairs and free-standing objects. The structured one gives clean eaves, ridges and footprints. Record capture dates and height systems, and check a patch of bare pavement in each. A label or lowest value on a roof polygon may be the top of a wall below it, so section the geometry before using a number.

For Zürich the [city 2025 mesh](https://data.stadt-zuerich.ch/dataset/geo_3d_mesh_2025_stadt_zuerich) can be read with `scripts/zurich_mesh.py` (needs pyproj, requests, and the [swisstopo height grid](https://cdn.proj.org/ch_swisstopo_chgeo2004_ETRS89_LN02.tif) in the folder given below). Check for a newer edition first.

```sh
python3 scripts/zurich_mesh.py site.npz --remote --grid-dir ./grids --bounds 2683689 1246636 2683695 1246642
```

Replace the sample LV95 bounds. It writes LV95/LN02 metres. Move them into the model frame before `survey_diff.py`:

```python
import numpy as np
d=np.load('site.npz',allow_pickle=False)
P=d['xyz']-[E0,N0,H0]                      # recorded local anchor
c,s=np.cos(a),np.sin(a)                    # a turns the main façade parallel to X
np.savez('survey.npz',xyz=P@np.array([[c,s,0],[-s,c,0],[0,0,1]]),faces=d['faces'])
```

Never import scan imagery or vertex colours into the render.

## Register geometry and cameras

1. Record CRS, horizontal units, vertical datum, survey transformation, local anchor, true north and scale. Keep large geographic coordinates outside Blender. Save the reversible transform. Use one metre per unit, Z up. Retain an unrendered survey wire. Check independent widths, heights, diagonals, grade and roof breaks. Never count the same surveyed length twice as independent evidence.
2. Correct lens distortion before marking guides. Work in original top-left pixel coordinates, x right, y down. Retain the raw-to-working transform. For a crop beginning at (a,b) and scaled by s, the original pixel is (a+x/s,b+y/s). Account for separate axis scales when justified.
3. For one planar façade, use distributed noncollinear control points on that plane. A homography maps between image and plane. It cannot establish projecting columns, rear gables or other planes. For a rectified front view use u=(px−cx)/sx and height=z0+(cy−py)/sy, with pixels per metre sx,sy. Record the wall plane and outward normal. Trace native pixels before smoothing.
4. For setbacks or perspective fit the lens, location and rotation to known corners across several depths. Check vanishing lines, horizon and plumb. A shift-corrected photo may have an off-centre principal point. Compare at least one unused control, preferably a whole unused view. Keep the same world geometry across cameras. If rays disagree, check lens, axis, crop, datum, date and occlusion before moving geometry.
5. With sufficient overlap, use feature matching and triangulation or photogrammetry to estimate depth. Scale and orient against surveyed controls. Reject moving people, glass reflections, smooth or repetitious matches, speculative points behind obstructions and mixed restoration phases. Use reprojection residuals and a held-out view to reject bad matches. Retopologise useful shapes. Do not use the reconstructed texture.
6. In Blender store the source as a packed, toggleable camera background at about 35–40% opacity. Name cameras and timeline markers by view ID. Freeze resolution, crop, focal length, shift, pose and clipping. Save render and reference overlays and inspect silhouettes with the full photograph visible. Use shifted perspective for the roof behind a front plane. Do not treat an unmatched inspection angle as registered.

## Read metres off the photographs

Do this for every façade plane before modelling it. It replaces guessing proportions by eye.

1. List the cameras in one JSON as described in `scripts/ortho.py`. Run `ortho.py pose` first. A camera below ground or inside a building is a wrong fit, even with small residuals. Constrain its height and fit again.
2. Rectify the photograph onto the façade plane and read the grid. Example for a wall at y = 4.6, 24 m wide:

```sh
python3 scripts/ortho.py plane cameras.json front wall.png --origin -12 4.6 0 --along 1 0 --size 24 20 --ppm 70
```

3. The grid holds only in that plane. Cornices, columns and statues in front of it read too large. Rectify again at their own depth, or scale about the camera.
4. Read every level and axis from a second photograph or the survey as well. In one trial a perspective-corrected photo read upper levels about 0.35 m away from two other views. Retouched verticals often stretch height. Prefer the source that agrees with surveyed points.
5. Test each run for regularity. Equal bays and mirrored halves are strong checks on a reading, but confirm them. Do not impose them.
6. Locate lamps, statues, poles and stair corners with `ortho.py locate` from two directions. Check the reported miss distance. `onplane` gives a position from one view on known ground, but it is unreliable when the grazing angle is only a few degrees.

Write the results as the schedule: a table of levels, then one of bays per side, then free-standing objects. Give each value its sources and mark single-source values. Model from this table and correct the table, not the mesh.

## Optional control solver

Use Python with NumPy and OpenCV. Run `python3 scripts/register.py controls.json > fit.json`. Provide undistorted coordinates and metres. Here is a planar example.

```json
{"mode":"plane","fit":[[0,0,50,550],[10,0,1050,550],[10,5,1050,50],[0,5,50,50]],"test":[[3,2,350,350]]}
```

For `camera` use `intrinsics` as [focal length in pixels, cx, cy] for square pixels and six or more noncoplanar rows [X,Y,Z,u,v] in `fit`. Supply unused rows in `test`. The solver assumes known intrinsics. Estimate them separately if unknown. Use the returned camera world matrix with local world controls. For horizontal sensor fit and image W by H use lens_mm=focal_px×sensor_width_mm/W, shift_x=(W/2−cx)/W and shift_y=(cy−H/2)/W. Verify by projecting controls in the actual renderer.

Report fit and held-out errors separately. Inspect signed residual vectors, median, p90 and maximum in pixels. Set tolerances from source sharpness, calibration and intended shot size in advance. Fit critical silhouettes within their visible edge uncertainty. Coherent displacement across a storey requires diagnosis even with a low median. A single plane at one angle cannot prove centimetre accuracy.
