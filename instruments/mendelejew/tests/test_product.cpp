// SPDX-License-Identifier: MIT
// The MENDELEJEW product layer on the host, without the board: the parameter register
// (defaults, Damping mirrored once, CC plan), the note sources (keys per source, last
// onset, mode changes, pitch wheel, CV and gates), the panel (pickup per parameter, keys,
// octaves, Freeze, panic, bootloader chord, LEDs) and the composition with its hand-over
// of DSP rebuilds between the audio side and the main loop, including two threads.
// The register's defaults and a changed patch are rendered against the pinned engine.
#include "panel.h"
#include "engine/engine.h"
#include "product.h"
#include "register.h"
#include "sources.h"

#include <atomic>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <new>
#include <thread>
#include <vector>

using namespace mendelejew;
using namespace mendelejew::product;

static thread_local bool in_audio = false;
static std::atomic<unsigned> allocations{0};
[[gnu::noinline]] void* operator new(std::size_t n) {
    if(in_audio)
        allocations.fetch_add(1);
    if(void* p = std::malloc(n ? n : 1))
        return p;
    throw std::bad_alloc();
}
[[gnu::noinline]] void operator delete(void* p) noexcept { std::free(p); }
[[gnu::noinline]] void operator delete(void* p, std::size_t) noexcept { std::free(p); }

static int failures = 0;
#define CHECK(cond)                                                                                \
    do {                                                                                           \
        if(!(cond)) {                                                                              \
            std::printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);                            \
            ++failures;                                                                            \
        }                                                                                          \
    } while(0)

// What the pinned plug-in hands to its engine for a normalized parameter: its
// EngineValue() (source/parameters.h of the pin; the plug-in shell is not vendored).
// Index 13 is Damping, mirrored since 0.1.4.
static double PluginEngineValue(int index, double normalized) {
    const double v = elements_synth::ControlClamp01(normalized);
    return index == int(Control::Damping) ? 1.0 - v : v;
}

// A product with its storage, driven like the firmware drives it.
struct Rig {
    std::unique_ptr<DryPart> storage{new DryPart};
    Product<> product;
    State state;
    NoteRouter router;
    float left[kMaxBlock], right[kMaxBlock];
    Rig() {
        std::memset(static_cast<void*>(storage.get()), 0xa5, sizeof(DryPart));
        if(!product.Prepare(48000.f, *storage))
            std::abort();
    }
    Instrument& Voice() { return product.Voice(); }
    void Apply() {
        for(unsigned i = 0; i < kControlCount; ++i)
            Voice().SetControl(Control(i), EngineControl(state, Control(i)));
    }
    // One audio callback; `serve` runs the main loop's part afterwards.
    void Block(bool serve = true) {
        Apply();
        in_audio = true;
        product.Render(left, right, kMaxBlock);
        in_audio = false;
        if(serve)
            product.Service();
    }
    bool Silent() const {
        for(std::size_t i = 0; i < kMaxBlock; ++i)
            if(left[i] != 0.f || right[i] != 0.f)
                return false;
        return true;
    }
    bool Bounded() const {
        for(std::size_t i = 0; i < kMaxBlock; ++i)
            if(!std::isfinite(left[i]) || !std::isfinite(right[i]) || std::fabs(left[i]) > 1.f
               || std::fabs(right[i]) > 1.f)
                return false;
        return true;
    }
};

