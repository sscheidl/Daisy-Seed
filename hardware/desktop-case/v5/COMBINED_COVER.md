# Daisy's Lab combined V5 cover

The one-piece optional cover replaces the separate control and CV/Gate covers.
Align the rear CV/Gate section and the front locators at the same time and
lower the cover straight down. Lift straight up for removal and CV/Gate access.
The installed CV guide slots and front locator channels retain the original
V5 geometry. The tight fit of the original CV cover was observed by the owner.
The holding force of the combined cover is **NOT MEASURED**.

The original CV walls extend to the common roof at PCB-relative Z31.4 mm. The
flower is a 0.6 mm deep colour inlay flush with that same surface. The centered
front wordmark is 58.4 × 10.0 mm and engraved 0.45 mm into the black skirt.

## Orange wordmark variant

The [separate X2D project](print/daisys-lab-combined-cover-orange-wordmark.3mf)
uses the same 58.4 × 10.0 mm Daisy's Lab lettering as a **1.00 mm deep orange
inlay**. The orange surface is flush with the front face and has at least
0.70 mm of continuous black backing. The flower retains its 0.60 mm inlay.
Black is assigned to filament 1, and both orange inlays to filament 2.

The exported model passed the vertical fit check. Bambu Studio 02.09.02.65
sliced the stored X2D project at 0.20 mm with a 0.4 mm nozzle, PLA Basic,
Arachne, Textured PEI and supports disabled. The slice has orange outer-wall
paths on all 11 wordmark components, including the dot and apostrophe.
The estimated time is 1 h 53 min and estimated usage is 64.01 g including
the prime tower. The tower reaches 19.2 mm. Surface finish and physical fit
are **NOT MEASURED**. [Geometry and slicer results](combined-cover-orange-wordmark-check.json)

```powershell
python hardware/desktop-case/v5/build_combined_cover_orange_wordmark.py --slice
```

## Files and verification

- `print/daisys-lab-combined-cover.3mf` contains both colour volumes in the same
  203 × 128.6 × 22.4 mm face-down print pose.
- `print/daisys-lab-combined-cover.stl` is the continuous single-material model.
- The fit check uses a continuous vertical insertion and removal test against
  the exported V5 carrier, Seed lid and audio panel, with nominal jacks, plugs
  (audio), knobs and other control envelopes. Maximum computed interference is
  0.000034 mm³ at the carrier, below the existing 0.02 mm³ numerical contact
  tolerance. The Eurorack patch plugs are removed while the cover is installed.
- Bambu Studio 02.09.02.65 sliced the two-colour X2D project at 0.20 mm with a
  0.4 mm nozzle and supports disabled. The prime tower finishes at 0.8 mm.
  The estimated time was 1 h 32 min and estimated usage 59.5 g.

```powershell
python hardware/desktop-case/v5/build_combined_cover.py hardware/desktop-case/v5/print
python hardware/desktop-case/v5/check_combined_cover.py hardware/desktop-case/v5/print/daisys-lab-combined-cover.stl
```
