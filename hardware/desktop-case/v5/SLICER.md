# Daisy Desktop V5 — slicer check

Bambu Studio 02.09.02.65 CLI · machine `Bambu Lab X2D 0.4 nozzle` · process `0.20mm Standard @BBL X2D` · filament profile `Bambu PLA Basic @BBL X2D 0.4 nozzle` · area reached by both nozzles X 20.5..256.0, Y 0.0..256.0 mm · generated 2026-12-13T23:34:16Z by `slicer_check_v5.py`

**Digital result only.** Bambu Studio CLI slicing of the actual V5 STLs and G-code inspection. No part was printed; no G-code is stored or released as a print job. Slicing assumption for a dimensional trial only. Final polymer and profile are an owner decision.

Process overrides: `curr_bed_type=Textured PEI Plate`, `enable_support=1`, `support_type=tree(auto)`. Each part is sliced alone in the print pose of `manifest.json`, with both wall generators. Profile values: layer_height 0.2, wall_loops 2, top_shell_layers 5, bottom_shell_layers 3, sparse_infill_density 15%, sparse_infill_pattern grid, line_width 0.42, support_threshold_angle 30, brim_type None.

Extra runs: tray arachne `no-support` with `enable_support=0`.

| part | pose | walls | variant | time h | filament g | layers | height mm | bed margin mm | support mm | Bridge feature mm | overhang wall mm | extrusion < 0.30 mm wide (mm) | narrowest | warning |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| tray | as-installed | classic | default | 1.82 | 87.08 | 83 | 16.6 | 16.5 | 2246.4 | 57017.5 | 161.7 | 300.7 | 0.0894568 (Gap infill, Z 3.0) | - |
| tray | as-installed | arachne | default | 1.88 | 86.53 | 83 | 16.6 | 16.5 | 2246.4 | 56915.4 | 161.3 | 65.4 | 0.0894568 (Gap infill, Z 3.0) | - |
| tray | as-installed | arachne | no-support | 1.86 | 86.31 | 83 | 16.6 | 16.5 | 0 | 56915.4 | 161.3 | 65.4 | 0.0894568 (Gap infill, Z 3.0) | - |
| carrier | as-installed | classic | default | 6.77 | 134.4 | 127 | 25.4 | 16.5 | 499206.7 | 100784.7 | 5546.4 | 1006.7 | 0.10141 (Gap infill, Z 10.0) | - |
| carrier | as-installed | arachne | default | 6.75 | 134.07 | 127 | 25.4 | 16.5 | 499207.3 | 101166.0 | 5498.2 | 61.8 | 0.104009 (Gap infill, Z 1.6) | - |
| seed-slide-cover | top-down | classic | default | 0.14 | 2.56 | 53 | 10.6 | 88.1 | 0 | 944.0 | 0 | 302.8 | 0.219501 (Gap infill, Z 0.2) | - |
| seed-slide-cover | top-down | arachne | default | 0.14 | 2.55 | 53 | 10.6 | 88.1 | 0 | 995.4 | 0 | 1.9 | 0.349536 (Gap infill, Z 1.6) | - |
| cv-cover-block | top-down | classic | default | 0.30 | 12.51 | 82 | 16.4 | 91.2 | 0 | 5577.3 | 0 | 180.5 | 0.15516 (Gap infill, Z 3.8) | - |
| cv-cover-block | top-down | arachne | default | 0.32 | 12.5 | 82 | 16.4 | 91.2 | 0 | 5578.8 | 0 | 1.8 | 0.38292 (Floating vertical shell, Z 1.4) | - |
| control-cover-block | as-installed | classic | default | 4.09 | 82.6 | 114 | 22.8 | 16.5 | 390797.9 | 66864.0 | 1257.5 | 21028.4 | 0.109401 (Gap infill, Z 22.8) | - |
| control-cover-block | as-installed | arachne | default | 4.08 | 82.53 | 114 | 22.8 | 16.5 | 390797.9 | 66928.6 | 1255.0 | 75.7 | 0.0907628 (Gap infill, Z 22.2) | - |
| audio-rear-panel | rear-face-down | classic | default | 0.19 | 6.05 | 10 | 2.0 | 28.8 | 0 | 4972.8 | 0 | 101.0 | 0.110007 (Gap infill, Z 2.0) | - |
| audio-rear-panel | rear-face-down | arachne | default | 0.19 | 6.06 | 10 | 2.0 | 28.8 | 0 | 4978.0 | 0 | 14.0 | 0.154169 (Gap infill, Z 2.0) | - |

Lengths are summed G-code extrusion path lengths per feature type; the slicer labels solid layers over sparse infill as Bridge as well, so that column is not only free-air bridging. Time and filament are the slicer estimates including supports. Support length 0 means the slicer generated no support for that part in that pose. The bed margin is the smallest distance of model extrusion to the edge of the area both nozzles reach, as placed by the slicer; skirt, brim and purge structures are not included.

![One sliced layer per part](images/v5-slicer-layers.png)