static void TestRegister() {
    State s;
    // The defaults are the pinned controls' defaults, bit for bit; Damping is the
    // plug-in's 0.75 in the register and the hardware's 0.25 in the voice.
    for(unsigned i = 0; i < kControlCount; ++i)
        CHECK(EngineControl(s, Control(i)) == float(elements_synth::kControlDefaults[i]));
    CHECK(Get(s, kVoice, id::Damping) == 75000);
    CHECK(EngineControl(s, Control::Damping) == 0.25f);
    // Mirrored, and only once: more Damping is a shorter sound.
    CHECK(WriteParam(s, kVoice, id::Damping, 100000) && EngineControl(s, Control::Damping) == 0.f);
    CHECK(WriteParam(s, kVoice, id::Damping, 0) && EngineControl(s, Control::Damping) == 1.f);
    CHECK(WriteParam(s, kVoice, id::Damping, 30000));
    CHECK(EngineControl(s, Control::Damping) == float(PluginEngineValue(13, 0.3)));
    CHECK(Get(s, kVoice, id::Damping) == 30000); // reads back what was written
    // Every other control passes as it is.
    CHECK(WriteParam(s, kVoice, id::Geometry, 60000) && EngineControl(s, Control::Geometry) == 0.6f);
    CHECK(WriteParam(s, kVoice, id::Coarse, -7400) && Get(s, kVoice, id::Coarse) == -7000); // whole semitones
    CHECK(elements_synth::CoarseSemitones(EngineControl(s, Control::Coarse)) == -7);
    CHECK(WriteParam(s, kVoice, id::Fine, 150000)); // +150 cents
    CHECK(std::fabs(elements_synth::FineSemitones(EngineControl(s, Control::Fine)) - 1.5) < 1e-6);
    CHECK(WriteParam(s, kVoice, id::Freeze, 1000) && EngineControl(s, Control::Freeze) == 1.f);
    // Clamped, unknown and read-only.
    CHECK(WriteParam(s, kVoice, id::Volume, 250000) && Get(s, kVoice, id::Volume) == 100000);
    CHECK(WriteParam(s, kVoice, id::Volume, -5) && Get(s, kVoice, id::Volume) == 0);
    CHECK(!WriteParam(s, kVoice, 99, 0) && !WriteParam(s, 7, 1, 0));
    CHECK(!WriteParam(s, kProduct, id::InputMode, 1000) && WriteParam(s, kProduct, id::InputMode, 2000, true));
    CHECK(!WriteParam(s, kProduct, id::DspRecoveries, 1000));
    int32_t v = 1;
    CHECK(!ReadParam(s, kProduct, 99, v));

    // The plug-in's six controllers, and nothing else.
    const struct {
        uint8_t cc;
        uint16_t pid;
    } plan[] = {{21, id::Geometry}, {22, id::Brightness}, {23, id::Damping}, {24, id::Position}, {33, id::Volume},
                {91, id::Space}};
    int mapped = 0;
    for(unsigned cc = 0; cc < 128; ++cc)
        mapped += ParamOfCc(uint8_t(cc)).desc != nullptr;
    CHECK(mapped == 6);
    for(const auto& p : plan) {
        const CcTarget t = ParamOfCc(p.cc);
        CHECK(t.desc && t.component == kVoice && t.desc->id == p.pid);
        if(t.desc) {
            CHECK(FromCc(*t.desc, 0) == 0 && FromCc(*t.desc, 127) == 100000);
            CHECK(std::abs(FromCc(*t.desc, 64) - int32_t(std::lround(100000.0 * 64 / 127))) <= 1);
        }
    }
    // CC 23 at the top is the shortest sound.
    State c;
    WriteParam(c, kVoice, id::Damping, FromCc(*ParamOfCc(23).desc, 127));
    CHECK(EngineControl(c, Control::Damping) == 0.f);
}

// The product at the register's values is the pinned engine at the plug-in's.
static void TestPinnedParity() {
    for(int patch = 0; patch < 2; ++patch) {
        elements_synth::Engine engine;
        CHECK(engine.Prepare(48000.0) && engine.Quantum() == int(kQuantum));
        engine.Reset(Instrument::kDefaultSeed);
        Rig rig;
        if(patch == 1) {
            const struct {
                Control control;
                double plugin; // the plug-in's normalized parameter
            } changes[] = {{Control::Damping, 0.3}, {Control::Geometry, 0.6}, {Control::BowLevel, 0.4},
                           {Control::Space, 0.15}, {Control::Volume, 0.8}, {Control::Brightness, 0.7}};
            for(const auto& ch : changes) {
                engine.JumpControl(ch.control, float(PluginEngineValue(int(ch.control), ch.plugin)));
                WriteParam(rig.state, kVoice, VoiceId(ch.control), int32_t(std::lround(ch.plugin * 100000.0)));
                rig.Voice().JumpControl(ch.control, EngineControl(rig.state, ch.control));
            }
        }
        std::size_t differing = 0;
        float peak = 0.f;
        float l[kQuantum], r[kQuantum];
        for(int block = 0; block < 1500; ++block) {
            if(block == 10) {
                engine.NoteOn(60, 100);
                rig.router.NoteOn(rig.Voice(), SourceUsb, 60, 100);
            }
            if(block == 300) {
                engine.NoteOn(67, 80);
                rig.router.NoteOn(rig.Voice(), SourceDin, 67, 80);
            }
            if(block == 500) {
                engine.NoteOff(67);
                rig.router.NoteOff(rig.Voice(), SourceDin, 67);
            }
            if(block == 700) {
                engine.NoteOff(60);
                rig.router.NoteOff(rig.Voice(), SourceUsb, 60);
            }
            if(block == 800) {
                engine.SetControl(Control::Damping, float(PluginEngineValue(13, 0.9)));
                WriteParam(rig.state, kVoice, id::Damping, 90000);
            }
            rig.Block();
            for(std::size_t q = 0; q < kMaxBlock; q += kQuantum) {
                engine.Render(l, r);
                for(std::size_t i = 0; i < kQuantum; ++i) {
                    differing += l[i] != rig.left[q + i] || r[i] != rig.right[q + i];
                    peak = std::fmax(peak, std::fmax(std::fabs(rig.left[q + i]), std::fabs(rig.right[q + i])));
                }
            }
        }
        CHECK(differing == 0);
        CHECK(peak > 0.01f && peak <= 1.f);
        CHECK(rig.product.Stats().muted_quanta == 0 && rig.product.Recoveries() == 0);
        std::printf("  parity patch %d: 72000 frames, differing %zu, peak %.4f\n", patch, differing, double(peak));
    }
}

