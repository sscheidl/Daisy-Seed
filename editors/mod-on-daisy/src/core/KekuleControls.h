#pragma once
// KEKULÉ's sound parameters from the editor (the page "Sound parameters"): the control changes
// the firmware already understands (instruments/kekule/docs/MIDI.md). No protocol of its own:
// the monitor reports the pot/CC position of seven of them and the model that sounds; the
// other five are write-only, so their value is unknown until it is set here.
//
// Nothing is sent without an edit. No JUCE; tests/test_kekule_controls.cpp checks the table
// against the firmware's own parameter code.
#include "Session.h"
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <optional>
#include <string>

namespace editor {

struct KekuleControl {
    const char* label;
    uint8_t cc;
    int column;       // matrix column whose base value the kit reports; -1: not reported
    const char* note; // tooltip
};
inline constexpr KekuleControl kKekuleControls[] = {
    {"Frequency", 20, 0, "Transposes all voices by -24 … +24 semitones. Over MIDI the steps are 0.38 semitones; only the pot reaches exactly 0."},
    {"Structure", 21, 1, "Harmonic structure; in the chord model it selects the chord."},
    {"Brightness", 22, 2, ""},
    {"Damping", 23, 3, ""},
    {"Position", 24, 4, "Where the resonator is struck."},
    {"Excitation", 25, 5, "Taken over at the next strike."},
    {"Dry/Wet", 27, 7, "Reverb share."},
    {"Reverb decay", 26, -1, ""},
    {"Reverb damping", 30, -1, ""},
    {"Reverb diffusion", 31, -1, ""},
    {"Reverb input", 32, -1, "Level sent into the reverb."},
    {"Master volume", 33, -1, "At 0 the kit is silent until it is raised again or the kit restarts."},
};
inline constexpr int kKekuleControlCount = int(sizeof(kKekuleControls) / sizeof(kKekuleControls[0]));
inline constexpr uint8_t kKekuleModelCc = 28;
inline constexpr int kKekuleModels = 6;
inline bool IsKekule(const DeviceInfo& d) { return d.key == "physical-modeling"; }

// CC28 in the middle of the model's range: min(5, floor(6 * v / 127)).
inline uint8_t KekuleModelValue(int model) { return uint8_t((2 * model + 1) * 127 / 12); }

inline std::string KekuleText(int control, double value) {
    char text[16];
    if(control == 0)
        std::snprintf(text, sizeof(text), "%+.1f st", -24.0 + 48.0 * value / 127.0);
    else
        std::snprintf(text, sizeof(text), "%.0f %%", value / 127.0 * 100.0);
    return text;
}

class KekuleControls {
  public:
    static constexpr uint32_t kGapMs = 10;   // at most 100 messages per second in total
    static constexpr uint32_t kHoldMs = 400; // the kit's report is older than a value just sent

    void Reset() { *this = KekuleControls{}; }

    // 0..127; while dragging only the latest value of a control is sent.
    void Set(int control, int value) {
        Slot& s = slots_[std::size_t(control)];
        s.value = value < 0 ? 0 : (value > 127 ? 127 : value);
        s.pending = s.set = true;
    }
    void SetModel(int model) {
        if(model >= 0 && model < kKekuleModels)
            Set(kKekuleControlCount, KekuleModelValue(model));
    }
    void OnMonitor(const MonitorValues& m) {
        for(int i = 0; i < kKekuleControlCount; ++i)
            if(const int c = kKekuleControls[i].column; c >= 0)
                reported_[std::size_t(i)] = m.base[c] >= 0.0f ? double(m.base[c]) * 127.0 : -1.0;
        model_ = m.mode;
    }
    // Sends the next edited control; `send` returns false when the port refused it.
    template <class Send>
    void Tick(uint32_t now_ms, Send&& send) {
        now_ = now_ms;
        if(now_ms - sent_at_ < kGapMs)
            return;
        for(std::size_t k = 1; k <= slots_.size(); ++k) {
            const std::size_t i = (last_ + k) % slots_.size(); // in turn: no control starves another
            Slot& s = slots_[i];
            if(!s.pending)
                continue;
            const uint8_t cc = i < std::size_t(kKekuleControlCount) ? kKekuleControls[i].cc : kKekuleModelCc;
            const uint8_t message[3] = {0xB0, cc, uint8_t(s.value)};
            s.pending = false;
            s.sent_at = sent_at_ = now_ms;
            last_ = i;
            send(message, sizeof(message));
            return;
        }
    }
    // What the kit plays now, 0..127; empty: the kit does not report it and it was not set here.
    std::optional<double> Value(int control) const {
        const Slot& s = slots_[std::size_t(control)];
        if(Fresh(s))
            return double(s.value);
        if(reported_[std::size_t(control)] >= 0.0)
            return reported_[std::size_t(control)];
        return s.set ? std::optional<double>(double(s.value)) : std::nullopt;
    }
    // The model that sounds (0..5), -1 unknown; a change just sent counts until the kit reports it.
    int Model() const {
        const Slot& s = slots_.back();
        return Fresh(s) ? s.value * 6 / 127 : model_;
    }
    bool Pending() const {
        for(const Slot& s : slots_)
            if(s.pending)
                return true;
        return false;
    }

  private:
    struct Slot {
        int value = 0;
        bool pending = false, set = false;
        uint32_t sent_at = 0;
    };
    bool Fresh(const Slot& s) const { return s.pending || (s.set && now_ - s.sent_at < kHoldMs); }

    std::array<Slot, std::size_t(kKekuleControlCount) + 1> slots_{}; // the last one is the model
    std::array<double, std::size_t(kKekuleControlCount)> reported_ = [] {
        std::array<double, std::size_t(kKekuleControlCount)> none{};
        none.fill(-1.0);
        return none;
    }();
    int model_ = -1;
    std::size_t last_ = 0;
    uint32_t now_ = 0, sent_at_ = 0;
};
} // namespace editor
