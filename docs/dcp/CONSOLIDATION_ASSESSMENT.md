# Daisy Control Panel: consolidation assessment (Gate A)

**Status 2026-12-20:** assessment and proposal for [the owner brief](CLAUDE_CONSOLIDATION_WORK_ORDER.md).
Nothing is implemented and no product code changed. **Stopped at Gate A, waiting for the owner's decision (section 8).**

## 1. Summary

1. **No merger and no new framework.** The standalone app, the VST3 and the SD card page already share one
   JUCE-free C++ core (`editors/mod-on-daisy/src/core/`). Most of the "common core" the vision asks for exists.
2. **Repair first.** The VST3 can replace the patch stored in a Studio One song with an empty or foreign one when the
   kit loses power, is unplugged, or runs another firmware. Reproduced in software (F1). This is the most important finding.
3. **A closed enclosure is closer than expected.** KEKULÉ, MESSIER, FERRUM and MOREAU already accept their pots over
   MIDI CC, and FERRUM its buttons S1–S12 too. The control panel does not use any of this. One small panel page
   gives real benefit without a firmware change.
4. **Recommended first increment, three changes:** protect the song patch, make the sound-parameter pages live and honest
   about a silent kit, add a KEKULÉ panel page over the existing CCs.
5. **The MIDI bridge (instrument plugin) stays the right direction, but second.** A five-minute check in Studio One
   shows first how urgent it is (section 5).
6. **TAUREON MIDI engine: do not adopt now.** It is good at problems this app does not have (section 6).

## 2. Examined revisions and evidence

| Repository | Revision | Note |
| --- | --- | --- |
| Daisy-Seed | `95a43ff` (main) plus brief `596e3cb` | control panel and VST3 0.5.6, browser editor 0.4.5, Daisy Diagnostic 0.6.3 |
| TAUREON-Synth-Tool-V4 | `d96d252` | engine package 0.5.0; read-only |
| vst3_Plugins | `9171a13` | read-only |
| Daisy-Seed3-Desktop-Diagnostics | not examined | historical, see `diagnostics/docs/MIGRATION.md` |

**Evidence classes used here**

* **SIM:** a throw-away console program outside the repository compiled the unchanged `EditorComponent.cpp` and drove it
  against the built-in simulators, with `patch_changed` as the song state, as `Plugin.cpp` does. No MIDI or COM port was
  opened and no DAW was involved. Unplugging is the editor's own `Disconnect()`, a power cycle is a reconnect to a
  freshly started simulator. It was not committed; its cases should become the regression tests of change 1.
* **CODE:** read in the source at the revision above.
* **MEASURED (existing):** earlier hardware results at their own versions, not repeated.

**Open in the existing evidence:** 0.5.2 (stalled kit) and later have no hardware result. The SD share *core* passed on
the kit on 2026-11-08 ([log](SD_PAGE_LOG.md)), its GUI was not measured. Studio One beside the editor passed in one order
only (E7b, 2026-10-24). T4 (renamed automation parameters) was never run in Studio One. No test was rerun for this report.

## 3. What exists and what is duplicated

| Area | State | Duplication |
| --- | --- | --- |
| Matrix and sound-parameter sessions, patch formats, send thread, DDP and SD share | one C++ core, used by standalone and VST3 | a second client in the browser editor (`web/`, JavaScript) |
| SD share workflow | control panel (C++) | Daisy Diagnostic "SD share" tab (Python: `nebulae.py`, `looper.py` and two simulators, about 1,300 lines) |
| Board diagnostics (pots, keys, LEDs, CV, audio, SD test) | Daisy Diagnostic with its own firmware and DDP over USB CDC | none worth removing |
| Window shell | `EditorComponent` holds connection, SD workflow, project state and layout in one class (about 1,650 lines with its header) | none, but it makes F1-type errors easy |

The duplication has a visible cost: each renaming (FERRUM, MESSIER) touched C++, Python and JavaScript, and the
patch polling of 0.5.1 was written twice.

### Flows traced