static void TestSources() {
    Rig rig;
    Instrument& v = rig.Voice();
    NoteRouter& r = rig.router;
    // The same note from three sources is three keys.
    r.NoteOn(v, SourceUsb, 60, 100);
    r.NoteOn(v, SourceDin, 60, 90);
    r.NoteOn(v, SourcePanel, 60, 100);
    CHECK(v.HeldCount() == 3 && v.SoundingKey() == int(KeyOf(SourcePanel, 60)));
    r.NoteOff(v, SourceDin, 60);
    rig.Block();
    CHECK(v.Gate() && v.HeldCount() == 2 && v.SoundingKey() == int(KeyOf(SourcePanel, 60)));
    r.NoteOff(v, SourcePanel, 60);
    rig.Block();
    CHECK(v.Gate() && v.SoundingKey() == int(KeyOf(SourceUsb, 60)));
    r.NoteOff(v, SourceUsb, 60);
    rig.Block();
    CHECK(!v.Gate() && v.HeldCount() == 0);
    // Last accepted onset sounds; a release falls back to the most recent key still held.
    r.NoteOn(v, SourceUsb, 48, 100);
    r.NoteOn(v, SourcePanel, 64, 100);
    r.NoteOn(v, SourceDin, 72, 100);
    CHECK(v.SoundingNote() == 72);
    r.NoteOff(v, SourceUsb, 48); // not the sounding one: nothing changes
    CHECK(v.SoundingNote() == 72);
    r.NoteOff(v, SourceDin, 72);
    CHECK(v.SoundingNote() == 64 && v.SoundingKey() == int(KeyOf(SourcePanel, 64)));
    r.NoteOff(v, SourcePanel, 64);
    rig.Block();
    CHECK(!v.Gate());
    // Two kit keys on the same note (S8, and S1 an octave up): a release ends its own.
    r.KeyOn(v, SourcePanel, 7, 72, 100);
    r.KeyOn(v, SourcePanel, 0, 72, 100);
    r.KeyOff(v, SourcePanel, 7);
    rig.Block();
    CHECK(v.Gate() && v.SoundingNote() == 72 && v.HeldCount() == 1);
    r.KeyOff(v, SourcePanel, 0);
    rig.Block();
    CHECK(!v.Gate());
    // Velocity 0 never opens the gate.
    r.NoteOn(v, SourceUsb, 60, 0);
    rig.Block();
    CHECK(!v.Gate() && v.HeldCount() == 0);

    // The wheel: +-2 semitones, owned by the last MIDI source that moved it.
    r.Bend(v, SourceUsb, 8191);
    for(int i = 0; i < 40; ++i)
        rig.Block();
    r.NoteOn(v, SourceUsb, 60, 100);
    rig.Block();
    CHECK(std::fabs(v.Pitch() - 60.f) < 1e-6f); // the wheel is not part of the note
    r.Bend(v, SourceDin, -8192);
    r.Lost(v, SourceUsb); // USB unplugged: its key goes, the wheel is DIN's and stays
    rig.Block();
    CHECK(!v.Gate());
    r.Bend(v, SourcePanel, 4000); // not a MIDI source
    r.Lost(v, SourceDin);

    // SW18. MIDI + kit: CV is off.
    CHECK(SourceEnabled(ModeMidiKit, SourceUsb) && SourceEnabled(ModeMidiKit, SourceDin)
          && SourceEnabled(ModeMidiKit, SourcePanel) && !SourceEnabled(ModeMidiKit, SourceCv));
    CHECK(SourceEnabled(ModeMidiCvKit, SourceUsb) && SourceEnabled(ModeMidiCvKit, SourceCv));
    CHECK(!SourceEnabled(ModeCvKit, SourceUsb) && !SourceEnabled(ModeCvKit, SourceDin)
          && SourceEnabled(ModeCvKit, SourcePanel) && SourceEnabled(ModeCvKit, SourceCv));
    r.NoteOn(v, SourceUsb, 50, 100);
    r.NoteOn(v, SourcePanel, 62, 100);
    r.NoteOn(v, SourceDin, 55, 100);
    r.SetMode(v, ModeCvKit); // MIDI switched off: its keys go, the kit's key takes over
    CHECK(v.HeldCount() == 1 && v.SoundingNote() == 62);
    rig.Block();
    CHECK(v.Gate());
    r.NoteOn(v, SourceUsb, 70, 100); // ignored
    CHECK(v.SoundingNote() == 62);
    r.NoteOff(v, SourcePanel, 62);
    rig.Block();
    CHECK(!v.Gate());

    // CV: a gate that is high when CV is switched on waits for its next rising edge.
    CvInput cv;
    State& s = rig.state;
    r.SetMode(v, ModeMidiKit);
    CvFrame f;
    f.gate1 = true;
    f.cv1 = 0.2f; // 1 V: C5
    CvInput::Output o = cv.Process(f, s, r, v);
    CHECK(!o.gate && v.HeldCount() == 0); // CV is off in this position
    r.SetMode(v, ModeMidiCvKit);
    o = cv.Process(f, s, r, v);
    CHECK(!o.gate && v.HeldCount() == 0); // still the old gate
    f.gate1 = false;
    cv.Process(f, s, r, v);
    f.gate1 = true;
    o = cv.Process(f, s, r, v);
    CHECK(o.gate && v.SoundingKey() == int(kCvKey) && v.SoundingNote() == 72);
    rig.Block();
    CHECK(v.Gate() && std::fabs(v.Pitch() - 72.f) < 1e-4f);
    // The CV is tracked while its key sounds: a slide without a new strike.
    f.cv1 = 0.2f + 0.5f / 60.f; // half a semitone up
    cv.Process(f, s, r, v);
    rig.Block();
    CHECK(std::fabs(v.Pitch() - 72.5f) < 1e-3f && v.SoundingNote() == 72);
    // A keyboard note on top is not bent by the CV; after its release the CV is back.
    r.NoteOn(v, SourceUsb, 40, 100);
    cv.Process(f, s, r, v);
    rig.Block();
    CHECK(std::fabs(v.Pitch() - 40.f) < 1e-6f);
    r.NoteOff(v, SourceUsb, 40);
    cv.Process(f, s, r, v);
    rig.Block();
    CHECK(std::fabs(v.Pitch() - 72.5f) < 1e-3f);
    // The trims: +25 cents offset, +10 cents per octave.
    WriteParam(s, kProduct, id::CvPitchTrim, 25000);
    CHECK(std::fabs(CvPitch(0.f, s) - 60.25f) < 1e-4f);
    WriteParam(s, kProduct, id::CvScaleTrim, 10000);
    CHECK(std::fabs(CvPitch(0.4f, s) - (60.25f + 2.f * 12.1f)) < 1e-3f);
    CHECK(CvPitch(-1.f, s) == 0.f && CvPitch(1.f, s) == 120.25f + 5.f * 0.1f);
    CHECK(CvPitch(std::nanf(""), s) == 60.f);
    // Gate down: the key goes up. Five 1 ms ticks high, five low: each one is a note.
    f.gate1 = false;
    o = cv.Process(f, s, r, v);
    rig.Block();
    CHECK(!o.gate && !v.Gate());
    int strikes = 0;
    for(int pulse = 0; pulse < 4; ++pulse)
        for(int tick = 0; tick < 10; ++tick) {
            f.gate1 = tick < 5;
            const bool before = cv.Process(f, s, r, v).gate;
            rig.Block();
            strikes += tick == 0 && before && v.Gate();
            if(tick == 9)
                CHECK(!v.Gate());
        }
    CHECK(strikes == 4);
    // CV IN 2: Brightness around the register's value, a dead zone at 0 V, the depth of
    // the register; GATE IN 2 holds Freeze. Neither acts while CV is switched off.
    f = CvFrame();
    f.cv2 = 0.01f;
    CHECK(cv.Process(f, s, r, v).brightness_offset == 0.f);
    f.cv2 = 1.f;
    CHECK(std::fabs(cv.Process(f, s, r, v).brightness_offset - 0.5f) < 1e-6f);
    f.cv2 = -1.f;
    WriteParam(s, kProduct, id::CvBrightDepth, 100000);
    CHECK(std::fabs(cv.Process(f, s, r, v).brightness_offset + 1.f) < 1e-6f);
    f.gate2 = true;
    CHECK(cv.Process(f, s, r, v).freeze);
    r.SetMode(v, ModeMidiKit);
    o = cv.Process(f, s, r, v);
    CHECK(!o.freeze && o.brightness_offset == 0.f);
    // Switching CV off while its key is down releases it.
    r.SetMode(v, ModeCvKit);
    f = CvFrame();
    cv.Process(f, s, r, v);
    f.gate1 = true;
    cv.Process(f, s, r, v);
    CHECK(v.HeldCount() == 1);
    r.SetMode(v, ModeMidiKit);
    CHECK(v.HeldCount() == 0);
    o = cv.Process(f, s, r, v);
    CHECK(!o.gate);
}

