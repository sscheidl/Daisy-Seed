# MENDELEJEW: reference renders and what is compared with them

The port has to sound like MENDELEJEW 0.1.4, sample for sample under matched settings. Two
independent checks hold it to that.

## 1. The oracle in every test run

`make test` links the pinned engine (`pinned/engine/engine.cpp` with the pinned `part.cc`,
unmodified) into the host tests and renders the same scores through both:

| Test | What is compared | Result 2026-12-23 |
| --- | --- | --- |
| `test_voice`, wet | Voice component + pinned reverb in the effect slot vs. pinned engine, 13 scores | bit-identical, MEASURED |
| `test_voice`, dry | Voice component with the slot bypassed vs. pinned engine, for the 10 scores in which the pinned reverb is inaudible (SPACE at most 0.6, no Freeze) | bit-identical, MEASURED |
| `test_voice`, faults | A non-finite sample at three positions: output equals the pinned engine's recovery when the rebuild is served before the next quantum | bit-identical, MEASURED |
| `test_voice_packed` | The same scores with the sample tables packed and expanded, vs. the unpacked build | bit-identical, MEASURED |
| `test_product` | The product at the register's defaults, and with six changed parameters, vs. the pinned engine at the plug-in's values; 48-frame callbacks | bit-identical, MEASURED |

Because the oracle is compiled by the same compiler in the same run, these comparisons hold on
every host and need no stored hashes.

## 2. Reference files from the pinned tree alone

`make reference` (or `tools/reference/make_reference.py`) builds two programs from the pinned
sources and nothing of the port except the score list `tests/scenarios.h`:

* **pristine**: the pinned engine and core as they are. Writes `<score>.full.f32`.
* **tap**: the same with one line of a copy of `part.cc` made conditional, the reverb call.
  With the switch off it writes `<score>.full.f32` again; with it on, `<score>.dry.f32`: the
  pinned pre-reverb signal after the part's soft limit, followed by the pinned output stage.

The script then checks that the tapped build's full-path files are **byte-identical** to the
pristine build's (the tap changes nothing when it is off), writes `REFERENCE.json` with compiler,
flags and the checksums, and `test_voice --compare` holds the port against the files.

```
make -C instruments/mendelejew reference                         # vendored tree
make -C instruments/mendelejew reference REFERENCE_TREE=<pin>/instruments/elements
```

Result 2026-12-23, MEASURED, from the vendored tree and from a `git archive` of the pin: 26
files, tapped full path identical to pristine, port identical to all 26 (0 differing samples).

### Conditions

| | |
| --- | --- |
| Rate | 48000 Hz |
| Quantum | 24 samples per engine render (0.5 ms) |
| Seed | exciter random generator `0x21` (the engine's default) |
| Events | applied before the quantum they are scheduled for |
| Channels | stereo; left = the pinned part's `aux`, right = its `main`, as the plug-in outputs them |
| File format | interleaved float32, little endian, left first |
| Compiler | clang 23.1.3, x86_64-w64-windows-gnu (llvm-mingw 20261006) |
| Flags | `-std=c++17 -O2 -pthread -w -DTEST -D_USE_MATH_DEFINES` |

### Scores

Control values are the engine's (Damping in the hardware's sense, 1 rings longest). `Jump`
sets a control at once, `Set` with the engine's glide. Times are quanta; 2000 are one second.
The exact lists are `tests/scenarios.h`.

