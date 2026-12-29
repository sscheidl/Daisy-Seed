# Daisy’s Lab desktop enclosure

The **V6.2 magnetic monoblock with audio relief** is the final enclosure design for the Electro-Smith Seed3 Desktop Development Kit. It consists of a PCB base and a removable cover. The files passed CAD and slicer checks. Printed fit, warp, adhesion and magnetic pull force are **NOT MEASURED**.

## Download both print projects

| Part | Bambu Studio project | Slice estimate |
| --- | --- | ---: |
| Base with four magnet pockets | [Download base 3MF](v6.2/print/Daisys-Lab-V6.2-Magnetic-Base-X2D.3mf?raw=true) | 2 h 49 min |
| Monoblock with four steel-target pockets and audio relief | [Download monoblock 3MF](v6.2/print/Daisys-Lab-V6.2-AudioRelief-Monoblock-X2D.3mf?raw=true) | 4 h 12 min |

Open each 3MF as a project in Bambu Studio. Both use the **Bambu Lab X2D, 0.4 mm nozzle, 0.20 mm layers and PLA**. Assign anthracite and orange to the monoblock. The projects include support blockers for the pockets. Use the two parts as a matched pair.

## Assembly

- Fasten the kit PCB to the base on the four M3 male/female metal standoffs (8 mm body plus 6 mm stud), with M3×6 screws from below and M3 nuts above the PCB. The two middle supports use M3 nylon 8+6 standoffs and nylon nuts. Use feet that remain at least 2 mm tall under load if the nylon studs are full length.
- Glue four **Ø8 × 2 mm** disc magnets into the base and fit four **Ø10 × 2 mm** adhesive-backed steel targets into the monoblock. The model assumes a 0.20 mm magnet bond line and that the steel targets measure 2 mm including adhesive. Both metal faces sit nominally 0.20 mm below their plastic landings.
- The 10 mm guide seats the cover. The magnets hold it closed. Leave the audio jack nuts untightened so the cover can lift. Unplug external cables before lifting the cover straight up. The CV controls and jacks are under the cover.

## Inspect the assembly

The [base STL](v6.2/blender/Daisys-Lab-V6.2-Magnetic-Base-Assembled.stl?raw=true) and [monoblock STL](v6.2/blender/Daisys-Lab-V6.2-AudioRelief-Monoblock-Assembled.stl?raw=true) share an assembled coordinate system in millimeters, with the base bottom at Z=0. Import them into Blender at the same scale without centering each part separately. Use the 3MF projects above for the saved print orientation, colors and support settings.

The [validation report](v6.2/geometry-check.json) gives export SHA-256 hashes, hardware clearances, the audio-jack lift checks and the pocket toolpath results. Both plates sliced without warnings, with no support extrusion in the eight pockets.

## Optional modular kit

[Download the V5 modular magnetic-deck kit (ZIP)](modular-kit/Daisys-Lab-V5-Magnetic-Print-Files.zip?raw=true). This kit uses a separate base, screw-fastened frame, magnetic deck and slide-in grille. The ZIP includes the logo deck and a magnet fit coupon. See the [modular-kit assembly guide](https://github.com/sscheidl/Daisy-Seed/blob/f4bacac8ca5e5d16410758a1c82b54d7b0b1939d/hardware/desktop-case/v5/magnetic-deck/README.md) for the matching hardware and print orientations. Printed fit is **NOT MEASURED**.

## Earlier designs

- [V4.2 Paper on Daisy](https://github.com/sscheidl/Daisy-Seed/blob/31bc40fb4a045779f47d74c3a189929433b1028f/hardware/desktop-case/v4/full-v4.2/V4.2.md) is the older design with paper labels and acrylic layers. [V4.2 and earlier design history](https://github.com/sscheidl/Daisy-Seed/tree/31bc40fb4a045779f47d74c3a189929433b1028f/hardware/desktop-case) includes the drawings, sources and trial files.
- [V5 development sources and variants](https://github.com/sscheidl/Daisy-Seed/tree/f4bacac8ca5e5d16410758a1c82b54d7b0b1939d/hardware/desktop-case/v5) record the intermediate design and its fit trials. See the [V5 draft review](https://github.com/sscheidl/Daisy-Seed/pull/139) for the failed prints and open checks.
