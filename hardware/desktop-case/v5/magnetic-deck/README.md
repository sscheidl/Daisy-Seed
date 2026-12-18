# Daisy's Lab Desktop V5 · magnetic deck

The base holds the PCB on four M3 posts. Three independent bottom screws join
the base to the fixed frame. The flat deck lifts off vertically and carries
the orange Daisy artwork and side-loading orange grille. The 1 mm deep orange
Daisy's Lab wordmark sits flush in the fixed frame.

![Magnetic deck with the supplied Daisy logo aligned to the grille](daisy-logo-preview.png)

The [alternate flower-only deck preview](preview.png) shows the deck lifted and the
grille partially withdrawn.

## Print files

[Download the five checked print files as a ZIP](Daisys-Lab-V5-Magnetic-Print-Files.zip).

| Part | Setup |
|---|---|
| [Base STL](daisys-lab-magnetic-base-8-plus-6.stl) | Floor down, 8+6 nylon middle supports |
| [Fixed frame X2D project](daisys-lab-magnetic-frame-X2D.3mf) | Base mating side down, black and orange |
| [Magnetic deck with Daisy logo X2D project](daisys-lab-magnetic-deck-logo-X2D.3mf) | Exterior face down, black and orange |
| [Flower-only deck X2D project](daisys-lab-magnetic-deck-X2D.3mf) | Exterior face down, black and orange |
| [Slide-in grille STL](../flat-upper/daisys-lab-flat-upper-grille.stl) | Flat exterior face down, orange |
| [Optional magnet coupon X2D project](magnet-coupon/daisys-lab-magnetic-coupon-X2D.3mf) | Both pockets opening upward |

## Daisy logo on the deck

The outline follows the supplied artwork, including its eight petals and the
Daisy wordmark. The orange inlay is 128.0 × 53.6 mm and 0.60 mm deep. Its
centreline aligns with the grille and the nearest edge is 9.7 mm from the
grille opening. Use the same orange filament for the inlay and separate grille.

The assembled black and orange volumes reproduce the deck geometry within
mesh tolerance. The X2D slice placed orange toolpaths on all 15 logo components
in the first layer at 0.20 mm, with supports off and no warnings. The estimated time is
1 h 23 min and estimated usage is 56.53 g. [Geometry and slicer results](daisy-logo-check.json)

```powershell
python hardware/desktop-case/v5/build_daisy_logo_deck.py
```

## Inserts and assembly

- **4 × Ø8 × 2 mm axial neodymium discs, N45.** Glue one into each
  Ø8.6 × 2.40 mm recess in the fixed frame. The reference part is specified
  with ±0.1 mm dimensional tolerance. [supermagnete S-08-02-N data sheet](https://www.supermagnete.de/data_sheet_S-08-02-N.pdf)
- **4 × Ø10 × 2 mm self-adhesive steel targets.** Seat them in the Ø10.6 ×
  2.20 mm pockets on the deck underside. The steel targets work with either
  magnet polarity. [supermagnete PAS-10 data sheet](https://www.supermagnete.de/data_sheet_PAS-10.pdf)
- Fasten the four metal 8+6 posts into the base with the four lower M3×6
  screws. Set the PCB over the studs and fit four metal M3 nuts on the PCB
  pads. The nominal studs extend 4.4 mm above the PCB. Each lower screw
  enters its metal post by 4.0 mm nominally. Check that the actual blind
  bore clears the screw tip with the head seated. Stock 8+6 nylon middle
  supports require feet at least 2.0 mm high under load. The
  [8+6 nylon tray instructions](../rear-center-nylon-8-plus-6/README.md)
  also show the shortened-stud option.
- Install three M3 nuts in the frame wells, then lower the frame over the
  populated base with the audio washers and locknuts removed. Fit three
  M3×6 screws without washers from below and then the original audio washers and locknuts
  through the rear port mouths. The PCB stays attached to the base when the
  frame or deck is removed. M3×6 gives 0.40 mm nominal protrusion past each
  nut. In CAD, a full-diameter M3×8 shaft overlaps the pocket roof by
  approximately 0.044 mm³ at each station with 0.15 mm lateral offset.
- Slide the grille in from the left and lower the deck onto its four locator
  tabs. Use the small recess at the front seam to lift the deck.

Four plastic pads set the closure height, leaving 0.40 mm at the perimeter.
Set each fitted metal face 0.20 mm below its surrounding pad for a
metal-to-metal gap of 0.40 mm. With nominal inserts this takes a 0.20 mm
adhesive layer under each magnet. The assembled height of the steel target
includes its own factory adhesive. Actual insert depth, grip, bond durability
and thermal performance are **NOT MEASURED**.

The [two-piece magnet coupon](magnet-coupon/README.md) reproduces the pocket
dimensions and nominal gap for a fit and pull test on one magnet and target.

## Digital verification

After the independent design review, the reimported print parts passed the
vertical frame and deck paths, grille insertion and stops, three frame
fastener stacks and independent PCB mounting. The assembly clears the SD card,
the Ø17 mm audio tool envelope and the modeled plugs. The modeled knob
clearance with the frame seated is 0.80 mm. The steel and magnet models also
clear their pockets at maximum diameter.
[Mesh and hardware checks](validation.json)

Bambu Studio 02.09.02.65 sliced the base, frame and deck with the X2D 0.4 mm
nozzle, 0.20 mm Standard, Arachne and PLA Basic. The base, deck and shared
grille use supports off. Tree supports on the frame stay clear of all three
nut pockets, entry slots and screw bores. Toolpaths on the packaged logo
deck and frame confirm the 2.20 mm and 2.40 mm recesses at all four positions.
Estimated times are 1 h 59 min for the base, 2 h 14 min for the frame,
1 h 23 min for the logo deck and 7 min for the grille.
[Slicer results](slicer-check.json)

```powershell
python hardware/desktop-case/v5/build_magnetic_deck.py
python hardware/desktop-case/v5/slice_magnetic_deck.py
```