static ControlFrame Frame(float pots, uint32_t ms) {
    ControlFrame f;
    for(float& p : f.pots)
        p = pots;
    f.ms = ms;
    return f;
}
static uint32_t Led(const Controls& c, int index) { return (c.LedFrame() >> (2 * index)) & 3u; }

static void TestControls() {
    Controls c;
    State s;
    const State defaults;
    uint32_t ms = 0;
    ControlFrame f = Frame(0.9f, ++ms);
    // Power-up: every pot is off its parameter; nothing is written, however long it stands.
    for(int i = 0; i < 2000; ++i) {
        f.ms = ++ms;
        CHECK(!c.Process(f, s).state_changed);
    }
    CHECK(std::memcmp(&s, &defaults, sizeof(State)) == 0);
    for(int p = 0; p < kPots; ++p)
        CHECK(c.Latched(p)); // none of the defaults is within reach of 0.9
    // VR4 (Geometry, 20 %) comes down from 0.9: nothing until it reaches 0.2, then it follows.
    for(float pot = 0.9f; pot > 0.3f; pot -= 0.01f) {
        f.pots[3] = pot;
        f.ms = ++ms;
        c.Process(f, s);
    }
    CHECK(Get(s, kVoice, id::Geometry) == 20000 && c.Latched(3));
    for(float pot = 0.3f; pot > 0.1f; pot -= 0.01f) {
        f.pots[3] = pot;
        f.ms = ++ms;
        c.Process(f, s);
    }
    CHECK(!c.Latched(3) && std::abs(Get(s, kVoice, id::Geometry) - 10000) < 1500);
    // Noise below the hysteresis writes nothing.
    const int32_t before = Get(s, kVoice, id::Geometry);
    const float rest = f.pots[3];
    for(int i = 0; i < 500; ++i) {
        f.pots[3] = rest + ((i & 1) ? 0.0015f : -0.0015f);
        f.ms = ++ms;
        CHECK(!c.Process(f, s).state_changed);
    }
    CHECK(Get(s, kVoice, id::Geometry) == before);
    // A change from MIDI or the app takes the pot off again: it does not write back.
    WriteParam(s, kVoice, id::Geometry, 80000);
    c.Latch(kVoice, id::Geometry);
    f.pots[3] = rest + 0.05f;
    f.ms = ++ms;
    c.Process(f, s);
    CHECK(Get(s, kVoice, id::Geometry) == 80000 && c.Latched(3));
    // VR6 is Damping in the register's sense: the pot at the top is 100 %.
    for(float pot = 0.9f; pot >= 0.7f; pot -= 0.01f) {
        f.pots[5] = pot;
        f.ms = ++ms;
        c.Process(f, s);
    }
    f.pots[5] = 1.f;
    f.ms = ++ms;
    c.Process(f, s);
    CHECK(Get(s, kVoice, id::Damping) == 100000 && EngineControl(s, Control::Damping) == 0.f);

    // Map B (default): SW17 selects Edit; D9 shows it. Every pot but VR8 leaves its
    // parameter, and the Play values stay what they were.
    f.pots[7] = 1.f; // pick Volume up first
    f.ms = ++ms;
    c.Process(f, s);
    f.pots[7] = 0.6f;
    f.ms = ++ms;
    c.Process(f, s);
    CHECK(Get(s, kVoice, id::Volume) == 60000 && !c.Latched(7));
    const State play = s;
    f.sw17 = true;
    f.ms = ++ms;
    ControlOutput out = c.Process(f, s);
    CHECK(c.Page() == 1 && out.state_changed && Get(s, kProduct, id::PotPage) == 1000 && Led(c, 8) == 3);
    for(int p = 0; p < 7; ++p)
        CHECK(c.Latched(p));
    CHECK(!c.Latched(7)); // Volume on both pages: stays attached
    for(int i = 0; i < 300; ++i) {
        f.ms = ++ms;
        c.Process(f, s);
    }
    for(unsigned i = 0; i < kControlCount; ++i)
        CHECK(s.value[kVoice][i] == play.value[kVoice][i]);
    f.pots[7] = 0.5f;
    f.ms = ++ms;
    c.Process(f, s);
    CHECK(Get(s, kVoice, id::Volume) == 50000);
    // Edit: VR7 is Contour (100 %); the pot at 0.9 goes up to it and then moves it.
    f.pots[6] = 1.f;
    f.ms = ++ms;
    c.Process(f, s);
    f.pots[6] = 0.4f;
    f.ms = ++ms;
    c.Process(f, s);
    CHECK(Get(s, kVoice, id::Contour) == 40000 && Get(s, kVoice, id::Space) == play.value[kVoice][15]);
    // Back to Play: VR7 stands at 0.4, SPACE is 50 %: off its parameter until it gets there.
    f.sw17 = false;
    f.ms = ++ms;
    c.Process(f, s);
    CHECK(c.Page() == 0 && Led(c, 8) == 0 && c.Latched(6) && Get(s, kVoice, id::Space) == 50000);
    // Map A: SW17 does nothing.
    WriteParam(s, kProduct, id::PanelMap, MapA * 1000);
    f.sw17 = true;
    f.ms = ++ms;
    c.Process(f, s);
    CHECK(c.Page() == 0 && Get(s, kProduct, id::PotPage) == 0 && Led(c, 8) == 0);
    WriteParam(s, kProduct, id::PanelMap, MapB * 1000);
    f.sw17 = false;

    // SW18 is the input mode, shown on D13..D15.
    for(uint8_t sw = 0; sw < 3; ++sw) {
        f.sw18 = sw;
        f.ms = ++ms;
        c.Process(f, s);
        CHECK(Get(s, kProduct, id::InputMode) == sw * 1000);
        for(int d = 0; d < 3; ++d)
            CHECK(Led(c, 12 + d) == (d == sw ? 2u : 0u));
    }
    f.sw18 = 0;

    // S1..S8: C major from C4; the LEDs follow the keys.
    auto press = [&](uint16_t keys) {
        f.keys = keys;
        f.ms = ++ms;
        return c.Process(f, s);
    };
    out = press(1u << 0);
    CHECK(out.key_count == 1 && out.keys[0].on && out.keys[0].note == 60 && Led(c, 0) == 3);
    out = press((1u << 0) | (1u << 7));
    CHECK(out.key_count == 1 && out.keys[0].on && out.keys[0].note == 72);
    // S11: an octave up for the keys pressed from now on. S1 is still down and keeps
    // its C4; its release ends C4, not C5.
    out = press((1u << 0) | (1u << 7) | (1u << 10));
    CHECK(out.key_count == 0 && Get(s, kProduct, id::Octave) == 1000 && Led(c, 10) == 1 && Led(c, 9) == 0);
    out = press((1u << 7) | (1u << 10));
    CHECK(out.key_count == 1 && !out.keys[0].on && out.keys[0].note == 60);
    out = press(1u << 0);
    CHECK(out.key_count == 2); // S8 released (C5), S1 pressed again: now C5, and another key
    CHECK(!out.keys[0].on && out.keys[0].note == 72 && out.keys[0].key == 7);
    CHECK(out.keys[1].on && out.keys[1].note == 72 && out.keys[1].key == 0);
    press(0);
    press(1u << 10);
    press(0);
    press(1u << 10);
    press(0);
    CHECK(Get(s, kProduct, id::Octave) == 2000 && Led(c, 10) == 3); // two up is the limit
    for(int i = 0; i < 5; ++i) {
        press(1u << 9);
        press(0);
    }
    CHECK(Get(s, kProduct, id::Octave) == -2000 && Led(c, 9) == 3 && Led(c, 10) == 0);
    out = press(1u << 0);
    CHECK(out.keys[0].note == 36);
    press(0);
    press(1u << 10);
    press(0);
    press(1u << 10);
    press(0);
    CHECK(Get(s, kProduct, id::Octave) == 0);

    // S12 toggles Freeze; D12 shows what the callback reports as effective.
    out = press(1u << 11);
    CHECK(out.state_changed && Get(s, kVoice, id::Freeze) == 1000);
    press(0);
    f.freeze = true;
    press(0);
    CHECK(Led(c, 11) == 3);
    f.freeze = false;
    press(1u << 11);
    press(0);
    CHECK(Get(s, kVoice, id::Freeze) == 0 && Led(c, 11) == 0);
    // S9 and S13..S15 do nothing on their own.
    const State quiet = s;
    for(int key : {8, 12, 13, 14}) {
        out = press(uint16_t(1u << key));
        CHECK(out.key_count == 0 && !out.panic && !out.state_changed);
        out = press(0);
        CHECK(out.key_count == 0 && !out.panic && !out.state_changed);
    }
    CHECK(std::memcmp(&s, &quiet, sizeof(State)) == 0);

    // S16: panic on release. D16 shows the silence the callback reports.
    out = press(1u << 15);
    CHECK(!out.panic);
    out = press(0);
    CHECK(out.panic);
    f.muted = true;
    press(0);
    CHECK(Led(c, 15) == 3);
    f.muted = false;
    // S9+S16: the bootloader after 5 s, and never a panic, whether finished or let go.
    press(1u << 15);
    out = press((1u << 15) | (1u << 8));
    for(int i = 0; i < 2000; ++i) {
        f.ms = ++ms;
        out = c.Process(f, s);
        CHECK(!out.bootloader && !out.panic);
    }
    out = press(1u << 8); // let go early
    CHECK(!out.panic && !out.bootloader);
    out = press(0);
    CHECK(!out.panic);
    press((1u << 15) | (1u << 8));
    bool boot = false;
    for(int i = 0; i < 5100 && !boot; ++i) {
        f.ms = ++ms;
        out = c.Process(f, s);
        CHECK(!out.panic);
        boot = out.bootloader;
    }
    CHECK(boot);
    out = press(0);
    CHECK(!out.panic && !out.bootloader);
    // A third key with the chord is not the chord.
    press((1u << 15) | (1u << 8) | (1u << 12));
    for(int i = 0; i < 6000; ++i) {
        f.ms = ++ms;
        CHECK(!c.Process(f, s).bootloader);
    }
    press(0);
}

