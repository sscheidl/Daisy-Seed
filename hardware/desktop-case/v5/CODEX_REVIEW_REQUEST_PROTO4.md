# Review request for Codex — Daisy Desktop V5 "Monolith" 5.0-proto4

**Task: a second independent engineering review, limited to what changed since your review of
5.0-proto1 and to the question whether the six parts may be printed. Review only. Of the hardware,
only the small fastening coupon was printed and assembled (one corner, one print); the six parts
were not, and everything else is NOT_MEASURED.**

| | |
|---|---|
| Branch | `hardware/desktop-case-v5` |
| Commit under review | `a9770a3` (5.0-proto4; plus the commit that adds this file, which changes no geometry) |
| Your first review | [CODEX_REVIEW.md](CODEX_REVIEW.md), of 5.0-proto1, geometry commit `af6b2ad` |
| History since then | proto2 `933a9a0` (response to your review, print hold), coupon results `ff344ce`…`ab8e3be`, proto3 `8eca80f` (J7 guide restored), proto4 `a9770a3` (J7 guide left out again) |
| Draft pull request | https://github.com/sscheidl/Daisy-Seed/pull/139 — **do not merge** |
| Folder | `hardware/desktop-case/v5/` |
| Requirements | [DAISY_DESKTOP_V5_CLAUDE_HANDOVER.md](DAISY_DESKTOP_V5_CLAUDE_HANDOVER.md) (§11 is the yardstick) |
| Claims to test | [REVIEW_RESPONSE.md](REVIEW_RESPONSE.md), [V5.md](V5.md) §3, §6, §7, §8, [VALIDATION.md](VALIDATION.md), [SLICER.md](SLICER.md) |

Form your own view from the STLs, the parameter file and fresh slices **before** reading
`REVIEW_RESPONSE.md`. That file is the author's account of what was fixed; the purpose of this
review is to find where that account is wrong or too generous. A review that re-runs
`validate_v5.py` and reports "250 PASS" has no value.

## 1. Rules

* Review only. Do not change `build_v5.py`, `v5-parameters.json`, the STLs or any generated result.
  Do not touch V4, V4.1 or V4.2 files. If you see a fix, describe it; the owner decides who makes it.
* No merge, no manual GitHub Actions, no firmware work, no flashing, no print job, no G-code handed
  out as a validated job. Private invoices and vendor CAD stay out of the repository.
* Report only what you observed. Use the evidence classes of `V5.md` §1. A digital result is
  `DIGITALLY_VERIFIED` at best and never `MEASURED`. The coupon results are the owner's reports
  (`OBSERVED`, `OWNER_ESTIMATE`, one `MEASURED` with a plastic caliper); do not upgrade them.
* English for everything in the repository. Temporary files go to the git-ignored `build/`.

## 2. Deliverable

One new file `hardware/desktop-case/v5/CODEX_REVIEW_PROTO4.md`, committed on this branch. Leave
`CODEX_REVIEW.md` unchanged. Contents:

1. For each finding of your first review (B1, M1-F…M6-F, m1…m4, q1, q2, control cover orientation):
   `RESOLVED`, `PARTLY RESOLVED`, `NOT RESOLVED` or `CANNOT TELL`, with evidence you produced
   yourself, and whether you agree with the status word the author gave it in `REVIEW_RESPONSE.md`.
2. An updated verdict for the six brief §11 items you did not confirm.
3. New findings, ordered `BLOCKER`, `MAJOR`, `MINOR`, `QUESTION`, each with location in source
   coordinates, how to reproduce, why it matters and a proposed remedy.
4. Every number in the claim documents that you could not reproduce, with your value.
5. **A print recommendation per part** (tray, upper shell, Seed lid, CV block, control cover, rear
   panel): `PRINT`, `PRINT AFTER <named change>` or `DO NOT PRINT`, and a suggested print order that
   puts the cheapest informative part first. The owner decides on the hold; this is your advice.
6. What you did not check.

Small review scripts may be added under `hardware/desktop-case/v5/review/`.

## 3. Reproduce

Python 3.12, `manifold3d==3.5.4`, `trimesh==4.12.2`, `numpy`, `Pillow`. From the repository root:

```
python hardware/desktop-case/v5/build_v5.py
python hardware/desktop-case/v5/validate_v5.py
python hardware/desktop-case/v5/drawings_v5.py
blender -b -P hardware/desktop-case/v5/render_v5.py -- --quick --out build/v5/review-renders
python hardware/desktop-case/v5/slicer_check_v5.py
```

First checks:

* A rebuild must reproduce the SHA-256 values of `manifest.json` for all six print STLs and both
  coupon STLs.
* The author claims `print/carrier.stl` of proto4 is byte-identical to proto2
  (`git show 933a9a0:hardware/desktop-case/v5/print/carrier.stl`), and that between proto2 and
  proto4 no other print or coupon STL changed. Confirm or refute.
* The author claims that proto1 → proto2 changed only `carrier.stl` and `tray.stl`.

Frames are as in the first request: source frame X right (MIDI), Y toward the player, Z up, Z = 0 at
the PCB top; the export reflects Y once; STLs are stored in print pose.

## 4. What changed since proto1

