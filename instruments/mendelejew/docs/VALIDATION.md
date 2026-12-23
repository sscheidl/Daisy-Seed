# MENDELEJEW on Daisy: validation status

As of 2026-12-23: product 0.1.0, voice component 0.1.0, dry build. Everything below was run
locally on the tree that was then committed to branch `claude/mendelejew`. **Nothing has been
flashed; no result on the kit exists.**

## Gates of the work order

| Gate | Status |
| --- | --- |
| Panel design | **HOLD**: two maps prepared ([PANEL_MAPS.md](PANEL_MAPS.md)), both in the image; the owner has not chosen |
| Dry software | **PASS** locally, with the limits listed below (ThreadSanitizer not run) |
| Dry hardware | **NOT MEASURED** ([HARDWARE_TEST.md](HARDWARE_TEST.md)) |
| CV / Gate | **HOLD**: host-tested proposal; calibration, timing and idle readings NOT MEASURED; mapping waits for the panel decision |
| Standalone FX (`mendelejew-reverb-fx`) | **Not started**; follows a passed dry hardware gate |
| Composed instrument | **Not started**; follows a passed standalone FX hardware gate |

## Software checks (MEASURED 2026-12-23)

| Check | Command | Result |
| --- | --- | --- |
| Pinned source unchanged | `python tools/verify_pinned.py --repo <clone of the source repository>` | PASS: 39 of 39 vendored files identical to the blobs of commit `5c862c1` |
| Reference renders from the pinned tree | `make reference` (vendored tree and a `git archive` of the pin) | PASS: 26 files; tapped full path byte-identical to pristine; port identical to all 26 |
| Voice vs. pinned engine | `make test` → `test_voice` | PASS: wet parity 13 of 13 scores bit-identical, dry parity 10 of 10, fault recovery identical at three positions, saturation peak 0.999668 with 0 restarts and 0 panics |
| Packed sample tables | `test_voice_packed` | PASS: expanded tables equal the pinned ones; corrupted streams refused; all scores identical to the unpacked build |
| Product layer | `test_product` | PASS: register, Damping mirror, CC plan, pinned parity for the default and a changed patch (72,000 frames each, 0 differing), note sources, CV/gate, panel, pickup, hand-over |
| Firmware on fakes | `test_firmware` (the production `main.cpp`) | PASS: SQ identity and parameters, USB and DIN MIDI, channel, kit keys, octaves, pots, SW17, SW18, CV and gates incl. 5 ms pulses, USB loss, queue overflow, DSP fault, panic, bootloader chord and SysEx, no allocation in the callback |
| ASan + UBSan | `make test-sanitize` | PASS: all of the above, no report |
| ThreadSanitizer | `make test-thread` | **NOT RUN**: not available with the local Windows toolchain. The target exists and runs the product and firmware tests; it needs a Linux run |
| GCC warnings | `arm-none-eabi-g++ -fsyntax-only -Wall -Wextra -Werror` over our sources and tests | PASS (the two-thread host test needs a hosted `std::thread` and is not part of that pass) |
| Parameter tables | `python sequencers/step-seq/tools/gen_params.py --check` | PASS |
| Registry | `python scripts/component_manifest.py --validate` | PASS: 43 components, 39 firmware products |
| Suite selection | `python -m unittest discover -s tests -p test_components.py` | PASS: 12 tests |
| ARM image | `make PROJECT=mendelejew -j4` (here: `make -C instruments/mendelejew` with the toolchain paths) | Built: `Mendelejew-v0.1.0.bin`, 463,616 bytes |
| Image check | `python scripts/check-firmware.py --project mendelejew` | PASS: v0.1.0, 463616 bytes, BOOT_SRAM vectors |
| Manifest | `python scripts/component_manifest.py --project mendelejew --built` | Written (`build/COMPONENTS.json`) |

`make list`, `make components test-components` and `make PROJECT=mendelejew manifest` call the
scripts above through `python3`, which the local Windows shell does not have; the scripts were
run directly with `python` as listed. On Linux and in CI the make targets are the entry.

Host: Windows 11, llvm-mingw clang 23.1.3 (x86_64-w64-windows-gnu), `-std=c++17 -O2`.
Target: xPack GNU Arm Embedded GCC 13.2.1-1.1, `-O3`, `-std=gnu++17`, BOOT_SRAM.
libDaisy `f715e48`, DaisySP `2c72eaf` (unchanged pins). Base: `origin/main` `95a43ff`.

### Candidate image (MEASURED 2026-12-23: built and checked; hardware NOT MEASURED)

| | |
| --- | --- |
| Store | `firmware/mendelejew/0.1.0+4a15eb7/Mendelejew-v0.1.0.bin` of the main checkout, status `candidate` |
| Built from | commit `4a15eb7`, clean tree, clean build |
| Size | 463,616 bytes of 491,520 (BOOT_SRAM, 94.3 %) |
| SHA-256 | `211f7d59344136d60868b50262e17314516c1890c881b093fd76d797843f9a29` |
| Note | The build of the tree before the commit produced the same bytes |

Section sizes and the largest symbols are in [CONTRACT.md](CONTRACT.md), section 5.

Largest items of the image (from `arm-none-eabi-nm --size-sort`): packed strike samples
165,484 B, packed noise samples 75,177 B, `lut_sine` 16,388 B, `sq::Device::Execute`
12,592 B, the audio callback with the inlined voice 6,908 B.

## Not covered by software tests

| Topic | Status |
| --- | --- |
| Start-up on the kit, including the table expansion and its duration | NOT MEASURED |
| Audio out, noise floor, level, channel order | NOT MEASURED |
| Callback peak and deadline misses (target: peak at most 70 % of 480,000 cycles, zero misses) | NOT MEASURED |
| Effect of SDRAM placement of the voice state on CPU time | NOT MEASURED |
| Stack reserve at run time | NOT MEASURED |
| Target render compared with the host reference | NOT MEASURED; bit-identity is not claimed (FMA, newlib) |
| Listening comparison with the plug-in | NOT MEASURED |
| Pots, keys, LEDs, SW17 orientation, SW18 positions on the kit | NOT MEASURED |
| USB and DIN MIDI with real devices | NOT MEASURED |
| CV tuning, gate timing, idle readings of open jacks, CV OUT level | NOT MEASURED |
| Control app | No MENDELEJEW pages exist in the browser editor or the JUCE app; `sq_probe.py` is the stop-gap. Not tested against a device |

## Open findings

1. **Shared apps are not generic for a new SQ product.** The browser editor maps an unknown
   component to BABBAGE and both editors have fixed page lists. MENDELEJEW's contract is
   therefore kept firmware-only (`FIRMWARE_ONLY_SOURCES` in `gen_params.py`); app pages are a
   separate task with its own tests and app version.
2. **Image margin 27.9 KiB.** The wet composition (reverb code is small, its 64 KiB of delay
   memory is RAM, not image) should fit; app-facing additions will not grow the image much.
   Anything larger needs the samples moved or another image type.
3. **`gen_params.py`'s unit/type consistency check** does not yet include the firmware-only
   contract.
4. **Quick CI:** the pull request changes `quick.yml` (one path-gated step), which makes every
   host suite run once for that pull request.
