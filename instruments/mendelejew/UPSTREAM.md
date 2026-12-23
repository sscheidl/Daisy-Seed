# MENDELEJEW: where the code comes from

## Pin

| | |
| --- | --- |
| Source | [sscheidl/vst3_Plugins](https://github.com/sscheidl/vst3_Plugins/tree/5c862c1151cc619b54ed20e0b2952e363f4196f5/instruments/elements), directory `instruments/elements` |
| Commit | `5c862c1151cc619b54ed20e0b2952e363f4196f5` |
| Version | MENDELEJEW 0.1.4 (plug-in), engine 0.1.0 |
| Taken on | 2026-12-23, with `git archive` from a clone that contains the commit |

The pinned tree itself is a port of the Mutable Instruments Elements DSP by Emilie Gillet (MIT).
Its own provenance record, with the upstream commits of Elements and stmlib and every change
made for the plug-in, is vendored unchanged as [`pinned/UPSTREAM.md`](pinned/UPSTREAM.md), with
the per-file hashes of the original code in [`pinned/SHA256SUMS.upstream`](pinned/SHA256SUMS.upstream).

## Licenses

| What | License | Text |
| --- | --- | --- |
| Elements DSP, lookup tables, sampled strikes and noise (`pinned/core/elements/`) | MIT, Copyright 2014 Emilie Gillet | [`pinned/licenses/Elements-MIT.txt`](pinned/licenses/Elements-MIT.txt) |
| stmlib (`pinned/core/stmlib/`) | MIT, Copyright 2012 to 2014 Emilie Gillet | [`pinned/licenses/stmlib-LICENSE.txt`](pinned/licenses/stmlib-LICENSE.txt), `pinned/core/stmlib/LICENSE` |
| Plug-in additions (`sample_rate`, `matched_low_pass`, `rng.h`, the patches, `pinned/engine/`) | MIT, as the rest of the pinned project | [`pinned/licenses/Daisy-Seed-LICENSE.txt`](pinned/licenses/Daisy-Seed-LICENSE.txt) is the license text the pinned project ships for its own code |
| This port (`voice/`, `include/`, `src/`, `tests/`, `tools/`) | MIT | [`../../LICENSE`](../../LICENSE) |

Every vendored source file keeps its notice. `voice/dry_part.cc` and
`include/mendelejew/dry_part.h` are derived from `part.cc` / `part.h` and keep the original
notice with a line saying that they were modified. The sampled strikes and noise are the
tables of `resources.cc`; the firmware stores them packed (see below) and the notice of that
file covers them.

**Name.** The upstream asks that derivative works carry neither "Mutable Instruments" nor the
module's name. The product is called MENDELEJEW; "elements" appears only in the vendored
directory and namespace names and where this file says where the code comes from.

## What is vendored, and what is not

`pinned/` holds 39 files of the pinned tree, byte for byte (line endings as Git stores them):

| Part | Files | Used by |
| --- | --- | --- |
| `pinned/core/elements/dsp/` | exciter, multistage envelope, resonator, tube, voice, sample rate, matched low-pass, rng, patch, dsp; `fx/` diffuser, fx_engine, reverb | firmware (the reverb only from step 4 on) |
| `pinned/core/elements/dsp/part.{h,cc}` | the pinned part with its built-in reverb | **host tests only**, as the oracle |
| `pinned/core/elements/resources.{h,cc}` | lookup tables, sampled strikes and noise | firmware |
| `pinned/core/stmlib/` | dsp helpers, filters, delay line, units | firmware |
| `pinned/engine/controls.h` | the control list and its conversions | firmware |
| `pinned/engine/engine.{h,cpp}` | the plug-in's engine | **host tests only**, as the oracle |
| `pinned/licenses/`, `pinned/UPSTREAM.md`, `pinned/SHA256SUMS.upstream` | provenance | documentation |

Not vendored, and not in the firmware's dependency graph: the VST3 SDK, the plug-in shell
(`source/`), the editor and its resources, the desktop adapter, the plug-in's tests and its copy
of the complete original DSP (`tests/reference/`), build files and tools.

[`pinned/PINNED.sha256`](pinned/PINNED.sha256) lists the SHA-256 of every vendored file as the
pinned commit has it. `make test` runs `tools/verify_pinned.py`, which fails if a file is
missing, added or changed. With a clone of the source repository,
`python tools/verify_pinned.py --repo <clone>` compares each file with the blob of the pin.
Checked that way on 2026-12-23: 39 of 39 identical.

## Portability changes

**None in the vendored files.** What the firmware needs differently is in new files:

| New file | Derived from | Difference |
| --- | --- | --- |
| `include/mendelejew/dry_part.h`, `voice/dry_part.cc` | `part.{h,cc}` | The pinned part without its reverb and without its bypass switch; the stereo signal is handed out after the part's soft limit, where the pinned code enters the reverb. The resonator reset after a runaway level is a separate call instead of happening inside the audio block. Line for line otherwise |
| `include/mendelejew/instrument.h`, `voice/instrument.cc` | `engine/engine.{h,cpp}` | Caller-owned state instead of heap; the render split in two steps around the effect slot; fault recovery deferred to a caller outside audio; a key identity and a pitch offset for the product's note sources (inactive by default). Control reader, voice logic and output stage line for line |
| `include/mendelejew/rom.h`, `voice/rom.cc`, `tools/pack_resources.py` | none | The two sample tables stored losslessly packed and expanded at start-up. The pinned `exciter.cc` is compiled with two `-D` renames so that it reads the expanded copies; its text is unchanged |

Compile-time differences from the plug-in's build: the pinned build defines `TEST` on the desktop
(stmlib's portable C++ instead of ARM assembly). The firmware does not define it and uses the
ARM paths, as the original hardware does; the host tests define it, as the pinned build does.

The equivalence of the new files with the pinned code is tested, not argued: see
[docs/REFERENCE.md](docs/REFERENCE.md).
