# Daisy Desktop V5 — validation report

Version `5.0-proto3` · generated 2026-12-14T17:45:57Z by `validate_v5.py` · **hardware: NOT_MEASURED**

Every number below is a nominal digital result computed on the exported print-pose STL files placed with the transforms of `manifest.json`. PCB, component, Seed, fastener, knob and plug shapes are simplified envelopes from the parameter files, not exact CAD and not measurements. No part was printed, assembled or tested. Coordinates are PCB source coordinates (X right/MIDI, Y toward the player, Z up, Z=0 PCB top).

## Summary

- INFO: 18
- PASS: 255

`PASS` on a negative control means the deliberately wrong case was rejected: its value violates the stated requirement (interference volumes in mm3 for blocked motions). `INFO` rows carry a value without a requirement.

## Meshes

| part | role | watertight | bodies | non-manifold edges | volume cm3 | print size mm | det | hash ok |
|---|---|---|---|---|---|---|---|---|
| tray | print | True | 1 | 0 | 102.267 | [203.0, 128.6, 16.6] | 1.0 | True |
| carrier | print | True | 1 | 0 | 91.785 | [203.0, 128.6, 25.4] | 1.0 | True |
| seed-slide-cover | print | True | 1 | 0 | 2.095 | [59.7, 23.9, 10.5] | 1.0 | True |
| cv-cover-block | print | True | 1 | 0 | 11.618 | [53.6, 49.8, 16.4] | 1.0 | True |
| control-cover-block | print | True | 1 | 0 | 45.238 | [203.0, 81.8, 22.7] | 1.0 | True |
| audio-rear-panel | print | True | 1 | 0 | 5.351 | [178.4, 23.2, 2.035] | 1.0 | True |
| coupon-fastening-upper | coupon | True | 1 | 0 | 2.004 | [19.0, 18.4, 10.0] | 1.0 | True |
| coupon-fastening-lower | coupon | True | 1 | 0 | 2.582 | [19.0, 24.8, 16.6] | 1.0 | True |
| pcb-board | reference-not-for-print | True | 1 | 0 | 34.926 | [197.0, 111.0, 1.6] | 1.0 | True |
| pcb-smd-boxes | reference-not-for-print | True | 186 | 0 | 7.013 | [178.88, 94.295, 11.0] | 1.0 | True |
| pcb-tht-nominal | reference-not-for-print | True | 41 | 0 | 72.29 | [168.791, 110.7, 25.0] | 1.0 | True |
| seed-module | reference-not-for-print | True | 4 | 0 | 4.347 | [52.43, 18.0, 12.416] | 1.0 | True |
| fasteners-metal | reference-not-for-print | True | 4 | 0 | 1.493 | [193.351, 107.351, 18.4] | 1.0 | True |
| supports-nylon | reference-not-for-print | True | 2 | 0 | 0.439 | [55.5, 6.351, 11.0] | 1.0 | True |
| knobs-ASSUMED | reference-not-for-print | True | 8 | 0 | 20.299 | [120.953, 14.0, 16.5] | 1.0 | True |
| plugs-rear-side-ASSUMED | reference-not-for-print | True | 10 | 0 | 63.744 | [257.1, 187.5, 23.0] | 1.0 | True |
| plugs-cv-ASSUMED | reference-not-for-print | True | 6 | 0 | 12.746 | [49.9, 25.1, 30.0] | 1.0 | True |

Reference envelopes consist of several separate boxes by design; only the six `print` parts and the two `coupon` parts must be single bodies.

## Four mount axes, measured on the meshes (Z relative to PCB top)

| axis | recess depth | residual under head | pedestal top | post top | flange | nut well wall top | stud tip | gable 3.6 wide up to | nut engagement | screw in post | head below bottom |
|---|---|---|---|---|---|---|---|---|---|---|---|
| H1 | 3.0 | 2.0 | -9.6 | -1.6 | 0.0..1.6 | 4.92 | 4.4 | 5.96 | 2.4 | 4.0 | 0.6 |
| H2 | 3.0 | 2.0 | -9.6 | -1.6 | 0.0..1.6 | 4.92 | 4.4 | 5.96 | 2.4 | 4.0 | 0.6 |
| H3 | 3.0 | 2.0 | -9.6 | -1.6 | 0.0..1.6 | 4.92 | 4.4 | 5.96 | 2.4 | 4.0 | 0.6 |
| H4 | 3.0 | 2.0 | -9.6 | -1.6 | 0.0..1.6 | 4.92 | 4.4 | 5.96 | 2.4 | 4.0 | 0.6 |

### Captive-nut pockets (print pose = installed pose)

Free width across the slot axis, sampled every 0.02 mm in Z on the carrier mesh: at the mount axis (`well`) and 4 mm along the entry slot (`slot`). The roof is a 45 degree gable; the well walls are taller than the slot walls, which traps the nut when the shell lies upside down. Whether the printed pocket is clean enough for the nut is NOT_MEASURED (fastening coupon).

| axis | slot from | well wall top | well ridge | well roof angle | well width below Z 4 | slot wall top | slot ridge | slot roof angle | 3.6 wide up to (well) |
|---|---|---|---|---|---|---|---|---|---|
| H1 | +y | 4.92 | 7.74 | 45.0 | 5.7 | 4.42 | 7.24 | 45.0 | 5.96 |
| H2 | +x | 4.92 | 7.74 | 45.0 | 5.7 | 4.42 | 7.24 | 45.0 | 5.96 |
| H3 | +y | 4.92 | 7.74 | 45.0 | 5.7 | 4.42 | 7.24 | 45.0 | 5.96 |
| H4 | -x | 4.92 | 7.74 | 45.0 | 5.7 | 4.42 | 7.24 | 45.0 | 5.96 |

### Tolerance cases (assumed ranges, not measured)

| case | PCB datum error | nut engagement | tip to relief | screw in post | head below bottom | rejected because |
|---|---|---|---|---|---|---|
| nominal | 0.0 | 2.4 | 1.55 | 4.0 | 0.6 | - |
| short stud 5.5, thick PCB 1.7, flange printed 1.8 | 0.0 | 2.0 | 2.35 | 4.0 | 0.6 | - |
| long stud 6.5, thin PCB 1.5, flange printed 1.4, thin nut 2.2 | 0.0 | 2.2 | 0.75 | 4.0 | 0.6 | - |
| one stock washer 0.5 under the bottom screw head | 0.0 | 2.4 | 1.55 | 3.5 | 0.1 | - |
| screw head 3.0 high (socket-cap style) | 0.0 | 2.4 | 1.55 | 4.0 | 0.0 | - |
| tray residual printed 2.3 thick | 0.0 | 2.4 | 1.55 | 3.7 | 0.6 | - |

### Negative controls (must be rejected)

| case | PCB datum error | nut engagement | tip to relief | screw in post | head below bottom | rejected because |
|---|---|---|---|---|---|---|
| V4 lower post 10 mm on the V5 pedestal | 2.0 | 2.4 | 1.55 | 4.0 | 0.6 | post top is +2.0 mm off the PCB underside datum |
| flange 4.0 mm thick with the 6 mm stud | 0.0 | 0.4 | 3.95 | 4.0 | 0.6 | stud engagement in the nut below 2.0 mm |
| V4 bottom recess 1.8 mm in the 5 mm V5 pedestal stack | 0.0 | 2.4 | 1.55 | 2.8 | -0.6 | bottom screw engagement below one diameter; screw head proud of the bottom plane |
| F/F post with bottom screw only, no captive upper element | 0.0 | None | None | 4.0 | 0.6 | no upper stud and nut: upper shell not positively retained |
| PreenFM style top screws into M/F spacers | 0.0 | 2.4 | 1.55 | 4.0 | 0.6 | needs a top fastener (forbidden) |

