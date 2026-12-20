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

## Register geometry and cameras

1. Record CRS, horizontal units, vertical datum, survey transformation, local anchor, true north and scale. Keep large geographic coordinates outside Blender. Save the reversible transform. Use one metre per unit, Z up. Retain an unrendered survey wire. Check independent widths, heights, diagonals, grade and roof breaks. Never count the same surveyed length twice as independent evidence.
2. Correct lens distortion before marking guides. Work in original top-left pixel coordinates, x right, y down. Retain the raw-to-working transform. For a crop beginning at (a,b) and scaled by s, the original pixel is (a+x/s,b+y/s). Account for separate axis scales when justified.
3. For one planar façade, use distributed noncollinear control points on that plane. A homography maps between image and plane. It cannot establish projecting columns, rear gables or other planes. For a rectified front view use u=(px−cx)/sx and height=z0+(cy−py)/sy, with pixels per metre sx,sy. Record the wall plane and outward normal. Trace native pixels before smoothing.
4. For setbacks or perspective fit the lens, location and rotation to known corners across several depths. Check vanishing lines, horizon and plumb. A shift-corrected photo may have an off-centre principal point. Compare at least one unused control, preferably a whole unused view. Keep the same world geometry across cameras. If rays disagree, check lens, axis, crop, datum, date and occlusion before moving geometry.
5. With sufficient overlap, use feature matching and triangulation or photogrammetry to estimate depth. Scale and orient against surveyed controls. Reject moving people, glass reflections, smooth or repetitious matches, speculative points behind obstructions and mixed restoration phases. Use reprojection residuals and a held-out view to reject bad matches. Retopologise useful shapes. Do not use the reconstructed texture.
6. In Blender store the source as a packed, toggleable camera background at about 35–40% opacity. Name cameras and timeline markers by view ID. Freeze resolution, crop, focal length, shift, pose and clipping. Save render and reference overlays and inspect silhouettes with the full photograph visible. Use shifted perspective for the roof behind a front plane. Do not treat an unmatched inspection angle as registered.

## Optional control solver

Use Python with NumPy and OpenCV. Run `python3 scripts/register.py controls.json > fit.json`. Provide undistorted coordinates and metres. Here is a planar example.

```json
{"mode":"plane","fit":[[0,0,50,550],[10,0,1050,550],[10,5,1050,50],[0,5,50,50]],"test":[[3,2,350,350]]}
```

For `camera` use `intrinsics` as [focal length in pixels, cx, cy] for square pixels and six or more noncoplanar rows [X,Y,Z,u,v] in `fit`. Supply unused rows in `test`. The solver assumes known intrinsics. Estimate them separately if unknown. Use the returned camera world matrix with local world controls. For horizontal sensor fit and image W by H use lens_mm=focal_px×sensor_width_mm/W, shift_x=(W/2−cx)/W and shift_y=(cy−H/2)/W. Verify by projecting controls in the actual renderer.

Report fit and held-out errors separately. Inspect signed residual vectors, median, p90 and maximum in pixels. Set tolerances from source sharpness, calibration and intended shot size in advance. Fit critical silhouettes within their visible edge uncertainty. Coherent displacement across a storey requires diagnosis even with a low median. A single plane at one angle cannot prove centimetre accuracy.