| Score | Quanta | Content |
| --- | --- | --- |
| `default` | 3200 | Default patch. C4 vel 100 (40..1040), G4 vel 64 (1400..1800), C3 vel 127 (2200..2300) |
| `bow` | 4400 | Bow 0.9, Strike 0, Contour 0.5, Bow timbre 0.6 gliding to 0.2 at 1000. C3 (20..2400), G3 vel 80 (2800..3600) |
| `blow` | 4200 | Blow 0.85, Strike 0, Contour 0.7, Flow 0.3 gliding to 0.8 at 900, Blow timbre 0.65. C4 (20..2200), C5 vel 110 (2600..3400) |
| `strike` | 3600 | Strike 0.95, Timbre 0.7 then 0.2, Mallet 0.1, 0.35, 0.6, 0.9; six notes C4..C5 with velocities 127..30 |
| `spread` | 3000 | SPACE 0.45 (no reverb, full stereo spread), Position 0.7, Geometry 0.55; three notes; SPACE glides to 0.08 at 1500; one more note |
| `damping_short` | 2400 | Damping 0; C4, C5, C2 |
| `damping_long` | 5200 | Damping 1; C4, C5, C2 as short keys with long tails |
| `overlap` | 4400 | Overlapping keys with fallback, a release of a key that does not sound, repeated and one-quantum keys (retrigger gap), wheel +2 / −2 / 0, All Notes Off |
| `high84` | 3200 | MIDI note 84, Damping 0.95, Strike 0.9, Brightness 0.8; three keys |
| `high96` | 3200 | MIDI note 96, same patch |
| `reverb` | 6000 | SPACE 0.9, gliding to 0.65 at 2000 and to 1.0 at 3600; four notes |
| `freeze` | 6400 | SPACE 0.8; Freeze on at 1200, off at 4000; notes before, during and after |
| `mixed` | 4000 | All three exciters, glides of Geometry, Brightness, Coarse, Fine, Position, Damping, Contour, a volume ramp to 0.4 and back, wheel, notes 24 and 96 a quantum apart, All Notes Off |

### Checksums

FNV-1a 64 over the float bytes, left channel then right (the hash `test_voice` prints). The
SHA-256 of each file is in `build/reference/REFERENCE.json`. These values are what the compiler
above produced; another compiler or C library may differ in the last bits of `sin`, `pow` or
`exp` and print other hashes for the same sound, which is why the tests compare against the
oracle and not against this table.

| Score | Frames | Full path | Dry tap |
| --- | --- | --- | --- |
| `default` | 76800 | `dd84646daa166316` | `dd84646daa166316` |
| `bow` | 105600 | `841d90e5d10fc4c9` | `841d90e5d10fc4c9` |
| `blow` | 100800 | `6a0245914124a1d5` | `6a0245914124a1d5` |
| `strike` | 86400 | `9b214d0d5a9f94e9` | `9b214d0d5a9f94e9` |
| `spread` | 72000 | `750ca73e95347252` | `750ca73e95347252` |
| `damping_short` | 57600 | `f6b046563da382c3` | `f6b046563da382c3` |
| `damping_long` | 124800 | `c3634a8bcc4d978c` | `c3634a8bcc4d978c` |
| `overlap` | 105600 | `68e71f85c702cec7` | `68e71f85c702cec7` |
| `high84` | 76800 | `15762a5e2ab4488a` | `15762a5e2ab4488a` |
| `high96` | 76800 | `d6f37fd10c85f136` | `d6f37fd10c85f136` |
| `reverb` | 144000 | `fd6858f996b94120` | `b8bc8ad33c8befdf` |
| `freeze` | 153600 | `cc5bb5e674e87379` | `34ba4f088e047e84` |
| `mixed` | 96000 | `8cf50acd5b9d0c96` | `44872ad80574f3a2` |

Where the two columns agree, the pinned reverb passes the signal through unchanged: its amount
is exactly zero up to SPACE 0.6. That is the range in which the dry build is the complete
MENDELEJEW sound.

## What the references do not cover

* **The target.** The references are host renders. The ARM build uses the FPU's fused
  multiply-add and newlib's math functions, so its output may differ from the host's in the
  last bits. A render hash from the kit is **NOT MEASURED**.
* **Rates other than 48 kHz.** The voice component accepts 32 and 96 kHz like the pinned
  engine; the firmware uses 48 kHz only and only that is referenced here.
* **The effect composition.** The wet rows above use the pinned reverb object driven directly
  by the test. The effect component of step 4 will have to reproduce them through its adapter.