| Flow | Finding |
| --- | --- |
| Discover and connect | Works by reading first: SQ, then Mod on Daisy. The VST3 tries once per change of the port list. |
| Read and write parameters | Matrix edits are live, coalesced and confirmed by CRC. SQ sliders send only on release (F3). |
| Pot moved on the kit | Shown: matrix base values from the monitor, SQ event 5. |
| Disconnect, restart, other firmware | The device state replaces the editor's state; the song state follows it (F1). |
| DAW beside the editor | Both programs share the port through Windows MIDI Services. Sending left the GUI thread in 0.5.0; receiving is still polled there every 10 ms. |
| SD management and diagnostics | Separate firmware personality and protocol. Ownership rules are careful and should stay untouched. |

## 4. Findings

Effort: S = a few files with a focused test, M = a new unit plus integration, L = several areas.

| ID | Class | Finding | Evidence | Effort | Recommendation |
| --- | --- | --- | --- | --- | --- |
| **F1** | **Proven defect, data loss** | The VST3 song patch is overwritten by the state of whatever is connected. If the song is then saved, the patch is gone. Four cases below. | SIM; `EditorComponent.cpp:471` (`PatchText`), `:1006` and `:1024` (`patch_changed` on every refresh), `:1018` (project patch used once), `Plugin.cpp:53` | S–M | **Fix first** |
| **F2** | Proven defect | A BABBAGE, Streichwurst or FOURIER kit that goes silent stays "connected" in green. After 30 s of silence: still ready, 30 lost requests, no message. Matrix kits do report this. | SIM; `SqSession.h:325-331`, `:350`. `Restarted()` (`:371`) is never used. | S | Fix with F3 |
| **F3** | Proven defect (usability) | Sliders on the sound-parameter pages send only when the mouse is released, so a filter sweep cannot be heard while dragging. | CODE; `SqPanel.h:389-392`; the matrix coalesces live edits in `Session::FlushEdits` | S | Fix, with the same coalescing |
| **F4** | Missing feature, high value | The panel cannot change the pots of matrix instruments, although their firmware accepts CCs. | CODE; no CC is sent anywhere in `src/` except by the simulator; table in section 5 | M | KEKULÉ page first |
| **F5** | Plausible risk | Lag in Studio One (owner, 2026-11-01/02). Observed before the send thread existed; cause never measured. | [MIDI_ARCHITECTURE.md](MIDI_ARCHITECTURE.md) section 2 | check: none | Owner check before the bridge |
| **F6** | Missing feature | Instrument plugin with a single port owner, adopted 2026-11-02, not implemented. The plugin is still a pass-through effect without MIDI. | CODE; `CMakeLists.txt`, `Plugin.cpp` | M–L | Second increment |
| **F7** | Awkward | Fixed pixel layout with a 1200 × 860 minimum window; plain rows of sliders on the parameter pages. | CODE; `Plugin.cpp:114`, `SqPanel.h` | M | Scale with the panel page, not as a separate project |
| **F8** | Maintenance cost | SD share exists in C++ and Python; a second editor exists in JavaScript. | section 3 | S | Freeze the copies (decision 4) |

### F1 in detail

| Case | Song state before | Song state after |
| --- | --- | --- |
| Matrix kit (KEKULÉ) power-cycled while the song is open | patch "MYSONG", one connection | empty matrix, no name |
| BABBAGE kit unplugged | product patch | an empty `.modpatch` |
| BABBAGE kit power-cycled, cutoff edited to 1234 Hz | 1234 Hz | 800 Hz (default) |
| BABBAGE song opened, kit still connecting, or a KEKULÉ kit connected instead | product patch | an empty `.modpatch` |

"On reconnecting, the device's state applies" is documented behaviour and sensible for the standalone app. The defect is
that the plugin treats that device state as the new song state. The kit keeps the matrix in RAM only, so every power cycle triggers it.

**Proposed rule:** the song patch changes only through a user edit, or a change on the kit during an established
connection with the *same* product. Connecting, disconnecting and foreign firmware never change it. After a reconnect the
song patch is offered again: BABBAGE and Streichwurst ask as today (device has priority); for matrix kits see decision 2.

## 5. Direction

### One application or several?

Keep two programs with clear roles:

