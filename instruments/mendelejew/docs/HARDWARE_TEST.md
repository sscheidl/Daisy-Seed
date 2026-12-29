# MENDELEJEW 0.1.0 (dry): hardware test sheet

As of 2026-12-23. Every row is **NOT MEASURED** until the owner carries it out on the kit and
reports the result. The agent does not flash; flashing only when the owner has put the kit into
the bootloader and asked for it ([FLASHING.md](../../../docs/FLASHING.md)).

Image: the candidate `firmware/mendelejew/0.1.0+4a15eb7/Mendelejew-v0.1.0.bin` of the main
checkout, SHA-256 `211f7d59344136d60868b50262e17314516c1890c881b093fd76d797843f9a29`. Quote
the SHA-256 with the results. Before flashing:
`python scripts/check-firmware.py <bin>`.

Reading the counters: `python sequencers/step-seq/tools/sq_probe.py stats` (and `reset-stats`),
kit connected over USB (J7). Parameters without a pot:
`python sequencers/step-seq/tools/sq_probe.py set <component> <key> <value>`, components
`mendelejew-voice` and `mendelejew`. Enumerations take their index: `set mendelejew panel_map 0` is map A,
`1` is map B.

## A. Dry hardware gate

Pass condition of the work order: callback peak at most **70 % of the callback period**
(336,000 of 480,000 CPU cycles per 1 ms callback) and **zero deadline misses**.

| No. | Check | Expectation (not a measurement) | Result |
| --- | --- | --- | --- |
| D1 | Power-on | One of D13..D15 lit after the start-up; no click, no sound. D16 blinking alone means the image refused to start | NOT MEASURED |
| D2 | Start-up time until the LEDs appear | Short; the sample tables are expanded first. Record the time | NOT MEASURED |
| D3 | S1..S8 | Struck notes C4..C5 on both channels, D1..D8 follow | NOT MEASURED |
| D4 | Channel order: `position` and SPACE around 45 % | Stereo image as in the plug-in (left = plug-in left) | NOT MEASURED |
| D5 | USB MIDI: notes, velocity, pitch wheel ±2 semitones | Plays; wheel bends | NOT MEASURED |
| D6 | DIN MIDI: the same | Plays | NOT MEASURED |
| D7 | CC 21, 22, 23, 24, 33, 91 | Geometry, Brightness, Damping, Position, Volume, SPACE | NOT MEASURED |
| D8 | CC 123 and S16 | Keys released; S16 silences at once | NOT MEASURED |
| D9 | Worst-case patch for CPU: Bow, Blow and Strike at 100 %, Damping 0 %, Brightness 100 %, Geometry swept, fast repeated notes over the whole keyboard, wheel moved, pots turned; 2 minutes. Then `stats` | Callback peak ≤ 336,000 cycles; deadline overruns 0 | NOT MEASURED |
| D10 | The same with notes 84..108 | As D9 | NOT MEASURED |
| D11 | Queue and loss counters after D9 | Notes dropped 0, queue overflow 0; record queue high water | NOT MEASURED |
| D12 | Free stack after D9 | Clearly above 0; record | NOT MEASURED |
| D13 | `dsp_recoveries` after D9 (`sq_probe.py params mendelejew`) | 0 | NOT MEASURED |
| D14 | 10 minutes idle and 10 minutes of playing | No dropouts, no stuck notes, counters as before | NOT MEASURED |
| D15 | Listening comparison with the installed plug-in `Mendelejew.vst3` 0.1.4 (the pinned version) at SPACE ≤ 60 %: default patch, a bowed, a blown and a struck patch | Same character and tuning; describe differences | NOT MEASURED |
| D16 | Output level and noise with no key held | Record | NOT MEASURED |
| D17 | S9 + S16 for 5 s | Bootloader waits (DFU device). The SysEx request is host-tested only; no tool sends it for this product yet | NOT MEASURED |

If D9 or D10 fail on the peak: report the number. The first remedy to try is moving the voice
state from SDRAM to RAM_D2 ([CONTRACT.md](CONTRACT.md), section 5).

## B. Panel (after the owner has chosen a map)

Rows P1..P13 of [PANEL_MAPS.md](PANEL_MAPS.md), section 9. To record in any case:

| No. | Check | Result |
| --- | --- | --- |
| B1 | Which position of SW17 lights D9 (Edit) | NOT MEASURED |
| B2 | Which position of SW18 lights D13, D14, D15 | NOT MEASURED |
| B3 | The three walkthrough tasks on map A and on map B, and the choice | NOT MEASURED |

## C. CV and gate (HOLD until the mapping is confirmed)

| No. | Check | Expectation (not a measurement) | Result |
| --- | --- | --- | --- |
| C1 | CV IN 1 at 0 V, 1 V, 2 V with the gate high, trims at 0 | Record the three pitches in cents against C4, C5, C6 | NOT MEASURED |
| C2 | After calibration (`cv_pitch_trim`, `cv_scale_trim`) | Within ±10 cents at all three; record the trims | NOT MEASURED |
| C3 | Gate pulses 5 ms high / 5 ms low, 100 pulses | 100 notes | NOT MEASURED |
| C4 | CV slide with the gate high | Pitch follows, no new strike | NOT MEASURED |
| C5 | CV IN 2: open, 0 V, ±5 V | Neutral when open and at 0 V; Brightness moves by ± the depth | NOT MEASURED |
| C6 | GATE IN 2 | D12 lit while high | NOT MEASURED |
| C7 | SW18 changed while a gate is high | CV note stops; no note until the next rising edge after CV is on again | NOT MEASURED |
| C8 | CV OUT 1 and 2: at start-up, while playing, after S16 | Constant; record the voltage | NOT MEASURED |
| C9 | Open CV and gate jacks with SW18 in the centre, 5 minutes | No notes, no drift | NOT MEASURED |

The agent enters reported results with the date as MEASURED here and in
[VALIDATION.md](VALIDATION.md).
