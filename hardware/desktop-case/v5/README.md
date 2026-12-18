# Daisy Desktop V5 "Monolith"

**5.0-proto5 — parametric prototype under review. On 2026-12-17 the owner reported failed
prints of the upper shell and optional control cover.** Proto5 gives the control cover a flat
outside face for face-down printing. [Print observations](V5.md#owner-reported-print-results-2026-12-17)

The owner authorized fit trials of the Seed lid, rear panel and CV block on 2026-12-14 and of
the tray and upper shell on 2026-12-15, accepting the open joint checks. The last documented decision kept the
control cover on hold.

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
two-piece fastening coupon cut from the real tray and shell at H3. The owner printed and
assembled it on 2026-12-14. See the [coupon results](V5.md#fastening-coupon-printed-and-assembled-by-the-owner-2026-12-14).
The optional control cover has a [single-color STL](print/control-cover-block.stl) and a
[two-color model with a flush flower](print/control-cover-block-flush-flower.3mf). Both use
the same flat print pose. The two-color model uses two assignable filament volumes.

The [rear-center screw variant](rear-center/README.md) provides a separate pair of
digitally checked shells with a fifth M3 fastening point.

The [flat screw-fastened shell](flat-upper/README.md) and [magnetic-deck variant](magnetic-deck/README.md)
use a common flat roof profile and the same side-loading orange grille.

The meshes in `reference-NOT-FOR-PRINT/` are simplified envelopes for checks and renders only.

The design records the [open decisions](V5.md#7-deviations-and-decisions-for-the-owner)
and [physical measurements still needed](V5.md#9-not-measured-and-the-few-measurements-that-change-a-decision).

V4, V4.1 and V4.2 are unchanged in `../v4/`.
