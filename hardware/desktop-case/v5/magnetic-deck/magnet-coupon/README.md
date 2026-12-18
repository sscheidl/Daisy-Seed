# Daisy's Lab Desktop V5 · magnet fit and pull test

The [X2D print project](daisys-lab-magnetic-coupon-X2D.3mf) contains two
coupons with the same recess dimensions as the magnetic cover. Both print
with their recesses open upward. The pair occupies 66 × 18 mm and each
coupon is 4.00 mm high.

| Coupon | Recess | Hardware |
|---|---|---|
| Smaller opening | Ø8.60 × 2.40 mm deep | S-08-02-N magnet, Ø8 × 2 mm |
| Larger opening | Ø10.60 × 2.20 mm deep | PAS-10 steel target, Ø10 × 2 mm including its adhesive |

1. Check that both inserts seat flat. Fit the magnet using the same adhesive
   planned for the case. The design allowance for its bond line is 0.20 mm.
   Fit the steel target with its own adhesive.
2. Measure from each surrounding plastic face down to the metal. The nominal
   recesses after fitting are 0.20 mm at both the magnet and the steel.
   Their sum is the actual air gap when the plastic faces meet.
3. Centre the two round bodies face to face, with their tabs crossed at
   90 degrees. For an axial pull test, run a loop through both Ø3.2 mm holes
   in each coupon and pull the loops apart perpendicular to the mating faces.
   Record the peak at release for this one magnet and target pair.

The prescribed nominal gap is 0.40 mm. Hardware dimensions, glue thickness
and measured pull force are **NOT MEASURED**.

Bambu Studio 02.09.02.65 sliced the supplied project for PLA Basic with the
X2D 0.4 mm nozzle, 0.20 mm layers and supports off. The toolpaths place the
magnet floor at Z1.60, the steel floor at Z1.80, and both mating faces at
Z4.00. The resulting recess depths match the frame and deck toolpaths.
Estimated time is 11 min and estimated usage is 2.12 g.
[Model and slicer checks](validation.json)

```powershell
python hardware/desktop-case/v5/build_magnetic_coupon.py
```