## Middle supports

| support | pedestal top | nut seat | clamped print | post top | air gap under PCB | nut engagement | stud end inside bottom plane |
|---|---|---|---|---|---|---|---|
| S1 | -6.8 | -10.4 | 3.6 | -1.8 | 0.2 | 2.4 | 1.8 |
| S2 | -6.8 | -10.4 | 3.6 | -1.8 | 0.2 | 2.4 | 1.8 |

## Minimum clearances by region (mm)

| region | min clearance | limit | note |
|---|---|---|---|
| Shell vs main PCB outside the four contact pads | 0.4 | 0.39 | PCB edge and top clearance 0.4 |
| Shell vs all 186 SMD component boxes | 0.45 | 0.4 | closest: C29 0.45, C30 0.45, C41 0.45, C46 0.46, J7 0.50 |
| Shell vs nominal pots envelopes | 0.8 | 0.25 |  |
| Shell vs nominal keys envelopes | 0.3 | 0.25 | cap guide 5.6 for the 5.0 cap, as V4 |
| Shell vs nominal toggles envelopes | 0.05 | 0.04 | pocket inherited unchanged from V4 (nominal body + 0.05 CSG margin); the V4 print seated over these parts (OBSERVED), no new evidence |
| Shell vs nominal cv_jacks envelopes | 0.05 | 0.04 | pocket inherited unchanged from V4 (nominal body + 0.05 CSG margin); the V4 print seated over these parts (OBSERVED), no new evidence |
| Shell vs nominal audio_jacks envelopes | 0.7 | 0.25 |  |
| Shell vs nominal midi envelopes | 0.4 | 0.25 |  |
| Shell vs nominal wheel_headphone envelopes | 1.6 | 0.25 |  |
| Shell vs Seed module, nominal seating (lateral, at the pot 1 niche wall) | 0.7097 | 0.6 |  |
| Shell vs Seed module raised 1.5 mm (assumed tolerance) | 0.7097 | 0.6 |  |
| Seed lid vs Seed module, nominal seating | 3.7501 | 2.0 |  |
| Seed lid vs Seed module raised 1.5 mm | 2.2728 | 0.5 |  |
| Seed lid vs toggle envelopes (nominal lever sweep) | 6.9327 | 1.0 |  |
| Seed lid vs assumed knob 1 | 2.7029 | 1.0 | knob diameter 14 is ASSUMED_NOT_MEASURED |
| Tray vs main PCB | 0.4 | 0.39 |  |
| Tray vs SMD boxes (underside parts) | 2.289 | 1.0 | closest: J7 2.29, MICRO_SD7 2.41, C46 3.91, C49 3.91, U11 4.00 |
| Tray vs Seed module | 3.162 | 1.0 |  |
| Tray vs through-hole envelopes | 1.6155 | 0.25 |  |
| Rear panel vs main PCB | 0.8 | 0.5 |  |
| Rear panel vs SMD boxes | 10.2153 | 0.5 |  |
| Rear panel vs shell (captured with play, no load) | 0.25 | 0.15 |  |
| Rear panel vs tray | 6.45 | 0.5 | The tray does not touch the panel; capture is by the shell only (documented deviation) |
| Rear panel vs CV jacks | 6.265 | 2.0 |  |
| CV block vs CV jack bodies and noses (never rests on a jack) | 0.75 | 0.7 | underside relief: 0.75 lateral, 1.5 vertical above every jack body |
| CV block vs rear panel | 2.3 | 0.25 |  |
| CV block vs assumed knobs | 8.0 | 3.0 |  |
| Control cover vs assumed knobs (cover ceiling) | 1.0 | 0.8 | ASSUMED knob top Z=28 |
| Control cover vs nominal pot shafts | 4.0 | 2.0 |  |
| Control cover vs toggle envelopes | 5.37 | 2.0 |  |
| Control cover vs key caps | 10.2 | 2.0 |  |
| Control cover vs Seed lid (hovering, never loads it) | 0.3 | 0.25 |  |
| Control cover vs CV block (hovering, never loads it) | 0.3 | 0.25 |  |
| Shell vs assumed knobs | 1.3957 | 1.0 |  |
| Knob 1 (assumed 14 mm) to shell + lid + CV block | 1.396 |  |  |
| Knob 2 (assumed 14 mm) to shell + lid + CV block | 2.5 |  |  |
| Knob 3 (assumed 14 mm) to shell + lid + CV block | 2.5 |  |  |
| Knob 4 (assumed 14 mm) to shell + lid + CV block | 2.5 |  |  |
| Knob 5 (assumed 14 mm) to shell + lid + CV block | 2.5 |  |  |
| Knob 6 (assumed 14 mm) to shell + lid + CV block | 2.5 |  |  |
| Knob 7 (assumed 14 mm) to shell + lid + CV block | 2.5 |  |  |
| Knob 8 (assumed 14 mm) to shell + lid + CV block | 2.5 |  |  |

## Plug envelopes

| plug | min clearance mm | note |
|---|---|---|
| audio | 0.999 | reference plug 16 x 30 in the 18 mm port |
| usb_j7 | 0.93 | representative overmould 12 x 6.5; opening unchanged from V4 |
| usb_seed | 0.267 | representative overmould 12 x 6.5 at the nominal Seed height; lower edge 6.8 unchanged as specified |
| headphone | 0.5 | 10 mm plug barrel, opening unchanged |
| midi | 1.0 | 21 mm DIN plug in the 23 mm shared opening |
| six eurorack plugs, CV block removed | 1.85 | 9.5 x 30 barrels, ASSUMED_NOT_MEASURED |

### Seed USB plug versus Seed lift

Assumed 12 x 6.5 overmould moved up with the Seed. Seed seating height and the real plug are NOT_MEASURED.

| Seed lift mm | plug to opening mm | overlap mm3 |
|---|---|---|
| 0.0 | 0.267 | 0.0 |
| 1.5 | 1.767 | 0.0 |
| 3.0 | 0.433 | 0.0 |
| 3.5 | 0.0 | 1.944 |
| 4.0 | 0.0 | 16.344 |

## Pot 1 niche: free radius from the pot axis (mm)

Horizontal distance from the pot 1 axis to the nearest body surface at each height; null = nothing within 45 mm. V4.2 Seed hood top was Z 19.2; V5 is 6.2 mm higher, as required.

| Z | V4.2 | V5 |
|---|---|---|
| 10 | 6.06 | 8.4 |
| 12 | 6.06 | 8.4 |
| 14 | 6.06 | 8.4 |
| 16 | 6.06 | 9.99 |
| 18 | 6.06 | 12.12 |
| 19 | 6.06 | 13.18 |
| 20 | 20.0 | 14.24 |
| 22 | None | 15.0 |
| 24 | None | 15.0 |
| 25.3 | None | 16.1 |

## Fingertip approach around the knobs

knob 14.0 mm (ASSUMED_NOT_MEASURED), fingertip cylinder 14.0 mm placed 0.5 mm off the knob, neighbours fitted, CV block and Seed lid installed

