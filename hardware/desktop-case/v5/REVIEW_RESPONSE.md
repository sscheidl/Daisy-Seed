# Daisy Desktop V5 — response to the independent review (5.0-proto2)

Review: [CODEX_REVIEW.md](CODEX_REVIEW.md), of 5.0-proto1 (geometry commit `af6b2ad`). This file says
what proto2 changed, what was only re-stated, and what stays open. **Print release is on hold** by
owner decision of 2026-12-14. Everything below is a digital result on nominal geometry; hardware is
NOT_MEASURED and nothing was printed (state of proto2; the coupon and the second review follow in
the addenda at the end).

Status words: **CHANGED** = geometry or check changed and re-verified digitally; **RESTATED** = the
claim in the documents was corrected, geometry unchanged; **OPEN** = not resolved, needs the owner, a
measurement or a print.

## Geometry changes proto1 → proto2

Only `print/carrier.stl` and `print/tray.stl` changed. The other four print STLs are byte-identical
to proto1.

| Change | Where | Reason |
|---|---|---|
| Nut wells and entry slots closed by a 45° gable (ridge Z 7.75 / 7.25) instead of a flat ceiling at Z 4.4; separate stud relief bore absorbed by the gable | upper shell, H1…H4 | B1 |
| Well walls 0.5 mm taller than slot walls (nut trap for the upside-down assembly pose) | upper shell, H1…H4 | M1-F |
| H1 and H3 corner blocks raised from Z 6.6 to Z 9.0 | upper shell | to cover the gable |
| Wheel-niche buttress ends at the window sill Z −3.0 (was −2.0); the 0.4 mm wall skin between Z −3.0 and −2.0 under the PCB edge removed | tray | M6-F |
| New: two-piece fastening coupon cut from the real parts at H3 | `coupon/` | to test the joint for about 4 g of filament |

## Findings

| Finding | Status | Response |
|---|---|---|
| **B1** Support in all four nut pockets | **CHANGED**, print proof OPEN | Gable roofs. Slicer check: 0.0 mm support in every nut well, entry slot and screw hole, Classic and Arachne, no warning on the upper shell. `slicer_check_v5.py` now measures this per axis and fails otherwise; it reproduced the finding first (H2 still had 196 mm with a 1.7 mm ridge flat, one warning remained with a 0.5 mm flat). Whether the printed 45° roof is clean is NOT_MEASURED. |
| **M1-F** Nut can leave through its slot | **CHANGED** for the assembly pose, otherwise RESTATED | Shell upside down: the nut drops 0.5 mm into the well and is blocked from sliding back (negative control at 1, 2 and 4 mm; free travel 0.15 mm). Shell right side up: a loose nut can still slide out; this is now an explicit record instead of an implied "captive". |
| **M1-F** No counter-hold for a post with the tray on | **OPEN** (D13) | No geometry change. V5.md §3 describes the problem, a nominal recovery path that is not verified, and three options. Recommendation: test the plain procedure on the coupon before adding an anti-rotation collar. Owner decision. |
| **M2-F** Two washers impossible; 4.5 mm is not a minimum; H3 ligament; preload | **RESTATED**, OPEN | Bill of materials and text now allow at most one washer per axis. The 4.5 is described as 4.0 nominal intrusion plus 0.5 reserve. The 1.15 mm wall between the H3 pocket and the MIDI opening was re-measured and is listed; it is why the coupon is cut at H3. Preload, creep and all stock dimensions stay NOT_MEASURED. |
| **M3-F** Rear panel takes load only after 0.25 mm; no lower stop | **RESTATED**, OPEN (D14) | No geometry change. Stated in §6 and as a validator record. The axial installation sweep now includes the four jack noses (Ø 9.5 nominal). Tightening the gap without a fit test would trade one unknown for another. |
| **M4-F** Seed lid needs a coupled rise at the detent | **CHANGED** (check), RESTATED | The validator now runs the full meshes: the flat path collides by 2.37 mm³ (reported), the cam path (rise 0.3 over the first 0.5 mm, slide to 4.6, lift) is free at 0.05 mm steps. §6 describes that motion. Geometry unchanged; feel and wear NOT_MEASURED. |
| **M5-F** Supports 0.2 mm low, over vias; nylon nut can fall out | **RESTATED**, OPEN (D10) | §3 now calls the gap a departure from "same height", lists the four via positions and tells the assembler to hold the nut. No tolerance budget exists without measurements. |
| **M6-F** J7 pads, wheel, microSD, Seed USB upper edge | wheel **CHANGED**; rest RESTATED, OPEN (D4, D8, D15) | Wheel: see geometry table; nothing is added inside the V4.2 access envelope any more. The microSD fingertip probe (117 mm³) and the Seed USB plug on a raised Seed (hits from +3.5 mm) are now validator records with the same values as the review. J7 restraint and microSD throat are owner decisions after a fit test. |
| **m1** Pot 1 numbers | **CHANGED** (check) | Radii on a thin plane (9.99 / 12.12 / 13.18 / 14.24 / 16.10) and finger arcs at 1° (27…30° at pot 1, 69° at pots 2–7, 52° at pot 8). Geometry unchanged. |
| **m2** Realistic grips, angled CV plugs | **OPEN** (D16) | Only straight plugs are modelled. Not re-run here. |
| **m3** Seam location, yaw and warp | **OPEN** | Not re-run here. The text no longer says the joint is never forced. |
| **m4** Thin-feature screening, detent tip | **RESTATED** | §6 calls the detent tip effectively one extrusion line with unproven retention. |
| **q1** PreenFM precedent | **RESTATED**, OPEN | §3 no longer claims the printed PreenFM case is documented as screwed from both sides. The owner's own unit is still unverified. |
| **q2** BOOT/RESET only with the lid removed | **RESTATED** | Stated in §6. Owner decision if closed-lid access is wanted. |
| Print orientation of the control cover | **OPEN** (D1, D6) | Recessed logo and roof-down print would cut support sharply (review figures quoted in §8). |

