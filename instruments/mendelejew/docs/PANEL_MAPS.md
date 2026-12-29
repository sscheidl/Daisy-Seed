# MENDELEJEW on the Seed3 Desktop Kit: panel maps A and B

Status: **proposal, waiting for the owner's choice.** Both maps are in firmware 0.1.0, so they can
be compared on the kit with one image. Nothing here has been tried on hardware: every behaviour
below is host-tested (`tests/test_product.cpp`, `tests/test_firmware.cpp`) and **NOT MEASURED** on
the kit. The production panel and the CV/Gate mapping stay on HOLD until the choices in
[section 8](#8-what-the-owner-decides) are made.

The two maps differ in one thing only: whether SW17 selects a second pot page.

| | Map A, one page | Map B, Play / Edit |
| --- | --- | --- |
| Idea | The kit is a playing surface; detailed edits come from the app | Hands-on sound design on the kit |
| Pots | One page, always | Play page and Edit page |
| SW17 | Reserved, no function | Play / Edit |
| Everything else | identical | identical |

Map B's Play page is map A. Leaving SW17 in the Play position is therefore map A; the product
parameter `panel_map` (`a` / `b`, default `b`) only decides whether SW17 is read at all.

## 1. Map A (one page)

```
 POTS   VR1        VR2         VR3           VR4        VR5          VR6       VR7     VR8
        Bow level  Blow level  Strike level  Geometry   Brightness   Damping   SPACE   Volume

 KEYS   S1   S2   S3   S4   S5   S6   S7   S8        one octave of C major from C4
        C    D    E    F    G    A    B    C         LED D1..D8: key held

        S9   S10     S11     S12      S13  S14  S15  S16
        -    Oct -   Oct +   Freeze   -    -    -    Panic (on release)
        D9   D10     D11     D12      D13  D14  D15  D16
        off  below   above   Freeze   note sources   silenced
                                      (SW18)

 SW17   reserved (not read)
 SW18   up: MIDI + kit        centre: MIDI + CV + kit        down: CV + kit

 JACKS  CV IN 1   pitch, 1 V/oct        GATE IN 1   note on/off for CV IN 1
        CV IN 2   Brightness offset     GATE IN 2   Freeze while high
        CV OUT 1, CV OUT 2   reserved, inactive
        USB (J7)  MIDI in, control app  DIN MIDI IN  notes, wheel, CCs
        AUDIO OUT L/R
```

S9 + S16 held together for 5 s: the shared bootloader entry (`common/bootloader`).

## 2. Map B (Play / Edit)

```
 SW17 = Play (D9 off)
 POTS   VR1        VR2         VR3           VR4        VR5          VR6       VR7     VR8
        Bow level  Blow level  Strike level  Geometry   Brightness   Damping   SPACE   Volume

 SW17 = Edit (D9 lit)
 POTS   VR1         VR2        VR3      VR4        VR5          VR6            VR7       VR8
        Bow timbre  Blow flow  Mallet   Position   Blow timbre  Strike timbre  Contour   Volume

 KEYS, LEDS, SW18, JACKS   as in map A; D9 shows the Edit page
```

Volume is on VR8 on both pages and stays attached through a page change.

Which physical position of SW17 is Edit is **NOT MEASURED**: the firmware takes
`tog_sw17.Pressed()` as Edit; the first hardware session records which way that is, and the
constant is turned round if the labelled position should be the other one.

## 3. Controls in detail

### Pots

| Pot | A / B Play | B Edit | Range | Start value |
| --- | --- | --- | --- | --- |
| VR1 | Bow level | Bow timbre | 0..100 % | 0 % / 50 % |
| VR2 | Blow level | Blow flow | 0..100 % | 0 % / 50 % |
| VR3 | Strike level | Mallet | 0..100 % | 80 % / 50 % |
| VR4 | Geometry | Position | 0..100 % | 20 % / 30 % |
| VR5 | Brightness | Blow timbre | 0..100 % | 50 % / 50 % |
| VR6 | Damping | Strike timbre | 0..100 % | 75 % / 50 % |
| VR7 | SPACE | Contour | 0..100 % | 50 % / 100 % |
| VR8 | Volume | Volume | 0..100 % | 100 % |

* **Damping** has the plug-in's sense: clockwise is more damping, a shorter sound.
* **SPACE** in this dry build is the stereo spread and the raw-exciter blend of the voice (the
  lower part of the pot's travel does most of it). The reverb half of SPACE needs the wet
  composition (step 4 of the work order); the voice already hands the value to the effect slot.
* The parameters without a pot (Coarse, Fine, Velocity amount, MIDI channel, panel map, CV
  trims and depth) are set over the SQ protocol. Until the shared app has MENDELEJEW pages,
  `sequencers/step-seq/tools/sq_probe.py` does it from the command line, for example
  `python sequencers/step-seq/tools/sq_probe.py set mendelejew-voice coarse -12`.

**Pickup, per parameter.** A pot writes its parameter only after it has reached the stored value:
it crossed it, or came within 2 % of it. From then on it follows, with a hysteresis of 0.4 % of
the travel against noise. A pot that stands still never writes.

| Event | Effect on the pots |
| --- | --- |
| Power-on | Every parameter keeps its start value; every pot has to pick its parameter up |
| Page change (map B) | VR1..VR7 are off their parameters until they pick the new ones up. VR8 stays attached. The values of the page that was left are kept |
| A parameter changes from MIDI CC or the app | Only the pot of that parameter is taken off and has to pick it up again. The latest change wins |

Open for the review: at power-on the sound is the start patch, not the pot positions. If the
kit should come up with the pots as they stand, that is one line in `src/panel.h`.

### Keys and LEDs

| Key | Action | LED |
| --- | --- | --- |
| S1..S8 | C D E F G A B C from C4, velocity 100, shifted by the octave | D1..D8 bright while held |
| S9 | none (part of the bootloader chord) | D9: Edit page (map B), else off |
| S10 | Octave down, to −2 | D10: dim at −1, bright at −2 |
| S11 | Octave up, to +2 | D11: dim at +1, bright at +2 |
| S12 | Freeze on/off | D12 bright: Freeze is in effect, from S12, the app **or** GATE IN 2 |
| S13..S15 | none, free for the review | D13..D15: one lit, the SW18 position |
| S16 | Panic, when released | D16 bright while the voice is silenced |
| S9 + S16, 5 s | Bootloader entry; never a panic, whether completed or let go | |

* **Held keys and octave changes.** A key keeps the note it started. Its release ends that key
  and nothing else, also when another key reaches the same note after an octave change.
* **Freeze** acts on the reverb of the wet composition. In this dry build S12, D12 and
  GATE IN 2 work as described and move the Freeze parameter, but nothing audible follows.
* **Panic** fades the output out within 0.5 ms, releases every key of every source, centres the
  pitch wheel and rebuilds the voice (no tail). The CV gate has to fall before it plays again.
  MIDI CC 120 does the same. D16 is also lit while the firmware recovers from a DSP fault.
* **Power-on LEDs.** D1..D12 off (D9 lit if SW17 stands on Edit in map B), exactly one of
  D13..D15 lit, D16 off. D16 alone, blinking at 2 Hz, with no sound: the image could not start.
* LEDs are written by the main loop over I2C, never in the audio callback.

### SW18: note sources

| SW18 | Sources that play | LED |
| --- | --- | --- |
| up | USB MIDI, DIN MIDI, kit keys | D13 |
| centre | USB MIDI, DIN MIDI, CV + gate, kit keys | D14 |
| down | CV + gate, kit keys | D15 |

* The kit's keys play in every position.
* **Parameters are independent of SW18**: MIDI CCs and the app move parameters in every
  position, also with SW18 down.
* **Switching a source off** releases its keys at once. If another source still holds a key,
  that key takes over without a new strike; otherwise the gate closes.
* **Switching CV on with GATE IN 1 already high** plays nothing: the gate has to fall and rise.
* **Switching MIDI off** centres the pitch wheel.
* CV IN 2 and GATE IN 2 are read only while CV is on (centre, down). With SW18 up, nothing that
  is plugged into the jacks, or left open, can move the sound.

## 4. Note sources and priority

MENDELEJEW has one voice. Four sources can hold keys: USB MIDI, DIN MIDI, the kit, CV/gate.

* **Keys are held per source.** The same MIDI note from USB, DIN and the kit are three keys; a
  release ends only the key of its own source.
* **Last accepted onset sounds.** Every onset strikes again, as in the plug-in (one closed
  quantum of 0.5 ms before the strike if the gate was open).
* **Release:** if the released key was sounding, the most recent key still held takes over,
  from whichever source, without a new strike. Otherwise nothing audible changes.
* At most 16 keys are remembered; a 17th forgets the oldest.
* **Pitch wheel:** one value for the voice, ±2 semitones, from the last wheel message of a MIDI
  source that is switched on. It returns to the centre when MIDI is switched off, when the
  source that moved it last goes away (USB unplugged, MIDI channel changed) and on panic. It
  bends whatever sounds, CV and kit keys included.
* **CC 123** (All Notes Off): every key of every source goes up; the sound rings out.
* **Queue overflow:** a release that finds the command queue full becomes All Notes Off after
  everything queued before it. A note cannot hang; the counter is in the diagnostics.

## 5. MIDI

| Item | Behaviour |
| --- | --- |
| Inputs | USB MIDI (J7, device) and DIN MIDI IN, both always open |
| Channel | Product parameter `midi_channel`: 0 = omni (default), 1..16. Applies to notes, wheel and CCs of both inputs. Changing it releases the MIDI keys and centres the wheel |
| Note On | Velocity 1..127 sets the strike strength through `velocity` (Velocity amount, default 50 %) |
| Note On, velocity 0 | A release |
| Pitch bend | ±2 semitones |
| CC 21, 22, 23, 24 | Geometry, Brightness, Damping, Position (0..127 over 0..100 %) |
| CC 33 | Volume |
| CC 91 | SPACE |
| CC 123 | All Notes Off |
| CC 120 | All Sound Off: panic |
| SysEx | SQ protocol (control app, `sq_probe.py`) and the shared bootloader request, USB only |
| Not in this prototype | MIDI out, Thru, USB host, program change, sustain pedal |

## 6. CV and gate (proposal, calibration NOT MEASURED)

| Jack | Function | Details |
| --- | --- | --- |
| CV IN 1 | Pitch, 1 V/oct | 0 V = C4 (MIDI 60). Followed continuously while its key sounds: slides arrive as slides |
| GATE IN 1 | Note on / off | Rising edge: a key at the pitch of CV IN 1, velocity 100. Falling edge: release |
| CV IN 2 | Brightness offset | Added to the Brightness of the pots/app, never written back. ±5 V is ± `cv_bright_depth` (default 50 %) of the range; 0 V and an open jack are neutral, with a dead zone of ±0.1 V |
| GATE IN 2 | Freeze, momentary | Freeze is in effect while the gate is high **or** the Freeze parameter is on. The gate never changes the parameter, so S12 and the app keep their state |
| CV OUT 1, 2 | Reserved | Written once at start-up (DAC code 0) and never again, not on panic either |

**Nominal scaling.** The firmware takes the ADC reading times 5 as volts, like the other firmware
in this repository, and 12 semitones per volt. That is a starting point, not a measurement.

**Calibration** (two product parameters, set from the app or `sq_probe.py`, no new image):

1. Reference: **0 V = C4**. Apply 0.000 V, hold the gate high, read the pitch with a tuner, set
   `cv_pitch_trim` (cents, ±100) until C4 is in tune.
2. Scale: apply **+2.000 V** (C6, the two-octave span). Set `cv_scale_trim` (cents per octave,
   ±100) until C6 is in tune. Check +1.000 V (C5).
3. **Target:** within ±10 cents at 0 V, 1 V and 2 V. Record the three readings and both trims.

The trims are not stored: they return to 0 at power-on until the owner approves storage.

**Gate timing.** Gates are read once per audio callback (1 ms). Test target: pulses of **5 ms
high, 5 ms low** each produce one note, none is lost, none doubles. Host-tested with exactly that
pattern; on the kit NOT MEASURED. Expected latency from edge to strike: up to 1 ms for the
callback plus 0.5 ms for the closed quantum if the gate was open.

**A CV edge and a gate edge at the same time.** The pitch input is low-pass filtered by the
kit's control reader; a sequencer that sets CV and gate in the same instant may start the note a
few cents off for the first milliseconds, then it is on pitch because the CV is followed.
Whether that is audible is for the hardware session.

## 7. Three tasks to try on each map

Each task is done once on map A (SW17 left on Play, or `panel_map a`) and once on map B.

**Task 1: play and shape a sound on the board alone.** SW18 up, nothing connected but audio.
1. Power on: D13 lit, no sound. Play S1..S8: struck notes, D1..D8 follow the keys.
2. Turn VR3 (Strike level) down past 80 % and back: nothing changes until the pot reaches 80 %,
   then it follows.
3. Bring VR1 (Bow) up from zero, hold S1: a bowed tone. Shape it with VR4..VR6.
4. S11, then S8: an octave higher, D11 dim. S10 twice: an octave below the start, D10 dim.
5. Map B only: SW17 to Edit (D9 lit). Move VR1 (Bow timbre) and VR3 (Mallet). Back to Play:
   the levels are where they were left, and VR1/VR3 have to be picked up again.
6. S16: the sound stops at once. Question: is one page enough, or is Edit used all the time?

**Task 2: tweak a sound while playing over MIDI.** SW18 up, a keyboard on USB or DIN.
1. Hold a chord of three notes: the last one sounds; releasing it falls back to the previous
   one without a new strike.
2. While playing with one hand, turn Geometry, Brightness and Damping with the other.
3. Send CC 22 (Brightness) from the keyboard, then touch VR5: the pot does not jump the value
   back; it takes over once it reaches the value the CC set.
4. Play a kit key under a held MIDI note, release in both orders.
5. Question: are the eight Play parameters the right ones to have under the hand while playing?

**Task 3: play a tuned voice from a CV sequencer.** SW18 centre or down, CV and gate patched.
1. Calibrate as in section 6. Run a two-octave sequence: record tuning at three points.
2. Slide the CV with the gate high: the pitch slides, no new strike.
3. Patch an LFO into CV IN 2: Brightness moves around the pot's value; pull the cable: back to
   the pot's value. Send a gate into GATE IN 2: D12 lit while high.
4. Move SW18 to up while a gate is high: the CV note stops. Back to centre: silent until the
   next gate.
5. Question: is one key (pitch + gate) per CV pair the right use of the four jacks?

## 8. What the owner decides

| # | Decision | Proposal |
| --- | --- | --- |
| 1 | Map A or map B | B as the hands-on starting point |
| 2 | Is one diatonic octave with S10/S11 enough, or is a chromatic surface wanted? | Diatonic; a chromatic alternative would take S9..S16 as the black keys' row and move octave, Freeze and panic to chords |
| 3 | S13..S15 | Free. Candidates: exciter mutes, start-patch recall, velocity for the kit keys |
| 4 | Power-on: start patch or pot positions | Start patch with pickup (as now) |
| 5 | CV IN 1 reference and span | 0 V = C4, calibrated over 0..+2 V |
| 6 | CV IN 2 target and depth | Brightness, ±50 % at ±5 V |
| 7 | GATE IN 2 | Momentary Freeze (audible only in the wet composition) |
| 8 | Storage of the trims and of the last patch | Not stored in this prototype |

## 9. Acceptance tests for the panel gate

All rows are **NOT MEASURED**. They become the panel part of `HARDWARE_TEST.md` once a map is
chosen.

| # | Test | Pass when |
| --- | --- | --- |
| P1 | Power-on with all pots at arbitrary positions | Start patch sounds; no parameter moves until its pot is picked up |
| P2 | Each pot through its travel on each page | Its parameter and no other follows; no zipper noise or jumps |
| P3 | Page change with pots standing still (map B) | No parameter changes; D9 follows SW17 |
| P4 | CC, then the pot of the same parameter | No jump back; pickup at the CC's value |
| P5 | S1..S8 at octaves −2..+2 | Correct notes; every release ends its own note; LEDs follow |
| P6 | S12, GATE IN 2 | D12 shows the effective Freeze |
| P7 | S16 during a long tail | Silence within one callback, no click judged disturbing, D16 flashes |
| P8 | S9 + S16 for 5 s, and released after 3 s | Bootloader only after 5 s; never a panic |
| P9 | SW18 in three positions with all four sources connected | Sources as in the table; keys of a disabled source stop |
| P10 | CV tuning at 0, 1, 2 V after calibration | Within ±10 cents; trims recorded |
| P11 | Gate pulses 5 ms / 5 ms, 100 pulses | 100 notes |
| P12 | CV IN 1/2 open, SW18 centre | No drift of pitch or Brightness; idle readings recorded |
| P13 | CV OUT 1/2 at start-up, while playing, after panic | Constant level; value recorded |
