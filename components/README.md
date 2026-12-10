# Components and product versions

New modules and substantial extensions follow the
[mandatory modular development policy](../docs/MODULAR_DEVELOPMENT_POLICY.md):
their own module versions and contracts, separate tests, replaceable FX and
reproducible product compositions.

`registry.json` assigns stable IDs to all implemented instruments, the two reverb
components, the Tape FX component (`tape-fx`), Mod on Daisy, the shared bootloader entry (`bootloader-entry`,
in every firmware product) and the control panels (browser, VST3, and the JUCE standalone
`daisy-control-panel`, since 0.5.0 with the SD card page for Nebulae and the Looper). The
versions are read from their own headers or CMake. The registry contains
no second copy of these version numbers. The browser shows its own
version from `editors/mod-on-daisy/web/version.js`.

```bash
make components                         # check the registry and version sources
make test-components                    # test mapping, identity and dependencies
python3 scripts/component_manifest.py   # show all component versions
python3 scripts/component_manifest.py --project kekule-fx-ambient
make PROJECT=kekule-fx-ambient manifest # check the built BIN, write COMPONENTS.json
```

A manifest lists the product ID/version, component versions with their
version sources and dependencies, matching control panels, Git revision,
working tree status as well as BIN size and SHA-256. Panels are listed separately from
the embedded components: the VST3 editor is not audio DSP in the Daisy BIN.
The manual Firmware workflow attaches the manifest beside the BIN and checksum in
the release draft. Registered products also supply Make arguments and project-specific
checks. Regenerate the Make catalogue, workflow choices and firmware overview
with `python3 scripts/generate_firmware_catalog.py` after changing the product list.

`common/sd` is split the way it is linked: `sd-driver` (disk layer and vendored FatFs),
one filesystem profile per image (`sd-fs-readonly` for Nebulae, `sd-fs-writable` for the
Looper) and `sd-reader` (USB card reader); kind `storage`, versions in
`common/sd/sd_version.h` and `common/sd/reader/reader_version.h`.

New components and product variants use three-part SemVer. Existing
values such as Toy Piano `0.3` and Ambient Reverb `0.2` are kept for accepted images.
A change in sound semantics requires a justified version bump
and a new golden proof; a registry entry alone does not change any sound.

The new composed products use **one** product version from
`composed_version.h` for the file name, firmware marker and IDENTIFY. The historical
Mod4 file names are kept; `legacy_device_version` points out the
known deviating IDENTIFY string there. The manifest is a build artifact,
not a new SysEx message. The composition is not yet shown live in the panel.

**BABBAGE** (formerly Acid Seq; work order 3.1, R12): The components `step-seq` (kind
`sequencer`), `acid-303`, `saturation` (kind `dsp`, version in the macro
`SEED_SATURATION_VERSION` of `common/dsp/saturation.h`), `drive` and
`stereo-delay` as well as `fast-math` (kind `dsp`, `common/dsp/fastmath.h`) are in the registry as soon as their
version source exists. Their
firmware products (`step-seq`, `acid-303`, `drive-fx`, `delay-fx`, `babbage`) are only
added with the first validated build. The registry generates `BUILDABLE_PROJECTS`. Valid kinds: `instrument`, `effect`,
`control`, `panel`, `contract`, `sequencer`, `dsp`.

**Streichwurst** (2026-11-01): components `streichwurst-instrument` (kind `instrument`)
and `streichwurst-fx` (kind `effect`, depends on the FX contract) with their own
version headers; the product `streichwurst` (version `src/version.h`) additionally embeds
Mod on Daisy, the SQ device and the queues from `step-seq` as well as the bootloader entry.
The three panels depend on the Streichwurst parameter contract.

**Filter** (2026-11-06): `filter-core` (kind `dsp`, header-only, `modules/filter-core`). Its test
product is `toy-piano-filter`: Toy Piano with a filter per voice, no effects.

Audio contract and exact limits: [MODULAR_COMPONENTS.md](../docs/MODULAR_COMPONENTS.md).

**Daisy Control Panel** (2026-11-08): the JUCE standalone is registered as `daisy-control-panel`
(kind `panel`, version from `editors/mod-on-daisy/CMakeLists.txt`, 0.5.0). `messier-mod` and
`ferrum-mod` list it next to the editor panels; `messier` and `ferrum` list it as their only
panel, because its SD card page serves those images too (no matrix).