static void TestHandOver() {
    // A non-finite sample: silence until the main loop has rebuilt the DSP, keys up.
    {
        Rig rig;
        rig.router.NoteOn(rig.Voice(), SourceUsb, 60, 100);
        for(int i = 0; i < 50; ++i)
            rig.Block();
        CHECK(!rig.Silent());
        rig.Voice().InjectFaultForTest();
        rig.Block(false);
        CHECK(rig.product.Muted() && rig.Voice().HeldCount() == 0);
        for(int i = 0; i < 20; ++i) { // the main loop is late: still silence, nothing breaks
            rig.Block(false);
            CHECK(rig.Silent() && rig.product.Muted());
        }
        CHECK(rig.product.Service() && !rig.product.Service());
        rig.Block();
        CHECK(!rig.product.Muted());
        const ProductStats stats = rig.product.Stats();
        CHECK(stats.non_finite == 1 && stats.resonator == 0 && stats.silences == 0 && rig.product.Recoveries() == 1);
        CHECK(stats.muted_quanta >= 40);
        rig.router.NoteOn(rig.Voice(), SourceUsb, 62, 100);
        bool sound = false;
        for(int i = 0; i < 50; ++i) {
            rig.Block();
            sound = sound || !rig.Silent();
            CHECK(rig.Bounded());
        }
        CHECK(sound);
    }
    // The resonator's own panic: the keys stay, the voice comes back.
    {
        Rig rig;
        rig.router.NoteOn(rig.Voice(), SourcePanel, 60, 100);
        for(int i = 0; i < 20; ++i)
            rig.Block();
        rig.storage->ForcePanicForTest();
        rig.Block(false);
        rig.Block(false);
        CHECK(rig.product.Muted() && rig.Silent());
        CHECK(rig.product.Service());
        for(int i = 0; i < 3; ++i)
            rig.Block();
        CHECK(!rig.product.Muted() && rig.Voice().HeldCount() == 1);
        CHECK(rig.product.Stats().resonator == 1 && rig.product.Service() == false);
        rig.router.NoteOn(rig.Voice(), SourcePanel, 64, 100);
        bool sound = false;
        for(int i = 0; i < 30; ++i) {
            rig.Block();
            sound = sound || !rig.Silent();
        }
        CHECK(sound);
    }
    // Panic: the next quantum fades to zero, then silence without a tail; not a defect.
    {
        Rig rig;
        WriteParam(rig.state, kVoice, id::Damping, 0); // rings for a long time
        rig.Voice().JumpControl(Control::Damping, 1.f);
        rig.router.NoteOn(rig.Voice(), SourceUsb, 48, 127);
        for(int i = 0; i < 100; ++i)
            rig.Block();
        rig.router.NoteOff(rig.Voice(), SourceUsb, 48);
        for(int i = 0; i < 100; ++i)
            rig.Block();
        CHECK(!rig.Silent()); // the tail
        rig.router.NoteOn(rig.Voice(), SourceDin, 50, 100);
        rig.router.Clear(rig.Voice());
        rig.product.Panic();
        rig.Block(false);
        CHECK(rig.left[kQuantum - 1] == 0.f && rig.right[kQuantum - 1] == 0.f);
        for(std::size_t i = kQuantum; i < kMaxBlock; ++i)
            CHECK(rig.left[i] == 0.f && rig.right[i] == 0.f);
        CHECK(rig.product.Muted() && rig.Voice().HeldCount() == 0);
        CHECK(rig.product.Service());
        for(int i = 0; i < 200; ++i) {
            rig.Block();
            CHECK(rig.Silent()); // no tail comes back
        }
        CHECK(!rig.product.Muted());
        CHECK(rig.product.Stats().silences == 1 && rig.product.Recoveries() == 0);
        rig.router.NoteOn(rig.Voice(), SourceUsb, 60, 100);
        bool sound = false;
        for(int i = 0; i < 30; ++i) {
            rig.Block();
            sound = sound || !rig.Silent();
        }
        CHECK(sound);
    }
    // A panic while a rebuild is already asked for: both are served, in turn.
    {
        Rig rig;
        rig.storage->ForcePanicForTest();
        rig.Block(false);
        rig.Block(false);
        rig.product.Panic();
        rig.Block(false);
        CHECK(rig.product.Service());
        rig.Block(false);
        CHECK(rig.product.Muted());
        CHECK(rig.product.Service());
        rig.Block();
        rig.Block();
        CHECK(!rig.product.Muted() && !rig.product.Service());
        const ProductStats stats = rig.product.Stats();
        CHECK(stats.resonator == 1 && stats.silences == 1);
    }
    // A block that is not whole quanta is refused with silence.
    {
        Rig rig;
        float l[40], r[40];
        for(float& x : l)
            x = 1.f;
        CHECK(!rig.product.Render(l, r, 40) && l[0] == 0.f && l[39] == 0.f);
    }
}

