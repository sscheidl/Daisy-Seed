// SPDX-License-Identifier: MIT
// The deterministic reference scores of the MENDELEJEW port (docs/REFERENCE.md).
// Shared by the host tests and by tools/reference, which renders them from the
// pinned source. Free of engine types except the pinned control list.
//
// Rate 48 kHz, quantum 24 samples (0.5 ms), exciter seed 0x21. An event at
// quantum q is applied before quantum q is rendered. Control values are the
// engine's (pinned/engine/controls.h): Damping in the hardware's sense, where
// 1 rings longest. `Jump` sets a control without a glide, `Set` with the
// engine's glide.
#pragma once

#include "engine/controls.h"

#include <cstddef>
#include <cstdint>
#include <vector>

namespace scenarios {

using elements_synth::Control;

constexpr double kRate = 48000.0;
constexpr int kQuantum = 24;
constexpr std::uint32_t kSeed = 0x21;

enum class Kind : std::uint8_t { Jump, Set, NoteOn, NoteOff, Bend, AllNotesOff };

struct Event {
    int quantum;
    Kind kind;
    int a;   // control index or MIDI note
    float v; // control value, velocity or semitones
};

constexpr Event Jump(int q, Control c, float v) { return {q, Kind::Jump, static_cast<int>(c), v}; }
constexpr Event Set(int q, Control c, float v) { return {q, Kind::Set, static_cast<int>(c), v}; }
constexpr Event On(int q, int note, int velocity) { return {q, Kind::NoteOn, note, static_cast<float>(velocity)}; }
constexpr Event Off(int q, int note) { return {q, Kind::NoteOff, note, 0.0f}; }
constexpr Event Bend(int q, float semitones) { return {q, Kind::Bend, 0, semitones}; }
constexpr Event AllOff(int q) { return {q, Kind::AllNotesOff, 0, 0.0f}; }

struct Scenario {
    const char* name;
    const char* what;
    int quanta;
    const Event* events;
    std::size_t count;
};

// 2000 quanta are one second.
inline constexpr Event kDefault[] = {
    On(40, 60, 100), Off(1040, 60), On(1400, 67, 64), Off(1800, 67), On(2200, 48, 127), Off(2300, 48),
};
inline constexpr Event kBow[] = {
    Jump(0, Control::BowLevel, 0.9f), Jump(0, Control::StrikeLevel, 0.0f), Jump(0, Control::Contour, 0.5f),
    Jump(0, Control::BowTimbre, 0.6f),
    On(20, 48, 100), Set(1000, Control::BowTimbre, 0.2f), Off(2400, 48), On(2800, 55, 80), Off(3600, 55),
};
inline constexpr Event kBlow[] = {
    Jump(0, Control::BlowLevel, 0.85f), Jump(0, Control::StrikeLevel, 0.0f), Jump(0, Control::Contour, 0.7f),
    Jump(0, Control::BlowFlow, 0.3f), Jump(0, Control::BlowTimbre, 0.65f),
    On(20, 60, 100), Set(900, Control::BlowFlow, 0.8f), Off(2200, 60), On(2600, 72, 110), Off(3400, 72),
};
inline constexpr Event kStrike[] = {
    Jump(0, Control::StrikeLevel, 0.95f), Jump(0, Control::StrikeMallet, 0.1f), Jump(0, Control::StrikeTimbre, 0.7f),
    On(20, 60, 127), Off(220, 60), Set(400, Control::StrikeMallet, 0.35f), On(500, 62, 90), Off(700, 62),
    Set(900, Control::StrikeMallet, 0.6f), On(1000, 64, 60), Off(1200, 64), Set(1400, Control::StrikeMallet, 0.9f),
    On(1500, 65, 30), Off(1700, 65), Set(1900, Control::StrikeTimbre, 0.2f), On(2000, 67, 127), Off(2040, 67),
    On(2400, 72, 100), Off(2600, 72),
};
inline constexpr Event kSpread[] = {
    Jump(0, Control::Space, 0.45f), Jump(0, Control::Position, 0.7f), Jump(0, Control::Geometry, 0.55f),
    On(20, 52, 100), Off(420, 52), On(500, 59, 100), Off(900, 59), On(1000, 64, 100), Off(1400, 64),
    Set(1500, Control::Space, 0.08f), On(1800, 52, 100), Off(2200, 52),
};
inline constexpr Event kDampingShort[] = {
    Jump(0, Control::Damping, 0.0f),
    On(20, 60, 100), Off(420, 60), On(600, 72, 100), Off(1000, 72), On(1200, 36, 100), Off(1600, 36),
};
inline constexpr Event kDampingLong[] = {
    Jump(0, Control::Damping, 1.0f),
    On(20, 60, 100), Off(120, 60), On(1600, 72, 100), Off(1700, 72), On(3200, 36, 100), Off(3300, 36),
};
inline constexpr Event kOverlap[] = {
    On(20, 60, 100),  On(420, 64, 80),   Off(820, 64),  // falls back to 60 without a strike
    On(1000, 67, 110), Off(1100, 60),    Off(1400, 67), // 60 goes unnoticed, 67 closes the gate
    On(1600, 60, 100), On(1601, 60, 100), On(1602, 62, 100), Off(1603, 62), Off(1900, 60), // retrigger gap
    On(2100, 48, 127), Bend(2200, 2.0f),  Bend(2600, -2.0f), Bend(3000, 0.0f), On(3100, 55, 90),
    AllOff(3400),      On(3600, 72, 100), Off(3601, 72),
};
inline constexpr Event kHigh84[] = {
    Jump(0, Control::Damping, 0.95f), Jump(0, Control::StrikeLevel, 0.9f), Jump(0, Control::Brightness, 0.8f),
    On(20, 84, 127), Off(420, 84), On(1400, 84, 127), Off(1420, 84), On(1700, 84, 60), Off(2100, 84),
};
inline constexpr Event kHigh96[] = {
    Jump(0, Control::Damping, 0.95f), Jump(0, Control::StrikeLevel, 0.9f), Jump(0, Control::Brightness, 0.8f),
    On(20, 96, 127), Off(420, 96), On(1400, 96, 127), Off(1420, 96), On(1700, 96, 60), Off(2100, 96),
};
inline constexpr Event kReverb[] = {
    Jump(0, Control::Space, 0.9f),
    On(20, 60, 100), Off(420, 60), On(1000, 67, 100), Off(1200, 67), Set(2000, Control::Space, 0.65f),
    On(2400, 55, 100), Off(2600, 55), Set(3600, Control::Space, 1.0f), On(4000, 72, 100), Off(4100, 72),
};
inline constexpr Event kFreeze[] = {
    Jump(0, Control::Space, 0.8f),
    On(20, 60, 110), Off(420, 60), On(600, 64, 110), Off(900, 64),
    Set(1200, Control::Freeze, 1.0f), On(2000, 72, 100), Off(2300, 72), On(2600, 48, 100), Off(2900, 48),
    Set(4000, Control::Freeze, 0.0f), On(4400, 67, 100), Off(4700, 67),
};
inline constexpr Event kMixed[] = {
    Jump(0, Control::BowLevel, 0.6f), Jump(0, Control::BlowLevel, 0.7f), Jump(0, Control::StrikeLevel, 1.0f),
    Jump(0, Control::Contour, 0.3f), Jump(0, Control::Space, 0.75f), Jump(0, Control::Velocity, 1.0f),
    On(20, 50, 127), Set(200, Control::Geometry, 0.9f), Set(400, Control::Brightness, 0.95f), On(600, 57, 20),
    Off(700, 50), Set(800, Control::Coarse, 0.75f), Bend(900, 1.5f), Set(1000, Control::Fine, 0.9f),
    On(1200, 62, 100), Set(1300, Control::Position, 0.95f), Off(1500, 57), Off(1600, 62),
    Set(1700, Control::Volume, 0.4f), On(1800, 38, 127), Set(2000, Control::Geometry, 0.05f),
    Set(2100, Control::Damping, 0.9f), Set(2200, Control::Contour, 0.9f), Bend(2300, 0.0f), Off(2600, 38),
    Set(2700, Control::Volume, 1.0f), Set(2800, Control::Coarse, 0.5f), On(3000, 96, 127), On(3001, 24, 127),
    AllOff(3300),
};

#define MENDELEJEW_SCENARIO(id, events, quanta, what) \
    Scenario { id, what, quanta, events, sizeof(events) / sizeof(events[0]) }

inline const std::vector<Scenario>& All() {
    static const std::vector<Scenario> all = {
        MENDELEJEW_SCENARIO("default", kDefault, 3200, "default patch, three keys"),
        MENDELEJEW_SCENARIO("bow", kBow, 4400, "bow alone, timbre glide"),
        MENDELEJEW_SCENARIO("blow", kBlow, 4200, "blow alone with the tube, flow glide"),
        MENDELEJEW_SCENARIO("strike", kStrike, 3600, "strike alone through every mallet model, with bleed"),
        MENDELEJEW_SCENARIO("spread", kSpread, 3000, "stereo spread without reverb, then the raw exciter range"),
        MENDELEJEW_SCENARIO("damping_short", kDampingShort, 2400, "engine Damping 0: the shortest decay"),
        MENDELEJEW_SCENARIO("damping_long", kDampingLong, 5200, "engine Damping 1: the longest decay"),
        MENDELEJEW_SCENARIO("overlap", kOverlap, 4400, "overlapping keys, fallback, retrigger gap, wheel, All Notes Off"),
        MENDELEJEW_SCENARIO("high84", kHigh84, 3200, "MIDI note 84, long decay, bright"),
        MENDELEJEW_SCENARIO("high96", kHigh96, 3200, "MIDI note 96, long decay, bright"),
        MENDELEJEW_SCENARIO("reverb", kReverb, 6000, "SPACE in the reverb range, glides"),
        MENDELEJEW_SCENARIO("freeze", kFreeze, 6400, "reverb with Freeze entry, hold and exit"),
        MENDELEJEW_SCENARIO("mixed", kMixed, 4000, "all exciters, control glides, volume ramp, extremes"),
    };
    return all;
}

// Plays `scenario` on anything with the engine's control and key calls.
// `render(left, right)` renders one quantum of kQuantum samples.
template <typename EngineLike, typename RenderFn>
void Play(EngineLike& engine, const Scenario& scenario, RenderFn&& render, std::vector<float>& left,
          std::vector<float>& right) {
    left.assign(static_cast<std::size_t>(scenario.quanta) * kQuantum, 0.0f);
    right.assign(left.size(), 0.0f);
    std::size_t next = 0;
    for(int q = 0; q < scenario.quanta; ++q) {
        for(; next < scenario.count && scenario.events[next].quantum <= q; ++next) {
            const Event& e = scenario.events[next];
            switch(e.kind) {
                case Kind::Jump: engine.JumpControl(static_cast<Control>(e.a), e.v); break;
                case Kind::Set: engine.SetControl(static_cast<Control>(e.a), e.v); break;
                case Kind::NoteOn: engine.NoteOn(static_cast<unsigned>(e.a), static_cast<unsigned>(e.v)); break;
                case Kind::NoteOff: engine.NoteOff(static_cast<unsigned>(e.a)); break;
                case Kind::Bend: engine.SetPitchBend(e.v); break;
                case Kind::AllNotesOff: engine.AllNotesOff(); break;
            }
        }
        render(&left[static_cast<std::size_t>(q) * kQuantum], &right[static_cast<std::size_t>(q) * kQuantum]);
    }
}

// FNV-1a over the little-endian bytes of both channels, left first.
inline std::uint64_t Hash(const std::vector<float>& left, const std::vector<float>& right) {
    std::uint64_t h = 14695981039346656037ull;
    auto add = [&h](const std::vector<float>& x) {
        for(float f : x) {
            std::uint32_t bits;
            static_assert(sizeof(bits) == sizeof(f), "float is 32 bits");
            __builtin_memcpy(&bits, &f, sizeof(bits));
            for(int b = 0; b < 4; ++b) {
                h ^= (bits >> (8 * b)) & 0xffu;
                h *= 1099511628211ull;
            }
        }
    };
    add(left);
    add(right);
    return h;
}

} // namespace scenarios