* **Daisy Control Panel:** play, edit, manage (matrix, sound, SD card, update mode). This is where work goes.
* **Daisy Diagnostic:** board test with dedicated firmware over DDP. Its value is its independence from the app under
  development, and its measuring pages work. Porting them to JUCE would cost much and give the user nothing new.

A link between the two is enough. If one window is still wanted later, the C++ DDP session already exists to build on.

### What a closed enclosure can do today

| Firmware | Pots remote | Buttons and switches remote | Feedback to the panel | Missing |
| --- | --- | --- | --- | --- |
| KEKULÉ (MOD build) | CC20–27; also CC30–33 | model by CC28; keys by notes | base values of seven pot parameters; sounding model | reverb decay and CC30–33 have no feedback |
| FERRUM (MOD build) | CC20–27 | **S1–S12 by CC102–113** | base values of seven pots, loop mode | feedback for Inertial Slope; state of record, play and the other keys |
| MESSIER (MOD build) | CC20–27 | keys by notes | base values of the eight main pots | second pot page, mode switches |
| MOREAU | CC20–30 | warp by CC31 | none | feedback, switches |
| BABBAGE, Streichwurst, FOURIER | SQ parameters | BABBAGE start/stop, only with SW17 on Run | yes, SQ monitor | physical switches |
| Toy Piano | **none for the sound** | keys by notes | matrix only | remote pots need a firmware change |

Update mode is available remotely in every firmware. Recovery after a crash still needs S9+S16, RESET/BOOT or a power cycle.

**Why KEKULÉ first:** its feedback covers almost the whole page, so requested and applied values can be kept apart
honestly. A CC has no acknowledgement, so the page shows a value as applied only once the monitor reports it and marks
the controls without feedback. The pot does not move; the firmware already lets it take over when it is turned. FERRUM can follow from the same
CC table and would be the first instrument fully playable with the case closed. CC values have 128 steps; that is
acceptable for this purpose.

**Not proposed:** generic "virtual button" events. Where a function matters, a named function such as FERRUM's CC102
is clearer than a faked key press. It must never appear as a hardware measurement in the diagnostics.

### MIDI bridge

The decision of 2026-11-02 remains sound: one port owner, notes through the plugin, no second USB port, no dependency on Windows
MIDI Services, no new protocol. Two points have changed since:

* Sending already runs on its own thread with a time limit (`SendWorker`). It lives in the port, so the bridge can build on it.
* Section 2 of the old plan still describes direct sends on the message thread; that part is outdated.

**Check before building it (owner, about five minutes, version 0.5.6):** edit matrix cells in the VST3 with "Daisy Seed
External" enabled in Studio One, then disabled. If the lag disappears when disabled, the shared port is the cause and the bridge is
the cure. If it stays, the cause is the GUI thread and the bridge alone will not help.

| Role | Product | Notes, CC, aftertouch, clock | Recall and automation |
| --- | --- | --- | --- |
| Native sound generator | Kekulé, Mendelejew, Toy Piano Classic (vst3_Plugins) | into the desktop DSP | own plugin state; separate products, unchanged |
| Hardware instrument bridge | **new plugin ID**, later | through the plugin to the kit | song patch; automation after T4 |
| Hardware FX editor | today's "Mod on Daisy" effect, ID unchanged | not handled; Studio One talks to the port itself | song patch, no automation |

Audio always comes back through the audio interface. One plugin instance controls a kit; further instances and the
standalone app must show "in use" instead of sending as well. Today nothing prevents two instances from both sending. A bridge has
to pass clock on explicitly, because a host does not deliver it to the plugin as ordinary MIDI; this is unplanned so far.
T4 is needed only when automation is designed, not for the first increment.

### GUI: what to take from the native plugins

Take the ideas, not the code. Useful: a fixed base layout with 50–200 % zoom at constant aspect ratio, display
scale combined with user zoom, knobs with value arcs, Ctrl+click to reset, typed values, and asking the host before resizing. JUCE
can do all of this in the current UI. Switching to VSTGUI would mean rewriting every page. The three native
plugins copy their window-sizing code from each other (`common/` is empty), which shows that a shared library is not needed at this scale yet.

## 6. TAUREON MIDI engine