| pot | free arc from Z14 (deg) | from Z18 | from Z22 | knob to fixed body, Z20..25 (mm) |
|---|---|---|---|---|
| 1 | 27 | 28 | 30 | 7.0 |
| 2 | 69 | 69 | 69 | 8.0 |
| 3 | 69 | 69 | 69 | 8.0 |
| 4 | 69 | 69 | 69 | 8.0 |
| 5 | 69 | 69 | 69 | 8.0 |
| 6 | 69 | 69 | 69 | 8.0 |
| 7 | 69 | 69 | 69 | 8.0 |
| 8 | 52 | 52 | 52 | 4.0 |

## microSD, vents, CV block grip

```json
{
 "microsd": {
  "opening_y": [
   84.2,
   101.5
  ],
  "opening_width": 17.3,
  "outer_width_with_lead_in": 20.5,
  "opening_z": [
   -2.5,
   6.5
  ],
  "opening_height": 9.0,
  "lower_edge_above_bottom": 12.1,
  "card_face_depth_behind_outer_wall": 4,
  "v4_opening_y": [
   83,
   105
  ],
  "v4_opening_z": [
   -0.5,
   6.5
  ],
  "assumed_fingertip_diameter": 14.0,
  "note": "Width is 4.7 mm less than V4 (Seed USB widening and the H2 nut block); height is 2.0 mm more. Fingertip reach NOT_MEASURED."
 },
 "vents": {
  "exhaust_slots": 11,
  "exhaust_slot_width": 2.0,
  "exhaust_open_area_mm2": 294.0,
  "exhaust_web_between_slots": 2.0,
  "intake_slots": 6,
  "intake_open_area_mm2": 50.4,
  "touch_probe": "slot width 2.0 < 2.5 mm access probe (IEC 60529 IP3X geometry only)",
  "thermal": "NOT_MEASURED"
 },
 "cv_block_grip": {
  "front_face_y": 41.0,
  "exposed_height": 16.4,
  "block_width": 53.6,
  "thumb_room_to_assumed_knobs": 8.0,
  "rear_face": "flush with the case rear wall, fully exposed"
 }
}
```

## Thin features in print pose

Cross-sections of the print-pose meshes every 0.2 mm, eroded by half the stated width. Every cluster is listed with source XY, installed Z range, layer count and longest length. One- and two-layer clusters are where a chamfer, lip or cone runs out to an edge; a 0.45 mm cluster over three or more layers would be a single-line wall and fails the check, a 0.85 mm one is reported for review.

- `tray` thinner than 0.45 mm: none
- `tray` thinner than 0.85 mm: (184.0, 116.5) Z 1.9..1.9, 1 layers, 4.6 mm; (88.1, 116.5) Z 1.9..1.9, 1 layers, 154.8 mm; (181.6, -5.5) Z 1.9..1.9, 1 layers, 9.2 mm; (101.2, -5.5) Z 1.9..1.9, 1 layers, 50.5 mm; (18.1, -5.5) Z 1.9..1.9, 1 layers, 14.8 mm
- `carrier` thinner than 0.45 mm: (26.0, 85.0) Z 23.7..23.7, 1 layers, 12.0 mm
- `carrier` thinner than 0.85 mm: (53.4, 63.2) Z 15.1..15.3, 2 layers, 1.3 mm; (26.0, 85.0) Z 23.5..23.7, 2 layers, 12.0 mm
- `seed-slide-cover` thinner than 0.45 mm: none
- `seed-slide-cover` thinner than 0.85 mm: (26.0, 86.1) Z 23.5..23.7, 2 layers, 12.7 mm
- `cv-cover-block` thinner than 0.45 mm: none
- `cv-cover-block` thinner than 0.85 mm: none
- `control-cover-block` thinner than 0.45 mm: none
- `control-cover-block` thinner than 0.85 mm: none
- `audio-rear-panel` thinner than 0.45 mm: none
- `audio-rear-panel` thinner than 0.85 mm: none

## All checks


### mesh

| status | kind | check | value | requirement | unit | note |
|---|---|---|---|---|---|---|
| PASS | mesh | tray: watertight, consistent outward winding, one body, no non-manifold edge, hash and rigid transform | True | true True |  |  |
| PASS | mesh | carrier: watertight, consistent outward winding, one body, no non-manifold edge, hash and rigid transform | True | true True |  |  |
| PASS | mesh | seed-slide-cover: watertight, consistent outward winding, one body, no non-manifold edge, hash and rigid transform | True | true True |  |  |
| PASS | mesh | cv-cover-block: watertight, consistent outward winding, one body, no non-manifold edge, hash and rigid transform | True | true True |  |  |
| PASS | mesh | control-cover-block: watertight, consistent outward winding, one body, no non-manifold edge, hash and rigid transform | True | true True |  |  |
| PASS | mesh | audio-rear-panel: watertight, consistent outward winding, one body, no non-manifold edge, hash and rigid transform | True | true True |  |  |
| PASS | mesh | coupon-fastening-upper: watertight, consistent outward winding, one body, no non-manifold edge, hash and rigid transform | True | true True |  |  |
| PASS | mesh | coupon-fastening-lower: watertight, consistent outward winding, one body, no non-manifold edge, hash and rigid transform | True | true True |  |  |

### print

