# MENDELEJEW on Daisy: component contract

Product `mendelejew` 0.1.0 is built at compile time from the components below
(`components/registry.json`; `make PROJECT=mendelejew manifest` writes the actual composition
next to the image). There is no runtime loader.

## 1. Components and versions

| Component | Kind | Version source | Role |
| --- | --- | --- | --- |
| `mendelejew-voice` 0.1.0 | instrument | `include/mendelejew/version.h` | The monophonic voice up to the pre-reverb stereo signal, and the output stage after the effect slot |
| `step-seq` | shared | its own | SQ protocol device, SPSC queue, snapshot buffer, callback meter, stack probe (as in Streichwurst) |
| `bootloader-entry` | shared | its own | S9 + S16 chord and SysEx request |
| `mendelejew` 0.1.0 | product | `src/version.h` | Register, panel, note sources, CV/gate, MIDI, composition with the effect slot |
| `mendelejew-reverb` | effect | not yet in the tree | Step 4: the pinned reverb as `effects/mendelejew-reverb/`, with its own standalone image |

The pinned source (MENDELEJEW 0.1.4, engine 0.1.0) is in `pinned/`; see
[UPSTREAM.md](../UPSTREAM.md).

## 2. The voice component (`mendelejew::Instrument`)

```cpp
bool Prepare(double sample_rate, DryPart& memory);   // outside audio; false: unsupported rate
void SetControl(Control, float normalized);          // glides as the pinned engine does
void JumpControl(Control, float normalized);
void NoteOn(note, velocity); void NoteOff(note); void AllNotesOff();
void NoteOnKey(key, note, velocity); void NoteOffKey(key); void ReleaseKeys(first, last);
void SetPitchBend(float semitones); void SetPitchOffset(float semitones);
void RenderDry(float* left, float* right, size_t frames);   // frames <= 24 at 48 kHz
float Space() const;                                         // what the effect slot gets
void ApplyOutput(float* left, float* right, size_t frames); // after the slot
Fault PendingFault() const; void RecoverDsp(); void Resume(); void Silence();
```

* **State is the caller's.** `DryPart` (185,832 bytes on the host build) is passed to `Prepare`
  and placed by the product; `Instrument` itself is 544 bytes. No heap, no statics that carry
  sound, no locks, no I/O.
* **Preserved from the pin:** the lookup and sample tables, the 24-sample quantum at 48 kHz,
  the exciter seed, the control reader's smoothing, last-note priority with fallback, the
  one-quantum retrigger gap, the level staging, and the output stage (gain 0.5, soft limit,
  clamp to ±1, volume ramp). Proven by the parity tests ([REFERENCE.md](REFERENCE.md)).
* **Controls** are the pinned list (`pinned/engine/controls.h`), normalized 0..1, with
  **Damping in the engine's sense** (1 rings longest). The public Damping (clockwise damps
  more) is translated exactly once, in the product's register (`src/register.h`,
  `EngineControl`): public 0.75 is engine 0.25. Nothing else mirrors it.
* **Rates:** 32, 48 and 96 kHz as the pinned engine; the product uses 48 kHz.

### The seam

`RenderDry` writes the stereo signal at the point where the pinned part enters its reverb:
after the part's soft limit, **in the physical order of the outputs** (left = the pinned
`aux`, right = the pinned `main`). `ApplyOutput` is the pinned output stage. Between the two
calls the product runs the effect slot:

```cpp
struct Slot {                      // compile-time, see BypassSlot in src/product.h
    static constexpr bool kProcesses;
    bool Prepare(double sample_rate);
    void Process(float* left, float* right, size_t frames, float space);  // in place
    void Recover();                // main loop, after a DSP rebuild
};
```

* `space` is the voice's smoothed SPACE value 0..1. The pinned mapping from SPACE to the
  reverb's amount, time, diffusion and low-pass is `mendelejew::MapSpaceToReverb()`; the
  effect's adapter owns Freeze and its own state.
