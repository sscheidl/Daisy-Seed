# MENDELEJEW on Daisy: changes

## Product 0.1.0 (voice 0.1.0), 2026-12-23

First firmware prototype, dry build. Built and host-tested locally; hardware, CPU load and
listening NOT MEASURED.

* Voice component `mendelejew-voice` 0.1.0: the monophonic voice of MENDELEJEW 0.1.4 (pinned
  at commit `5c862c1`) with caller-owned state, split at the pre-reverb stereo signal, output
  stage after the effect slot. Bit-identical to the pinned engine on the 13 reference scores
  with the pinned reverb in the slot, and on the 10 scores without audible reverb when the
  slot is bypassed.
* Faults (non-finite sample, resonator level, panic) are repaired by the main loop; the audio
  callback only renders silence meanwhile.
* The two sample tables are stored losslessly packed (338 KB to 241 KB) and expanded into
  SDRAM at start-up with a checksum, so that the image fits BOOT_SRAM (463,616 bytes).
* Product: one register for pots, MIDI CCs and the SQ protocol with per-parameter pickup;
  panel maps A and B in one image (`panel_map`, default B); kit keys with octave shift,
  Freeze and panic; note sources USB MIDI, DIN MIDI, kit and CV/gate with per-source keys and
  last-onset priority; SW18 input modes; CV IN 2 Brightness offset, GATE IN 2 Freeze; CV outs
  inactive; shared bootloader chord and SysEx; callback diagnostics over SQ.
* The parameter contract is firmware-only for now: the shared editors do not list MENDELEJEW
  until they have pages for it.