| status | kind | check | value | requirement | unit | note |
|---|---|---|---|---|---|---|
| PASS | print | tray: fits the X2D bed 256 mm with 8 mm margin per side | 203.0 | <= 240.0 | mm |  |
| PASS | print | carrier: fits the X2D bed 256 mm with 8 mm margin per side | 203.0 | <= 240.0 | mm |  |
| PASS | print | seed-slide-cover: fits the X2D bed 256 mm with 8 mm margin per side | 59.7 | <= 240.0 | mm |  |
| PASS | print | cv-cover-block: fits the X2D bed 256 mm with 8 mm margin per side | 53.6 | <= 240.0 | mm |  |
| PASS | print | control-cover-block: fits the X2D bed 256 mm with 8 mm margin per side | 203.0 | <= 240.0 | mm |  |
| PASS | print | audio-rear-panel: fits the X2D bed 256 mm with 8 mm margin per side | 178.4 | <= 240.0 | mm |  |
| PASS | print | coupon-fastening-upper: fits the X2D bed 256 mm with 8 mm margin per side | 19.0 | <= 240.0 | mm |  |
| PASS | print | coupon-fastening-lower: fits the X2D bed 256 mm with 8 mm margin per side | 24.8 | <= 240.0 | mm |  |
| PASS | print | H1: nut well roof is a gable, angle from horizontal (print pose = installed pose; review B1) | 45.0 | >= 44.0 | deg |  |
| PASS | print | H1: nut well roof ridge flat width, measured 0.1 mm below the ridge (no bridge wider than two lines) | 0.22 | <= 0.8 | mm |  |
| PASS | print | H1: nut slot roof is a gable, angle from horizontal (print pose = installed pose; review B1) | 45.0 | >= 44.0 | deg |  |
| PASS | print | H1: nut slot roof ridge flat width, measured 0.1 mm below the ridge (no bridge wider than two lines) | 0.22 | <= 0.8 | mm |  |
| PASS | print | H2: nut well roof is a gable, angle from horizontal (print pose = installed pose; review B1) | 45.0 | >= 44.0 | deg |  |
| PASS | print | H2: nut well roof ridge flat width, measured 0.1 mm below the ridge (no bridge wider than two lines) | 0.22 | <= 0.8 | mm |  |
| PASS | print | H2: nut slot roof is a gable, angle from horizontal (print pose = installed pose; review B1) | 45.0 | >= 44.0 | deg |  |
| PASS | print | H2: nut slot roof ridge flat width, measured 0.1 mm below the ridge (no bridge wider than two lines) | 0.22 | <= 0.8 | mm |  |
| PASS | print | H3: nut well roof is a gable, angle from horizontal (print pose = installed pose; review B1) | 45.0 | >= 44.0 | deg |  |
| PASS | print | H3: nut well roof ridge flat width, measured 0.1 mm below the ridge (no bridge wider than two lines) | 0.22 | <= 0.8 | mm |  |
| PASS | print | H3: nut slot roof is a gable, angle from horizontal (print pose = installed pose; review B1) | 45.0 | >= 44.0 | deg |  |
| PASS | print | H3: nut slot roof ridge flat width, measured 0.1 mm below the ridge (no bridge wider than two lines) | 0.22 | <= 0.8 | mm |  |
| PASS | print | H4: nut well roof is a gable, angle from horizontal (print pose = installed pose; review B1) | 45.0 | >= 44.0 | deg |  |
| PASS | print | H4: nut well roof ridge flat width, measured 0.1 mm below the ridge (no bridge wider than two lines) | 0.22 | <= 0.8 | mm |  |
| PASS | print | H4: nut slot roof is a gable, angle from horizontal (print pose = installed pose; review B1) | 45.0 | >= 44.0 | deg |  |
| PASS | print | H4: nut slot roof ridge flat width, measured 0.1 mm below the ridge (no bridge wider than two lines) | 0.22 | <= 0.8 | mm |  |
| PASS | print | tray: features thinner than one 0.45 mm line persisting over 3 or more layers (layer-count sum) | 0 | == 0 | layers |  |
| INFO | print | tray: locations thinner than two lines (0.85 mm), listed for review | 0 |  | clusters |  |
| PASS | print | carrier: features thinner than one 0.45 mm line persisting over 3 or more layers (layer-count sum) | 0 | == 0 | layers |  |
| INFO | print | carrier: locations thinner than two lines (0.85 mm), listed for review | 0 |  | clusters |  |
| PASS | print | seed-slide-cover: features thinner than one 0.45 mm line persisting over 3 or more layers (layer-count sum) | 0 | == 0 | layers |  |
| INFO | print | seed-slide-cover: locations thinner than two lines (0.85 mm), listed for review | 0 |  | clusters |  |
| PASS | print | cv-cover-block: features thinner than one 0.45 mm line persisting over 3 or more layers (layer-count sum) | 0 | == 0 | layers |  |
| INFO | print | cv-cover-block: locations thinner than two lines (0.85 mm), listed for review | 0 |  | clusters |  |
| PASS | print | control-cover-block: features thinner than one 0.45 mm line persisting over 3 or more layers (layer-count sum) | 0 | == 0 | layers |  |
| INFO | print | control-cover-block: locations thinner than two lines (0.85 mm), listed for review | 0 |  | clusters |  |
| PASS | print | audio-rear-panel: features thinner than one 0.45 mm line persisting over 3 or more layers (layer-count sum) | 0 | == 0 | layers |  |
| INFO | print | audio-rear-panel: locations thinner than two lines (0.85 mm), listed for review | 0 |  | clusters |  |

### datum

| status | kind | check | value | requirement | unit | note |
|---|---|---|---|---|---|---|
| PASS | datum | Main body height, outside bottom to common roof (tray + shell + lid + CV block + panel) | 40.0 | == 40.0 | mm |  |
| PASS | datum | PCB top above outside bottom | 14.6 | == 14.6 | mm |  |
| PASS | datum | Footprint X | 203.0 | == 203 | mm |  |
| PASS | datum | Footprint Y | 128.6 | == 128.6 | mm |  |
| PASS | datum | seed-slide-cover: top flush with the 40 mm plane | 25.4 | == 25.4 | mm |  |
| PASS | datum | cv-cover-block: top flush with the 40 mm plane | 25.4 | == 25.4 | mm |  |
| INFO | deviation | control-cover-block: top above the 40 mm plane (CONDITIONAL RAISED cover, incl. 0.5 mm placeholder relief) | 6.5 |  | mm | Flush is impossible with the nominal bare pot shaft top Z=25 against a 23.0 inner ceiling. Owner decision required. |
| PASS | datum | Seam gap between shell rim and tray rim (posts are the vertical datum) | 0.3 | == 0.3 | mm |  |

### orientation

| status | kind | check | value | requirement | unit | note |
|---|---|---|---|---|---|---|
| PASS | landmark | Seed USB window open in the left wall | True | true True |  |  |
| PASS | landmark | MIDI opening in the right wall | True | true True |  |  |
| PASS | landmark | Headphone window in the front wall | True | true True |  |  |
| PASS | landmark | Left wall solid opposite MIDI IN | True | true True |  |  |
| PASS | landmark | Front wall solid at the mirrored headphone position | True | true True |  |  |
| PASS | landmark | Toggle 1 aperture open | True | true True |  |  |
| PASS | landmark | Deck solid at the mirrored toggle position | True | true True |  |  |
| PASS | negative-control | Negative control: X-mirrored mesh must fail the landmark set (6 of 7 landmarks fail) | False | must violate: true True |  |  |
| PASS | negative-control | Negative control: Y-mirrored mesh must fail the landmark set (5 of 7 landmarks fail) | False | must violate: true True |  |  |
| PASS | negative-control | Negative control: mesh rotated 180 degrees about Z must fail the landmark set (4 of 7 landmarks fail) | False | must violate: true True |  |  |

### controls

| status | kind | check | value | requirement | unit | note |
|---|---|---|---|---|---|---|
| PASS | landmark | pots: apertures open at the unchanged PCB centres | 8 | == 8 | count |  |
| PASS | landmark | LEDs: apertures open at the unchanged PCB centres | 16 | == 16 | count |  |
| PASS | landmark | keys: apertures open at the unchanged PCB centres | 16 | == 16 | count |  |
| PASS | landmark | toggles: apertures open at the unchanged PCB centres | 2 | == 2 | count |  |
| PASS | landmark | CV jacks: apertures open at the unchanged PCB centres | 6 | == 6 | count |  |

### fastening