| Step | Change | Author's evidence |
|---|---|---|
| proto2 | Nut wells and entry slots closed by 45° gables; wells 0.5 mm deeper than the slots (nut trap, shell upside down); H1/H3 corner blocks raised to Z 9.0; wheel buttress lowered to Z −3.0; fastening coupon cut from the real parts at H3 | validator records, `slicer_check_v5.py` measures support per mount axis and fails above 0 |
| coupon, 2026-12-14 | Printed by the owner without support and assembled with a brass 8+6 post and three M3 washers as a 1.5 mm PCB substitute | `V5.md` §3 "Fastening coupon": pocket and slot free, nut seated, nut held, about 5.5 turns, screw came out every time, post stayed tight, screw protrusion about 4 mm (OWNER_ESTIMATE), seam about 0.5 mm and not perfectly even |
| measurement | PCB thickness 1.5 mm (plastic caliper, ±0.1 mm at best) | `V5.md` §9 |
| proto3 | Five V4 J7 guide pads restored under a full-height block on the left wall | commit `8eca80f` only |
| proto4 | J7 guide removed again by owner decision (D15) | carrier identical to proto2 |
| not changed | Rear panel: a lower stop was examined and judged impossible; the 0.25 mm gap was kept (D14) | reasoning in `V5.md` §6 |

## 5. Questions this review must answer

### 5.1 Nut pockets and nut trap (B1, M1-F)

* Re-slice the upper shell yourself and inspect the toolpaths at H1…H4: is there really no support
  in wells, slots, gables and screw holes, with both wall generators and with the supports the
  owner's default profile would generate? Does `slicer_check_v5.py` measure what it says, or can it
  report 0.0 mm while support is present (zone definition, path-midpoint criterion)?
* Is the 45° gable printable as drawn at 0.20 mm layers, and does it leave the nut enough seat? What
  did the gable cost in wall thickness around H1…H4, in particular at H3 beside the MIDI opening?
* The nut trap is claimed only for the upside-down assembly pose. Is the 0.5 mm step enough for a
  nut with real chamfers, and is the assembly sequence of `V5.md` §3 safe with it?

### 5.2 What the coupon does and does not show

* The coupon is one corner (H3), cut out of the parts, without a PCB, without the other three axes
  and without tray stiffness. List what transfers to the full case and what does not.
* The owner reports a seam of about 0.5 mm that is not perfectly even; the nominal shadow gap is
  0.3 mm. Three washers stood in for a 1.5 mm PCB (nominal board 1.6 mm). Is the author's reading in
  §3 sound, or does this point at a stack error?
* About 5.5 turns ≈ 2.75 mm of engagement and about 4 mm screw protrusion: reconcile these with the
  stack calculation of §3. Are they consistent with each other?
* Counter-hold (D13) is kept as a procedure only, on the strength of "the screw came out every time
  and the post stayed" on one coupon. Is that enough to print the tray and the upper shell, and what
  is the recovery if a post does back out in the full case?
* The flange relief bridge flagged on the upper coupon ("new observation in proto2"): the owner
  reported a clean print. Is the remaining risk on the full shell acceptable?

### 5.3 J7 without a guide (M6-F, D15)

* The owner removed the guide for three reasons given by the author: with the V4 0.5 mm gap the pads
  touch the connector only after it has moved; their benefit in V4 was never measured; the proto3
  block needs support right at the J7 window. Check each against the Rev4 data (how J7 is anchored
  to the board) and the proto3 geometry in `8eca80f`. Say plainly if you consider the removal a
  regression that should block the print, and whether a guide could be added later without
  reprinting the upper shell.

### 5.4 Rear panel (M3-F, D14)

* Is it true that no lower stop is possible (panel X 9.3…187.7, Y 1.5…3.5, bottom 0.8 mm above the
  PCB, shell lowered over it from above, tray below the board)? If you see a stop or an opposed
  bearing that the author missed, describe it.
* Is keeping the 0.25 mm gap until a fit test defensible, or should it be changed before the upper
  shell is printed, given that the shell is the expensive part (about 6.7 h)?

### 5.5 Remaining proto1 findings

Check the status the author gave each of them: M2-F (one washer at most, 4.5 mm target, H3
ligament), M4-F (lid cam path, full-mesh sweep at 0.05 mm), M5-F (supports 0.2 mm low over vias,
D10), wheel buttress, microSD throat (D4), Seed USB edges (D8), m1…m4, q1, q2, control cover
orientation (D1, D6). For the items marked RESTATED: does the corrected text now say exactly what
the evidence supports?

### 5.6 Validator and reporting

* The validator corrections listed in `REVIEW_RESPONSE.md` ("Validator and report corrections"): are
  they implemented as described? Any negative control that passes for the wrong reason?
* The validator still imports `build_v5` for parameters and reference envelopes. Repeat your direct
  comparison against `../v4/v4-parameters.json` for anything proto2 touched.
* Any place where `V5.md`, `REVIEW_RESPONSE.md`, `SLICER.md` or the pull request text states or
  implies more than the evidence supports — in particular about the coupon.

## 6. Known weak points of the author's evidence

1. Proto2, proto3 and proto4 were not reviewed independently; the author checked the author's work.
2. The coupon is a single print on one printer with one filament, assembled once by the owner; all
   results reached the author as chat messages and photographs.
3. The PCB thickness is the only new measurement, taken with a plastic caliper.
4. Support placement was inspected only inside the nut pocket zones. Nobody looked at where the
   remaining roughly 500 m of support path in the upper shell actually is or how it comes out.
5. Stock dimensions (post length and female depth, nut, screw head, washers) are still label values
   or estimates.
6. No positioned 3MF plates, no warp or seam analysis, no angled plugs, no thermal estimate.

## 7. What the owner still has to supply

The measurement list is in `V5.md` §9. If your review shows that a different or an additional
measurement, or a second coupon, would change the print decision, say so with the reason.
