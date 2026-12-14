# Review request for Codex — Daisy Desktop V5 "Monolith" 5.0-proto1

**Task: an independent engineering review of the first V5 prototype. Review only. Hardware is
NOT_MEASURED; nothing was printed, assembled or tested.**

| | |
|---|---|
| Branch | `hardware/desktop-case-v5` |
| Commit under review | `af6b2ad` (plus the commit that adds this file; no geometry changed after `af6b2ad`) |
| Draft pull request | https://github.com/sscheidl/Daisy-Seed/pull/139 — **do not merge** |
| Folder | `hardware/desktop-case/v5/` |
| Requirements | [DAISY_DESKTOP_V5_CLAUDE_HANDOVER.md](DAISY_DESKTOP_V5_CLAUDE_HANDOVER.md) (the brief; its §11 acceptance line is the yardstick) |
| Claims to test | [V5.md](V5.md), [VALIDATION.md](VALIDATION.md), [SLICER.md](SLICER.md) |

Read `AGENTS.md` and the brief first, then form your own view from the STLs and the parameter files
**before** reading `V5.md`. The purpose is a second opinion that is not anchored on the author's
conclusions. A review that only re-runs `validate_v5.py` and reports "194 PASS" has no value.

## 1. Rules

* Review only. Do not change `build_v5.py`, `v5-parameters.json`, the STLs or any generated result.
  Do not touch V4, V4.1 or V4.2 files. If you see a fix, describe it; the owner decides who makes it.
* No merge, no manual GitHub Actions, no firmware work, no flashing, no print job, no G-code handed
  out as a validated job. Private invoices and vendor CAD stay out of the repository.
* Report only what you observed. Use the evidence classes of `V5.md` §1. A digital result is
  `DIGITALLY_VERIFIED` at best and never `MEASURED`.
* English for everything in the repository. Temporary files go to the git-ignored `build/`.

## 2. Deliverable

One file `hardware/desktop-case/v5/CODEX_REVIEW.md`, committed on this branch, containing:

1. A verdict per acceptance item of brief §11: `CONFIRMED`, `NOT CONFIRMED` or `CANNOT TELL`, each
   with the evidence you produced yourself (command, script or section, and the number).
2. Findings ordered by severity: `BLOCKER` (must be fixed before any print), `MAJOR` (fix before the
   expensive parts are printed), `MINOR`, `QUESTION`. For each: location in source coordinates, how
   to reproduce, why it matters, a proposed remedy.
3. Every number in `V5.md` or `VALIDATION.md` that you could not reproduce, with your value.
4. Requirements of the brief that were missed, misread or silently narrowed.
5. What you did not check.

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

`slicer_check_v5.py` takes `BAMBU_STUDIO` and `BAMBU_PROFILES` from the environment (see its
docstring) and writes its working files to `build/v5/slicer`. First check: a rebuild must reproduce
the SHA-256 values of `manifest.json` for all six print STLs.

Frames: source frame X right (MIDI), Y toward the player, Z up, Z = 0 at the PCB top. The export
reflects Y once to the installed right-handed frame (+Y rear). STLs are stored in print pose;
`manifest.json` holds the rigid print-to-installed matrix.

## 4. Known weak points of the author's own evidence

Attack these first. They are limits of the method, not claims that something is wrong.

1. **The validator is not fully independent.** `validate_v5.py` imports `build_v5` for the parameters
   and for every reference envelope (PCB, SMD boxes, through-hole parts, Seed, fasteners, knobs,
   plugs). An error in an envelope or in the frame conversion cancels out on both sides. Rebuild at
   least the mount holes, pot axes, toggles, jacks, Seed outline and port positions directly from
   `../v4/v4-parameters.json` (or the Rev4 KiCad source it cites) and compare them with the STLs.
2. **Orientation.** The mirror controls use seven landmarks chosen by the author. Confirm handedness
   by an independent route, for example against the archived V4.2 STLs
   (`../v4/full-v4.2/print/`, installed frame, `installed_z_offset` from its manifest).
3. **Motion checks are sampled**, not swept volumes (for example 12 steps over the 4.6 mm lid slide).
   A collision between two samples would be missed.
4. **Every fastener dimension is a label value or an assumption**: post 8+6, nut 5.5 × 2.4, screw
   head Ø 5.7 × 2.4, washer 0.5. The tolerance cases in `VALIDATION.md` are assumed ranges.
5. **Component envelopes are simplified boxes and cylinders.** Solder joints, pin ends and wires on
   the PCB underside are not modelled beyond the V4 data.
6. **Thin-feature screening** is a 2D erosion of 0.2 mm slices, with a pass criterion written by the
   author (under 0.45 mm over three or more layers). It says nothing about strength.
