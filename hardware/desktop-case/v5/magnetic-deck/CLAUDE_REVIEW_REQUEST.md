# Independent design review · Daisy's Lab Desktop V5 magnetic deck

This brief describes the pre-review snapshot. The linked print files now
include the changes from the review, recorded in [the current build notes](README.md).

Review the final magnetic-deck design before the branch is pushed or the
enclosure is printed. Work read-only. Report findings with severity, evidence
and the files or dimensions involved. Distinguish CAD or slicer evidence from
physical performance. Physical fit, bond durability and retention are
`NOT_MEASURED`.

## Exact files under review

Use the five files in
[`Daisys-Lab-V5-Magnetic-Print-Files.zip`](Daisys-Lab-V5-Magnetic-Print-Files.zip).
It contains the 8+6 base, fixed frame, deck with the supplied large Daisy logo,
side-loading grille and the two-piece magnet coupon. The flower-only deck and
the screw-fastened flat upper shell are earlier alternatives. Read
[`AGENTS.md`](../../../../AGENTS.md) for the repository rules and
[`README.md`](README.md) for the assembly sequence and hardware.

| Area | Evidence and implementation |
|---|---|
| PCB, lower shell, frame and magnetic joints | [Builder](../build_magnetic_deck.py), [CAD checks](validation.json), [slicer checks](slicer-check.json) |
| Dovetail grille and rear audio geometry | [Shared builder](../build_flat_upper.py), [grille STL and print notes](../flat-upper/README.md) |
| Large flush Daisy artwork | [Deck variant builder](../build_daisy_logo_deck.py), [variant checks](daisy-logo-check.json) |
| Fit and pull-test coupon | [Coupon builder](../build_magnetic_coupon.py), [test procedure and files](magnet-coupon/README.md) |
| Packaged layout | [Assembly preview](daisy-logo-preview.png), [magnet arrangement](preview.png) |

## Review questions

1. Can the PCB seat on and be fastened to the four base posts independently
   of the frame? Check connector and audio-hardware assembly order and tool
   access. Check frame closure at the three shell joints with the assumed PCB
   and connector tolerances, including the 8+6 nylon supports and stud tips.
2. Do the frame lands and deck locators seat the deck predictably? Check the
   8.6 × 2.25 mm magnet recess and 10.6 × 2.25 mm target recess, adhesive
   allowances, tolerance stack, peel from the finger recess and retention
   assumptions. Identify what the single-pair coupon can establish.
3. Check how the grille enters and is retained, support removal, and the
   face-down black and orange deck. Verify that magnetic recesses and the
   inlay leave adequate backing and that the ports and captive-nut entries
   remain usable after slicing.
4. Flag any issue that deserves a model change before printing. Separate those
   issues from observations the owner can make with the coupon or first print.

If running any verification, use a temporary build directory and the local
Bambu Studio CLI. Keep the final print files and existing working-tree changes
in place. Return a short verdict and the findings in priority order.
