# Daisy's Lab Desktop V5 · flat screw-fastened shell

The raised sides, full horizontal roof and audio jack shoulders are one
upper shell. The orange grille slides in from the Seed USB side and meets
the roof on the same plane. This is the closed MIDI layout. MIDI, audio,
headphones, USB and microSD remain accessible. Controls and CV/Gate jacks
are reached during disassembly.

![Screw-fastened shell and side-loading grille](preview.png)

| File | Print setup |
|---|---|
| [Upper shell X2D project](daisys-lab-flat-upper-X2D.3mf) | Roof face down, black body, orange flower and wordmark |
| [Slide-in grille STL](daisys-lab-flat-upper-grille.stl) | Flat face down, orange |
| [Lower shell for 8+6 nylon supports](../rear-center-nylon-8-plus-6/README.md) | Five bottom screws |
| [Lower shell for 5+6 nylon supports](../rear-center/README.md) | Five bottom screws |

Use the four V5 corner post assemblies and the existing rear-center M3×6
joint. Insert the five captive nuts while the shell is upside down. Install
the populated PCB from below with the audio nuts and washers removed. The
jack noses slide into the open-bottom slots of the integrated audio
shoulders. Fit the original audio washers and locknuts from the outside
after the PCB is seated. Fit the tray and five bottom screws.

Slide the orange grille in from the left until it reaches the stop. The
double dovetail has 0.25 mm nominal play on each side and retains the grille
vertically. The 11 slots total 342.6 mm² nominal free area. Sliding force and
cooling are **NOT MEASURED**.

## Digital verification

The exported shells and grille were checked for vertical shell assembly,
the five fastening stacks, the full grille slide and rear access for a
modeled Ø17 mm audio nut tool. The fit model leaves 1.0 mm between the roof
underside and the assumed high knobs. [Mesh checks](validation.json)

Bambu Studio 02.09.02.65 sliced both parts on the X2D with PLA Basic,
0.4 mm nozzles, 0.20 mm Standard, Arachne and Textured PEI. The upper
project uses interior tree supports and blockers at the five nut pockets.
One removable branch starts in the open grille channel with clearance to
the guides. The grille itself slices with support off. Both runs completed
without warnings. [Slicer results](slicer-check.json)

The [magnetic-deck variant](../magnetic-deck/README.md) uses its own frame
and base to allow only the deck to lift off during use.

```powershell
python hardware/desktop-case/v5/build_flat_upper.py
python hardware/desktop-case/v5/slice_flat_upper.py
```
