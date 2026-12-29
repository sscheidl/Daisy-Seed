#pragma once
// SPDX-License-Identifier: MIT
// Who plays the one voice (docs/PANEL_MAPS.md, "Note sources"): USB MIDI, DIN MIDI, the
// kit's keys and CV IN 1 with GATE IN 1. Host-tested, no libDaisy.
//
//  * Every source holds its own keys: the same MIDI note from USB, DIN and the kit are
//    three keys, and a release ends only its own. The voice component keeps them in the
//    order of their onsets: the last accepted onset sounds, a release hands over to the
//    most recent key still held, without a new strike.
//  * SW18 selects the sources (register.h InputMode); the kit's keys always play. A source
//    that is switched off loses its keys at once, and a gate that is already high when CV
//    is switched on plays only from its next rising edge.
//  * The pitch wheel is one value for the voice: the last message of a MIDI source that
//    is switched on. It is centred when MIDI is switched off and when the source that
//    moved it last goes away.
//  * CV IN 1 is the pitch of the CV key for as long as GATE IN 1 holds it, without
//    steps: slides arrive as slides. CV IN 2 moves Brightness around its register value,
//    GATE IN 2 holds Freeze; both only while CV is switched on, so that open jacks cannot
//    move anything in the MIDI position.
#include "register.h"
#include <cmath>
#include <cstdint>

namespace mendelejew::product {

enum Source : uint8_t { SourceUsb = 0, SourceDin = 1, SourcePanel = 2, SourceCv = 3, kSources = 4 };
constexpr unsigned KeyOf(Source source, unsigned slot) { return unsigned(source) * 128u + (slot & 127u); }
constexpr unsigned kCvKey = KeyOf(SourceCv, 0);

constexpr bool SourceEnabled(int mode, Source source) {
    return source == SourcePanel || (source == SourceCv ? mode != ModeMidiKit : mode != ModeCvKit);
}

class NoteRouter {
  public:
    int Mode() const { return mode_; }
    // SW18 moved: the sources that are off now let go.
    void SetMode(Instrument& voice, int mode) {
        if(mode == mode_)
            return;
        mode_ = mode;
        for(uint8_t s = 0; s < kSources; ++s)
            if(!SourceEnabled(mode_, Source(s)))
                Lost(voice, Source(s));
    }
    // `slot` is what tells a source's keys apart: the note for MIDI, the key's number for
    // the kit, where two keys can stand for the same note after an octave change.
    void NoteOn(Instrument& voice, Source source, unsigned note, unsigned velocity) {
        KeyOn(voice, source, note, note, velocity);
    }
    void NoteOff(Instrument& voice, Source source, unsigned note) { KeyOff(voice, source, note); }
    void KeyOn(Instrument& voice, Source source, unsigned slot, unsigned note, unsigned velocity) {
        if(SourceEnabled(mode_, source) && note <= 127 && slot <= 127)
            voice.NoteOnKey(KeyOf(source, slot), note, velocity);
    }
    void KeyOff(Instrument& voice, Source source, unsigned slot) {
        if(slot <= 127)
            voice.NoteOffKey(KeyOf(source, slot));
    }
    // 14-bit wheel value minus 8192, as MIDI has it; +-2 semitones like the plug-in.
    void Bend(Instrument& voice, Source source, int value) {
        if(!SourceEnabled(mode_, source) || source > SourceDin)
            return;
        value = value < -8192 ? -8192 : (value > 8191 ? 8191 : value);
        voice.SetPitchBend(float(elements_synth::kPitchBendRange) * float(value) / (value < 0 ? 8192.f : 8191.f));
        bend_owner_ = source;
    }
    // CC 123: every key of every source goes up; what still rings, rings out.
    void AllNotesOff(Instrument& voice) { voice.AllNotesOff(); }
    // A source went away (switched off, USB unplugged): its keys go up, and the wheel
    // returns to the centre if this source moved it last.
    void Lost(Instrument& voice, Source source) {
        voice.ReleaseKeys(KeyOf(source, 0), KeyOf(source, 127));
        if(bend_owner_ == source) {
            voice.SetPitchBend(0.f);
            bend_owner_ = kSources;
        }
    }
    // Panic: nothing held, wheel centred.
    void Clear(Instrument& voice) {
        voice.AllNotesOff();
        voice.SetPitchBend(0.f);
        bend_owner_ = kSources;
    }