| status | kind | check | value | requirement | unit | note |
|---|---|---|---|---|---|---|
| PASS | landmark | H1: one free M3 axis from the outside bottom to the stud relief at the PCB hole centre | True | true True |  |  |
| PASS | landmark | H2: one free M3 axis from the outside bottom to the stud relief at the PCB hole centre | True | true True |  |  |
| PASS | landmark | H3: one free M3 axis from the outside bottom to the stud relief at the PCB hole centre | True | true True |  |  |
| PASS | landmark | H4: one free M3 axis from the outside bottom to the stud relief at the PCB hole centre | True | true True |  |  |
| PASS | stack | H1: nominal stack closes (post reaches PCB, full nut engaged, screw >= 1 d in the post, head recessed) | True | true True |  |  |
| PASS | contact | H1: flange lower face sits on the PCB top (intended contact on the plated pad) | 0.0 | == 0.0 | mm |  |
| PASS | stack | H1: nut well keeps the full width for the nut below Z 4.0 | 5.7 | >= 5.65 | mm |  |
| PASS | stack | H1: nut slot keeps the full width for the nut below Z 4.0 | 5.7 | >= 5.65 | mm |  |
| PASS | stack | H1: nut well is deeper than the entry slot (trap for upside-down assembly; review M1-F) | 0.5 | >= 0.45 | mm |  |
| PASS | stack | H2: nominal stack closes (post reaches PCB, full nut engaged, screw >= 1 d in the post, head recessed) | True | true True |  |  |
| PASS | contact | H2: flange lower face sits on the PCB top (intended contact on the plated pad) | 0.0 | == 0.0 | mm |  |
| PASS | stack | H2: nut well keeps the full width for the nut below Z 4.0 | 5.7 | >= 5.65 | mm |  |
| PASS | stack | H2: nut slot keeps the full width for the nut below Z 4.0 | 5.7 | >= 5.65 | mm |  |
| PASS | stack | H2: nut well is deeper than the entry slot (trap for upside-down assembly; review M1-F) | 0.5 | >= 0.45 | mm |  |
| PASS | stack | H3: nominal stack closes (post reaches PCB, full nut engaged, screw >= 1 d in the post, head recessed) | True | true True |  |  |
| PASS | contact | H3: flange lower face sits on the PCB top (intended contact on the plated pad) | 0.0 | == 0.0 | mm |  |
| PASS | stack | H3: nut well keeps the full width for the nut below Z 4.0 | 5.7 | >= 5.65 | mm |  |
| PASS | stack | H3: nut slot keeps the full width for the nut below Z 4.0 | 5.7 | >= 5.65 | mm |  |
| PASS | stack | H3: nut well is deeper than the entry slot (trap for upside-down assembly; review M1-F) | 0.5 | >= 0.45 | mm |  |
| PASS | stack | H4: nominal stack closes (post reaches PCB, full nut engaged, screw >= 1 d in the post, head recessed) | True | true True |  |  |
| PASS | contact | H4: flange lower face sits on the PCB top (intended contact on the plated pad) | 0.0 | == 0.0 | mm |  |
| PASS | stack | H4: nut well keeps the full width for the nut below Z 4.0 | 5.7 | >= 5.65 | mm |  |
| PASS | stack | H4: nut slot keeps the full width for the nut below Z 4.0 | 5.7 | >= 5.65 | mm |  |
| PASS | stack | H4: nut well is deeper than the entry slot (trap for upside-down assembly; review M1-F) | 0.5 | >= 0.45 | mm |  |
| PASS | stack | Tolerance case "nominal" | True | true True |  |  |
| PASS | stack | Tolerance case "short stud 5.5, thick PCB 1.7, flange printed 1.8" | True | true True |  |  |
| PASS | stack | Tolerance case "long stud 6.5, thin PCB 1.5, flange printed 1.4, thin nut 2.2" | True | true True |  |  |
| PASS | stack | Tolerance case "one stock washer 0.5 under the bottom screw head" | True | true True |  |  |
| PASS | stack | Tolerance case "screw head 3.0 high (socket-cap style)" | True | true True |  |  |
| PASS | stack | Tolerance case "tray residual printed 2.3 thick" | True | true True |  |  |
| PASS | negative-control | Negative control: invalid stack "V4 lower post 10 mm on the V5 pedestal" must be rejected | False | must violate: true True |  | post top is +2.0 mm off the PCB underside datum |
| PASS | negative-control | Negative control: invalid stack "flange 4.0 mm thick with the 6 mm stud" must be rejected | False | must violate: true True |  | stud engagement in the nut below 2.0 mm |
| PASS | negative-control | Negative control: invalid stack "V4 bottom recess 1.8 mm in the 5 mm V5 pedestal stack" must be rejected | False | must violate: true True |  | bottom screw engagement below one diameter; screw head proud of the bottom plane |
| PASS | negative-control | Negative control: invalid stack "F/F post with bottom screw only, no captive upper element" must be rejected | False | must violate: true True |  | no upper stud and nut: upper shell not positively retained (declared property of the concept, not a geometric test) |
| PASS | negative-control | Negative control: invalid stack "PreenFM style top screws into M/F spacers" must be rejected | False | must violate: true True |  | needs a top fastener (forbidden) (declared property of the concept, not a geometric test) |
| PASS | motion | H1: M3 nut slides sideways (+y) into its pocket without interference (shell right side up, nut on the seat) | 0.0 | <= 0.02 | mm3 |  |
| INFO | assembly | H1: shell right side up, a loose nut can slide back out through its slot (stated, not prevented: assemble upside down) | True |  |  | Review M1-F. The trap below acts only with the shell upside down. |
| PASS | motion | H1: shell upside down, nut rides along the slot roof to the axis without interference | 0.0 | <= 0.02 | mm3 |  |
| PASS | motion | H1: shell upside down, nut rests in the well on the gable (drop 0.50 mm) | 0.0 | <= 0.02 | mm3 |  |
| PASS | negative-control | H1: shell upside down, nut in the well cannot slide back into the slot (1, 2, 4 mm must be blocked) | 0.2211 | must violate: <= 0.02 | mm3 |  |
| PASS | stack | H1: free travel of the trapped nut toward the slot before the step stops it | 0.15 | <= 0.6 | mm |  |
| PASS | negative-control | H1: pocket blocks nut rotation (nut turned 30 degrees must collide) | 1.7609 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | H1: nut cannot leave upward (pocket roof above the nut) | 1.2319 | must violate: <= 0.02 | mm3 |  |
| PASS | motion | H2: M3 nut slides sideways (+x) into its pocket without interference (shell right side up, nut on the seat) | 0.0 | <= 0.02 | mm3 |  |
| INFO | assembly | H2: shell right side up, a loose nut can slide back out through its slot (stated, not prevented: assemble upside down) | True |  |  | Review M1-F. The trap below acts only with the shell upside down. |
| PASS | motion | H2: shell upside down, nut rides along the slot roof to the axis without interference | 0.0 | <= 0.02 | mm3 |  |
| PASS | motion | H2: shell upside down, nut rests in the well on the gable (drop 0.50 mm) | 0.0 | <= 0.02 | mm3 |  |
| PASS | negative-control | H2: shell upside down, nut in the well cannot slide back into the slot (1, 2, 4 mm must be blocked) | 0.2211 | must violate: <= 0.02 | mm3 |  |
| PASS | stack | H2: free travel of the trapped nut toward the slot before the step stops it | 0.15 | <= 0.6 | mm |  |
| PASS | negative-control | H2: pocket blocks nut rotation (nut turned 30 degrees must collide) | 1.7609 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | H2: nut cannot leave upward (pocket roof above the nut) | 1.2319 | must violate: <= 0.02 | mm3 |  |
| PASS | motion | H3: M3 nut slides sideways (+y) into its pocket without interference (shell right side up, nut on the seat) | 0.0 | <= 0.02 | mm3 |  |
| INFO | assembly | H3: shell right side up, a loose nut can slide back out through its slot (stated, not prevented: assemble upside down) | True |  |  | Review M1-F. The trap below acts only with the shell upside down. |
| PASS | motion | H3: shell upside down, nut rides along the slot roof to the axis without interference | 0.0 | <= 0.02 | mm3 |  |
| PASS | motion | H3: shell upside down, nut rests in the well on the gable (drop 0.50 mm) | 0.0 | <= 0.02 | mm3 |  |
| PASS | negative-control | H3: shell upside down, nut in the well cannot slide back into the slot (1, 2, 4 mm must be blocked) | 0.2211 | must violate: <= 0.02 | mm3 |  |
| PASS | stack | H3: free travel of the trapped nut toward the slot before the step stops it | 0.15 | <= 0.6 | mm |  |
| PASS | negative-control | H3: pocket blocks nut rotation (nut turned 30 degrees must collide) | 1.7609 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | H3: nut cannot leave upward (pocket roof above the nut) | 1.2318 | must violate: <= 0.02 | mm3 |  |
| PASS | motion | H4: M3 nut slides sideways (-x) into its pocket without interference (shell right side up, nut on the seat) | 0.0 | <= 0.02 | mm3 |  |
| INFO | assembly | H4: shell right side up, a loose nut can slide back out through its slot (stated, not prevented: assemble upside down) | True |  |  | Review M1-F. The trap below acts only with the shell upside down. |
| PASS | motion | H4: shell upside down, nut rides along the slot roof to the axis without interference | 0.0 | <= 0.02 | mm3 |  |
| PASS | motion | H4: shell upside down, nut rests in the well on the gable (drop 0.50 mm) | 0.0 | <= 0.02 | mm3 |  |
| PASS | negative-control | H4: shell upside down, nut in the well cannot slide back into the slot (1, 2, 4 mm must be blocked) | 0.2211 | must violate: <= 0.02 | mm3 |  |
| PASS | stack | H4: free travel of the trapped nut toward the slot before the step stops it | 0.15 | <= 0.6 | mm |  |
| PASS | negative-control | H4: pocket blocks nut rotation (nut turned 30 degrees must collide) | 1.7609 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | H4: nut cannot leave upward (pocket roof above the nut) | 1.2319 | must violate: <= 0.02 | mm3 |  |
| PASS | stack | Metal post hexagon (across corners) stays inside the 7.0 mm plated PCB pad, radial margin | 0.3246 | >= 0.2 | mm | Pad diameter NOMINAL from the Rev4 KiCad footprint; post across-flats 5.5 NOMINAL, not measured |
| PASS | landmark | V5 shell: top skin closed at the four former auxiliary top-screw axes (no top screws) | 4 | == 4 | count |  |

