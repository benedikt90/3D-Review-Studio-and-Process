# Construction and material judgement

## Build from measured sections

Start with editable volumes and work in one local coordinate frame. Give every assembly a stable name, parent feature ID and source IDs. Retain editable profile curves, hand-sculpted assets, parameters and overrides. If regenerating from code, link or reapply approved sculpt edits explicitly. Keep coarse, refined and release models separate. Never replace the user's previous work.

- **Envelope.** Project roof ridges, eaves, returns, chimneys, flyover silhouettes and height changes into the registered photographs. Check the full plan, including rear blocks visible only above a wing. Examine the apparent gaps between volumes. Compare roof pitches against sections. For a flowing canopy trace measured stations, fit a continuous curve, check tangent and endpoints, then sweep the ribs and glazing along it. Avoid a two-segment approximation of a curved silhouette.
- **Bay schedule.** Draw an elevation strip per side from pavement to skyline. Mark all level transitions, floor offsets, bay axes, opening counts and the spaces between them. Trace the full vertical stack above a portal, including shallow bands between the arch and lettering. Determine which bands turn corners, which stop at a pier, and which exist only at the roof. Check negative space under each arch. Copying the crowning dentils to an intermediate ledge is a failure even if the spacing looks elegant.
- **Openings.** Construct solid returns or a tessellated wall with actual holes. Work from outer surround to recess, lining, frame, sash, transom, bead, glass, latch and hardware. Build head, threshold, soffit, sill slope, rear trim and visible interior reveal. Use separate volumes for glazing, with plausible thickness and a seat behind the frame. Match the visible darkness with interior occlusion and glass response. Walk through the aperture. Never seal a passage with an invented door to hide a crossing.
- **Masonry.** Measure course count, individual runs, corner interlock, joint widths and recessions independently per storey. Build rustication as actual projecting faces with chamfers, drafted margins, joints, bed and return edges. Continue it in the wall fields between piers, above narrow windows and along recessed flanks. Fit arch stones radially. Confirm depth with side light or obliques. In one ETH study the model projected about 88 mm below and 26 mm above. Those are illustrative modelling decisions for one façade. Derive fresh values for each subject.
- **Profiles.** Sweep measured cross-sections along archivolts, drip moulds and ledges. Mitre turns and close terminal ends. Check all four faces of a tower cap. Evaluate spouts, finials, seams and pin supports from above and below. A clock may deform the silhouette of the copper behind it. Trace that curved shoulder separately from the round dial.
- **Street furnishings.** Count lamps, posts, chains, brackets, plaques, grilles, handrails and flagpoles. Anchor each to a plinth, masonry, bracket or grade. Include supports and sockets. Compare both sides for flags and fittings. Distinguish a permanent pole from the flag flown on one day.

## Joints between walls

Most visible holes appear where two correct walls meet. Decide the condition of every wall end before building it.

- **Outside corner.** Stones from both sides meet on a mitre or interlock. Neither side's bed may enter the other.
- **Inside corner.** The backing of one wall runs on behind the other. If both stop at the corner line, a slit remains that a frontal view hides.
- **Same plane.** Two parts of one wall continue without a joint or overlap.
- **Doors.** Plinths and base mouldings stop at the opening and return into it. Add the threshold and the jamb below the plinth line.
- **Undersides.** Carry each cornice profile back to the wall, or the soffit is open from below.
- **Ground.** Take plinths and terraces below the lowest grade beside them.

Shoot 45 degree rays into each inside corner along its height. All must stop at the surface.

Two faces in exactly the same plane turn black or flicker. Offset the hidden one by a few millimetres, or remove it.

## Repeats and mirrored halves

Generate repeated parts from one definition and the schedule. Mirroring also mirrors text, heraldry, turned heads and raised arms. Place those outside the mirrored part, or flip them back, and read every inscription in a close render. Fit long words inside their panel with a margin. Give paired statues and portraits their own pose, name and attributes from the photographs.

## When a photograph is about one feature

