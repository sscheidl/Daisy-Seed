// Host test of KEKULÉ's sound parameters (core/KekuleControls.h) against the firmware's own
// MIDI mapping and parameter code. No JUCE. make -C editors/mod-on-daisy test
#include "../src/core/KekuleControls.h"
#include "../src/core/KekuleSim.h"
#include <cstdio>

using namespace editor;

static int failures = 0;
#define CHECK(cond)                                                                 \
    do {                                                                            \
        if(!(cond)) {                                                               \
            std::printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);              \
            ++failures;                                                             \
        }                                                                           \
    } while(0)

static bool Near(double a, double b) { return std::abs(a - b) < 1e-4; }

int main() {
    namespace pm = physical_modeling;
    const unsigned ids[] = {pm::Frequency, pm::Structure, pm::Brightness, pm::Damping, pm::Position, pm::Excitation,
                            pm::Wet, pm::Decay, pm::ReverbDamping, pm::Diffusion, pm::InputGain, pm::Master};
    static_assert(sizeof(ids) / sizeof(ids[0]) == std::size_t(kKekuleControlCount));
    KekuleControls c;
    KekuleSim kit;
    int sent = 0;
    const auto send = [&](const uint8_t* b, std::size_t n) {
        CHECK(n == 3 && b[0] == 0xB0 && b[1] < 128 && b[2] < 128);
        kit.Midi(b[0], b[1], b[2]);
        ++sent;
        return true;
    };
    uint32_t now = 1000;
    const auto run = [&](int ms) {
        for(int i = 0; i < ms; ++i)
            c.Tick(++now, send);
    };
    // Nothing is known and nothing is sent before an edit.
    run(100);
    CHECK(sent == 0 && !c.Value(0) && c.Model() == -1);
    // Every control reaches exactly its own parameter.
    for(int i = 0; i < kKekuleControlCount; ++i) {
        KekuleSim before = kit;
        c.Set(i, 30 + i);
        run(20);
        for(unsigned id = 0; id < pm::Count; ++id)
            CHECK(Near(kit.parameters.Target(id), id == ids[i] ? (30 + i) / 127.0 : double(before.parameters.Target(id))));
        // The column whose base value the kit reports carries the same parameter.
        CHECK(kKekuleControls[i].column < 0 || unsigned(kKekuleControls[i].column) == ids[i]);
    }
    for(int m = 0; m < kKekuleModels; ++m) {
        c.SetModel(m);
        run(20);
        CHECK(kit.parameters.DesiredModel() == unsigned(m) && c.Model() == m);
    }
    // Dragging two controls: few messages, the last values arrive.
    sent = 0;
    for(int v = 0; v <= 100; ++v) {
        c.Set(1, v);
        c.Set(2, 100 - v);
        run(2);
    }
    run(30);
    CHECK(sent <= 24 && !c.Pending());
    CHECK(Near(kit.parameters.Target(pm::Structure), 100 / 127.0) && Near(kit.parameters.Target(pm::Brightness), 0));
    // The report wins once it is newer than the edit; a pot moved on the kit shows up.
    MonitorValues m;
    for(float& b : m.base)
        b = 0.25f;
    m.mode = 2;
    c.OnMonitor(m);
    CHECK(c.Value(1) == 100.0);
    run(int(KekuleControls::kHoldMs));
    CHECK(c.Value(1) && Near(*c.Value(1), 0.25 * 127) && c.Model() == 2);
    CHECK(c.Value(11) == 41.0); // write-only: what was set here
    CHECK(KekuleText(0, 0) == "-24.0 st" && KekuleText(0, 127) == "+24.0 st" && KekuleText(3, 127) == "100 %");
    c.Reset();
    CHECK(!c.Value(11) && !c.Value(1) && !c.Pending());
    if(failures) {
        std::printf("FAIL: %d checks\n", failures);
        return 1;
    }
    std::printf("PASS: KEKULÉ controls reach the firmware's parameters, paced, with the kit's report\n");
    return 0;
}
