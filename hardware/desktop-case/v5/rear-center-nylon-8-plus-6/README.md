# Daisy's Lab Desktop V5 · rear-center tray for 8+6 nylon supports

Use the [8+6 tray STL](tray-rear-center-nylon-8-plus-6.stl) with the
[rear-center upper shell STL](../rear-center/carrier-rear-center.stl).
The two middle support shoulders are 3.0 mm lower than in the 5+6 tray.
The flat female ends still stop 0.2 mm below the nominal PCB underside.
The tray keeps the fifth screw joint, all four corner seats and compatibility
with the combined cover.

## Fit the 8+6 supports

Install the supports with the male studs down and the two assumed 2.4 mm
high M3 nylon nuts in the underside hex pockets. The printed web between
the post shoulder and nut is 1.8 mm. Both assembly options engage the full
nut height at nominal dimensions.

| Stud length | Tip relative to the exterior bottom | Setup |
|---|---:|---|
| Stock 6.0 mm | 1.2 mm below | Fit feet at the four corners that keep the base at least 2.0 mm above the table under load. This leaves 0.8 mm of nominal clearance below the tips. |
| Shortened to 4.4 mm | 0.4 mm recessed | For a flat underside, shorten the male studs only. Keep the 8 mm bodies and their flat PCB-facing ends intact. Check that the nuts run freely after dressing the cut tips. |

Use the [rear-center assembly instructions](../rear-center/README.md) for
the fifth screw. With the supports on their shoulders and the corner screws
seated, verify the gap under the PCB and the seam before tightening the center
screw. Actual standoff and nut dimensions, loaded foot height, the solder
height at the two support contacts and enclosure fit are **NOT MEASURED**.

## Digital verification

The exported tray is one watertight body. Outside the two support regions
its geometry matches the rear-center tray. The support models clear the
nominal populated PCB throughout the straight tray installation. In the
seated position they have at least 1.79 mm to the modeled SMD envelopes.
[Dimensions, assembly check and STL hashes](manifest.json)

Bambu Studio 02.09.02.65 sliced the actual tray flat-side-down for the X2D
with a 0.4 mm nozzle, 0.20 mm Standard, PLA Basic and Arachne. Supports were
disabled and the slicer reported no warnings. Estimate 1 h 53 min and
86.30 g. [Slicer report](slicer-check.json)

```powershell
python hardware/desktop-case/v5/build_nylon_8_plus_6.py
python hardware/desktop-case/v5/slice_rear_center.py rear-center-nylon-8-plus-6
```