7. **Slicing** used default single-part placement and automatic tree supports. Nobody looked at where
   the supports actually are. No positioned 3MF plates and no ZIP package were produced (optional in
   brief §11; state whether you consider them necessary).
8. **Not done at all:** comparison of the renders with the owner's prototype photographs, an angled
   CV plug, knob push/pull motion, tool access for the toggle and jack nuts, any thermal estimate.

## 5. Questions the review must answer

### 5.1 Fastening (highest priority, brief §6)

* Is the load path shell flange → captive nut → stud → post → M3×6 → tray really closed on all four
  axes, including H3 beside the MIDI opening? Re-derive the stack of `V5.md` §3 from the meshes, not
  from the parameter file.
* Can each nut physically be inserted through its slot with the shell upside down, and does it stay
  in place while the PCB is lowered and the post is started? Is there wrench or finger access to each
  post (5.5 mm across flats) with the PCB populated?
* Do the automatic supports end up inside the four nut pockets, their slots or the stud reliefs of
  the upper shell, where they could not be removed? Inspect the G-code or re-slice.
* Is a 1.6 mm printed flange on a Ø 7 / Ø 3.5 annulus an adequate bearing under the nut, and is
  2.0 mm of tray under the screw head adequate around a Ø 3.5 hole in a Ø 7.4 recess?
* With 4.0 mm screw intrusion and an unverified female depth: is "at least 4.5 mm" the right
  requirement, and is the washer fallback sound?
* Loosening: can a post back out of its nut together with the bottom screw, and what happens then?
* Middle supports: the brief asks for the same bearing height as the mounts; the design leaves 0.2 mm
  nominal air (deviation D10). Is that defensible? Can the nylon nut turn or fall out of its pocket?
  The Rev4 layout has two 0.6 mm vias under each support contact.
* PreenFM: `V5.md` §3 summarises the READMEs of a local clone. Check that summary against the files
  if you have them, and say whether the V5 joint meets the owner's intent.

### 5.2 Fit against the V4 findings (brief §2)

* Seed bay: clearance of shell, lid and tray to the module at nominal seating and raised; nothing may
  load the module or its pins. Is +1.5 mm a sensible upper bound against the owner's "3–4 mm more"?
* Seed USB opening: the lower edge stayed at Z 6.8 as specified and an assumed 12 × 6.5 plug clears
  it by 0.27 mm (D8). Does the opening really follow the brief (+3 mm top, +1 mm each side)?
* microSD: lower edge exactly 2.0 mm lower, upper edge unchanged — but the opening is 4.7 mm narrower
  in Y than V4 (D4). Is that acceptable or a regression that needs a different H2 nut slot?
* J7, headphone, wheel niche and MIDI opening: compare aperture by aperture with the V4.2 meshes.
  The wheel lip was replaced by a 1.2 mm buttress; does that change the tested interface?
* Rear panel: installation over the four jack noses, capture in all directions without the tray
  touching it (D3), no load into the PCB on plug insertion, remaining thread for the jack nuts with a
  2 mm panel (brief: 5.79 − 2 = 3.79 mm nominal).

### 5.3 Ergonomics and covers (brief §7, §8)

* Pot 1: is the niche the best available trade against the Seed PCB corner, and is the reported
  30° versus 50–70° fingertip arc a fair measure? Note that above Z 19.2 the old V4.2 hood ended, so
  V5 is higher there than V4.2 was.
* Seed lid: slide 4.6 mm then lift instead of a full slide-out (D2). Are the 1.6 mm tabs with 1.0 mm
  teeth and the 0.3 mm detent printable and durable? Is BOOT/RESET access what the brief asks for?
* CV block: guide clearances, depth stop, no rest on any jack, both grip faces reachable with audio
  cables plugged in.
* Control cover: +6.0 mm above the 40 mm plane (D1). Is the conflict real, and is the raised cover
  the right response? Removal order with lid and CV block.
* Lap joint and seam: tongues only front and rear (D5), 0.3 mm shadow gap, posts as the only Z datum.

### 5.4 Printability (brief §10.3)

* Print poses, in particular the upper shell deck-up with about 500 m of support path, and the
  control cover roof-up. Is there a better pose or a small geometry change that removes most of it?
* Bridges and overhangs the slicer accepted without warning but that are doubtful in practice: bottom
  recess ceilings, nut pocket roofs, hood and band roofs, the pot 1 cone, lid tab slots.
* Walls and ribs that carry load with fewer than two extrusion lines.

### 5.5 Reporting honesty

* Any place where `V5.md`, `VALIDATION.md`, `SLICER.md` or the pull request text states or implies
  more than the evidence supports, or where an `INFO` row hides a real problem.
* Any negative control that passes for the wrong reason.

## 6. What the owner still has to supply

The measurement list is in `V5.md` §9. If your review shows that a different or an additional
measurement would change a decision, add it to your report with the reason.