### supports

| status | kind | check | value | requirement | unit | note |
|---|---|---|---|---|---|---|
| PASS | stack | S1: nylon post top never higher than the four mount seats (air gap under PCB) | 0.2 | >= 0.0 | mm |  |
| PASS | stack | S1: nylon nut fully engaged | 2.4 | >= 2.4 | mm |  |
| PASS | stack | S1: stud end and nut stay inside the bottom plane | 1.8 | >= 0.5 | mm |  |
| PASS | landmark | S1: free M3 axis through pedestal and floor | True | true True |  |  |
| PASS | stack | S2: nylon post top never higher than the four mount seats (air gap under PCB) | 0.2 | >= 0.0 | mm |  |
| PASS | stack | S2: nylon nut fully engaged | 2.4 | >= 2.4 | mm |  |
| PASS | stack | S2: stud end and nut stay inside the bottom plane | 1.8 | >= 0.5 | mm |  |
| PASS | landmark | S2: free M3 axis through pedestal and floor | True | true True |  |  |
| PASS | clearance | Metal fasteners versus SMD boxes | 2.3696 | >= 1.0 | mm |  |
| PASS | clearance | Nylon supports versus SMD boxes (underside parts) | 1.795 | >= 1.0 | mm |  |

### coupon

| status | kind | check | value | requirement | unit | note |
|---|---|---|---|---|---|---|
| PASS | mesh | Fastening coupon upper: no material that the full carrier does not have | 0.0001 | <= 0.02 | mm3 |  |
| PASS | mesh | Fastening coupon upper: identical to the full carrier within 7.5 mm of the H3 axis | 0.0001 | <= 0.02 | mm3 |  |
| PASS | mesh | Fastening coupon upper: share of the box cut that was dropped as loose fragments | 0.0 | <= 0.03 |  |  |
| PASS | mesh | Fastening coupon lower: no material that the full tray does not have | 0.0002 | <= 0.02 | mm3 |  |
| PASS | mesh | Fastening coupon lower: identical to the full tray within 7.5 mm of the H3 axis | 0.0 | <= 0.02 | mm3 |  |
| PASS | mesh | Fastening coupon lower: share of the box cut that was dropped as loose fragments | 0.0 | <= 0.03 |  |  |
| PASS | motion | Fastening coupons: upper and lower piece do not interfere when stacked as in the case | 0.0 | <= 0.02 | mm3 |  |

### clearance

| status | kind | check | value | requirement | unit | note |
|---|---|---|---|---|---|---|
| PASS | clearance | Shell vs main PCB outside the four contact pads | 0.4 | >= 0.39 | mm | PCB edge and top clearance 0.4 |
| PASS | contact | Shell does not penetrate the main PCB (pads only touch) | 0.0 | <= 0.02 | mm3 |  |
| PASS | clearance | Shell vs all 186 SMD component boxes | 0.45 | >= 0.4 | mm | closest: C29 0.45, C30 0.45, C41 0.45, C46 0.46, J7 0.50 |
| PASS | clearance | Shell vs nominal pots envelopes | 0.8 | >= 0.25 | mm |  |
| PASS | clearance | Shell vs nominal keys envelopes | 0.3 | >= 0.25 | mm | cap guide 5.6 for the 5.0 cap, as V4 |
| PASS | clearance | Shell vs nominal toggles envelopes | 0.05 | >= 0.04 | mm | pocket inherited unchanged from V4 (nominal body + 0.05 CSG margin); the V4 print seated over these parts (OBSERVED), no new evidence |
| PASS | clearance | Shell vs nominal cv_jacks envelopes | 0.05 | >= 0.04 | mm | pocket inherited unchanged from V4 (nominal body + 0.05 CSG margin); the V4 print seated over these parts (OBSERVED), no new evidence |
| PASS | clearance | Shell vs nominal audio_jacks envelopes | 0.7 | >= 0.25 | mm |  |
| PASS | clearance | Shell vs nominal midi envelopes | 0.4 | >= 0.25 | mm |  |
| PASS | clearance | Shell vs nominal wheel_headphone envelopes | 1.6 | >= 0.25 | mm |  |
| PASS | clearance | Shell vs Seed module, nominal seating (lateral, at the pot 1 niche wall) | 0.7097 | >= 0.6 | mm |  |
| PASS | clearance | Shell vs Seed module raised 1.5 mm (assumed tolerance) | 0.7097 | >= 0.6 | mm |  |
| PASS | clearance | Seed lid vs Seed module, nominal seating | 3.7501 | >= 2.0 | mm |  |
| PASS | clearance | Seed lid vs Seed module raised 1.5 mm | 2.2728 | >= 0.5 | mm |  |
| PASS | clearance | Seed lid vs toggle envelopes (nominal lever sweep) | 6.9327 | >= 1.0 | mm |  |
| PASS | clearance | Seed lid vs assumed knob 1 | 2.7029 | >= 1.0 | mm | knob diameter 14 is ASSUMED_NOT_MEASURED |
| PASS | clearance | Tray vs main PCB | 0.4 | >= 0.39 | mm |  |
| PASS | clearance | Tray vs SMD boxes (underside parts) | 2.289 | >= 1.0 | mm | closest: J7 2.29, MICRO_SD7 2.41, C46 3.91, C49 3.91, U11 4.00 |
| PASS | clearance | Tray vs Seed module | 3.162 | >= 1.0 | mm |  |
| PASS | clearance | Tray vs through-hole envelopes | 1.6155 | >= 0.25 | mm |  |
| PASS | clearance | Rear panel vs main PCB | 0.8 | >= 0.5 | mm |  |
| PASS | clearance | Rear panel vs SMD boxes | 10.2153 | >= 0.5 | mm |  |
| PASS | clearance | Rear panel vs shell (captured with play, no load) | 0.25 | >= 0.15 | mm |  |
| PASS | clearance | Rear panel vs tray | 6.45 | >= 0.5 | mm | The tray does not touch the panel; capture is by the shell only (documented deviation) |
| PASS | clearance | Rear panel vs CV jacks | 6.265 | >= 2.0 | mm |  |
| PASS | clearance | CV block vs CV jack bodies and noses (never rests on a jack) | 0.75 | >= 0.7 | mm | underside relief: 0.75 lateral, 1.5 vertical above every jack body |
| PASS | clearance | CV block vs rear panel | 2.3 | >= 0.25 | mm |  |
| PASS | clearance | CV block vs assumed knobs | 8.0 | >= 3.0 | mm |  |
| PASS | clearance | Control cover vs assumed knobs (cover ceiling) | 1.0 | >= 0.8 | mm | ASSUMED knob top Z=28 |
| PASS | clearance | Control cover vs nominal pot shafts | 4.0 | >= 2.0 | mm |  |
| PASS | clearance | Control cover vs toggle envelopes | 5.37 | >= 2.0 | mm |  |
| PASS | clearance | Control cover vs key caps | 10.2 | >= 2.0 | mm |  |
| PASS | clearance | Control cover vs Seed lid (hovering, never loads it) | 0.3 | >= 0.25 | mm |  |
| PASS | clearance | Control cover vs CV block (hovering, never loads it) | 0.3 | >= 0.25 | mm |  |
| PASS | clearance | Shell vs assumed knobs | 1.3957 | >= 1.0 | mm |  |
| PASS | contact | Intended contact only, no penetration: lid on the bay walls | 0.0 | <= 0.02 | mm3 |  |
| PASS | contact | Intended contact only, no penetration: CV block on the deck | -0.0 | <= 0.02 | mm3 |  |
| PASS | contact | Intended contact only, no penetration: control cover on the frame | -0.0 | <= 0.02 | mm3 |  |
| PASS | contact | Shell and tray do not intersect (lap joint with play) | 0.0 | <= 0.02 | mm3 |  |
| PASS | clearance | Shell rim to tray, minimum distance (tongue play) | 0.25 | >= 0.2 | mm |  |
| PASS | contact | Metal fasteners do not penetrate shell or tray | 0.0 | <= 0.02 | mm3 |  |
| PASS | contact | Nylon supports do not penetrate the tray | 0.0 | <= 0.02 | mm3 |  |
| PASS | contact | V5 shell + lid: Seed envelope raised 3.5 mm is free | 0.0 | <= 0.02 | mm3 |  |

