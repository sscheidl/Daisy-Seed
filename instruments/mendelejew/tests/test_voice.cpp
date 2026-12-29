// SPDX-License-Identifier: MIT
// Host tests of the `mendelejew-voice` component against the pinned MENDELEJEW 0.1.4
// engine, which is linked into this program unchanged (pinned/engine, pinned/core) and
// serves as the oracle: same compiler, same flags, same floating point, so every
// comparison is sample for sample.
//
//   test_voice                    run the tests
//   test_voice --write <dir>      also write <scenario>.dry.f32 and <scenario>.full.f32
//   test_voice --compare <dir>    compare with the files tools/reference wrote from the
//                                 pinned source tree (docs/REFERENCE.md)
#include "engine/engine.h"

#include "elements/dsp/fx/reverb.h"
#include "mendelejew/instrument.h"
#if MENDELEJEW_PACKED_SAMPLES
#include "elements/resources.h"
#include "mendelejew/rom.h"
#endif
#include "mendelejew/version.h"
#include "scenarios.h"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <new>
#include <string>
#include <vector>

#define CHECK(condition) \
    do { \
        if(!(condition)) { \
            std::printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #condition); \
            std::exit(1); \
        } \
    } while(false)

// Counts operator new of this thread, to show that rendering does not allocate.
static thread_local unsigned long long t_allocations = 0;
void* operator new(std::size_t size) {
    ++t_allocations;
    if(void* p = std::malloc(size ? size : 1))
        return p;
    std::abort();
}
void operator delete(void* p) noexcept {
    std::free(p);
}
void operator delete(void* p, std::size_t) noexcept {
    std::free(p);
}

namespace {

using elements_synth::Control;
using mendelejew::Fault;
using mendelejew::Instrument;
using scenarios::kQuantum;
using scenarios::Scenario;

struct Take {
    std::vector<float> left, right;
    bool operator==(const Take& o) const {
        return left.size() == o.left.size() && right.size() == o.right.size()
               && std::memcmp(left.data(), o.left.data(), left.size() * sizeof(float)) == 0
               && std::memcmp(right.data(), o.right.data(), right.size() * sizeof(float)) == 0;
    }
};

void CheckBounded(const Take& take) {
    for(std::size_t i = 0; i < take.left.size(); ++i) {
        CHECK(std::isfinite(take.left[i]) && std::isfinite(take.right[i]));
        CHECK(std::fabs(take.left[i]) <= 1.0f && std::fabs(take.right[i]) <= 1.0f);
    }
}

double Energy(const std::vector<float>& x, std::size_t from, std::size_t to) {
    double sum = 0.0;
    for(std::size_t i = from; i < to && i < x.size(); ++i)
        sum += static_cast<double>(x[i]) * x[i];
    return sum;
}

// The pinned reverb outside the part, driven the way the pinned part drives it: the
// effect slot of the wet composition as the tests need it. (The versioned effect
// component follows the standalone qualification, work order step 4.)
struct SlotReverb {
    elements::SampleRate rate;
    elements::Reverb reverb;
    std::vector<std::uint16_t> buffer;

    void Init() {
        CHECK(rate.Init(48000.0f));
        buffer.assign(elements::Reverb::BufferSize(rate), 0xffff); // Init() clears it
        CHECK(buffer.size() == 32768);
        CHECK(reverb.Init(&rate, buffer.data(), buffer.size()));
    }
    void Process(float space, float* left, float* right, int n) {
        const mendelejew::SpaceReverbMapping m = mendelejew::MapSpaceToReverb(space);
        reverb.set_amount(m.amount);
        reverb.set_diffusion(Instrument::kReverbDiffusion);
        if(m.freeze) {
            reverb.set_time(1.0f);
            reverb.set_input_gain(0.0f);
            reverb.set_lp(1.0f);
        } else {
            reverb.set_time(m.time);
            reverb.set_input_gain(0.2f);
            reverb.set_lp(Instrument::kReverbLp);
        }
        reverb.Process(right, left, static_cast<size_t>(n)); // the pinned part's (main, aux)
    }
};

// One instrument with its storage; `wet` puts the pinned reverb into the slot.
struct Rig {
    std::unique_ptr<mendelejew::DryPart> storage;
    Instrument instrument;
    SlotReverb slot;
    bool wet = false;
    int deferred_quanta = 0;   // quanta a fault waits for its recovery
    int waiting = -1;
    bool served = false;
    unsigned long long silent_quanta = 0;

