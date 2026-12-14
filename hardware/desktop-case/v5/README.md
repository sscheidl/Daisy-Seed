# Daisy Desktop V5 "Monolith"

**5.0-proto4 — parametric prototype under review. Seed lid, rear panel and CV block (owner decision,
2026-12-14) and tray and upper shell (owner decision, 2026-12-15, with the open joint checks
accepted as a risk) are released as fit trials; no result reported yet. PRINT RELEASE ON HOLD for
the control cover. Only the fastening coupon has been
printed and assembled so far, and everything else is NOT_MEASURED. Not a release and not a validated print job.**

| Read | For |
|---|---|
| [V5.md](V5.md) | design, fastening with stack calculation, stock bill of materials, assembly, modes, deviations, open measurements, commands |
| [VALIDATION.md](VALIDATION.md) | every check on the exported meshes, clearance tables, negative controls |
| [SLICER.md](SLICER.md) | Bambu Studio X2D slicing results |
| [DAISY_DESKTOP_V5_CLAUDE_HANDOVER.md](DAISY_DESKTOP_V5_CLAUDE_HANDOVER.md) | the engineering brief |
| [CODEX_REVIEW_REQUEST.md](CODEX_REVIEW_REQUEST.md) | request for the first independent review (5.0-proto1) |
| [CODEX_REVIEW.md](CODEX_REVIEW.md) | the independent review of 5.0-proto1 |
| [REVIEW_RESPONSE.md](REVIEW_RESPONSE.md) | what proto2 changed in response, the coupon result, proto3, proto4, the response to the second review, and what stays open |
| [CODEX_REVIEW_REQUEST_PROTO4.md](CODEX_REVIEW_REQUEST_PROTO4.md) | request for the second independent review (5.0-proto4) |
| [CODEX_REVIEW_PROTO4.md](CODEX_REVIEW_PROTO4.md) | the second independent review, with print advice per part |

Six print parts are in `print/`: `tray`, `carrier`, `seed-slide-cover`, `cv-cover-block`,
`control-cover-block` (optional, raised, conditional) and `audio-rear-panel`. `coupon/` holds a
two-piece fastening coupon cut from the real tray and shell at H3; it is the only print released
while the hold lasts (owner decision 2026-12-14; printed and assembled the same day, results in V5.md §3). The meshes in `reference-NOT-FOR-PRINT/` are
simplified envelopes for checks and renders only.

Before any full part is printed the owner lifts the hold, decides on the deviations in [V5.md §7](V5.md#7-deviations-and-decisions-for-the-owner)
and supplies the few fastener measurements in [V5.md §9](V5.md#9-not-measured-and-the-few-measurements-that-change-a-decision).

V4, V4.1 and V4.2 are unchanged in `../v4/`.