* The slot receives one quantum (24 frames) at a time, two per audio callback.
* **Dry build:** `BypassSlot` does nothing and the compiler removes the call: a true bypass.
  The dry build equals MENDELEJEW 0.1.4 exactly where the pinned reverb's amount is zero
  (SPACE up to 60 %, no Freeze); above that the pinned sound has reverb and the dry build has
  none.
* Master volume and output protection are after the slot, as in the pin, so an effect cannot
  bypass them.
* FX contract 1.0 (`common/audio/fx_contract.h`) is the intended shape of the effect
  component; the slot above is the product-side adapter interface and will be mapped onto it
  in step 4. No claim is made yet that the reverb fits contract 1.0 unchanged.

### Faults: bounded audio work

The pinned engine reinitializes itself inside the audio block when a sample is not finite or
the resonator's level runs away. Clearing 186 KB does not belong in a callback, so:

1. Audio detects the fault, outputs silence for the rest of the quantum and raises a request.
   From then on it renders silence, which costs almost nothing.
2. The main loop (`Product::Service`) rebuilds the DSP state and, except for a resonator
   reset, the slot's state, then signals done.
3. Audio resumes at the next quantum. Held keys do not come back by themselves after a
   non-finite fault (as in the pin); the next onset plays.

Panic (`Silence`) uses the same path on purpose. Counters: `dsp_recoveries` (non-finite +
resonator, product parameter 9) and the silences in the product's statistics. Output is finite
and within ±1 at all times (tests: fault injection at three positions, saturation, 2-thread
hand-over under ThreadSanitizer on Linux: NOT RUN locally, see [VALIDATION.md](VALIDATION.md)).

## 3. Control IDs

`contracts/parameters.json` is the source; `src/param_table.h` is generated from it by
`sequencers/step-seq/tools/gen_params.py` (firmware-only: the editors' generated tables do not
list MENDELEJEW until the shared app has pages for it). Wire values are milli-units.

**Component `mendelejew-voice`** (IDs follow the pinned control order)

| ID | Key | Range | Default | CC |
| --- | --- | --- | --- | --- |
| 1 | `contour` | 0..100 % | 100 | |
| 2 | `bow_level` | 0..100 % | 0 | |
| 3 | `bow_timbre` | 0..100 % | 50 | |
| 4 | `blow_level` | 0..100 % | 0 | |
| 5 | `blow_flow` | 0..100 % | 50 | |
| 6 | `blow_timbre` | 0..100 % | 50 | |
| 7 | `strike_level` | 0..100 % | 80 | |
| 8 | `strike_mallet` | 0..100 % | 50 | |
| 9 | `strike_timbre` | 0..100 % | 50 | |
| 10 | `coarse` | −30..+30 semitones | 0 | |
| 11 | `fine` | −200..+200 cents | 0 | |
| 12 | `geometry` | 0..100 % | 20 | 21 |
| 13 | `brightness` | 0..100 % | 50 | 22 |
| 14 | `damping` | 0..100 %, clockwise damps more | 75 | 23 |
| 15 | `position` | 0..100 % | 30 | 24 |
| 16 | `space` | 0..100 % | 50 | 91 |
| 17 | `freeze` | off / on | off | |
| 18 | `velocity` | 0..100 % | 50 | |
| 19 | `volume` | 0..100 % | 100 | 33 |

**Component `mendelejew`** (product)

| ID | Key | Range | Default | |
| --- | --- | --- | --- | --- |
| 1 | `midi_channel` | 0 (omni)..16 | 0 | |
| 2 | `panel_map` | `a`, `b` | `b` | |
| 3 | `pot_page` | `play`, `edit` | | read-only |
| 4 | `input_mode` | `midi_kit`, `midi_cv_kit`, `cv_kit` | | read-only, SW18 |
| 5 | `octave` | −2..+2 | | read-only |
| 6 | `cv_pitch_trim` | ±100 cents | 0 | |
| 7 | `cv_scale_trim` | ±100 cents per octave | 0 | |
| 8 | `cv_bright_depth` | 0..100 % | 50 | |
| 9 | `dsp_recoveries` | 0..9999 | | read-only |

