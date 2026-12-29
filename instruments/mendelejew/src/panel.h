#pragma once
// SPDX-License-Identifier: MIT
// Seed3 Desktop Kit operation of MENDELEJEW (docs/PANEL_MAPS.md), host-tested. Both panel
// maps of the proposal are in this one image; the product parameter `panel_map` selects.
//
//  * Pots. Map A has one page; map B has Play and Edit, selected by SW17 and shown by D9.
//    Pickup is per parameter: a pot writes only after it has reached the stored value
//    (crossed it, or come within kPickup of it), and afterwards only when it has moved by
//    kPotHysteresis. A page change takes a pot off its parameter unless both pages have
//    the same one on it (VR8); a change from MIDI or the app takes off the pot of that
//    parameter. A pot that stands still never writes.
//  * S1..S8 play one octave of C major from C4, shifted by S10 (down) and S11 (up), two
//    octaves each way. A held key keeps its note through an octave change, and its
//    release ends that key only (two keys can reach the same note). D1..D8 show the
//    held keys.
//  * S12 toggles Freeze; D12 shows the effective state, GATE IN 2 included.
//  * S16 is panic, on release. S9 and S16 held together for 5 s are the shared bootloader
//    chord (common/bootloader); a chord, finished or not, is never a panic. S9 has no
//    action of its own; S13..S15 are free.
//  * SW18 selects the note sources; D13..D15 show the position.
//  * The LED frame is rendered by the main loop (I2C), never in the audio callback.
#include "../../../common/bootloader/bootloader_entry.h"
#include "register.h"
#include <cmath>
#include <cstdint>

namespace mendelejew::product {

constexpr int kPots = 8, kKeys = 16, kPages = 2;
constexpr float kPickup = 0.02f, kPotHysteresis = 0.004f;
constexpr uint8_t kLocalNotes[8] = {60, 62, 64, 65, 67, 69, 71, 72};
constexpr unsigned kLocalVelocity = 100;
constexpr int kOctaveRange = 2;

// [page][pot]: voice parameter IDs (docs/PANEL_MAPS.md, "Pots").
constexpr uint16_t kPotMap[kPages][kPots] = {
    {id::BowLevel, id::BlowLevel, id::StrikeLevel, id::Geometry, id::Brightness, id::Damping, id::Space, id::Volume},
    {id::BowTimbre, id::BlowFlow, id::StrikeMallet, id::Position, id::BlowTimbre, id::StrikeTimbre, id::Contour,
     id::Volume},
};

struct ControlFrame {
    float pots[kPots]{};
    uint16_t keys = 0;  // debounced held keys, bit 0 = S1
    bool sw17 = false;  // hw.tog_sw17.Pressed()
    uint8_t sw18 = 0;   // 0 up, 1 centre, 2 down
    bool freeze = false; // the effective Freeze of the last tick, for D12
    bool muted = false;  // a panic or a recovery is silencing the voice, for D16
    uint32_t ms = 0;
};

// What one control tick produced for the callback.
struct ControlOutput {
    struct Key {
        bool on;
        uint8_t key;  // 0..7: S1..S8, the key's identity for its release
        uint8_t note; // the note it started
    };
    Key keys[16];
    int key_count = 0;
    bool panic = false;
    bool bootloader = false;
    bool state_changed = false;
};

class Controls {
  public:
    // A voice parameter changed from somewhere else (MIDI, app): its pot must pick it up.
    void Latch(uint8_t component, uint16_t pid) {
        if(component != kVoice)
            return;
        for(int p = 0; p < kPots; ++p)
            if(kPotMap[page_][p] == pid)
                latched_[p] = true;
    }
    int Page() const { return page_; }
    bool Latched(int pot) const { return latched_[pot]; }

    // One control tick (1 kHz). Writes pot, key and switch changes into `s`.
    ControlOutput Process(const ControlFrame& f, State& s) {
        ControlOutput out;
        Switches(f, s, out);
        if(first_) {
            first_ = false;
            for(int p = 0; p < kPots; ++p) {
                last_pot_[p] = Clamp(f.pots[p]);
                latched_[p] = true; // power-up: the defaults hold until each pot reaches them
            }
            keys_ = f.keys;
            Leds(f, s);
            return out;
        }
        Pots(f, s, out);
        Keys(f, s, out);
        if(combo_.Process(f.keys, f.ms))
            out.bootloader = true;
        Leds(f, s);
        return out;
    }
    uint32_t LedFrame() const { return leds_; }