## Validator and report corrections

| Review point | Change |
|---|---|
| Tray approach sweep left out the fasteners | Tray now moves with both nylon supports against PCB, parts, shell and the four posts with their nuts |
| Panel installation sweep left out the audio noses | Four Ø 9.5 noses added |
| "10 mm post does not reach the datum" | Now reports "post top is +2.0 mm off the PCB underside datum" |
| F/F and top-screw controls only toggle flags | Still flag-driven; they are now labelled as declared properties of the concept, not geometric tests |
| "+Z escape" control did not test the slot | Slot escape right side up is recorded as possible; the upside-down trap has its own negative control |
| Lid sweep removed the ridge and sampled coarsely | Full-mesh flat and cam paths at 0.05 mm steps; the ridge-less sweep is kept and named as such |
| Overstated sentences | "PCB is not bent", "all support reached from the open underside", "never forced shut", "nothing to buy" and "V4.2 interfaces unchanged" were rewritten in V5.md |
| A slice without warning was read as printable | §8 and SLICER.md say that a missing warning is not a print release |

## Brief §11 acceptance after proto2 (own assessment, not an independent verdict)

| Item | Review verdict on proto1 | Proto2 |
|---|---|---|
| Credible bottom-fastened joint | NOT CONFIRMED | Still not confirmed. Pocket support removed digitally; counter-hold, stock dimensions and female depth open. The coupon is the proposed test. |
| Two safe same-height supports | NOT CONFIRMED | Unchanged, disclosed as deviation D10. |
| Enlarged Seed and SD openings | NOT CONFIRMED | Unchanged, D4 and D8. |
| Preserved J7, headphone and wheel | NOT CONFIRMED | Wheel envelope restored; J7 restraint open (D15). |
| Modular covers and captured plate | NOT CONFIRMED | Lid motion documented and checked; panel play open (D14). |
| Horizontal-print-compatible STLs | NOT CONFIRMED | Pocket support is 0.0 mm in the slicer check. Not confirmed until printed. |

The six items the review confirmed were not touched. A second independent look at proto2 has not
taken place.

## New observation in proto2 (not from the review)

The 0.4 mm relief between each corner block and the PCB, around the contact pad, is printed as a
bridge two layers above the bed (about 66…77 mm² per corner). The slicer flags it on the upper
coupon. If it sags fully, the block touches the PCB beside the plated pad. This was already so in
proto1. The slicer warning on the coupon shows the bridge; no change was made. (The printed coupon
was later reported clean; sag was not measured.)

## Addendum 2026-12-14: fastening coupon printed

The owner printed and assembled the H3 fastening coupon (support structures disabled). Reported:
nut pocket and slot free and clean, nut holds while the post is tightened, the bottom screw came out
on every loosening cycle while the post stayed in the nut, no damage to the flange. Screw engagement
about 5.5 turns, seam about 0.5 mm. Details and the open readings are in V5.md §3. This addresses
B1 and M1-F on one printed corner; it is not a second independent review, and the hold on the six
parts is unchanged.

## Addendum 2026-12-14: proto3

Requested by the owner after the coupon. One geometry change, in the upper shell only; the other
five print STLs and both coupon STLs are byte-identical to proto2.