  private:
    int mode_ = ModeMidiKit;
    uint8_t bend_owner_ = kSources;
};

// CV and gate inputs, once per control tick (1 kHz). Nominal scaling until the kit has
// been measured (docs/HARDWARE_TEST.md): the ADC value times 5 is volts, as in the other
// firmware of this repository; 0 V is C4 (MIDI 60), 1 V per octave. The two trims of the
// register correct offset and scale without a new image.
struct CvFrame {
    float cv1 = 0.f, cv2 = 0.f; // hw.cv[n].Value(), -1..1
    bool gate1 = false, gate2 = false;
};
constexpr float kCvVoltsPerUnit = 5.f;
constexpr int kCvZeroVoltNote = 60;
constexpr unsigned kCvVelocity = 100;
constexpr float kCvBrightDeadZone = 0.02f; // of full scale, around 0 V: an open jack rests here

// The pitch CV IN 1 stands for, in MIDI notes with fraction.
inline float CvPitch(float cv1, const State& s) {
    const float trim = float(Get(s, kProduct, id::CvPitchTrim)) / 100000.f;         // semitones
    const float scale = 12.f + float(Get(s, kProduct, id::CvScaleTrim)) / 100000.f; // semitones per volt
    float pitch = float(kCvZeroVoltNote) + cv1 * kCvVoltsPerUnit * scale + trim;
    if(!std::isfinite(pitch))
        pitch = float(kCvZeroVoltNote);
    return pitch < 0.f ? 0.f : (pitch > 127.f ? 127.f : pitch);
}

class CvInput {
  public:
    struct Output {
        float brightness_offset = 0.f; // added to the Brightness control, -1..1
        bool freeze = false;           // GATE IN 2 holds Freeze
        bool gate = false;             // the CV key is down
    };
    Output Process(const CvFrame& f, const State& s, NoteRouter& router, Instrument& voice) {
        Output out;
        const bool enabled = SourceEnabled(router.Mode(), SourceCv);
        if(!enabled) {
            Release(voice);
            armed_ = false; // a gate that is high when CV comes back does not play
        } else if(!f.gate1) {
            Release(voice);
            armed_ = true;
        } else if(armed_ && !held_) {
            const float pitch = CvPitch(f.cv1, s);
            note_ = int(std::lround(pitch));
            voice.NoteOnKey(kCvKey, unsigned(note_), kCvVelocity);
            held_ = true;
        }
        // The CV is the pitch for as long as its key sounds; any other key is a keyboard's.
        voice.SetPitchOffset(held_ && voice.SoundingKey() == int(kCvKey) ? CvPitch(f.cv1, s) - float(note_) : 0.f);
        if(enabled) {
            float cv2 = std::isfinite(f.cv2) ? (f.cv2 < -1.f ? -1.f : (f.cv2 > 1.f ? 1.f : f.cv2)) : 0.f;
            cv2 = cv2 > kCvBrightDeadZone ? cv2 - kCvBrightDeadZone
                                          : (cv2 < -kCvBrightDeadZone ? cv2 + kCvBrightDeadZone : 0.f);
            out.brightness_offset = cv2 / (1.f - kCvBrightDeadZone) * float(Get(s, kProduct, id::CvBrightDepth)) / 100000.f;
            out.freeze = f.gate2;
        }
        out.gate = held_;
        return out;
    }
    // After a panic: the gate has to fall before it plays again.
    void Disarm() {
        held_ = false;
        armed_ = false;
    }

  private:
    void Release(Instrument& voice) {
        if(held_)
            voice.NoteOffKey(kCvKey);
        held_ = false;
    }
    bool armed_ = false, held_ = false;
    int note_ = kCvZeroVoltNote;
};

} // namespace mendelejew::product
