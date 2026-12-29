# MENDELEJEW on Daisy

Monophonic modal-synthesis voice for the Electro-Smith Seed3 Desktop Kit: a port of the
MENDELEJEW 0.1.4 plug-in (bow, blow and strike exciters into a 64-mode resonator; DSP from
Mutable Instruments Elements by Emilie Gillet, MIT). Project ID `mendelejew`.

**Status 2026-12-23: first firmware prototype 0.1.0, dry build.** Host-tested sample for
sample against the pinned plug-in engine; image built and checked locally. Hardware, CPU load
and listening are **NOT MEASURED**. The original reverb is not in this image: it follows as
its own effect component behind the slot that is already in place.

| | |
| --- | --- |
| Product | `mendelejew` 0.1.0 (`src/version.h`) |
| Voice component | `mendelejew-voice` 0.1.0 (`include/mendelejew/version.h`) |
| Pinned source | MENDELEJEW 0.1.4, commit `5c862c1` ([UPSTREAM.md](UPSTREAM.md)) |
| Image | `Mendelejew-v0.1.0.bin`, BOOT_SRAM, 48 kHz, 48-frame callbacks |

## Documents

| | |
| --- | --- |
| [docs/PANEL_MAPS.md](docs/PANEL_MAPS.md) | The two panel maps, MIDI, CV/gate, note priority, the walkthrough tasks and what the owner decides |
| [docs/CONTRACT.md](docs/CONTRACT.md) | Components, the effect slot, control IDs and CCs, fault handling, memory placement |
| [docs/REFERENCE.md](docs/REFERENCE.md) | Reference scores, conditions, checksums and the parity tests |
| [docs/VALIDATION.md](docs/VALIDATION.md) | What was run, with results; gate status |
| [docs/HARDWARE_TEST.md](docs/HARDWARE_TEST.md) | Test sheet for the kit |
| [UPSTREAM.md](UPSTREAM.md) | Pin, licenses, vendored files, portability changes |
| [CHANGELOG.md](CHANGELOG.md) | Versions |

## Playing it (map B, the default)

* S1..S8: C major from C4. S10 / S11: octave down / up. S12: Freeze. S16: panic.
* Pots, SW17 on Play: Bow, Blow, Strike, Geometry, Brightness, Damping, SPACE, Volume.
  SW17 on Edit: Bow timbre, Blow flow, Mallet, Position, Blow timbre, Strike timbre, Contour,
  Volume. A pot takes over once it reaches the stored value.
* SW18: MIDI + kit / MIDI + CV + kit / CV + kit.
* USB (J7) and DIN MIDI: notes, velocity, pitch wheel ±2 semitones; CC 21, 22, 23, 24, 33, 91
  for Geometry, Brightness, Damping, Position, Volume, SPACE; CC 123.
* CV IN 1 / GATE IN 1: 1 V/oct and gate. CV IN 2: Brightness. GATE IN 2: Freeze.
* S9 + S16 for 5 s: firmware update (bootloader).

## Layout

| Path | Content |
| --- | --- |
| `pinned/` | 39 files of the pinned plug-in tree, unchanged; partly firmware, partly test oracle |
| `include/mendelejew/`, `voice/` | The voice component: `DryPart`, `Instrument`, packed sample tables |
| `contracts/parameters.json` | Parameter contract; `src/param_table.h` is generated from it |
| `src/` | Product: register, panel, note sources and CV, composition, `main.cpp` |
| `tests/` | Reference scores, voice parity, product tests, firmware on host fakes |
| `tools/` | `verify_pinned.py`, `pack_resources.py`, `reference/` |

## Build and test

```
make PROJECT=mendelejew test            # pinned files, voice parity, packed tables, product, firmware on fakes
make PROJECT=mendelejew test-sanitize   # the same under ASan and UBSan
make PROJECT=mendelejew test-thread     # product and firmware tests under TSan (Linux)
make -C instruments/mendelejew reference
make PROJECT=mendelejew -j4             # Mendelejew-v0.1.0.bin
python scripts/check-firmware.py --project mendelejew
make PROJECT=mendelejew manifest
```

Flashing is the owner's step ([FLASHING.md](../../docs/FLASHING.md)).

## Not in this prototype

Polyphony, the generative sequencer, Mod on Daisy targets, native 96 kHz, external audio into
the exciter, patch storage, the reverb (next step), pages in the shared control app.
