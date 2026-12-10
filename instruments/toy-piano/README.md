# Toy Piano v0.4

Project ID: `toy-piano` · [All instruments and effects](../../README.md)

Playable C++ firmware for the **Electro-Smith Seed3 Desktop Development Kit**:
16 independent key voices, button LEDs, two AD envelope controls and **USB-MIDI**.
Audio runs at 48 kHz, with the same mono signal on both outputs and headphones.

The hardware diagnostic suite is maintained separately in
[sscheidl/Daisy-Seed3-Desktop-Diagnostics](https://github.com/sscheidl/Daisy-Seed3-Desktop-Diagnostics).

## Playing

Separate modular products: [Toy Piano + Ambient Reverb](docs/AMBIENT.md),
`make PROJECT=toy-piano-ambient`, [Toy Piano + Tape FX](docs/TAPE.md),
`make PROJECT=toy-piano-tape`, the research build [Toy Piano + FV-1 interpreter](docs/FV1.md),
`make PROJECT=toy-piano-fv1`, the [filter test build](docs/FILTER.md), `make PROJECT=toy-piano-filter`, and
[Toy Piano on Cumulonimbus](docs/CUMULONIMBUS.md) (Clouds granular FX + Torus reverb, two pages with pickup),
`make PROJECT=toy-piano-cumulonimbus[-32][-profile]`. Each has its own version, controls and image;
the v0.3 controls below still describe the original `toy-piano` target.

| Button | Note | MIDI note | Button | Note | MIDI note |
| --- | --- | --- | --- | --- | --- |
| S1 | C4 | 60 | S9 | C5 | 72 |
| S2 | D4 | 62 | S10 | D5 | 74 |
| S3 | E4 | 64 | S11 | E5 | 76 |
| S4 | F4 | 65 | S12 | F5 | 77 |
| S5 | G4 | 67 | S13 | G5 | 79 |
| S6 | A4 | 69 | S14 | A5 | 81 |
| S7 | B4 | 71 | S15 | B5 | 83 |
| S8 | C5 | 72 | S16 | C6 | 84 |

S1–S8 form the first row; S9–S16 form the second. S8 and S9 intentionally play
C5 using independent voices. Edit [src/config.h](src/config.h) to change the mapping.

* **VR1 (since 0.5):** transposition of all voices, continuous −24 to +24 semitones; the centre has a small
  detent at the original pitch. Turning it also bends notes that are sounding.
* **VR2:** attack, 2–300 ms; left is shorter (VR1 before 0.5).
* **VR3:** decay, 50–3000 ms; left is shorter (VR2 before 0.5).
* Attack and decay mappings are logarithmic. The ADC uses 32× oversampling; PotFilter adds
  20 ms smoothing and hysteresis. Changes apply to the next strike. Active
  envelopes retain their times to avoid parameter jumps.
* Each press triggers a one-shot AD envelope. Releasing does not interrupt it;
  holding provides neither sustain nor repeat. A key held at startup triggers
  about 7 ms after audio starts.
* LEDs D1–D16 follow the debounced keys independently of the envelope.
* **USB-MIDI over J7:** incoming notes use 16 additional voices with velocity;
  S1–S16 transmit notes on channel 1. See [MIDI](docs/MIDI.md).
* **DIN MIDI in (since 0.5):** notes, CC1, aftertouch and clock from the 5-pin MIDI input are handled like USB;
  SysEx (editor, bootloader request) works only over USB. Keys are not sent to DIN.
* **Modulation (v0.3):** the [Mod on Daisy](../../modules/mod-on-daisy/) 8×8
  matrix modulates the targets below; see [Modulation](#modulation-v03).
* VR4–VR8, toggle switches, SD and audio inputs have no musical function.
  CV 1/2 and Gate 1/2 are matrix sources and sync inputs. **RV1** is the separate
  analog headphone volume control, not VR1.

The sound is a sine with a quiet second harmonic (12%). Retriggering preserves
phase and envelope level. Fixed scaling and a soft limiter below 0.8 protect
against digital clipping; single notes are relatively quiet. S8/S9 have separate
phases, so their fundamentals can partially cancel when played together.

## Modulation (v0.3)

Toy Piano is the development environment of the
[Mod on Daisy](../../modules/mod-on-daisy/) matrix. Its columns:

| Column | Target | Applies to | Depth 100 means |
| --- | --- | --- | --- |
| 0 | Pitch | each voice (vibrato, Poly AT bends) | ±2 semitones |
| 1 | Level | each voice (tremolo, Poly AT swells) | ±100 % gain (0–2×) |
| 2 | Harmonic | each voice | ±0.5 second-harmonic weight (range 0–0.5) |
| 3 | Attack | next strike (latched) | the full pot range |
| 4 | Decay | next strike (latched) | the full pot range |
| 5–7 | — | free for experiments | greyed out |

* Rows (sources): LFO 1, LFO 2, Random/S&H, CV 1, CV 2, mod wheel (CC1), channel
  aftertouch and polyphonic aftertouch.
* Poly AT modulates only the MIDI voice that plays the pressed note. Key voices
  have no aftertouch.
* LFOs offer six waveforms and can be free running, synced to MIDI clock or synced
  to a gate input.
* Configuration is done over USB-MIDI SysEx. Until the editor exists, use
  [`mod_probe.py`](../../modules/mod-on-daisy/tools/mod_probe.py), for example:

```bash
python modules/mod-on-daisy/tools/mod_probe.py matrix
python modules/mod-on-daisy/tools/mod_probe.py set-cell LFO1 0 30    # vibrato
python modules/mod-on-daisy/tools/mod_probe.py source LFO1 rate 9000 # ~0.9 Hz
python modules/mod-on-daisy/tools/mod_probe.py set-cell POLYAT 1 80  # pressure swells each note
python modules/mod-on-daisy/tools/mod_probe.py clear
```

* The matrix is empty after power-on (no storage yet), and Toy Piano then sounds
  exactly like v0.2.

## Building

Set up the libraries and toolchain as described in [BUILD.md](../../docs/BUILD.md).
From the repository root:

```bash
make PROJECT=toy-piano -j4
make PROJECT=toy-piano test
make PROJECT=toy-piano test-sanitize
make PROJECT=toy-piano test-thread
make test-release
python3 scripts/check-firmware.py
```

Output: **`instruments/toy-piano/build/ToyPiano-v0.2.bin`**, plus ELF, HEX and map.
Direct builds also work with `make -C instruments/toy-piano`.
The version lives only in [src/version.h](src/version.h); it determines the file
name and embedded `TOYPIANO-FW-VERSION=…` marker. See the [changelog](CHANGELOG.md).
Keep the pinned submodules; do not use `git submodule update --remote` for a
reproducible build. The [Firmware workflow](../../docs/FIRMWARE.md) stores the BIN and SHA-256 in a release draft.

## Flashing

Like the official Desktop template, the application uses **`APP_TYPE=BOOT_SRAM`**
and the external Daisy DFU bootloader:

1. Only if the appropriate bootloader is missing: install it once through the
   USB-C connector **on the Seed3 module**.
2. For normal use and firmware updates: use **J7 on the Desktop carrier**. Hold
   **S9 + S16** for 5 s (or click **Firmware-Update …** in the editor): all LEDs
   light up and the bootloader waits without a time limit. Select the BIN under
   Custom in the [Daisy Web Programmer](https://flash.daisy.audio/). Firmware older
   than this entry, or a hung one, still needs RESET then BOOT within about two seconds.

See [FLASHING.md](../../docs/FLASHING.md) for the separate procedures. An installed,
appropriate bootloader does not need reinstalling. No hardware was flashed from cloud.

## Manual hardware checks

1. Connect headphones to J5 or a line-level amplifier/interface to the outputs.
   Start at low volume, power through J7 and flash the firmware.
2. Set VR1 to the centre detent and turn VR2/VR3 left; test each key and matching LED. S8/S9 should have
   equal pitch.
3. Turn VR3 right, strike briefly, then release: the LED goes off while sound decays.
4. Turn VR2 right and strike again: the onset should be noticeably slower.
4a. Turn VR1 fully left and right: the pitch moves two octaves down and up; back in the centre it is the original.
4b. Play a DIN MIDI keyboard into the 5-pin input: notes sound like USB notes.
5. Play chords and S8/S9 separately. Hold a key longer than 3.3 seconds: sound ends,
   but its LED remains on until release.
6. Compare outputs; test quick repetitions and knob movement for clicks/dropouts.
7. Test USB-MIDI in both directions, simultaneous key changes, semitones, velocity
   and more than 16 incoming notes. Also test power-only operation without a USB
   host and reconnection. Details: [MIDI.md](docs/MIDI.md).

## Validation status

ARM cross-compilation and host tests including ASan, UBSan and TSan passed.
The [validation report](docs/VALIDATION.md) separates software checks from reported
hardware tests. The operator reports successful keys, AD, polyphony, fast playing
and basic bidirectional USB-MIDI with Studio One. ADC endpoints and callback time
remain unmeasured. The final release BIN still needs its manual acceptance test.

Sources: `src/main.cpp` handles hardware, MIDI and LEDs; `src/toy_piano.*` implements
key/MIDI voices, envelopes, limiting and the sine table; `src/spsc_queue.h` provides
the lock-free queue. See [hardware details](../../docs/HARDWARE.md).
No samples, effects, presets, display or networking; MIDI carries notes over USB only.
