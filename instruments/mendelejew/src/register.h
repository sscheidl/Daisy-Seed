#pragma once
// SPDX-License-Identifier: MIT
// One parameter register for kit pots and keys, MIDI CC and the SQ protocol (control
// app). The state is the wire values themselves, the SQ milli-units of the generated
// tables (contracts/parameters.json); this file turns them into the controls of the
// voice component. Host-tested, no libDaisy.
//
// Damping: the register and everything in front of it (pots, CC 23, the app) have the
// plug-in's sense, higher = shorter. The voice keeps the hardware's, where 1 rings
// longest. EngineControl() mirrors it, and nothing else does.
#include "mendelejew/instrument.h"
#include "param_table.h"
#include <cmath>
#include <cstdint>

namespace mendelejew::product {

// SQ component indices (IDENTIFY order).
enum Component : uint8_t { kVoice = 0, kProduct = 1, kComponents = 2 };
constexpr int kMaxParams = 19;

inline const sq::ComponentParams& Table(uint8_t component) {
    static const sq::ComponentParams* const kTables[kComponents] = {&sq::kMendelejewVoiceComponent,
                                                                   &sq::kMendelejewComponent};
    return *kTables[component < kComponents ? component : 0];
}

// Parameter IDs (stable, contracts/parameters.json). The voice's are the pinned controls
// in their order, starting at 1.
namespace id {
enum Voice : uint16_t {
    Contour = 1, BowLevel, BowTimbre, BlowLevel, BlowFlow, BlowTimbre, StrikeLevel, StrikeMallet, StrikeTimbre,
    Coarse, Fine, Geometry, Brightness, Damping, Position, Space, Freeze, Velocity, Volume
};
enum Product : uint16_t {
    MidiChannel = 1, PanelMap, PotPage, InputMode, Octave, CvPitchTrim, CvScaleTrim, CvBrightDepth, DspRecoveries
};
} // namespace id
static_assert(id::Volume == kControlCount, "one voice parameter per pinned control");
constexpr uint16_t VoiceId(Control control) { return uint16_t(unsigned(control) + 1u); }

enum PanelMap : int { MapA = 0, MapB = 1 };
enum InputMode : int { ModeMidiKit = 0, ModeMidiCvKit = 1, ModeCvKit = 2 };

// The complete register state (what the app, the pots and MIDI see): wire values by
// component and position in its table.
struct State {
    int32_t value[kComponents][kMaxParams];
    State() {
        for(uint8_t c = 0; c < kComponents; ++c)
            for(int i = 0; i < kMaxParams; ++i)
                value[c][i] = i < Table(c).count ? Table(c).params[i].def : 0;
    }
};
static_assert(sq::kMendelejewVoiceComponent.count <= kMaxParams && sq::kMendelejewComponent.count <= kMaxParams,
              "State holds every parameter");

inline int IndexOf(uint8_t component, uint16_t pid) {
    if(component >= kComponents)
        return -1;
    const sq::ComponentParams& t = Table(component);
    for(uint8_t i = 0; i < t.count; ++i)
        if(t.params[i].id == pid)
            return i;
    return -1;
}

// Wire value of a parameter; false for an unknown ID.
inline bool ReadParam(const State& s, uint8_t component, uint16_t pid, int32_t& out) {
    const int i = IndexOf(component, pid);
    if(i < 0)
        return false;
    out = s.value[component][i];
    return true;
}
inline int32_t Get(const State& s, uint8_t component, uint16_t pid) {
    int32_t v = 0;
    ReadParam(s, component, pid, v);
    return v;
}
inline int Whole(int32_t milli) { return int((milli >= 0 ? milli + 500 : milli - 500) / 1000); }

// Writes a wire value, clamped and rasterized by the descriptor first. Read-only
// parameters are refused unless `device` is set (the kit's own state). False: unknown or
// refused.
inline bool WriteParam(State& s, uint8_t component, uint16_t pid, int32_t value, bool device = false) {
    const int i = IndexOf(component, pid);
    if(i < 0)
        return false;
    const sq::ParamDesc& d = Table(component).params[i];
    if((d.flags & sq::FlagReadonly) && !device)
        return false;
    s.value[component][i] = sq::Constrain(d, value);
    return true;
}

// The value of a pinned control (0..1) for a register state. Damping is mirrored here.
inline float EngineControl(const State& s, Control control) {
    const int32_t v = s.value[kVoice][unsigned(control)];
    switch(control) {
        case Control::Coarse: return float(elements_synth::CoarseNormalized(Whole(v)));
        case Control::Fine: return float(elements_synth::FineNormalized(double(v) / 100000.0));
        case Control::Freeze: return v >= 500 ? 1.f : 0.f;
        case Control::Damping: return float(100000 - v) / 100000.f;
        default: return float(v) / 100000.f;
    }
}

// Normalized 0..1 position of a wire value inside the descriptor range (pots, pickup).
inline float Normalized(const sq::ParamDesc& d, int32_t value) {
    if(d.max <= d.min)
        return 0.f;
    const float n = float(value - d.min) / float(d.max - d.min);
    return n < 0.f ? 0.f : (n > 1.f ? 1.f : n);
}
inline int32_t FromNormalized(const sq::ParamDesc& d, float n) {
    if(!std::isfinite(n))
        n = 0.f;
    n = n < 0.f ? 0.f : (n > 1.f ? 1.f : n);
    double v;
    if(d.type != sq::TypeFloat) {
        const int count = (d.max - d.min) / 1000 + 1; // equal zones per value
        int k = int(n * float(count));
        if(k >= count)
            k = count - 1;
        v = double(d.min) + 1000.0 * k;
    } else
        v = double(d.min) + (double(d.max) - double(d.min)) * double(n);
    return sq::Constrain(d, int32_t(std::lround(v)));
}

// CC plan: the plug-in's six controllers (21..24, 33, 91), value / 127 over the range.
inline int32_t FromCc(const sq::ParamDesc& d, uint8_t cc) {
    if(d.type == sq::TypeBool)
        return cc >= 64 ? d.max : d.min;
    return FromNormalized(d, float(cc > 127 ? 127 : cc) / 127.f);
}
struct CcTarget {
    uint8_t component = 0;
    const sq::ParamDesc* desc = nullptr;
};
inline CcTarget ParamOfCc(uint8_t cc) {
    if(cc >= sq::kNoCc)
        return {};
    for(uint8_t c = 0; c < kComponents; ++c)
        for(uint8_t i = 0; i < Table(c).count; ++i)
            if(Table(c).params[i].cc == cc && !(Table(c).params[i].flags & sq::FlagReadonly))
                return {c, &Table(c).params[i]};
    return {};
}

} // namespace mendelejew::product
