# MENDELEJEW on Daisy: project rules

In addition to the repository rules:

* The work order is `docs/mendelejew/CLAUDE_WORK_ORDER.md` (branch
  `codex/mendelejew-work-order`). Name and build ID are `MENDELEJEW` / `mendelejew`; the
  upstream module's name and its maker's name are not used for the product
  ([UPSTREAM.md](UPSTREAM.md)).
* `pinned/` is the pinned plug-in source, byte for byte. Never edit a file there; the test
  `tools/verify_pinned.py` fails if one changes. Port changes go into `voice/`, `include/`
  and `src/`. A new pin is its own task: new files, `verify_pinned.py --repo <clone> --write`,
  new references.
* Sound must match the pin: `test_voice` and `test_product` compare with the pinned engine
  sample for sample. A change that breaks parity is a deliberate, documented decision
  ([docs/CONTRACT.md](docs/CONTRACT.md), section 6), never a side effect.
* Damping is mirrored in exactly one place (`src/register.h`).
* The reverb belongs in `effects/mendelejew-reverb/` with its own standalone image and
  hardware acceptance before it is composed into this product (Modular FX first).
* `contracts/parameters.json` is the source of `src/param_table.h`
  (`python sequencers/step-seq/tools/gen_params.py`). It stays out of the editors' generated
  tables until the shared apps have MENDELEJEW pages.
* The image is close to the BOOT_SRAM limit; check the size after every addition.
* Hardware results are entered only as the owner reports them
  ([docs/HARDWARE_TEST.md](docs/HARDWARE_TEST.md)).