### motion

| status | kind | check | value | requirement | unit | note |
|---|---|---|---|---|---|---|
| INFO | intended-interference | Seed lid detent: lid sliding over the 0.3 mm ridge interferes by design (snap, needs the 0.4 mm tab play); volume | 2.3657 |  | mm3 | Only intended elastic interference in the design; fit and feel NOT_MEASURED |
| PASS | contact | Seed lid closed: no interference with the detent ridge (ridge sits in the groove) | 0.0 | <= 0.02 | mm3 |  |
| INFO | intended-interference | Seed lid, flat path on the full meshes: slide 4.6 mm then lift (collides with the detent ridge; review M4-F) | 2.3657 |  | mm3 | A rigid lid cannot follow this path. The removal motion is the cam path of the next row. |
| PASS | motion | Seed lid, cam path on the full meshes: rise 0.3 mm over the first 0.5 mm, slide to 4.6 mm, lift 30 mm (Seed raised 1.5 mm, toggles, knobs; 0.05 mm steps) | 0.0 | <= 0.02 | mm3 | Nominal rigid geometry with near-zero clearance at the ridge; flex, wear and feel NOT_MEASURED |
| PASS | motion | Seed lid with the detent ridge removed: slide 4.6 mm, then lift 30 mm (everything except the detent) | 0.011 | <= 0.02 | mm3 |  |
| PASS | negative-control | Seed lid retention: straight lift without sliding must be blocked | 19.5388 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | Seed lid positive stop: sliding 1 mm past the open position must be blocked | 8.0669 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | Seed lid positive stop: sliding 0.6 mm rearward past the closed position must be blocked | 39.6407 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | Seed lid lateral location: 0.5 mm sideways shift must be blocked | 3.1894 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | Seed lid with the control cover installed: lid slide is blocked (removal order: cover first) | 9.6866 | must violate: <= 0.02 | mm3 |  |
| PASS | motion | Seed module: vertical extraction 40 mm with the lid removed (module raised 1.5 mm) | 0.0 | <= 0.02 | mm3 |  |
| PASS | motion | Seed module: vertical extraction 40 mm, nominal seating | 0.0 | <= 0.02 | mm3 |  |
| PASS | motion | CV block: straight vertical extraction 30 mm (jacks, panel, lid, knobs present) | 0.0 | <= 0.02 | mm3 |  |
| PASS | negative-control | CV block location: 0.6 mm shift +X must be blocked | 240.4831 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | CV block location: 0.6 mm shift -X must be blocked | 240.4887 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | CV block location: 0.6 mm shift toward the player must be blocked | 14.1231 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | CV block location: 0.6 mm shift rearward must be blocked | 14.1324 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | CV block depth stop: 0.3 mm further down must be blocked | 107.6047 | must violate: <= 0.02 | mm3 |  |
| PASS | motion | Control cover: straight vertical extraction 40 mm (lid, CV block, knobs, toggles, keys present) | 0.0 | <= 0.02 | mm3 |  |
| PASS | motion | Control cover without the CV block: extraction 40 mm | 0.0 | <= 0.02 | mm3 |  |
| PASS | negative-control | Control cover location: 1 mm shift +X must be blocked | 2.4852 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | Control cover location: 1 mm shift -X must be blocked | 2.4852 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | Control cover location: 1 mm shift toward the player must be blocked | 43.2123 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | Control cover location: 1 mm shift rearward must be blocked | 51.3627 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | Control cover seat: 0.5 mm further down must be blocked | 335.1675 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | CV block can be removed while the control cover is installed (must be blocked: cover first) | 498.7801 | must violate: <= 0.02 | mm3 | Removal order: control cover, then CV block or Seed lid. |
| PASS | motion | Shell closes vertically over populated PCB, raised Seed and rear panel (30 mm approach) | 0.0 | <= 0.02 | mm3 |  |
| PASS | motion | Tray closes vertically from below over PCB, posts and supports (20 mm approach) | 0.0 | <= 0.02 | mm3 | Moving: tray with both nylon supports. Fixed: PCB, parts, shell and the four metal posts with their nuts (bottom screws not yet fitted). |
| PASS | motion | Rear panel: axial installation over the four jack noses, 12 mm rearward travel, shell absent | 0.0 | <= 0.02 | mm3 | Includes four jack noses as 9.5 mm cylinders (V4 audio_ferrule_diameter, NOMINAL); nuts and washers are fitted afterwards |
| INFO | deviation | Rear panel: free play toward and away from the player before the shell takes load (review M3-F) | 0.25 |  | mm | Within this play the panel is held only by the four jack noses and their solder joints. Vertical location is by the jacks; the shell stops upward motion only. |
| PASS | negative-control | Rear panel capture: 0.6-0.8 mm shift rearward (plug extraction) must be blocked by the shell | 108.1349 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | Rear panel capture: 0.6-0.8 mm shift toward the player (plug insertion) must be blocked by the shell | 107.1294 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | Rear panel capture: 0.6-0.8 mm shift +X must be blocked by the shell | 23.5901 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | Rear panel capture: 0.6-0.8 mm shift -X must be blocked by the shell | 23.5903 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | Rear panel capture: 0.6-0.8 mm shift up must be blocked by the shell | 96.9782 | must violate: <= 0.02 | mm3 |  |