| | (a) keep and improve the JUCE path | (b) reuse parts | (c) adopt the CMake engine |
| --- | --- | --- | --- |
| Benefit for Daisy | covers today's messages (control frames up to 120 bytes) | strict SysEx parser, loss markers | abort of a stuck send, guaranteed quiet close, device-loss state, exact port identity |
| Cost | none | C++20 or a rewrite; a copy to maintain | C++20 instead of C++17, Windows/MSVC only, matching static runtime, exact version pin, second MIDI stack beside JUCE |
| What stays to be done | note queue and port owner for the bridge | the same | the same: `send()` blocks and the engine has no queue for the audio thread |
| Risk | JUCE waits 5 s on a stuck SysEx; contained by `SendWorker` | low benefit | WMS crash of 2026-12-19 not yet cleared by a long run; hardware acceptance open |

**Conclusion: (a), do not adopt now.** Licence is no obstacle (MIT). The engine's strengths are large SysEx transfers and exact routing, which fit the D-50
and K5000 tools. The planned comparison exists as
[TAUREON issue 29](https://github.com/sscheidl/TAUREON-Synth-Tool-V4/issues/29): it recommends the own engine over
libremidi and finds Windows MIDI Services still in preview. It did not consider a Daisy plugin and measured no
hardware, so it does not change this result.

**Reconsider** if a fault is measured in JUCE's MIDI path that `SendWorker` cannot contain, or if Daisy needs large SysEx transfers such as samples or
firmware. Keep the existing `Transport` interface as the place where an engine could be plugged in.

## 7. Options and proposed sequence

| | A. Repair only | **B. Staged (recommended)** | C. Merge and framework |
| --- | --- | --- | --- |
| Content | F1, F2, F3 | A plus one panel page, then the bridge if the check supports it | one app incl. diagnostics, templates, shared GUI library |
| User benefit | songs are safe, editing feels right | also: playing with the case closed, simpler DAW setup | late; little that B does not give |
| Effort and risk | S–M, low | M per step, each usable alone | L, high; risks tested SD and diagnostics paths |
| Can stop after | yes | after every step | no |

**Increment 1** (host only; no firmware, protocol or plugin ID change):

| # | Change | Affected | Benefit | Validation |
| --- | --- | --- | --- | --- |
| 1 | Song patch protected (F1) | `EditorComponent`, `Plugin.cpp`; the rule as a small JUCE-free class in `core/` | no lost patches | the four cases as host tests; owner: save a song, power-cycle the kit, reopen |
| 2 | Live, coalesced SQ sliders and an honest link state (F2, F3) | `SqSession.h`, `SqPanel.h` | audible sweeps; a dead kit is visible | existing SQ tests plus one for each; owner: one sweep |
| 3 | KEKULÉ panel page over existing CCs with feedback, scalable layout (F4, part of F7) | new page in `src/ui/`, CC table in `core/` | sound editable with the case closed, standalone and VST3 | codec and feedback test against the simulator; owner: ordinary use |

Changes 1 and 2 belong in one release; 3 can follow separately.

**Increment 2, after the check in section 5:** the bridge as a new plugin, built on the existing core. Move connection
handling out of `EditorComponent` as part of that step, because the bridge needs it; not earlier as a cleanup.

**Later, only if wanted:** FERRUM page; Toy Piano remote pots (firmware work, with the modular policy and golden tests);
automation after T4.

**Deliberately not built:** a page builder or template generator, a plugin loader, a general synth framework, one merged app including
diagnostics, DDP over MIDI, an own driver or second USB port, a VSTGUI conversion, a new shared
repository, and a GUI library before a second page has shown what is really common.

## 8. Decisions needed from the owner

1. **Increment 1:** approve changes 1–3, or only the repairs 1 and 2?
2. **Matrix kit after a power cycle in the VST3:** send the song patch automatically when the kit reports an empty matrix, and ask
   when it holds something different (recommended), or always ask?
3. **Bridge:** keep it as increment 2, dependent on the Studio One check (recommended), or start it now?
4. **Second copies:** freeze the Python "SD share" tab and the browser editor, fixes only (recommended)? Removing the tab
   could follow once the control panel's SD page has been used on the kit.
5. **TAUREON:** agree not to adopt it for now?

Until then nothing is implemented.