    explicit Rig(bool with_reverb) : wet(with_reverb) {
        // Storage nobody cleared, as in a NOLOAD section after a warm reset: every byte
        // set, which reads as "tables computed for 48 kHz" nowhere and as NaN everywhere.
        void* raw = ::operator new(sizeof(mendelejew::DryPart));
        std::memset(raw, 0xa5, sizeof(mendelejew::DryPart));
        storage.reset(static_cast<mendelejew::DryPart*>(raw));
        CHECK(instrument.Prepare(48000.0, *storage));
        CHECK(instrument.Quantum() == kQuantum);
        instrument.Reset(scenarios::kSeed);
        if(wet)
            slot.Init();
    }

    void Render(float* left, float* right) {
        const bool sound = instrument.RenderDry(left, right);
        if(!sound)
            ++silent_quanta;
        if(wet && instrument.PendingFault() != Fault::NonFinite)
            slot.Process(instrument.Space(), left, right, kQuantum);
        instrument.ApplyOutput(left, right);
        Service();
    }

    // The product's hand-over, single-threaded: recover `deferred_quanta` quanta after
    // the fault was seen.
    void Service() {
        const Fault fault = instrument.PendingFault();
        if(fault == Fault::None) {
            waiting = -1;
            served = false;
            return;
        }
        if(served)
            return; // the fault clears in the audio path
        if(waiting < 0)
            waiting = deferred_quanta;
        if(waiting-- > 0)
            return;
        instrument.RecoverDsp(fault);
        if(wet && fault == Fault::NonFinite)
            slot.Init();
        instrument.Resume();
        served = true;
    }
};

Take PlayRig(Rig& rig, const Scenario& s) {
    Take take;
    scenarios::Play(rig.instrument, s, [&rig](float* l, float* r) { rig.Render(l, r); }, take.left, take.right);
    return take;
}

Take PlayOracle(elements_synth::Engine& engine, const Scenario& s) {
    Take take;
    CHECK(engine.Prepare(48000.0) && engine.Quantum() == kQuantum);
    engine.Reset(scenarios::kSeed);
    scenarios::Play(engine, s, [&engine](float* l, float* r) { engine.Render(l, r); }, take.left, take.right);
    return take;
}

// The highest SPACE a scenario reaches: up to 0.6 the pinned reverb adds nothing.
bool ReverbStaysOut(const Scenario& s) {
    for(std::size_t i = 0; i < s.count; ++i) {
        const scenarios::Event& e = s.events[i];
        if(e.kind != scenarios::Kind::Jump && e.kind != scenarios::Kind::Set)
            continue;
        if(static_cast<Control>(e.a) == Control::Freeze && e.v >= 0.5f)
            return false;
        if(static_cast<Control>(e.a) == Control::Space && e.v > 0.6f)
            return false;
    }
    return true;
}

void WriteF32(const std::string& path, const Take& take) {
    std::FILE* f = std::fopen(path.c_str(), "wb");
    CHECK(f != nullptr);
    for(std::size_t i = 0; i < take.left.size(); ++i) {
        const float frame[2] = {take.left[i], take.right[i]};
        CHECK(std::fwrite(frame, sizeof(float), 2, f) == 2);
    }
    std::fclose(f);
}

bool ReadF32(const std::string& path, Take& take) {
    std::FILE* f = std::fopen(path.c_str(), "rb");
    if(!f)
        return false;
    float frame[2];
    while(std::fread(frame, sizeof(float), 2, f) == 2) {
        take.left.push_back(frame[0]);
        take.right.push_back(frame[1]);
    }
    std::fclose(f);
    return true;
}

// ----- tests -------------------------------------------------------------------------------

void TestPrepare() {
    Instrument instrument;
    auto storage = std::make_unique<mendelejew::DryPart>();
    CHECK(!instrument.Prepared());
    CHECK(!instrument.Prepare(44100.0, *storage) && !instrument.Prepare(0.0, *storage) && !instrument.Prepared());
    CHECK(instrument.Prepare(32000.0, *storage) && instrument.Quantum() == 16);
    CHECK(instrument.Prepare(96000.0, *storage) && instrument.Quantum() == 48);
    CHECK(instrument.Prepare(48000.0, *storage) && instrument.Quantum() == 24 && instrument.SampleRate() == 48000.0);
    CHECK(!instrument.Prepare(22050.0, *storage) && instrument.SampleRate() == 48000.0); // stays as it was
    for(unsigned i = 0; i < elements_synth::kControlCount; ++i)
        CHECK(instrument.ControlTarget(static_cast<Control>(i))
              == static_cast<float>(elements_synth::kControlDefaults[i]));
    // Silence until a key goes down, with every control at its default.
    float l[Instrument::kMaxQuantum], r[Instrument::kMaxQuantum];
    for(int q = 0; q < 1000; ++q) {
        CHECK(instrument.RenderDry(l, r) && instrument.ApplyOutput(l, r));
        for(int i = 0; i < 24; ++i)
            CHECK(l[i] == 0.0f && r[i] == 0.0f);
    }
    std::printf("  state: DryPart %zu bytes, Instrument %zu bytes\n", Instrument::StateBytes(), sizeof(Instrument));
}

// The split is mechanical: voice, then the pinned reverb in the slot, then the output
// stage give the pinned engine's output sample for sample.
void TestWetParity(const char* write_dir) {
    for(const Scenario& s : scenarios::All()) {
        elements_synth::Engine oracle;
        const Take expected = PlayOracle(oracle, s);
        Rig rig(true);
        const unsigned long long before = t_allocations;
        const Take actual = PlayRig(rig, s);
        CHECK(t_allocations - before == 2); // the two vectors of the take, nothing in the audio path
        CheckBounded(actual);
        CHECK(Energy(actual.left, 0, actual.left.size()) > 0.0);
        if(!(actual == expected)) {
            std::printf("FAIL wet parity: %s\n", s.name);
            std::exit(1);
        }
        CHECK(rig.silent_quanta == 0 && rig.instrument.RestartCount() == 0 && rig.instrument.PanicCount() == 0);
        CHECK(oracle.RestartCount() == 0);
        std::printf("  wet  %-14s %7zu frames  fnv1a %016llx\n", s.name, actual.left.size(),
                    static_cast<unsigned long long>(scenarios::Hash(actual.left, actual.right)));
        if(write_dir)
            WriteF32(std::string(write_dir) + "/" + s.name + ".full.f32", actual);
    }
}

// The dry composition is a true bypass at the seam. Where the pinned reverb adds nothing
// (SPACE up to 0.6), it is the pinned engine's output sample for sample.
void TestDryParity(const char* write_dir) {
    int compared = 0;
    for(const Scenario& s : scenarios::All()) {
        Rig rig(false);
        const Take actual = PlayRig(rig, s);
        CheckBounded(actual);
        CHECK(rig.silent_quanta == 0);
        if(ReverbStaysOut(s)) {
            elements_synth::Engine oracle;
            const Take expected = PlayOracle(oracle, s);
            if(!(actual == expected)) {
                std::printf("FAIL dry parity: %s\n", s.name);
                std::exit(1);
            }
            ++compared;
        }
        std::printf("  dry  %-14s %7zu frames  fnv1a %016llx%s\n", s.name, actual.left.size(),
                    static_cast<unsigned long long>(scenarios::Hash(actual.left, actual.right)),
                    ReverbStaysOut(s) ? "  = pinned engine" : "");
        if(write_dir)
            WriteF32(std::string(write_dir) + "/" + s.name + ".dry.f32", actual);
    }
    CHECK(compared >= 9);
}

// A non-finite sample: served before the next quantum, the output is the pinned engine's,
// which reinitializes on the spot.
void TestNonFiniteMatchesPinned() {
    const Scenario& s = scenarios::All()[12]; // mixed
    CHECK(std::string(s.name) == "mixed");
    for(int fault_quantum : {30, 650, 1801}) {
        elements_synth::Engine oracle;
        CHECK(oracle.Prepare(48000.0));
        oracle.Reset(scenarios::kSeed);
        Take expected, actual;
        int q = 0;
        scenarios::Play(oracle, s,
                        [&](float* l, float* r) {
                            if(q++ == fault_quantum)
                                oracle.InjectFaultForTest();
                            oracle.Render(l, r);
                        },
                        expected.left, expected.right);
        Rig rig(true);
        q = 0;
        scenarios::Play(rig.instrument, s,
                        [&](float* l, float* r) {
                            if(q++ == fault_quantum)
                                rig.instrument.InjectFaultForTest();
                            rig.Render(l, r);
                        },
                        actual.left, actual.right);
        CHECK(oracle.RestartCount() == 1 && rig.instrument.RestartCount() == 1);
        CHECK(rig.silent_quanta == 1);
        CHECK(actual == expected);
        CheckBounded(actual);
    }
}

// The same fault with the recovery late: silence meanwhile, keys up, bounded, and the
// voice plays again afterwards.
void TestDeferredRecovery() {
    Rig rig(false);
    rig.deferred_quanta = 37;
    Instrument& inst = rig.instrument;
    inst.JumpControl(Control::BowLevel, 0.9f);
    float l[Instrument::kMaxQuantum], r[Instrument::kMaxQuantum];
    inst.NoteOn(60, 100);
    for(int q = 0; q < 400; ++q)
        rig.Render(l, r);
    CHECK(inst.Gate() && inst.HeldCount() == 1);
    inst.InjectFaultForTest();
    rig.Render(l, r);
    CHECK(inst.PendingFault() == Fault::NonFinite && inst.RestartCount() == 1);
    CHECK(!inst.Gate() && inst.HeldCount() == 0); // keys up at once
    for(int i = 0; i < kQuantum; ++i)
        CHECK(l[i] == 0.0f && r[i] == 0.0f);
    int silent = 0;
    while(inst.PendingFault() != Fault::None) {
        // Notes that arrive meanwhile are kept and play after the recovery.
        if(silent == 10)
            inst.NoteOn(67, 100);
        rig.Render(l, r);
        for(int i = 0; i < kQuantum; ++i)
            CHECK(l[i] == 0.0f && r[i] == 0.0f);
        CHECK(++silent < 100);
    }
    CHECK(silent == 37);
    double energy = 0.0;
    for(int q = 0; q < 400; ++q) {
        rig.Render(l, r);
        for(int i = 0; i < kQuantum; ++i) {
            CHECK(std::isfinite(l[i]) && std::fabs(l[i]) <= 1.0f && std::fabs(r[i]) <= 1.0f);
            energy += static_cast<double>(l[i]) * l[i];
        }
    }
    CHECK(energy > 0.0 && inst.SoundingNote() == 67 && inst.PendingFault() == Fault::None);
    CHECK(inst.RestartCount() == 1);
}

// The resonator's panic: one panic block when served at once, keys stay down, and a
// bowed note sounds on without a new key.
void TestResonatorPanic() {
    for(int deferred : {0, 25}) {
        Rig rig(false);
        rig.deferred_quanta = deferred;
        Instrument& inst = rig.instrument;
        inst.JumpControl(Control::BowLevel, 0.9f);
        inst.JumpControl(Control::StrikeLevel, 0.0f);
        float l[Instrument::kMaxQuantum], r[Instrument::kMaxQuantum];
        inst.NoteOn(48, 100);
        for(int q = 0; q < 600; ++q)
            rig.Render(l, r);
        rig.storage->ForcePanicForTest();
        int silent = 0;
        do {
            rig.Render(l, r);
            for(int i = 0; i < kQuantum; ++i)
                CHECK(l[i] == 0.0f && r[i] == 0.0f);
            CHECK(++silent < 100);
        } while(inst.PendingFault() != Fault::None);
        CHECK(silent == 2 + deferred); // the forced block, then the fault's own panic block(s)
        CHECK(inst.PanicCount() == 1 && inst.RestartCount() == 0);
        CHECK(inst.Gate() && inst.HeldCount() == 1 && inst.SoundingNote() == 48);
        double energy = 0.0;
        for(int q = 0; q < 600; ++q) {
            rig.Render(l, r);
            for(int i = 0; i < kQuantum; ++i)
                energy += static_cast<double>(r[i]) * r[i];
        }
        CHECK(energy > 0.0);
    }
}

// A non-finite sample out of the effect slot is caught by the output stage.
void TestOutputStageGuard() {
    Rig rig(false);
    Instrument& inst = rig.instrument;
    float l[Instrument::kMaxQuantum], r[Instrument::kMaxQuantum];
    inst.NoteOn(60, 100);
    for(int q = 0; q < 50; ++q)
        rig.Render(l, r);
    CHECK(inst.RenderDry(l, r));
    l[7] = INFINITY;
    CHECK(!inst.ApplyOutput(l, r));
    for(int i = 0; i < kQuantum; ++i)
        CHECK(l[i] == 0.0f && r[i] == 0.0f);
    CHECK(inst.PendingFault() == Fault::NonFinite && inst.RestartCount() == 1 && inst.HeldCount() == 0);
    inst.RecoverDsp(Fault::NonFinite);
    inst.Resume();
    CHECK(inst.PendingFault() == Fault::None);
    CHECK(inst.RenderDry(l, r) && inst.ApplyOutput(l, r));
}

// Full-scale and out-of-range input: the output never leaves ±1.
void TestSaturation() {
    Rig rig(true);
    Instrument& inst = rig.instrument;
    for(Control c : {Control::BowLevel, Control::BlowLevel, Control::StrikeLevel, Control::Brightness,
                     Control::Damping, Control::Space, Control::Velocity})
        inst.JumpControl(c, 1.0f);
    inst.JumpControl(Control::Geometry, 0.0f);
    inst.SetControl(Control::Volume, 7.0f);   // clamped to 1
    inst.SetControl(Control::Position, NAN);  // becomes 0
    inst.SetPitchBend(NAN);                   // ignored
    inst.SetPitchBend(1000.0f);               // clamped
    float l[Instrument::kMaxQuantum], r[Instrument::kMaxQuantum];
    float peak = 0.0f;
    for(int q = 0; q < 6000; ++q) {
        if(q % 100 == 0)
            inst.NoteOn(static_cast<unsigned>(24 + (q / 100) * 13 % 100), 127);
        if(q % 100 == 60)
            inst.AllNotesOff();
        if(q == 3000)
            inst.SetPitchBend(-1000.0f);
        rig.Render(l, r);
        for(int i = 0; i < kQuantum; ++i) {
            CHECK(std::isfinite(l[i]) && std::isfinite(r[i]));
            peak = std::fmax(peak, std::fmax(std::fabs(l[i]), std::fabs(r[i])));
        }
    }
    CHECK(peak <= 1.0f && peak > 0.1f);
    CHECK(inst.ControlTarget(Control::Volume) == 1.0f && inst.ControlTarget(Control::Position) == 0.0f);
    std::printf("  saturation: peak %.6f, restarts %llu, panics %llu\n", static_cast<double>(peak),
                static_cast<unsigned long long>(inst.RestartCount()),
                static_cast<unsigned long long>(inst.PanicCount()));
}

// Keys: priority, fallback, velocity 0, the 17th key, All Notes Off.
void TestKeys() {
    Rig rig(false);
    Instrument& inst = rig.instrument;
    float l[Instrument::kMaxQuantum], r[Instrument::kMaxQuantum];
    inst.NoteOn(60, 0); // not a key: the product turns velocity 0 into a release
    inst.NoteOn(128, 100);
    CHECK(inst.HeldCount() == 0);
    inst.NoteOn(60, 100);
    rig.Render(l, r);
    CHECK(inst.Gate() && inst.SoundingNote() == 60);
    inst.NoteOn(64, 90);
    rig.Render(l, r);
    CHECK(!inst.Gate()); // the retrigger gap: one quantum closed
    rig.Render(l, r);
    CHECK(inst.Gate() && inst.SoundingNote() == 64 && inst.HeldCount() == 2);
    inst.NoteOff(64);
    rig.Render(l, r);
    CHECK(inst.Gate() && inst.SoundingNote() == 60); // fallback without a gap
    inst.NoteOff(60);
    rig.Render(l, r);
    CHECK(!inst.Gate() && inst.HeldCount() == 0);
    // A key shorter than a quantum still strikes once.
    inst.NoteOn(72, 100);
    inst.NoteOff(72);
    rig.Render(l, r);
    CHECK(inst.Gate());
    rig.Render(l, r);
    CHECK(!inst.Gate());
    for(unsigned n = 0; n < 17; ++n)
        inst.NoteOn(40 + n, 100);
    CHECK(inst.HeldCount() == Instrument::kHeldNotes && inst.SoundingNote() == 56);
    inst.AllNotesOff();
    rig.Render(l, r); // the gap of the last key
    rig.Render(l, r); // its strike
    rig.Render(l, r);
    CHECK(!inst.Gate() && inst.HeldCount() == 0);
}

#if MENDELEJEW_PACKED_SAMPLES
// The packed build: the exciter reads the tables Expand() wrote. They are the pinned
// constants bit for bit, and a damaged stream is refused.
void TestPackedTables() {
    using namespace mendelejew::rom;
    std::vector<std::int16_t> sample(kSampleData.count), noise(kNoiseSample.count);
    CHECK(kSampleData.count == SMP_SAMPLE_DATA_SIZE && kNoiseSample.count == SMP_NOISE_SAMPLE_SIZE);
    CHECK(Unpack(kSampleData, sample.data()) && Unpack(kNoiseSample, noise.data()));
    CHECK(std::memcmp(sample.data(), elements::smp_sample_data, sample.size() * sizeof(std::int16_t)) == 0);
    CHECK(std::memcmp(noise.data(), elements::smp_noise_sample, noise.size() * sizeof(std::int16_t)) == 0);
    // Truncated, and one flipped bit at several places: never accepted.
    PackedTable broken = kSampleData;
    broken.size -= 1;
    CHECK(!Unpack(broken, sample.data()));
    std::vector<std::uint8_t> copy(kNoiseSample.data, kNoiseSample.data + kNoiseSample.size);
    for(std::size_t at : {std::size_t{0}, copy.size() / 3, copy.size() / 2, copy.size() - 1}) {
        copy[at] ^= 0x10;
        broken = kNoiseSample;
        broken.data = copy.data();
        CHECK(!Unpack(broken, noise.data()));
        copy[at] ^= 0x10;
    }
    CHECK(!Expanded());
    CHECK(Expand() && Expanded());
    std::printf("  packed tables: %zu + %zu bytes for %zu + %zu samples, expanded = pinned\n", kSampleData.size,
                kNoiseSample.size, kSampleData.count, kNoiseSample.count);
}
#endif

int Compare(const char* dir) {
    int failures = 0;
    for(const Scenario& s : scenarios::All()) {
        for(int wet = 0; wet < 2; ++wet) {
            Rig rig(wet != 0);
            const Take actual = PlayRig(rig, s);
            Take reference;
            const std::string path = std::string(dir) + "/" + s.name + (wet ? ".full.f32" : ".dry.f32");
            if(!ReadF32(path, reference)) {
                std::printf("MISSING %s\n", path.c_str());
                ++failures;
                continue;
            }
            float peak = 0.0f;
            std::size_t differing = 0;
            const std::size_t n = actual.left.size() < reference.left.size() ? actual.left.size()
                                                                              : reference.left.size();
            for(std::size_t i = 0; i < n; ++i) {
                const float d = std::fmax(std::fabs(actual.left[i] - reference.left[i]),
                                          std::fabs(actual.right[i] - reference.right[i]));
                if(d != 0.0f)
                    ++differing;
                peak = std::fmax(peak, d);
            }
            const bool same = actual == reference;
            std::printf("%s %-14s %s  frames %zu/%zu  differing %zu  peak error %.9g\n", same ? "SAME" : "DIFF",
                        s.name, wet ? "full" : "dry ", actual.left.size(), reference.left.size(), differing,
                        static_cast<double>(peak));
            if(!same)
                ++failures;
        }
    }
    std::printf("%s: %d difference(s) against the pinned-source reference\n", failures ? "FAIL" : "PASS", failures);
    return failures ? 1 : 0;
}

} // namespace

int main(int argc, char** argv) {
#if MENDELEJEW_PACKED_SAMPLES
    TestPackedTables(); // also expands the tables every later render reads
#endif
    if(argc == 3 && std::string(argv[1]) == "--compare")
        return Compare(argv[2]);
    const char* write_dir = (argc == 3 && std::string(argv[1]) == "--write") ? argv[2] : nullptr;
    std::printf("mendelejew-voice %s against the pinned engine %s\n", MENDELEJEW_VOICE_VERSION,
                elements_synth::kEngineVersion);
    TestPrepare();
    TestKeys();
    TestWetParity(write_dir);
    TestDryParity(write_dir);
    TestNonFiniteMatchesPinned();
    TestDeferredRecovery();
    TestResonatorPanic();
    TestOutputStageGuard();
    TestSaturation();
    std::printf("PASS test_voice\n");
    return 0;
}
