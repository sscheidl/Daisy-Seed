# Daisy Desktop V5 — slicer check

Bambu Studio 02.09.02.65 CLI · machine `Bambu Lab X2D 0.4 nozzle` · process `0.20mm Standard @BBL X2D` · filament profile `Bambu PLA Basic @BBL X2D 0.4 nozzle` · area reached by both nozzles X 20.5..256.0, Y 0.0..256.0 mm · generated 2026-12-14T01:42:44Z by `slicer_check_v5.py`

**Digital result only.** Bambu Studio CLI slicing of the actual V5 STLs and G-code inspection. No part was printed; no G-code is stored or released as a print job. Slicing assumption for a dimensional trial only. Final polymer and profile are an owner decision.

Process overrides: `curr_bed_type=Textured PEI Plate`, `enable_support=1`, `support_type=tree(auto)`. Each part is sliced alone in the print pose of `manifest.json`, with both wall generators. Profile values: layer_height 0.2, wall_loops 2, top_shell_layers 5, bottom_shell_layers 3, sparse_infill_density 15%, sparse_infill_pattern grid, line_width 0.42, support_threshold_angle 30, brim_type None.

Extra runs: tray arachne `no-support` with `enable_support=0`.

| part | pose | walls | variant | time h | filament g | layers | height mm | bed margin mm | support mm | Bridge feature mm | overhang wall mm | extrusion < 0.30 mm wide (mm) | narrowest | warning |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tray | as-installed | classic | default | 1.82 | 87.03 | 83 | 16.6 | 16.5 | 2246.4 | 57013.5 | 161.7 | 300.7 | 0.0894568 (Gap infill, Z 3.0) | - |
| tray | as-installed | arachne | default | 1.88 | 86.49 | 83 | 16.6 | 16.5 | 2246.4 | 56915.4 | 161.3 | 65.4 | 0.0894568 (Gap infill, Z 3.0) | - |
| tray | as-installed | arachne | no-support | 1.86 | 86.27 | 83 | 16.6 | 16.5 | 0 | 56915.4 | 161.3 | 65.4 | 0.0894568 (Gap infill, Z 3.0) | - |
| carrier | as-installed | classic | default | 6.75 | 134.16 | 127 | 25.4 | 16.5 | 495414.8 | 100443.3 | 5403.4 | 1025.0 | 0.10141 (Gap infill, Z 10.0) | - |
| carrier | as-installed | arachne | default | 6.73 | 133.88 | 127 | 25.4 | 16.5 | 496166.9 | 100895.8 | 5354.0 | 61.3 | 0.104023 (Gap infill, Z 1.6) | - |
| seed-slide-cover | top-down | classic | default | 0.14 | 2.56 | 53 | 10.6 | 88.1 | 0 | 944.0 | 0 | 302.8 | 0.219501 (Gap infill, Z 0.2) | - |
| seed-slide-cover | top-down | arachne | default | 0.14 | 2.55 | 53 | 10.6 | 88.1 | 0 | 995.4 | 0 | 1.9 | 0.349536 (Gap infill, Z 1.6) | - |
| cv-cover-block | top-down | classic | default | 0.30 | 12.51 | 82 | 16.4 | 91.2 | 0 | 5577.3 | 0 | 180.5 | 0.15516 (Gap infill, Z 3.8) | - |
| cv-cover-block | top-down | arachne | default | 0.32 | 12.5 | 82 | 16.4 | 91.2 | 0 | 5578.8 | 0 | 1.8 | 0.38292 (Floating vertical shell, Z 1.4) | - |
| control-cover-block | as-installed | classic | default | 4.09 | 82.6 | 114 | 22.8 | 16.5 | 390797.9 | 66864.0 | 1257.5 | 21028.4 | 0.109401 (Gap infill, Z 22.8) | - |
| control-cover-block | as-installed | arachne | default | 4.08 | 82.53 | 114 | 22.8 | 16.5 | 390797.9 | 66928.6 | 1255.0 | 75.7 | 0.0907628 (Gap infill, Z 22.2) | - |
| audio-rear-panel | rear-face-down | classic | default | 0.19 | 6.05 | 10 | 2.0 | 28.8 | 0 | 4972.8 | 0 | 101.0 | 0.110007 (Gap infill, Z 2.0) | - |
| audio-rear-panel | rear-face-down | arachne | default | 0.19 | 6.06 | 10 | 2.0 | 28.8 | 0 | 4978.0 | 0 | 14.0 | 0.154169 (Gap infill, Z 2.0) | - |
| coupon-fastening-upper | as-installed | classic | default | 0.10 | 1.64 | 50 | 10.0 | 108.5 | 0 | 648.7 | 45.9 | 31.7 | 0.142131 (Gap infill, Z 1.6) | Unsupported overhangs were detected. Model "part.stl" has 1 overhang region(s) that could not get support. Try adjusting the support settings or re-orienting the object. |
| coupon-fastening-upper | as-installed | arachne | default | 0.10 | 1.61 | 50 | 10.0 | 108.5 | 0 | 664.2 | 45.2 | 8.3 | 0.105968 (Gap infill, Z 9.0) | Unsupported overhangs were detected. Model "part.stl" has 1 overhang region(s) that could not get support. Try adjusting the support settings or re-orienting the object. |
| coupon-fastening-lower | as-installed | classic | default | 0.14 | 2.6 | 83 | 16.6 | 108.4 | 379.4 | 1019.1 | 27.0 | 15.7 | 0.163221 (Gap infill, Z 12.6) | - |
| coupon-fastening-lower | as-installed | arachne | default | 0.15 | 2.55 | 83 | 16.6 | 108.5 | 379.4 | 1022.1 | 26.9 | 10.6 | 0.105254 (Gap infill, Z 14.4) | - |