One register (`src/register.h`) holds all of them. Pots, MIDI CCs and the SQ protocol write
into it; the audio callback reads it; readback and monitor frames come from it. CV IN 2 and
GATE IN 2 are applied on top at the voice and never written back. Nothing is stored in flash.

SQ identity: product `mendelejew`, version 0.1.0, capabilities voice, DIN, monitor. No pattern,
no Mod on Daisy matrix, no new protocol messages.

## 4. Firmware structure

| Context | Does |
| --- | --- |
| Audio callback, 48 frames at 48 kHz (1 ms) | Drains the command queue (64 entries, single producer/consumer); reads pots, keys, switches, CV and gates; routes notes; applies the register to the voice; renders two 24-frame quanta through voice, slot and output stage; publishes a state snapshot and the LED frame; measures its own duration |
| Main loop | USB and DIN MIDI parsing with back-pressure (8 entries kept free); SQ device; DSP rebuilds; LEDs over I2C; counters; bootloader entry |

No allocation, lock, blocking call or bulk initialization in the callback (host test: an
allocation counter around the firmware's callback; fault path: the hand-over above).

Counters over SQ (`sq_probe.py stats`): callback peak in CPU cycles (budget 480,000 per
callback at 480 MHz), deadline overruns, command-queue high water, notes dropped, queue
overflows (true losses plus All-Notes-Off fallbacks), free stack.

## 5. Memory placement (image 0.1.0, local build 2026-12-23, MEASURED from the map)

| Region | Used | Of | Content |
| --- | --- | --- | --- |
| SRAM (BOOT_SRAM image) | 463,616 B | 480 KiB (94.3 %) | Code, constants, lookup tables, packed samples |
| DTCMRAM | 109,112 B | 128 KiB (83.3 %) | `.data`, `.bss`: kit driver, USB MIDI, SQ device, register, product |
| RAM_D2 (DMA) | 18,084 B | 32 KiB | Audio DMA buffers |
| SDRAM | 523,600 B | 64 MiB | `voice_memory` (`DryPart`, 185,644 B) and the expanded sample tables (337,952 B) |

* **Sample tables.** The pinned `smp_sample_data` (128,013 samples) and `smp_noise_sample`
  (40,963 samples) are 337,952 bytes, which does not fit a BOOT_SRAM image next to the code.
  They are stored packed without loss (165,484 + 75,177 bytes, 71.2 %), expanded into SDRAM at
  start-up and verified with FNV-1a against the hashes of the pinned tables; the image refuses
  to start (D16 blinks) if they do not match. Host test: expanded tables equal the pinned ones
  and all reference scores are identical with them.
* **SDRAM for the voice state** is a first choice to get an image; its effect on the callback
  time is **NOT MEASURED**. Fallback if the dry gate fails on CPU: move `DryPart` to RAM_D2
  (256 KiB, free) with a linker section.
* **Reverb (step 4):** the pinned reverb needs 32,768 16-bit words = 64 KiB of caller-owned
  delay memory plus its small state. It will not fit DTCMRAM beside the present `.bss`
  (about 19 KiB free); RAM_D2 or SDRAM are the candidates, to be decided on measured CPU.
* Margin of the image: 27,904 bytes. The wet composition has to fit into that or the image
  type has to change (BOOT_QSPI), which would be its own decision.

## 6. Known deviations from the pinned plug-in

| Topic | Port | Reason |
| --- | --- | --- |
| Reverb | Absent in the dry build | Step 4, behind the slot |
| Fault recovery | Rebuilt by the main loop, silent meanwhile (a few ms) | Bounded audio work |
| Resonator reset after a runaway level | By the main loop: one silent quantum when served at once, keys stay down and a sustained note sounds on; the pin resets inside the block | Same |
| Notes | Keys with a source identity; same audible rule (last onset, fallback) | Several note sources |
| CV pitch | A pitch offset that is exactly inactive without CV | New input |
| Target arithmetic | ARM FPU with fused multiply-add, newlib math, stmlib's ARM paths instead of the `TEST` paths | Target build; bit-identity with the host render is not claimed (NOT MEASURED) |
| Host-only parameters of the plug-in (program, bypass, automation smoothing in the shell) | Not present | Plug-in shell is out of scope |
