# Daisy Desktop V5 — Monolith

**Engineering brief / implementation task for Claude Code (or Codex)**  
**Owner fit-test session:** 2026-12-13 · **Status:** design requirements consolidated; V5 not yet implemented or physically validated.  
**Repository:** `sscheidl/Daisy-Seed` · **Target:** `hardware/desktop-case/v5/`

## 0. Assignment and scope

Plan and implement the first functional, printable V5 prototype using the existing parametric geometry and real PCB data. This is a new enclosure architecture, not V4.3. First audit the actual hardware coordinates, stack-ups and fastener paths; then create a coherent industrial design, a reproducible parametric model and individual printable STLs. Render and independently inspect the actual meshes in Blender (API access is available on the owner's computer). Check the actual parts in Bambu Studio for horizontal printing on the Bambu Lab X2D. Do not start a print or operate the electronics without the owner.

The owner has Claude capacity; Claude Code should take the first implementation. Codex may independently review the geometry and calculations later. Do not make the user choose between multiple unrelated design concepts: the selected concept is **Monolith with recessed control surface**. Small comparative shape studies of the same concept are permitted if they help resolve ergonomics. Produce a complete first prototype draft even if some hardware measurements remain unavailable; label unresolved interfaces and use conservative, explicit assumptions. Do not present an unverified prototype as a production-ready case.

### Repository discipline

- Read `AGENTS.md`, root `README.md`, `HANDOVER.md`, `hardware/desktop-case/README.md` and the existing V4 documents. Check `git status`, current branch and `origin/main`; preserve local work. Create a dedicated V5 branch from the latest appropriate base. English is the primary language for repo documentation and code.
- Keep all V4, V4.1 and V4.2 print packages, source history, validation records and STLs unchanged. New code, parameter set, outputs and reports go under `hardware/desktop-case/v5/`; reuse shared libraries without breaking archived generation.
- The owner's external V4 fit prototype corresponds to the original V4 archive, not necessarily the corrected V4.2 STLs. The assembly findings must not be presented as a physical test of V4.2.
- No firmware changes, flashing, electronics modifications, manual GitHub Actions, unrelated refactoring or automatic printer jobs. Run targeted local mechanical checks. Follow repository branch/PR rules; include validation and outstanding hardware checks in the PR.

## 1. Authoritative evidence and references

Read the current versions and record their commit/blob identifiers before implementing. The following were directly inspected when preparing this brief:

| File (relative to repo root) | Purpose |
|---|---|
| `hardware/desktop-case/v4/v4-parameters.json` | Authoritative V4 nominal parameter set and provenance; inspected blob `6ec32cc9c08afd48e371b7281f7101ef126f8127` |
| `hardware/desktop-case/v4/build_v4.py` | Actual generator, latest V4.2 geometry and coordinate transform |
| `hardware/desktop-case/v4/validate_v4.py` | Existing independent checks; extend rather than assume sufficient |
| `hardware/desktop-case/v4/full/V4.md` | Original printed V4 BOM, dimensions and assembly |
| `hardware/desktop-case/v4/full-v4.2/V4.2.md` | MIDI correction, V4.1 rear plate, known thin structures, slicer results; inspected blob `5e16b5be3dd645bad136fa1e6b36fbe3788ed9c1` |
| `hardware/desktop-case/v4/POST_PRINT_HANDOVER.md` | Prior physical feedback and V4.1/V4.2 correction history |
| `hardware/desktop-case/v4/build_v4_coupons.py` | Reusable geometry primitives |
| `hardware/desktop-case/v4/slicer_check_v42.py` | Existing X2D slicer analysis |
| Rev4 KiCad data: `daisyaudio/Seed3-DevKit-Desktop@987297fb7c9a8c58721ef40abf6d6eedd1fcda2a` | PCB reference cited by V4 parameters; locate local CAD and verify actual hardware revision |
| Official Seed3 Rev5 FBX, existing transformed `seed_model_boxes` | Module envelope; seating height previously assumed, not measured |

Also locate the owner's actual **PreenFM enclosure** design/assembly files locally or in the relevant repository and inspect its fastening mechanism. Do not substitute a generic sketch for the actual design. The PreenFM files were not verified during preparation of this brief. If unavailable, explicitly document that and derive an independently workable bottom-fastened joint.

Use the owner photographs and observations from 2026-12-13 summarized below. They are physical evidence, but photographs are not calibrated metrology. Do not derive exact dimensions from perspective photos. Classify data as `MEASURED` (numerical physical measurement with method/date), `OBSERVED` (qualitative physical result), `OWNER_ESTIMATE`, `NOMINAL` (CAD/supplier/label), `DESIGN_TARGET`, `DIGITALLY_VERIFIED`, or `NOT_MEASURED`. Never turn estimates or nominal manufacturer data into measured results. Record source and status in V5 parameters and the verification report.

## 2. Physical V4 fit-test findings and mandatory responses

| Location / evidence | Status | V5 response |
|---|---|---|
| Seed area prevents upper shell from seating; clipped off internal USB supports and partly removed service-screw bosses, improving fit | OBSERVED | Remove all Seed USB restraint pillars, service bosses, reinforcement and threaded service mounting. Rework cavity and roof; no loading the module or pins. |
| Seed hood needs about 3–4 mm more height | OWNER_ESTIMATE | Common raised housing height 40 mm gives nominal +6.2 mm vs old Seed roof; verify actual envelope and deck clearance. |
| Seed side opening too tight; USB connector likely difficult to insert | OBSERVED tight; full insertion NOT_MEASURED | Increase upper boundary by 3 mm and width by 1 mm each side from V4; check cable shell and finger access. |
| Poti 1 close to Seed hood even without knob; higher hood worsens access | OBSERVED | Mandatory local ergonomic corner relief, based on actual knob and Seed envelope, not arbitrary 45° bevel. |
| Standard Eurorack straight patch plug fits; adjacent walls close | OBSERVED | Preserve/improve standard patch access. Remove audio mounting bosses in CV region; validate six plugs and fingers. Stacking plugs not required, not physically tested. |
| Headphone plug can be inserted | OBSERVED | Preserve working opening and insertion path. |
| Wheel can be comfortably turned with finger | OBSERVED | Preserve working niche and chamfer, except fragile nonfunctional residue if needed. |
| J7 USB fits perfectly | OBSERVED | Preserve its opening and tested local interface. Do not enlarge or remove working J7 features merely by analogy with Seed. Audit any internal contact and keep only if needed and confirmed. |
| microSD just accessible; card sits deep | OBSERVED | Expand lower boundary down by exactly 2 mm, leave upper boundary initially unchanged; check finger/nail reach and card ejection. |
| Switches protrude enough for original nuts | OBSERVED | Preserve geometry; verify final stack without assuming future acrylic. |
| Buttons protrude about 3–4 mm above printed carrier | OWNER_ESTIMATE | Preserve cap fit; measure installed travel and clearance. Future overlays must not consume usable travel. |
| Upper carrier not flat, irregular seam; external service probably printed upright | OBSERVED warp; cause UNCONFIRMED | Design for horizontal print, structural continuity, locating seam; inspect flatness independently of collisions. |
| Original four extra shell screws cannot be used without inserts, which owner deliberately omitted for cost | OBSERVED / OWNER DECISION | Replace shell fastening completely with shared four PCB-mount axes and bottom-fastening architecture. No heat-set inserts. |
| Two additional support bosses feel too tall | OBSERVED concern; actual heights NOT_MEASURED | Replace with insulated screw-mounted support posts from purchased stock; verify common reference plane and unloaded PCB. |
| Temporary long nylon posts from above reduce shell play | OBSERVED | Temporary V4 workaround only; not V5 BOM. |
| Rear audio red plate fastening unsatisfactory; protruding bosses near CV jacks obstruct | OBSERVED | Captured plate with no separate screws, nuts or bosses except original audio jack nuts. |
| MIDI divider webs broke on original V4 | OBSERVED earlier | Incorporate V4.2 common opening; no dividers. |
| V4 audio return interfered; trimmed manually, right overhang reported | OBSERVED earlier | Start from V4.1/V4.2 corrected plate contour, redesign edge capture without reintroducing return collision. |

## 3. Coordinate system and PCB master data (mm)

**Do not mirror or relocate the PCB.** Source X increases towards MIDI/right; source Y increases towards player/front. Installed physical RH coordinates: X right, Y rear, Z up; transform source `(x,y,z)` to `(x,-y,z)` exactly once, correct face winding. Installed Z=0 is top of main PCB. When STLs are bed-normalized, record offsets and rotations in a manifest to reconstruct the assembly; do not mirror on reimport to Blender.

### 3.1 Nominal PCB locations from `v4-parameters.json`

| Parameter | Value |
|---|---|
| Main PCB width × depth × thickness | 197 × 111 × 1.6 |
| PCB mounting hole diameter | 3.5 |
| PCB mounting centers | (5,5), (5,106), (192,5), (192,106) |
| Extra insulating supports | (87,93), (137,93) — inspect underside, no components or solder joints under contact |
| Eight potentiometer axes (Y=56) | X = 59.1235, 74.4025, 89.6815, 104.9605, 120.2395, 135.5185, 150.7975, 166.0765 |
| 16 button axes | X = 69, 81.285714, 93.571429, 105.857143, 118.142857, 130.428571, 142.714286, 155; Y=85 and 101 |
| 16 LED axes | same X as buttons; Y=78 and 94 |
| Two toggle switches | (45.5675,96.335), (32.07375,96.335) |
| Six CV/Gate jack axes | X = 82, 112.3, 122.4; Y=15.8 and 31.4 |
| Four audio jack axes | X = 39.915, 62.4, 140.4, 162.8; Z=8.14; source face planes Y=3.5, 3.535, 3.535, 3.535 |
| Three MIDI axes | Y = 20.3, 44.3, 68.3; Z=10 |
| Seed PCB envelope in source coordinates | X=1.4…52.55, Y=64.7…82.7, thickness 1.115504; nominal Seed PCB top Z=9 |
| Seed BOOT/RESET button centers | (15.895,70.655), (15.895,76.655); nominal top Z=11.7 |
| J7 USB shell center/envelope | (3.57,41.09,1.68); 7.7 × 9 × 3.36 |
| Seed USB shell center relative to Seed PCB top / envelope | (3.97,73.7,1.3175); 7.7 × 11.3 × 3.885; nominal shell top Z≈12.26 |
| SD card reference | center Y=94, X face=0, nominal Z=1.5; card 15 × 11 × 1; ejection travel 2 |
| Volume wheel | center (191.325,91.6); diameter 14, thickness 1; bottom Z=1.5 |
| Headphone axis | (173.6,110.7,2.5) |

These are a convenient snapshot, not an alternative to the complete parameter file. Load all relevant `modeled_component_boxes` and `seed_model_boxes` from the source with provenance; validate against the KiCad and manufacturer data. Old assumptions about Seed seating height, actual USB package, solder and knobs need correction. Do not change original electronic coordinates to make an enclosure fit. Correct erroneous geometric assumptions and document before/after values and evidence.

### 3.2 Old body dimensions and openings to use as regression references

| V4/V4.2 parameter | Baseline |
|---|---|
| Overall source rectangle (x,y,w,d) | (-4,-8.8,203,128.6) |
| Old corner radius / walls / skin | 3 / 2.4 / 2.4 |
| Old PCB clearance / plate clearance | 0.4 / 0.4 |
| Audio hood footprints L / R | (20,-8.8,57,44.8) / (128,-8.8,46.4,44.8) |
| MIDI hood footprint | (177.4,7.5,21.6,74.2) |
| Seed hood footprint | (-4,61,59.7,25.5) |
| Audio / MIDI / Seed inner roof Z | 18.5 / 22 / 16.8 |
| Audio body envelope | 18.2 × 23.53 × 15.67 |
| Audio outer access / reference plug | Ø18 / Ø16 × 30 |
| Corrected audio panel hole / thickness | Ø11.4 / 2; retain stepped jack seating planes; V4.2 archive panel envelope ≈154.4 × 2.035 × 18.4 |
| MIDI body / outer opening | 17 × 20 × 20 at X=179.8; shared opening X≥196, Y=8.8…80.0, Z=-1.5…21.5; joined to wheel niche by CSG margin |
| Wheel niche | Y=80…101, Z=-3…6.6; chamfer 0.6 |
| Headphone opening | source (166.6,108,14,15), Z=-3…8 |
| J7 cut | center Y=41.09, width 16, Z=-2.5…6 |
| Seed cut | center Y=73.7, width 16, Z=6.8…14 |
| microSD cut | source (-5,83,7,22), Z=-0.5…6.5 |
| Pot shaft / nominal top | Ø6 / Z=25 |
| Pot body / old hole | 9.8 × 10.6 × 7 / Ø11 |
| CV body / nominal threaded nose top | 9 × 10.5 × 9 / Z=13.5; old paired clearances and lower-plate hole Ø6.4 |
| Toggle body / shoulder / bushing top | 5.08 × 8.13 × 8.64 / Z=8.64 / Z=14.23 |
| Toggle lever | Ø2.54 × 9.4 nominal, check full swing and installed height |
| Taster cap geometry | nominal square 5, old guide 5.6; old cap top Z=13, stroke 0.25; actual cap protrusion owner estimate 3–4 above deck |
| Existing intake | six 2 × 4.2 slots; Y centers 58,62,66,70,74,78; Z=0.8…5 |
| Old exhaust | five 2 × 15 slots; now extend along Seed sliding lid as feasible |

## 4. V5 master height stack — recalculate, do not blindly copy

The owner has fixed **40.0 mm** as the overall nominal height of the raised enclosure shell, measured from the outside bottom, excluding adhesive feet, protruding controls and decorative relief. All raised areas, the Seed sliding lid and the CV block share that plane. Retain the old low control-plane height only as a baseline until new screw and support geometry is resolved.

With original 3 mm floor, 10 mm lower posts, 1.6 mm PCB and PCB top Z=0:

| Reference | Installed Z | Height above case bottom |
|---|---:|---:|
| Outside bottom | -14.6 | 0.0 |
| Inner floor | -11.6 | 3.0 |
| PCB underside | -1.6 | 13.0 |
| PCB top | 0.0 | 14.6 |
| Old low deck underside (2.4 mm skin) | 6.6 | 21.2 |
| Old low deck top | 9.0 | 23.6 |
| New common roof top | 25.4 | 40.0 |
| New inner roof if 2.4 mm skin | 23.0 | 37.6 |

Consequences: common roof +1.0 mm vs old MIDI (39), +4.5 mm vs old audio (35.5), +6.2 mm vs old Seed (33.8). Old low-to-new-high difference 16.4 mm. A 45° ramp across this full rise would consume 16.4 mm of horizontal space; avoid at tight Poti/CV boundaries. If floor/post/PCB stack changes, recompute all installed Z values and roof plane while preserving 40 mm external height. Do not silently increase case height.

**Explicit V5 port deltas if stack unchanged:**

- Seed opening: Y=64.7…82.7 (old 65.7…81.7; width 18 instead of 16), Z=6.8…17.0 (old top 14, +3). This is the side opening, not an instruction to widen the entire Seed hood. Check actual insertion path, surrounding wall and plug shells; further relief only if needed and reported.
- microSD opening: Z=-2.5…6.5 (old lower boundary -0.5, -2). In absolute bottom height, lower edge 12.1 mm. Verify that PCB/card ejection and a fingertip can access the slot and the remaining wall is sound.
- J7 opening unchanged; preserve tested headphone and volume controls. Port positions follow PCB if stack changes; no arbitrary shifting relative to components.
- MIDI shared opening as V4.2; ensure merged cuts do not alter the successful wheel grip or weaken the outer structure.

### Mandatory conflict check: full control cover at 40 mm

Old nominal pot shaft top is Z=25 (=39.6 mm from bottom). A lid whose outside top is 40 mm and skin is 2.4 mm has inside ceiling Z=23, i.e. **2 mm below the bare shaft**, before knob height, tolerance or switch sweep. At the old toggle reference, bushing top + lever length suggests another possible tight envelope; this sum is not a measured tip height. This is a real nominal design conflict, not a cosmetic issue. Obtain/record actual knob and toggle heights, and test the complete assembled stack. Do not shorten shafts, force the switches, press buttons, or fake a fit. The main 40 mm body is the priority. If the optional full-control cover cannot close within that plane, provide a separately labeled raised-cover option or demonstrate another physically viable geometry; clearly flag the exception for owner decision. Do not increase the permanent body or lower the PCB solely to hide this conflict without review. The optional cover must be genuinely removable and must not obstruct the Seed vents.

## 5. Hardware inventory — owner-purchased stock, labels photographed 2026-12-13

These are package-label quantities and nominal sizes, **not measured dimensions or remaining counts**. Keep standard M3 as the main interface. Sizes `L+6` indicate body length L and external stud length 6 mm per label. Female threaded depth, through/blind bore, material grade, thread pitch, actual head profile and washer thickness are not confirmed.

### 5.1 Metal M3 standoff assortment (680 pcs, gold-colored hex posts)

Label: “M3 hexagonal copper column set-boxed 680 pieces”; visually brass-colored. Treat as metal posts; do not claim exact alloy.

| Type | Nominal size | Label quantity |
|---|---|---:|
| Female/female | M3 × 6 mm | 25 |
| Female/female | M3 × 8 mm | 25 |
| Female/female | M3 × 10 mm | 20 |
| Female/female | M3 × 12 mm | 15 |
| Female/female | M3 × 15 mm | 15 |
| Male/female | M3 × 6+6 mm | 25 |
| Male/female | M3 × 8+6 mm | 25 |
| Male/female | M3 × 10+6 mm | 20 |
| Male/female | M3 × 12+6 mm | 15 |
| Male/female | M3 × 15+6 mm | 15 |
| Screws | M3 × 6 mm | 160 |
| Nuts | M3 | 160 |
| Washers | M3 | 160 |

Screws in photo appear cross-recessed rounded heads; do not assume ISO 7380 dimensions or SW2 tool fit. The two generic M3 label fields are identified as washers and nuts from the visible compartments. No long metal screw is established by these labels. Actual nut thickness and washer thickness must be checked. Old nominal screw head diameter 5.7, height 1.65, recess Ø6.4 × 1.8, nut AF5.5 × 2.4 and washer 0.5 are V4 design values, not verified against this stock.

### 5.2 Black nylon assortment (940 pcs)

| Thread | Male/female body+stud lengths (mm; label quantities in parentheses) | Screws | Nuts |
|---|---|---|---|
| M2 | 5+6 (20), 10+6 (20), 15+6 (20), 20+6 (10) | M2×4 (80) | 80 |
| M2.5 | 5+6 (20), 10+6 (20), 15+6 (20), 20+6 (10) | M2.5×6 (80) | 80 |
| M3 | 5+6 (20), 8+6 (20), 10+6 (20), 15+6 (20), 20+6 (10), 25+6 (10) | M3×6 (100) | 100 |
| M4 | 8+6 (10), 10+6 (10), 15+6 (10), 20+6 (10), 25+6 (10), 30+6 (10) | M4×8 (60) | 60 |

Only male/female nylon posts are shown on the label, not female/female. Do not assume a closed top support surface if the threaded stud faces the PCB. No heat-set inserts, no new specialty components without approval. Adhesive round/rectangular rubber feet are already owned; no dedicated feet mechanism. The owner previously mentioned the PreenFM assembly and other screws, but additional screw lengths are not confirmed in these photos; list any missing hardware separately, never invent availability.

## 6. New fastening architecture — engineering priority

### 6.1 Four main axes, bottom fastening

Owner requirement: use the four existing PCB mounting coordinates to fasten the case in the manner of the PreenFM enclosure, preferably entirely from the bottom through the standoff system. Remove the four old auxiliary tray domes at (5,-4.5), (192,-4.5), (5,115.5), (192,115.5), associated carrier holes and Ruthex inserts. Do not add a different set of four cosmetic top screws to evade the requirement. Prefer stocked metal M3 posts for the structural load path; do not rely on FDM threads in the main assembly. Bottom screws/nuts must be recessed so feet can cover them and the case sits flat.

**Important distinction:** a male/female threaded spacer and a female/female threaded spacer are not clearance-bore sleeves. The available M3×6 screws cannot be assumed to extend through a 10+8 mm stack. Merely chaining the original bottom screw, PCB clamping stud and upper screw does not prove that the upper shell is retained when the lower screw is tightened. Draw the actual captive surfaces and tension/load path. Compare the PreenFM approach to the purchased parts. A viable design might use a bottom-accessible fastener and a positively captured upper threaded element/shoulder, or another demonstrably equivalent mechanical joint. If continuous long fasteners, clearance sleeves or different standoffs are necessary, explicitly identify the required minimal hardware rather than claiming the current kit can do it. Do not drill/modify purchased posts or PCB without approval. No new heat-set inserts.

Provide a dimensioned sectional drawing for EACH axis (H3/right rear especially near MIDI) plus exploded view, screw directions, accessible tools and assembly/disassembly sequence. The four mounts must not clamp against soldered components or bend the PCB. Verify whether differing access due to hood shape changes require local shoulders; use the same hardware where possible. If temporarily using independent mechanical top retention, label it a deviation requiring owner approval, not the finished PreenFM solution. Future acrylic may be mounted independently but is explicitly out of current scope; reserve enough space for later choices without designing or ordering sheets now.

### 6.2 Required stack calculations

For each candidate screw/post pairing and each axis, tabulate actual/nominal:

- Length under head, head diameter/height, recess diameter/depth and residual floor thickness; driver access and screw path.
- All clamped stack thicknesses including floor, PCB, washers, shoulders and any countersinks; bearing surface area, PCB clearances, load path and tolerance extremes.
- Male stud engagement = external stud length minus thicknesses between mating faces; screw engagement = under-head length minus traversed unthreaded thicknesses. Verify full usable threaded depth at both ends, including blind-hole runout and opposite screw intrusion. Require meaningful thread engagement and positive tip-to-tip/bottom clearance under tolerances; justify minimum engagement (prefer at least one nominal diameter for metal when possible, and verify hardware/material limits; do not equate this rule of thumb with strength certification).
- For a shared threaded cavity, compute `usable cavity length - intrusion from end A - intrusion from end B`; independently check each blind bore if ends are separated. A positive nominal sum is not proof of actual bore depth.
- For through-fastening calculate total grip + nut/thread allowance, availability of required length, tip protrusion, and whether standoffs actually have clearance bores. Check no head or stud bottoms out before intended clamping, no loose upper shell, no need to squeeze electronics to close the seam.
- Recompute installed roof, control deck, every opening and support relative to actual PCB stack if any thickness changes.

Old V4 reference only: floor 3, 1.8 mm bottom recess → 1.2 mm remaining; M3×6 screw protrudes 4.8 mm into 10 mm F/F post. A 6 mm stud with PCB 1.6 and two 0.5 washers gives 3.4 mm engagement and nominal 1.8 mm separation if truly shared 10 mm cavity. Old 8 mm upper body + 1 mm washers gave Z=9 deck plane. These numbers **do not** establish a complete shell fastening solution or actual usable depths. A 6 mm supplied screw head may differ from old design. Re-evaluate the residual floor thickness and local reinforcement for V5, keeping screw heads below the bottom plane.

### 6.3 Two middle supports — same datum, not additional PCB fastening holes

Positions (87,93) and (137,93) are supports only. Do not drill PCB. Owner wants them installed from below, with the same bearing height as the four PCB mounts. Eliminate old tall printed supports, internal nut pockets and complicated adjustment scheme. Old nominal support height calculation: 7.4 mm printed boss plus 2 mm nylon screw head = 9.4 mm minimum, only 0.6 mm nominal reserve; actual fit unconfirmed. New target = 10 mm above inner floor if lower post remains 10 mm. Use a stocked 10+6 mm M/F nylon spacer with stud oriented **downward** if feasible, or suitable stocked shorter post + insulating cap/shim; the upper end must be a broad safe nonconductive contact, with no protruding screw. A downward 6 mm stud through 3 mm floor could protrude 3 mm before nut/recess, more with a recess: compute actual retention and flush underside, do not assume it works. Alternatively use a stocked nylon screw into a female-facing-down support if the top stud is safely eliminated by a deliberate approved design. Compare options and specify exact stack and BOM. Do not let any steel fastener touch PCB underside. Verify contact footprint, vias/solder/component heights and tolerances on real PCB. Prefer zero preload/slight safe clearance, never taller than outer mounts. Bottom retention must be independent of electronics, with no protruding fastener interfering with flatness/feet.

## 7. Industrial design: continuous 40 mm Monolith

- One continuous elevated body: rear Audio L and Audio R joined across CV opening/insert; right MIDI region; left connecting fourth shoulder towards the horizontal Seed module. Raised surfaces share 40.0 mm plane, not four separate blocks. Preserve actual asymmetric PCB arrangement: audio/CV rear, MIDI right, Seed horizontal at left further forward, two toggles left/front and button rows forward, eight pots in horizontal row. No controls on vertical front face. Do not use prior chat sketches as CAD references.
- Extend the rear audio mass towards the pots as desired; owner estimated roughly 5 mm of finger space remains at current concept. This is **not** a validated clearance, and must be checked with actual knobs. CV access must remain wide enough with the block removed; no additional screw protrusions. Do not cover jack mouths with a fixed roof.
- Keep low horizontal control deck, raised surfaces continuous, outer corners rounded, coherent radii/facets and as few visible seams as possible. Try a modest common edge treatment (e.g. R3–6 or chamfers) as design parameters, not fixed requirements. Use sloped shoulders where space allows, steep/receding walls at control pinch points. Prefer simple manufacturable surfaces over elaborate individual component pockets. Keep coherent bottom/upper footprint; old 203×128.6 is a baseline, avoid growth unless demonstrably needed; state any deviation.
- Poti 1 at (59.1235,56): V4 Seed hood extends to X=55.7 and begins at Y=61, leaving only about 6.05 mm from Poti axis to nominal top-view near corner (before wall thickness, rounding, knobs and fingers). This is an approximate geometric corner distance from old bounding rectangle, not a measured usable gap. Use the actual 3D Seed and knob envelope; cut back/round/chamfer the upper Seed-side corner, locally recess the side wall or change its slope as required. Check Poti 8 and all others as well. Validate attaching/removing knobs and turning without rubbing. Keep PCB protected and lid guide intact; use smaller suitable knobs only as a stated fallback, not an invented hardware choice.
- Design underside as a rational shell with large shared cavity volumes, smooth transitions and uniform wall thickness where practical. Do not retain obsolete Seed supports, old auxiliary domes, service bosses, audio fastening pillars or unnecessary MIDI connector saddles without justification. Preserve already successful J7 interface. Check all passive component heights and stress paths. Audio jack restraint via separate captured panel. No contact with electronic components except intended insulated PCB supports or verified bearing interfaces.
- Positive locating joint around tray/carrier perimeter (tongue and groove / stepped lap joint). Interrupt and reinforce near ports as required. It must align halves without forcing a warped print together or covering openings; provide tolerance, vertical seating stop and horizontal shear restraint. Ensure no fragile thin rim slivers. Maintain bottom screw access.

## 8. Separate functional parts and operating modes

Target six printable parts, two optional covers; use a single base architecture. Owner does not want extra partial covers or hinge variants.

### 8.1 Main tray and monolithic upper shell

Two primary structural parts, four shared PCB mounting axes, two middle insulating supports. Horizontal control surface, rounded coherent high frame. Clean up all unnecessary V4 fastening holes, including top ones beside PCB mounting positions. The permanent case remains functional with both optional covers removed.

### 8.2 Seed sliding ventilation lid (required)

Full-length removable lid over Seed; flush with 40 mm raised surfaces. Slide in/out along a defined horizontal path towards the player/front, as owner requested. The module itself lies horizontally from the left connector inward; choose rails accordingly, verify extraction direction on real CAD rather than assume long-axis sliding. Side grooves or rebates, positive stop, slight secure retention, no service-screw bosses or hinges. No obstruction of BOOT/RESET; allow module service/removal if the genuine vertical extraction envelope permits. Ensure access to the lid even when neighboring optional covers are present, or define the necessary cover removal order. Extend ventilation slots across previous service area; not logo placement. Preserve bottom/side intake and unobstructed flow. Maintain small vent opening/touch protection, verify minimum webs and no direct pressure on Seed. No unsupported filigree. Define assembly and removal motion; use a grip edge if needed, avoid gratuitous visible notches.

### 8.3 CV/Gate removable block (optional)

A rectangular, hollow, vertically insertable/withdrawable block between rear audio areas. Flush top plane at 40 mm. Grip the exposed **front face from the pot side with thumb and rear face from audio side with fingers**, pull straight up. **No thumb notch, no grip recess, no hinge, no battery-compartment latch, no magnet, no tool or screw.** Ensure these two gripping faces actually remain accessible in the final design (also consider installed audio cables); do not bury them behind a fixed wall. Short lateral vertical guides on left/right, positive depth stop, light anti-rattle retention via localized tapered fit or rounded shallow detent; no full-perimeter press fit and no brittle hooks. Do not create a self-locking dovetail opposing the vertical extraction. Test print guide/rast sample only if useful; choose reasonable starting clearance e.g. 0.25–0.35 mm per side and tune from actual slicer/material. Block must not rest on or contact CV jack noses, nuts or electronics. Open state supports standard plugs and hand insertion; stacking plugs not required. No ventilation required in CV block.

### 8.4 Full control-field removable block (optional)

One additional vertically removable hollow cover for **all** eight pots/knobs, 16 buttons, 16 LEDs and both toggles. No third variant leaving only pots exposed. No additional permanent shell variant. When inserted with CV block, instrument looks like a closed MIDI-controlled monolith; external ports, wheel and headphones remain usable, Seed airflow remains open. When removed, developer mode exposes all normal controls; CV block can remain installed independently or be removed. Use simple guide/locating surfaces and modest anti-rattle retention; no screws or hinges. No inadvertent contact with switches, keys or knobs in any position; allow actual hand extraction without tools. If flush 40 mm is impossible, document the conflict and provide a separate feasible cover geometry as described in §4; do not compromise main enclosure. Optional cover is secondary to mechanical correctness of the base.

**Logo:** large, centered, raised Daisy flower/symbol on the full control-field block, visually centered on that uninterrupted surface (or overall composition if achievable). Earlier idea of logo on CV/Seed cover superseded; avoid offset logo due to cover divisions. One decorative logo, same material relief, suggested 0.4–0.6 mm above surface, verify acceptable line widths and contrast. Roof datum remains 40 mm excluding decorative relief. Use actual project logo asset if available, verify its provenance and record source; if unavailable use explicitly labeled placeholder rather than pass a fabricated symbol as the official one. No interference with ventilation.

### 8.5 Audio stabilizing rear plate (required)

Use corrected V4.1/V4.2 audio geometry as starting point, including measured complaint about the old return and overhang. Original four audio jack nuts/washers still attach panel to the jack noses. The **separate plate has no additional screws or nuts**: capture it form-fit between the assembled tray and upper shell using slots/rebates and solid bearing shoulders. It must resist insertion/extraction forces, both directions, without flexing PCB or shifting into CV pocket. No separate elastic latch necessary if both halves positively capture it; owner wants the plate to fit securely. Remove the old rear fastening holes/pads at X=80.5 and 124.5, Z=16 and all protruding bosses near CV. Ensure axial plate installation over four closed jack holes before closing case; original jack nut tool access and thread engagement remain available. Nominal jack nose length 5.79 minus 2 mm plate = 3.79 mm for washer/nut; verify actual nut stack and seating, do not add plate thickness blindly. Recompute capture dimensions, wall overlap, plug reach and disassembly.

## 9. Later overlay work — deliberately deferred

Acrylic/Paper/Acrylic is **not a V5-first-prototype deliverable**. The owner wants no sheet design/order or paper-change engineering at this stage because the final contour can change again. Preserve the concept as a future possibility, keep the low control deck practical, and record relevant dimensions. Old planned 1+0.15+1 = 2.15 mm stack would leave roughly 0.85–1.85 mm protrusion from owner-estimated 3–4 mm; not a measured result. Do not create production SVGs or make mechanical success depend on overlays. Confirm switches accept original nuts on the intended printed surface without bending components, check CV retention and full button travel on the bare prototype. Defer Knurlie strategy until appropriate, without allowing future overlay assumptions to compromise main case retention.

## 10. Mechanical and print validation — required for actual exported STLs

### 10.1 CAD verification

- Create machine-readable `v5-parameters.json` with status/provenance, master datum and before/after V4 comparison. Keep actual source component boxes; do not regenerate positions from pictures. Generate from parameters, no hand-edited STL as source of truth.
- Verify every PCB/control landmark, all fastener centers, jack axes, wheel niche, Seed board and all ports. Test right-handed orientation and mirrored negative control. Check assembly transforms, mm units and bed-normalization round trip. No scaling.
- Audit full PCB+component envelope against both shells, every cover and rear plate, including wires, protruding solder/pins and conservative hardware tolerances. Explicitly test Seed at nominal and plausible higher seated positions; label assumed tolerance range. Check all motions: lower/upper fastening, rear plate axial insertion, cover extraction, knob push/pull and rotation, all switches, all caps, SD eject, USB/microSD/headphone and wheel. No physically inaccessible captive nuts, blind fasteners or blocked tools.
- Use real plug body and cable strain-relief envelopes, not just metal plug tip. Check both USB ports separately. For CV use six standard plugs simultaneously, straight and representative angled if available; stacking not required. Include finger approach paths especially Poti 1 and CV block removal, and note conservative finger envelope dimensions and limitations. Validate independent optional cover combinations. Audit vents and thermal path; actual temperature not measured.
- Compute interference and minimum clearances on the exported mesh assembly. Classify intentional contacts separately from prohibited collision. Do not report only an aggregate number of checks. Provide region-by-region minimum clearances, failure cases, and negative controls that actually fail (old Seed bosses/old tight fit, old thin MIDI webs, old rear panel blockage, invalid screw stack or mirrored mesh). Use appropriate evidence rather than claiming old models prove current fit.
- Watertight, outward-oriented, positive-volume printable solids; no nonmanifold edges, accidental separate components, self-intersections or zero-thickness parts. Inspect layer slices and meaningful minimum wall thickness. Prior V4.2 residuals: wheel lip 0.45 mm, dome-clearance rim slivers, 0.15×8.7 mm Seed strip, upper SD 0.1 mm and J7 0.6 mm strips. Resolve obsolete geometry and inspect remaining thin functional areas without sacrificing successful access. No load-bearing single-line features; prefer >=2 extrusion lines (rough starting 0.8–1.0 mm) and robust walls for clips/rails; actual slicer test controls.

### 10.2 Blender API / visual review

Use available Blender API or `bpy`/headless CLI on owner machine. Import actual exported STL meshes, apply manifest offsets, render without mirroring. Load actual PCB CAD/mesh where available; if using simplified component envelopes, label them. Provide top, front, rear, left, right, bottom and 3/4 views, exploded assembly and section views through main fastener axis, Poti 1, Seed cavity/USB, support posts, CV block guides and rear panel capture. Render developer mode and fully closed MIDI mode; independently show CV cover removed/installed, full control cover and Seed lid removed/slid. Include representative plugs and knobs. Mark any unverified envelope or height conflict clearly. Render neutral matte finish (anthracite is only a suggested visual color; actual material/color not fixed). Compare visually with owner prototype photographs. The independent Blender check is complementary, not a substitute for dimensional or mesh tests. If the API is unavailable, attempt local Blender CLI and report the limitation and what was checked.

### 10.3 Bambu Studio / fabrication

Target Bambu Lab X2D, 0.4 mm nozzle, horizontal tray and horizontal upper-shell major plane. Avoid upright long carrier print; choose a lying print orientation with documented support access, especially within closed shoulders. Verify bed fit including brim/margins. Inspect top/bottom orientation, visible surfaces, bridges, support removal, narrow walls, seam, grooves and print order. No supports trapped permanently. Slice all actual STLs with available X2D profile; initial 0.20 mm layer is a practical test starting point, not locked. Existing PLA/PLA+ may be used for dimensional trials if owner agrees; final polymer and profile not yet decided. Record material/profile, wall count, supports, estimated time/filament and warnings; avoid assuming the old external material or upright orientation was verified. Check Classic/Arachne where thin features are relevant. Export positioned 3MFs if practical; actual STLs mandatory. No printing or publishing G-code as validated printer job without owner authorization.

### 10.4 Minimal remaining physical measurement requests

Do not burden the owner with a full remeasurement campaign; use existing data and request only measurements that change a critical decision:

1. Actual screw head Ø/height, washer thickness, actual metal and nylon body lengths, 6 mm stud length and usable female bore depths (probe with a known screw/caliper without forcing); whether F/F threads communicate, plus available longer M3 screws if any. Determine actual PreenFM fastening details.
2. Installed Seed PCB/USB maximum height above main PCB and local tall pins near old bosses; verify seated state.
3. Actual preferred pot knob diameter and height when installed, highest bare shaft, full toggle envelope, and Poti 1 available clearance. This resolves the 40 mm optional-cover conflict. Measure button protrusion and travel if convenient.
4. Check underside PCB support contact spots and audio jack nut/washer stack if CAD cannot establish safely.

If measurements cannot be supplied immediately, proceed with a clearly parameterized provisional prototype, flag unresolved fastener and cover issues, and do not claim fit acceptance. Owner performs all real connector insertion, thermal, use and print tests.

## 11. Deliverables and acceptance gates

Produce in `hardware/desktop-case/v5/` (names may be adapted if documented):

| Deliverable | Required content |
|---|---|
| `README.md` / `V5.md` | design, exact BOM from stock, assembly, optional modes, measurements and open issues |
| `v5-parameters.json` | numeric parameter source, provenance, tolerance and evidence status; old→new changes |
| `build_v5.py` (or equivalent) | reproducible parametric CAD generator, dependencies and commands |
| `validate_v5.py` | independent tests of actual exports and assembly |
| `print/tray.stl` | printable lower shell |
| `print/carrier.stl` | continuous monolithic upper shell |
| `print/seed-slide-cover.stl` | ventilated required service cover |
| `print/cv-cover-block.stl` | optional vertical insert |
| `print/control-cover-block.stl` | optional full-control cover, label raised/conditional geometry if needed |
| `print/audio-rear-panel.stl` | captured panel |
| `manifest.json` | units, source commit, print and installed transforms, SHA-256 per file |
| `validation.json` + readable report | actual tests, clearances, failure/deviation list, screw stack and BOM, real-fit NOT_MEASURED |
| Blender assembly/renders | actual STL-based views and cross-sections, local scene if appropriate; do not redistribute restricted vendor assets |
| Slicer evidence / optional 3MF / ZIP | actual build plate checks, profiles, print orientation, source hashes and package |

A separate fit coupon is optional only for a critical rail/detent or seam uncertainty. No large coupon campaign or diversion into alternative product concepts. If exact hardware is unresolved, provide first-pass STLs with explicit prototype limitations and do not state that the geometry is ready for final print. Show the owner the design and any deviations (especially the fastening path or the optional lid exceeding 40 mm) before spending material. Do not silently omit the sixth optional part; deliver an honest conditional/raised option or a documented blocker if physically impossible from known measurements.

**Acceptance:** common 40 mm main raised roof; correct real PCB orientation and unchanged control centers; no obsolete insert/boss architecture; mechanically credible bottom-fastened joint with explicit stack and inventory compatibility (or flagged blocker); two safe same-height support contacts; enlarged Seed and SD openings; preserved J7/headphone/wheel; ergonomically checked Poti 1; modular independent covers and captured audio plate; horizontal-print-compatible STLs; evidence from real mesh and slicer review; no unsupported claim of physical verification.

### Final handover to owner / Codex reviewer

Summarize: what was built, exact fasteners needed and confirmed availability, deviations from V5 constraints, numerical clearances, actual commands/results, what remains `NOT_MEASURED`, files/renders and proposed next real fit tests. Explicitly distinguish label-based stock from measured thread depths. Do not merge a mechanically unresolved design as final production geometry. Preserve the existing V4 packages. The first V5 draft is a design/fit prototype, not a release.