  private:
    static float Clamp(float v) { return std::isfinite(v) ? (v < 0.f ? 0.f : (v > 1.f ? 1.f : v)) : 0.f; }
    static void Device(State& s, uint16_t pid, int value, ControlOutput& out) {
        if(Get(s, kProduct, pid) != value * 1000) {
            WriteParam(s, kProduct, pid, value * 1000, true);
            out.state_changed = true;
        }
    }
    void Switches(const ControlFrame& f, State& s, ControlOutput& out) {
        const int page = Whole(Get(s, kProduct, id::PanelMap)) == MapB && f.sw17 ? 1 : 0;
        if(page != page_) {
            for(int p = 0; p < kPots; ++p)
                if(kPotMap[page][p] != kPotMap[page_][p])
                    latched_[p] = true;
            page_ = page;
        }
        Device(s, id::PotPage, page_, out);
        Device(s, id::InputMode, f.sw18 > 2 ? 1 : f.sw18, out);
    }
    void Pots(const ControlFrame& f, State& s, ControlOutput& out) {
        for(int p = 0; p < kPots; ++p) {
            const uint16_t pid = kPotMap[page_][p];
            const sq::ParamDesc* d = sq::FindParam(Table(kVoice), pid);
            if(!d)
                continue;
            const int32_t current = Get(s, kVoice, pid);
            const float value = Normalized(*d, current);
            const float pot = Clamp(f.pots[p]);
            if(latched_[p]) {
                const bool crossed = (last_pot_[p] - value) * (pot - value) <= 0.f && last_pot_[p] != pot;
                if(std::fabs(pot - value) < kPickup || crossed) {
                    latched_[p] = false;
                    moved_[p] = pot; // picked up; the first write needs a movement from here
                }
                last_pot_[p] = pot;
                continue;
            }
            last_pot_[p] = pot;
            if(std::fabs(pot - moved_[p]) < kPotHysteresis)
                continue;
            moved_[p] = pot;
            const int32_t v = FromNormalized(*d, pot);
            if(v != current && WriteParam(s, kVoice, pid, v))
                out.state_changed = true;
        }
    }
    void Keys(const ControlFrame& f, State& s, ControlOutput& out) {
        const uint16_t pressed = uint16_t(f.keys & ~keys_), released = uint16_t(keys_ & ~f.keys);
        keys_ = f.keys;
        // Releases first: each ends the note its key started, whatever the octave is now.
        for(int k = 0; k < 8; ++k)
            if((released >> k) & 1u)
                Push(out, false, k, key_note_[k]);
        for(int k = 0; k < 8; ++k)
            if((pressed >> k) & 1u) {
                const int note = int(kLocalNotes[k]) + 12 * octave_;
                key_note_[k] = uint8_t(note < 0 ? 0 : (note > 127 ? 127 : note));
                Push(out, true, k, key_note_[k]);
            }
        if((pressed & (1u << 9)) && octave_ > -kOctaveRange)
            --octave_;
        if((pressed & (1u << 10)) && octave_ < kOctaveRange)
            ++octave_;
        Device(s, id::Octave, octave_, out);
        if(pressed & (1u << 11)) {
            WriteParam(s, kVoice, id::Freeze, Get(s, kVoice, id::Freeze) >= 500 ? 0 : 1000);
            out.state_changed = true;
        }
        // S16 (bit 15) acts on release, and only if S9 (bit 8) was not down meanwhile.
        constexpr uint16_t kS9 = 1u << 8, kS16 = 1u << 15;
        if(pressed & kS16)
            s16_armed_ = true;
        if((f.keys & kS9) && (f.keys & kS16))
            s16_armed_ = false;
        if((released & kS16) && s16_armed_) {
            s16_armed_ = false;
            out.panic = true;
        }
    }
    static void Push(ControlOutput& out, bool on, int key, uint8_t note) {
        if(out.key_count < 16)
            out.keys[out.key_count++] = {on, uint8_t(key), note};
    }
    // 2 bits per LED: off, dim, mid, bright.
    void Leds(const ControlFrame& f, const State& s) {
        uint32_t leds = 0;
        auto set = [&](int i, uint32_t level) { leds |= level << (2 * i); };
        for(int k = 0; k < 8; ++k)
            if((f.keys >> k) & 1u)
                set(k, 3);
        set(8, page_ == 1 ? 3 : 0);                                // D9: Edit page
        set(9, octave_ < 0 ? (octave_ == -1 ? 1 : 3) : 0);         // D10: octave down, one or two
        set(10, octave_ > 0 ? (octave_ == 1 ? 1 : 3) : 0);         // D11: octave up
        set(11, f.freeze ? 3 : 0);                                 // D12: Freeze, effective
        set(12 + Whole(Get(s, kProduct, id::InputMode)), 2);       // D13..D15: note sources
        set(15, f.muted ? 3 : 0);                                  // D16: panic or recovery
        leds_ = leds;
    }

    bool first_ = true;
    int page_ = 0, octave_ = 0;
    float last_pot_[kPots]{}, moved_[kPots]{};
    bool latched_[kPots]{};
    uint16_t keys_ = 0;
    uint8_t key_note_[8]{};
    bool s16_armed_ = false;
    bootloader::KeyCombo combo_;
    uint32_t leds_ = 0;
};

} // namespace mendelejew::product