| Finding | Status | Proto3 |
|---|---|---|
| **M6-F** J7 lost its V4 restraint pads (D15) | **CHANGED** | Top pad, two rear stops and two side stops restored from the V4 parameters. The validator compares them with the archived V4.2 carrier below Z 6.55: symmetric difference 0.0 mm³, 0.5 mm to the nominal connector shell and tab keep-out. They hang from a new block on the left wall above the J7 window, from the V4 deck underside (Z 6.6) up into the shoulder roof. A first version with a thin shelf left a roof region above it without support in the slicer; the full-height block slices without warning. The block underside and the pads need support in the print pose; real fit is NOT_MEASURED. |
| **M3-F** Rear panel: play, no lower stop (D14) | **RESTATED**, OPEN | A fixed lower stop was examined and does not fit the assembly sequence (wording corrected after the second review): the panel stands over the PCB, the shell comes down over it from above, the tray is below the board. The 0.25 mm gap is kept until a fit test (reasoning in V5.md §6). |

Proto3 was not reviewed independently and is superseded by proto4.

## Addendum 2026-12-14: proto4

Owner decision after proto3: the J7 guide is left out again. The upper shell STL is byte-identical
to the proto2 shell; the other five print STLs and both coupon STLs are unchanged.

| Finding | Status | Proto4 |
|---|---|---|
| **M6-F** J7 lost its V4 restraint pads (D15) | **RESTATED**, OWNER_DECISION | No pads and no block. Reasons given to the owner: with the V4 0.5 mm gap the pads touch the connector only after it has already moved, so they do not protect its solder joints; their benefit in V4 was never measured; the block needs support material right at the J7 window. Whether J7 moves on plug insertion is NOT_MEASURED and is to be checked on the assembled unit. The proto3 guide stays available in commit `8eca80f`. |

The second independent review followed the same day; see the next addendum.

## Addendum 2026-12-14: response to the second review (proto4)

Review: [CODEX_REVIEW_PROTO4.md](CODEX_REVIEW_PROTO4.md), geometry `a9770a3`. No geometry was
changed in response. The reviewer rebuilt all eight STLs byte for byte and found no support in any
nut well, slot or bore in fresh slices of the upper shell.

| Review point | Status | Response |
|---|---|---|
| BLOCKER for tray and upper shell: screw engagement and non-destructive release undemonstrated | **OPEN** (D13, §9 item 1) | Accepted for the engagement: 5.5 turns (about 2.75 mm) against about 4 mm protrusion leaves about 1.25 mm unexplained; V5.md §3 now says so instead of explaining it away. The screw is to be measured alone in the post. The release test on a multi-axis assembly cannot be done without printing the two parts; whether that risk is taken for a prototype is the owner's decision. |
| MAJOR: the nut-pocket support test admitted false zeros | **CHANGED** by the reviewer in `2b47873` | The midpoint test could miss a support path crossing a cavity. The reviewer replaced it by clipping each segment with its bead width and added `test_slicer_check_v5.py` (6 tests, passing). That commit went beyond the review-only assignment; the change is kept because it is correct. `slicer-check.json` and `SLICER.md` were regenerated with it. |
| MAJOR: "a lower stop is not possible" was too absolute | **RESTATED** | V5.md §6 and D14 now say that a fixed stop does not fit the present assembly sequence and that a post-installed part is possible but not designed. The 0.25 mm gap stays for the first fit, as the review also advises. |
| J7 (D15): "the pads do not protect" was too strong; J7 is surface-mounted with four shell tabs | **RESTATED**, OPEN | D15 corrected. The removal stays an owner decision and, per the review, does not block a fit print. Connector movement on plug insertion is to be checked on the board and on the assembled unit. |
| MINOR: 3.9 mm intrusion with a 1.5 mm PCB is wrong | **RESTATED** | §9 corrected: intrusion stays 4.0 mm, the nominal seam becomes 0.2 mm. |
| MINOR: seam reading | **RESTATED** | §3 no longer calls 0.5 mm "within uncertainty"; it is about 0.3 mm above the prediction for a 1.5 mm stand-in and is to be re-checked. |
| MINOR: bridge sag, "nothing measured" and "nothing printed" statements | **RESTATED** | Corrected in V5.md §1, §8, §9 and at the top of this file. |
| MINOR: validator controls with limited coverage (escape paths, V4.2 top-hole negative, Seed USB strips) and numerical differences of 0.02 mm | **OPEN**, not changed | Agreed as limits of the validator; the labels were not reworked and no control was rewritten. |
| Print advice | owner decision | Lid, rear panel and CV block: print. Tray and upper shell: after the joint checks. Control cover: not yet. Copied into V5.md §9. |