// Audio and main loop as two threads: the rebuilds cross between them while notes,
// faults and panics keep coming. Under ThreadSanitizer this is the test of the hand-over.
static void TestTwoThreads() {
    Rig rig;
    std::atomic<bool> stop{false};
    std::atomic<unsigned> served{0};
    std::thread main_loop([&] {
        while(!stop.load(std::memory_order_acquire)) {
            if(rig.product.Service())
                served.fetch_add(1, std::memory_order_relaxed);
            std::this_thread::yield();
        }
        while(rig.product.Service())
            served.fetch_add(1, std::memory_order_relaxed);
    });
    bool bounded = true;
    unsigned asked = 0;
    const unsigned before = allocations.load();
    for(int block = 0; block < 6000; ++block) {
        if(block % 40 == 0)
            rig.router.NoteOn(rig.Voice(), SourceUsb, unsigned(48 + block / 40 % 24), 100);
        if(block % 40 == 30)
            rig.router.NoteOff(rig.Voice(), SourceUsb, unsigned(48 + block / 40 % 24));
        if(block % 97 == 50 && !rig.product.Muted()) {
            rig.Voice().InjectFaultForTest();
            ++asked;
        }
        if(block % 131 == 70 && !rig.product.Muted()) {
            rig.router.Clear(rig.Voice());
            rig.product.Panic();
            ++asked;
        }
        rig.Block(false);
        bounded = bounded && rig.Bounded();
        if(block % 8 == 0)
            std::this_thread::yield();
    }
    // Let the last request through.
    for(int i = 0; i < 2000 && rig.product.Muted(); ++i) {
        rig.Block(false);
        std::this_thread::yield();
    }
    stop.store(true, std::memory_order_release);
    main_loop.join();
    rig.Block(false);
    CHECK(bounded);
    CHECK(allocations.load() == before); // nothing allocates on the audio side
    CHECK(!rig.product.Muted());
    const ProductStats stats = rig.product.Stats();
    CHECK(asked > 50 && served.load() == asked && stats.non_finite + stats.silences == asked);
    std::printf("  two threads: %u rebuilds asked, %u served, %u silent quanta\n", asked, served.load(),
                stats.muted_quanta);
}

int main() {
    std::printf("mendelejew product layer\n");
    TestRegister();
    TestPinnedParity();
    TestSources();
    TestControls();
    TestHandOver();
    TestTwoThreads();
    if(failures) {
        std::printf("FAIL test_product: %d\n", failures);
        return 1;
    }
    std::printf("PASS test_product\n");
    return 0;
}
