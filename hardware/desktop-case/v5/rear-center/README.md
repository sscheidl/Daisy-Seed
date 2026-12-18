# Daisy's Lab Desktop V5 · rear-center screw

**DIGITALLY VERIFIED. Physical fit, seam closure and print outcome are NOT MEASURED.**

Use the two revised shells together. They are separate from the V5 print files used for the assembled case.

| Print file | Orientation on the bed |
|---|---|
| [Lower shell STL](tray-rear-center.stl) | Flat base down |
| [Upper shell STL](carrier-rear-center.stl) | Rim and four corner flanges down |

Use the existing four corner fasteners, audio rear panel, Seed lid and
[combined cover](../COMBINED_COVER.md) with this pair. The center screw has its own captive
nut and its own shell-to-shell landing. It is mechanically independent of the two nylon supports.

## Fastener and assembly

- Add one **metal M3×6 screw with no washer** and one **metal M3 hex nut**. The design uses
  the V5 stock assumptions of a 5.7 mm diameter × 2.4 mm high head and a 5.5 mm across-flats
  × 2.4 mm high nut. These stock dimensions are **NOT MEASURED**.
- With the upper shell upside down, slide the nut into the slot from the case interior, toward
  the rear wall, before fitting the shell over the board and panel. The nut drops 0.5 mm into
  the hex well. Keep the shell inverted while fitting the internal assembly and tray so the
  nut stays in the well. Check that the nut and screw start freely by hand.
- Bring the tray onto the assembly and use a straight driver shaft up to Ø5.5 mm with at least
  11 mm of slim reach. The screw head is recessed 10.4 mm at the driver end. Seat the existing
  corner screws and snug the center screw until the two printed lands meet.
- The specified 5+6 nylon supports are unavailable in the owner's stock. For a seam-only
  fit check, remove the two middle supports and handle the board without loading it. The
  8+6 supports give 2.8 mm of nominal PCB interference in this 5+6 tray. Use the
  [tray for 8+6 nylon supports](../rear-center-nylon-8-plus-6/README.md) to fit them.

At contact the two printed webs are 1.6 mm each, giving a 3.2 mm under-head stack.
The nominal 6.0 mm screw reaches 2.8 mm into and through the 2.4 mm nut, with 0.4 mm
of tip protrusion. At 2.0 mm short of contact the nominal geometric overlap is 0.8 mm
before accounting for the fastener lead-in chamfers. Actual thread pickup at that opening
is **NOT MEASURED**. The contact is designed for 0.2 mm of local take-up from the nominal
corner stack, or 0.1 mm with the owner's reported 1.5 mm PCB thickness. Plastic deflection
and clamp load at the corner mounts are **NOT MEASURED**.

![Rear-center section through the screw axis, cut from the exported shell meshes](section.png)

## Digital checks

- The axis is at PCB X97.5 mm, Y−4.4 mm. The lower counterbore is Ø6.4 mm to retain
  1.20 mm of exterior rear wall and 0.85 mm on the inside. The upper well has a 1.11 mm
  rear wall, 2.75 mm slot cheeks and 1.25 mm above the gable ridge. The rear tongue has
  a 13.6 mm local interruption.
- Continuous checks on the exported meshes cover the nut entry and drop, screw and driver
  entry, shell assembly, and the combined-cover lift. At contact the two printed faces have
  about 72 mm² of modeled overlap area. The rear-center region clears the nominal PCB by
  0.35 mm, the audio rear panel by 1.47 mm, and the modeled jack bodies and noses by 10.25 mm.
  The panel's 0.25 mm rearward play clears the new joint. Neither nylon support is in the
  fastening stack. Geometry outside the local edit window matches the V5 shells to mesh
  contact tolerance, including the four corner seats.
- See the [mesh results](validation.json) and the [STL hashes and print transforms](manifest.json).

## Slicing

Bambu Studio 02.09.02.65, X2D, 0.4 mm nozzle, 0.20 mm Standard, PLA Basic, Arachne
and Textured PEI. Each shell was centered on its own plate, with a 16.5 mm minimum
margin within the area reachable by both nozzles.

| Shell | Support in the verified slice | Estimate | Filament |
|---|---|---:|---:|
| Lower | Off. The new head seat bridges a recess up to Ø6.4 mm. | 1 h 54 min | 86.68 g |
| Upper | Automatic tree support for the deck and roofs. Measured from G-code, 0 mm of support paths touch the five nut pockets, slots or screw bores. | 6 h 45 min | 134.00 g |

Both STL slices completed without warnings. The upper uses the V5 rim-down
orientation and the earlier full-size upper print had a reported failure.
Bridge sag, support removal, distortion and seam closure of this pair are
**NOT MEASURED**. [Slicer profiles, estimates and G-code inspection results](slicer-check.json)

## Reproduce

From the repository root with the V5 Python dependencies and Bambu Studio installed:

```powershell
python hardware/desktop-case/v5/build_rear_center.py
python hardware/desktop-case/v5/check_rear_center.py
python hardware/desktop-case/v5/slice_rear_center.py
```
