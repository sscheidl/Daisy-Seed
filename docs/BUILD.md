# Reproducible project builds

For downloads, see the [firmware overview](FIRMWARE.md). Run local build commands
from the repository root. `components/registry.json` supplies the project catalogue
used by Make, GitHub Actions and the overview. Each project owns its build and tests.
`common/desktop.mk` provides shared board settings.

## Pinned dependencies

| Component | Commit / version |
| --- | --- |
| libDaisy | `f715e4875b2d28445d0c11a0a17f064a248f69d0` |
| DaisySP | `2c72eaf9eac5fc0dca1919d65d606da907832618` |
| Tested ARM toolchain | xPack GNU Arm Embedded GCC `13.2.1-1.1`, GCC `13.2.1 20231009` |
| Language / CPU | GNU++17, Cortex-M7, Thumb, FPv5-D16, hard float |
| Toy Piano | BOOT_SRAM, `-O3`, 48 kHz / 48 samples |
| Ambient Reverb | BOOT_SRAM, `-O3`, 48 kHz / 32 samples; 1,114,112 bytes of external SDRAM reserved |

This libDaisy version includes Desktop Dev Kit and Seed3 codec support. Older
DaisyExamples dependency pins are not automatically suitable. Fetch libDaisy's
own submodules recursively at their pinned commits. DaisySP-LGPL is required only by MOREAU and SC Reverb:
`git -C DaisySP submodule update --init DaisySP-LGPL`.

The Linux x86_64 installer downloads xPack `v13.2.1-1.1`, verifies the published
SHA-256 below and installs only into `.tools/`, without sudo:

```text
1252a8cafe9237de27a765376697230368eec21db44dc3f1edeb8d838dabd530
```

For other platforms follow the [official setup](https://docs.daisy.audio/tutorials/cpp-dev-env/)
and provide `arm-none-eabi-gcc`, `g++`, `ar`, `objcopy` and `size` in PATH.

## Commands

```bash
git submodule update --init libDaisy DaisySP
git -C libDaisy submodule update --init --recursive --jobs 4
bash scripts/install-toolchain.sh
export PATH="$PWD/.tools/xpack-arm-none-eabi-gcc-13.2.1-1.1/bin:$PATH"
make list
make PROJECT=toy-piano -j4
make PROJECT=toy-piano test
make PROJECT=toy-piano test-sanitize
make PROJECT=toy-piano test-thread
make PROJECT=fourier-fx -j4
make PROJECT=fourier-fx test
make PROJECT=fourier-fx test-sanitize
make test-release
python3 scripts/check-firmware.py
python3 scripts/check-firmware.py effects/fourier/build/Fourier-v0.5.0.bin
```

Toy Piano is the default when PROJECT is omitted. `make -C instruments/toy-piano`
builds the same firmware. Output is in `instruments/toy-piano/build/`; the former
root `build/` location is no longer used. Ambient Reverb builds into
`effects/fourier/build/`. Planned or unknown projects are rejected
rather than silently building a different instrument.

`make all-projects` and `make test-projects` process every implemented project in
`BUILDABLE_PROJECTS`. `make libs` explicitly rebuilds shared archives. After a
compiler/toolchain change, clean both the selected project and libraries:

```bash
make PROJECT=toy-piano clean
make -C libDaisy clean
make -C DaisySP clean
make PROJECT=toy-piano -j4
```

The official Makefiles build static archives and link only needed sections with
`--gc-sections`. Toy Piano uses DaisySP's `mtof()` with its own AD and sine-table DSP.
Generated files and toolchains are excluded from Git.

## Tests and CI

`make test` runs DSP tests and the production callback with fake GPIO/ADC and
libDaisy's unchanged DigitalControl debouncer. It does not replace hardware tests.
`make test-sanitize` runs ASan/UBSan with `-fno-sanitize-recover=all`;
`make PROJECT=toy-piano test-thread` runs ThreadSanitizer on the MIDI queue tests.
The reverb's host and sanitizer tests cover its DSP; its board controls and
callback timing still require a hardware check.
Run `make test-release` for catalogue, package and draft checks with a simulated
GitHub API.

Actions are divided into cost-controlled stages:

* **Automatic** `quick.yml`: one Linux job for the release guard plus only host
  tests of affected instruments/modules (Toy Piano, KEKULÉ including
  MOD, Nebulae, Looper, Reverb, Mod on Daisy, editor core and diagnostics).
  Runs on code PRs and pushes to `main`, not docs-only commits (`docs/`, `*.md`).
  No ARM toolchain, sanitizer sweep, Windows builds or full firmware matrix.
* **Manual** `build.yml`. Choose one project in **Actions → Firmware → Run workflow** on
  `main`. The workflow runs host tests, ASan/UBSan and the project's applicable thread
  and image checks. A successful build produces a persistent GitHub release draft.
* **Manual** `editor.yml` and `diagnostics.yml`. Build the native editor and Windows
  diagnostics app when needed.

Editor self-test reports and screenshots are retained for 3 days and native app
artifacts for 14 days. Firmware draft assets stay on GitHub until the draft is
published or explicitly deleted.

MESSIER (formerly Nebulae on Daisy) uses `make PROJECT=messier`, with the same `test` and `test-sanitize`
targets. Its additional `scripts/check-granular-elf.py` validates actual ARM
segments, the isolated AXI SD-DMA sector, stack reserve and dynamically derived
PCM16 SDRAM limits. See its [validation report](../instruments/messier/docs/VALIDATION.md).

## Adding another implemented project

1. Add sources, a project Makefile, host tests and a validation report. Verify a real
   ARM build and the BIN's identity before adding the project to the registry.
2. Register the product and its components in `components/registry.json`. Use the
   existing version source and Make output naming. Set variant Make arguments and
   any additional checks beside the product entry.
3. Run `python3 scripts/generate_firmware_catalog.py` and `make test-release test-components`.
   Commit the resulting Make catalogue, workflow choices and firmware overview.

## Firmware drafts

The tag is `<project>-v<version>` (for example `ferrum-v0.6.1`). The version is read
from the project's existing header. Previous releases keep their tags. The legacy
unprefixed Toy Piano tags and drafts reserve their respective versions.

Open the draft from the successful run summary using an account with repository
write access. The draft contains the BIN, `SHA256SUMS`,
`COMPONENTS.json` and `BUILD.txt`. The notes link to the project's flash guide and
record **Hardware acceptance: NOT MEASURED**. Verify the BIN against `SHA256SUMS`,
test it on the kit, and record the result, date and BIN SHA-256 in the draft notes.
After acceptance, publish that draft from GitHub Releases. GitHub tags the build's
commit upon publication. Keep the existing attachments and the package receipt
(the hidden HTML comment in the notes) when editing the hardware status.

A rerun for the same commit links to the existing draft after verifying its
attachment digests. A published version, existing tag or draft from a different
commit reports a conflict. For a draft that is still in use, continue with the
original BIN. If an upload failed, inspect the draft marked **Package incomplete**.
Delete an incomplete or deliberately discarded draft in the GitHub UI before
retrying. Give a genuinely new release its own version.

MOREAU and SC Reverb drafts also carry the pinned DaisySP-LGPL source, its license
and source-based relinking instructions.

To test the package locally, fetch the recursive submodules and install the
pinned toolchain as above, then run from a clean checkout.

```bash
python3 scripts/firmware_release.py build ferrum --package .work/ferrum-package
(cd .work/ferrum-package && sha256sum --check SHA256SUMS)
```