The warning on `coupon-fastening-upper` concerns the 0.4 mm relief between the corner block and the PCB around the contact pad: in the coupon the slicer places no tree support under it, in the full carrier it places a few millimetres. In both cases that surface is printed as a bridge two layers above the bed. Its sag is NOT_MEASURED.

## Support inside the captive-nut pockets

Review finding B1: proto1 received tree support in all four nut pockets and entry slots. This table sums the support extrusion whose path midpoint lies inside a nut well, its entry slot (up to the gable flat) or the screw hole below it, per mount axis. The G-code is registered to the STL by the bounding-box centres; the regions are grown by 0.3 mm except at the open slot mouth, which borders the intentionally supported deck underside. The script fails if the total is not zero.

| part | walls | variant | axis | support in pocket and slot (mm) | support in screw hole (mm) | print Z of that support |
|---|---|---|---|---|---|---|
| carrier | classic | default | H1 | 0.0 | 0.0 | - |
| carrier | classic | default | H2 | 0.0 | 0.0 | - |
| carrier | classic | default | H3 | 0.0 | 0.0 | - |
| carrier | classic | default | H4 | 0.0 | 0.0 | - |
| carrier | arachne | default | H1 | 0.0 | 0.0 | - |
| carrier | arachne | default | H2 | 0.0 | 0.0 | - |
| carrier | arachne | default | H3 | 0.0 | 0.0 | - |
| carrier | arachne | default | H4 | 0.0 | 0.0 | - |
| coupon-fastening-upper | classic | default | H3 | 0.0 | 0.0 | - |
| coupon-fastening-upper | arachne | default | H3 | 0.0 | 0.0 | - |

Total: **0.0 mm**. Digital slicer result for this profile only; surface quality of the 45 degree gable and the cleanliness of the printed pocket are NOT_MEASURED and are what the fastening coupon is for.

Lengths are summed G-code extrusion path lengths per feature type; the slicer labels solid layers over sparse infill as Bridge as well, so that column is not only free-air bridging. Time and filament are the slicer estimates including supports. Support length 0 means the slicer generated no support for that part in that pose. The bed margin is the smallest distance of model extrusion to the edge of the area both nozzles reach, as placed by the slicer; skirt, brim and purge structures are not included.

![One sliced layer per part](images/v5-slicer-layers.png)