1. Mark a crop with padding and a full-frame locator. Record extrema, inflections, holes, axes, seams, colour boundaries, overlaps and distinctive irregularities in source pixels. Trace left and right contours separately. Use the negative spaces to check shape. Retain the raw points.
2. Cross-check a second angle. Assign each profile a depth interval with evidence. Sample close to abrupt changes. Fit curves with controlled tangents and preserve sharp tips. Inspect the projected mesh over the original, including the empty areas. Check grazing and rear views for false flatness.
3. For lettering, dates, clocks, logos and numerals trace individual glyph silhouettes, counters, serifs, stroke terminals, spacing and baseline. Fit metal thickness, bevel, pins, cast shadow, enamel and colour boundaries. Reading the text or finding a similar font is insufficient.
4. For a dial trace all rings and minute marks. Follow each hand from axle through the collar, flare, folded ridge and tip to its counterweight. Model the actual pierced shapes. Determine concave versus convex from changing highlights and cast shadows. At St. Peter eight shallow pressed hollows had been mistaken for nine raised studs. Check cross-sections on both sides of the blade, ray-test the voids, count recesses and measure depth relative to the rim. Keep clock time coherent across faces unless the source says otherwise.
5. For capitals, statues and reliefs start with the silhouette, pose, proportions, undercuts and attachment. Sculpt identifiable anatomy, drapery, edge profiles, carving motifs and tool marks from complementary views. Distinguish pigment and dark inlay from depth. Keep each distinct bronze panel unique. An intensity-to-height conversion alone cannot establish relief. Check glass outlines, leadwork and painted black, gold or coloured bands separately.
6. Close the feature only after an enlarged comparison, a physical check appropriate to the shape and review of its neighbours. Preserve unresolved areas in the coverage record.

## Sculpture

Work in this order: height against a surveyed neighbour, footprint and distance from the edge, pose from two directions, silhouette, large folds and hair masses, then faces and fingers. A group seen from below hides its base, so take its position from a distant or raised view.

Smooth unions of simple solids, meshed as one surface, read as carving far better than stacked primitives. `scripts/figures.py` does this. Make feathers, leaves and petals overlap along their whole length and check them against the sky. Sit each figure into its plinth. Generic heads are not portraits, so say so.

## Avoid the miniature effect

- Make a material inventory by component and exposure. Infer substrate, finish and age from several lighting conditions. Separate sun, sky, white balance, wetness, grime and patina from pigment. Do not sample colours directly into maps. Compare neutral reference swatches and renders under fixed exposure.
- Use physically based materials. Give honed and bush-hammered stone different roughness and fine relief. Differentiate painted wood, weathered zinc, oxidised copper, exposed metal, gilding, bronze, lead, enamel, coloured glass and opaque coatings. Metal beneath oxidised or painted areas has a different response. Give glazing plausible reflections, transmission, backing and thickness.
- Keep three scales distinct. Use geometry for joints, chipped edges, tool cuts visible in silhouette and shadow-producing details. Derive stable per-piece seeds from a feature ID and course or fabrication index. Apply one variation around all faces of a block. Add metre-scale moisture and exposure gradients, gravity-aligned streaks below drips and millimetre-scale pores, grain and tool marks. Drive roughness separately where justified. Avoid uniform dirt and identical noise across materials.
- Vary course dimensions, stone tint, weathering, bevel wear and installation offsets only within evidenced construction tolerances. On rough masonry a few centimetres may be visible. Never jitter everything by 1–4 cm. Protect surveyed datums, shared corners, lettering, pane seats, supports, drainage and clearances. Save deterministic seeds.
- Inspect a neutral clay render, a diffuse daylight material render and a grazing-light render. Test both bright and shadowed areas, a moving eye-level camera and roof height. Check natural shadow scale, edge highlights and the distance at which detail disappears. Disable heavy depth of field, bloom and stylisation for comparisons. Recheck after export because volatile shader nodes, normals, clipping and level-of-detail transitions can change.
- Put relief where light finds it. Quarry-faced stone, joints, slates, leaves and flutes in real geometry carry a façade at street distance. Keep only grain in the shader. Match the strength of joint shadows and piece-to-piece contrast to the photograph at the same size. Both are easily overdone.
- Set exposure and sky before judging colour. Compare one sunlit and one shaded patch of the same finish.

### Wear

Save a control with all wear disabled. Compare control, finished render and photograph for the few finishes that dominate the view, and for each finish seen close up. Record what the photograph shows, where, how strongly, and whether the render reaches it. Outdoor sculpture and ledges usually carry much more staining than a first pass gives them. Finishes without a usable photograph are inferred. List them in one line.

## Optional kits

`scripts/kit.py` builds coursed stone with openings, mitred mouldings, columns, leafed capitals, balustrades, joinery and incised letters. Its `schedule()` gives the audit its opening tests and `to_scene()` welds and cleans the parts. `scripts/materials.py` gives stone, paint, metal and glass one `Wear` control. Read each file's header. The profiles are examples from a classical façade. Replace them with traced ones, and write your own parts when the building speaks another language. Never bend the evidence to fit the kit.