### access

| status | kind | check | value | requirement | unit | note |
|---|---|---|---|---|---|---|
| PASS | clearance | Plug envelope audio: clearance to tray + shell | 0.9992 | >= 0.8 | mm | reference plug 16 x 30 in the 18 mm port |
| PASS | clearance | Plug envelope usb_j7: clearance to tray + shell | 0.93 | >= 0.5 | mm | representative overmould 12 x 6.5; opening unchanged from V4 |
| PASS | clearance | Plug envelope usb_seed: clearance to tray + shell | 0.2675 | >= 0.2 | mm | representative overmould 12 x 6.5 at the nominal Seed height; lower edge 6.8 unchanged as specified |
| PASS | clearance | Plug envelope headphone: clearance to tray + shell | 0.5 | >= 0.4 | mm | 10 mm plug barrel, opening unchanged |
| PASS | clearance | Plug envelope midi: clearance to tray + shell | 1.0 | >= 0.8 | mm | 21 mm DIN plug in the 23 mm shared opening |
| PASS | clearance | Six straight patch plugs at once, CV block removed: clearance to shell | 1.85 | >= 1.0 | mm | 9.5 mm barrel assumed |
| PASS | clearance | Six patch plugs to assumed knobs | 12.9456 | >= 5.0 | mm |  |
| PASS | clearance | Audio plugs (16 mm reference) to the CV block | 3.7319 | >= 3.0 | mm |  |
| PASS | motion | microSD card: 15 mm straight withdrawal through the left wall | 0.0 | <= 0.02 | mm3 |  |
| PASS | datum | microSD opening lower edge moved down by exactly 2.0 mm from V4 | 2.0 | == 2.0 | mm |  |
| PASS | datum | microSD opening upper edge unchanged from V4 | 6.5 | == 6.5 | mm |  |
| PASS | clearance | microSD opening outer width versus assumed 14 mm fingertip | 6.5 | >= 3.0 | mm | ASSUMED fingertip |
| PASS | landmark | microSD opening free from the outer wall face to the card edge | 0.0 | <= 0.02 | mm3 |  |
| INFO | deviation | microSD: rigid 14 mm fingertip pushed straight in along X at Y 94, Z 2.0 (X -8..0) clips the opening by | 117.2354 |  | mm3 | Review M6-F. The 17.3 mm throat and the 9.0 mm height do not admit a rigid 14 mm cylinder; nail and soft fingertip access NOT_MEASURED (deviation D4). |
| INFO | deviation | Seed USB: smallest sampled Seed lift at which the assumed plug hits the upper edge of the opening (0, 1.5, 3, 3.5, 4 mm) | 3.5 |  | mm | Review M6-F. See tables.seed_usb_plug_versus_seed_lift |
| PASS | landmark | Seed USB opening: 18.0 wide, Z 6.8..17.0, free through the wall | 0.0 | <= 0.02 | mm3 |  |
| PASS | landmark | J7 opening unchanged: 16.0 wide, Z -2.5..6.0, free through the wall | 0.0 | <= 0.02 | mm3 |  |
| PASS | landmark | J7 opening not enlarged (wall solid 0.3 mm outside each edge) | True | true True |  |  |
| PASS | landmark | J7 guide: pad volume inside the guide zone (below the carrier block) | 125.5979 | >= 60.0 | mm3 | top pad, two rear stops, two side stops |
| PASS | landmark | J7 guide: V5 pads identical to the V4.2 carrier pads in the guide zone (symmetric difference) | 0.0 | <= 0.5 | mm3 | compared on the archived V4.2 carrier STL below Z 6.55 |
| PASS | clearance | J7 guide: distance from the pads to the nominal connector shell and its tab keep-out (non-loading) | 0.5 | >= 0.48 | mm | connector position NOMINAL; real seating and shim need NOT_MEASURED |

### ergonomics

| status | kind | check | value | requirement | unit | note |
|---|---|---|---|---|---|---|
| INFO | ergonomics | Pot 1: fingertip arc from Z 22 (degrees) versus the worst other pot (reported, not a requirement) | 30 |  | deg | worst other pot: 52 deg; rigid 14 mm cylinder 0.5 mm off an assumed 14 mm knob; see tables.knob_finger_access |
| PASS | motion | Pot 1: assumed knob can be pushed on and pulled off vertically (14 mm column above the deck, lid fitted) | 0.0 | <= 0.02 | mm3 |  |
| INFO | ergonomics | Pot 1: largest knob diameter that still clears the niche cylinder by 0.3 mm | 16.2 |  | mm |  |
| PASS | clearance | Pot 8: assumed knob, upper part from Z 20, to the MIDI band wall | 4.3235 | >= 4.0 | mm |  |
| PASS | clearance | All pots: assumed knob rear edge to the rear band front face | 8.0 | >= 5.0 | mm | owner estimate of the remaining finger space in the concept: about 5 mm |
| PASS | landmark | CV block: thumb zone in front of its front face is free of shell (12 mm deep, full block width) | 0.0 | <= 0.02 | mm3 |  |
| PASS | landmark | CV block: finger zone behind its rear face is free of shell and audio plugs | 0.0 | <= 0.02 | mm3 |  |
| PASS | clearance | Pot 1: V5 free radius exceeds V4.2 by at least 2 mm at every height of the old Seed hood (Z <= 19) | 0 | == 0 | heights |  |
| PASS | clearance | Pot 1: radial room between an assumed 14 mm knob and the niche at Z 22 | 8.0 | >= 8.0 | mm | knob ASSUMED_NOT_MEASURED |
| PASS | contact | V5: the same knob section is free | 0.0 | <= 0.02 | mm3 |  |

### vents

| status | kind | check | value | requirement | unit | note |
|---|---|---|---|---|---|---|
| PASS | landmark | Seed lid exhaust slots open through the lid | 11 | == 11 | count |  |
| PASS | landmark | Exhaust slots covered by the control cover | 0 | == 0 | count |  |
| PASS | landmark | Six intake slots open through the left wall | 6 | == 6 | count |  |

### negative-control

| status | kind | check | value | requirement | unit | note |
|---|---|---|---|---|---|---|
| PASS | landmark | V4.2 archive loads in the same frame (8 pot and 2 toggle apertures open, mirrored toggle position solid) | True | true True |  |  |
| PASS | negative-control | Old V4.2 carrier: an assumed 14 mm knob on pot 1 between Z 14 and 19 is free of the Seed hood (must fail) | 4.4197 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | Old V4.2 carrier: Seed envelope raised 3.5 mm (owner estimate of missing height) is free (must fail) | 134.4459 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | Old V4.2 body: the V5 Seed USB opening is free (must fail: old opening 16 x 7.2) | 154.56 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | Old V4.2 body: microSD opening free down to Z -2.5 (must fail: old lower edge -0.5) | 66.504 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | Old V4.2 carrier has no top-screw holes at the four auxiliary dome axes (must fail) | False | must violate: true True |  |  |
| PASS | negative-control | J7 guide: nominal connector shell pushed 0.6 mm further into the case is free of the rear stops (must fail) | 0.944 | must violate: <= 0.02 | mm3 |  |
| PASS | negative-control | J7 guide: nominal connector shell lifted 0.6 mm is free of the top pad (must fail) | 1.5 | must violate: <= 0.02 | mm3 |  |
