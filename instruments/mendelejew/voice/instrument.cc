// SPDX-License-Identifier: MIT
// See mendelejew/instrument.h. The control reader, the voice logic and the
// output stage are pinned/engine/engine.cpp line for line.
#include "mendelejew/instrument.h"

#include "stmlib/dsp/dsp.h"

#include <cmath>
#include <new>

namespace mendelejew {

using namespace elements_synth;

namespace {

constexpr unsigned Index(Control control) {
    return static_cast<unsigned>(control);
}

float Clamp01(float value) {
    return value >= 0.0f ? (value <= 1.0f ? value : 1.0f) : 0.0f; // NaN becomes 0
}

float Constrain(float value, float low, float high) {
    return value < low ? low : (value > high ? high : value);
}

// The limits the hardware's control reader puts on what it hands to the DSP
// (cv_scaler.cc, BIND).
constexpr float kPotTop = 0.9995f;
constexpr float kStrikeTimbreTop = 0.995f;
// SPACE at this value is what a control voltage on top of the pot reaches:
// the reverb freezes from 1.75 on.
constexpr float kSpaceFrozen = 2.0f;
// The second smoothing of the control reader, per control.
constexpr float kMetaSmoothing = 0.05f;
constexpr float kSlowSmoothing = 0.01f;

} // namespace

Instrument::Instrument() {
    for(unsigned i = 0; i < kControlCount; ++i)
        target_[i] = static_cast<float>(kControlDefaults[i]);
    SettleControls();
}

bool Instrument::SupportedRate(double sample_rate) {
    return sample_rate == 48000.0 || sample_rate == 96000.0 || sample_rate == 32000.0;
}

bool Instrument::Prepare(double sample_rate, DryPart& storage) {
    if(!SupportedRate(sample_rate))
        return false;
    // The storage may sit in memory nobody cleared: construct, so that the
    // sample rate's tables are computed.
    part_ = new(&storage) DryPart();
    rate_ = sample_rate;
    prepared_ = true;
    Reset(seed_);
    quantum_ = static_cast<int>(part_->block_size());
    return true;
}

float Instrument::SpaceTarget() const {
    return ControlIsOn(target_[Index(Control::Freeze)]) ? kSpaceFrozen : pot_[Index(Control::Space)];
}

void Instrument::SettleControls() {
    for(unsigned i = 0; i < kControlCount; ++i)
        pot_[i] = target_[i];
    blow_meta_ = Constrain(pot_[Index(Control::BlowFlow)], 0.0f, kPotTop);
    strike_meta_ = Constrain(pot_[Index(Control::StrikeMallet)], 0.0f, kPotTop);
    geometry_ = Constrain(pot_[Index(Control::Geometry)], 0.0f, kPotTop);
    position_ = Constrain(pot_[Index(Control::Position)], 0.0f, kPotTop);
    space_ = Constrain(SpaceTarget(), 0.0f, kSpaceFrozen);
    volume_ = target_[Index(Control::Volume)];
    volume_step_ = 0.0f;
    volume_ramp_left_ = 0;
}

void Instrument::ReleaseKeys() {
    held_count_ = 0;
    gate_ = false;
    gap_pending_ = false;
    strike_pending_ = false;
}

void Instrument::RemoveKey(unsigned key) {
    int kept = 0;
    for(int i = 0; i < held_count_; ++i)
        if(held_[i].id != key)
            held_[kept++] = held_[i];
    held_count_ = kept;
}

// One step of the control reader, then the patch as the DSP gets it.
void Instrument::UpdatePatch() {
    // Every pot is low-passed, as the hardware does once per block.
    for(unsigned i = 0; i < kControlCount; ++i)
        pot_[i] += kPotSmoothing * (target_[i] - pot_[i]);

    blow_meta_ += (Constrain(pot_[Index(Control::BlowFlow)], 0.0f, kPotTop) - blow_meta_) * kMetaSmoothing;
    strike_meta_ +=
        (Constrain(pot_[Index(Control::StrikeMallet)], 0.0f, kPotTop) - strike_meta_) * kMetaSmoothing;
    geometry_ += (Constrain(pot_[Index(Control::Geometry)], 0.0f, kPotTop) - geometry_) * kMetaSmoothing;
    position_ += (Constrain(pot_[Index(Control::Position)], 0.0f, kPotTop) - position_) * kSlowSmoothing;
    space_ += (Constrain(SpaceTarget(), 0.0f, kSpaceFrozen) - space_) * kSlowSmoothing;
}

void Instrument::Reset(std::uint32_t seed) {
    seed_ = seed;
    if(prepared_) {
        part_->Init(static_cast<float>(rate_));
        part_->mutable_rng()->Seed(seed_);
    }
    SettleControls();
    ReleaseKeys();
    sounding_note_ = -1;
    sounding_key_ = -1;
    pitch_offset_ = 0.0f;
    sounding_velocity_ = 64;
    last_gate_ = false;
    bend_target_ = bend_ = 0.0f;
    pitch_ = 69.0f;
    strength_ = 0.5f;
    quanta_ = 0;
    inject_fault_ = false;
    fault_ = Fault::None;
    resume_after_quantum_ = false;
}

void Instrument::SetControl(Control control, float value) {
    const unsigned index = Index(control);
    if(index >= kControlCount)
        return;
    value = Clamp01(value);
    if(control == Control::Volume && value != target_[index]) {
        const int samples = kVolumeRampQuanta * (quantum_ > 0 ? quantum_ : 1);
        volume_step_ = (value - volume_) / static_cast<float>(samples);
        volume_ramp_left_ = samples;
    }
    target_[index] = value;
}

void Instrument::JumpControl(Control control, float value) {
    const unsigned index = Index(control);
    if(index >= kControlCount)
        return;
    target_[index] = Clamp01(value);
    pot_[index] = target_[index];
    switch(control) {
        case Control::BlowFlow: blow_meta_ = Constrain(pot_[index], 0.0f, kPotTop); break;
        case Control::StrikeMallet: strike_meta_ = Constrain(pot_[index], 0.0f, kPotTop); break;
        case Control::Geometry: geometry_ = Constrain(pot_[index], 0.0f, kPotTop); break;
        case Control::Position: position_ = Constrain(pot_[index], 0.0f, kPotTop); break;
        case Control::Space:
        case Control::Freeze: space_ = Constrain(SpaceTarget(), 0.0f, kSpaceFrozen); break;
        case Control::Volume:
            volume_ = target_[index];
            volume_step_ = 0.0f;
            volume_ramp_left_ = 0;
            break;
        default: break;
    }
}

float Instrument::ControlTarget(Control control) const {
    const unsigned index = Index(control);
    return index < kControlCount ? target_[index] : 0.0f;
}

void Instrument::NoteOnKey(unsigned key, unsigned note, unsigned velocity) {
    if(key > kMaxKey || note > 127 || velocity == 0 || velocity > 127)
        return;
    RemoveKey(key);
    if(held_count_ == kHeldNotes) { // the oldest key is forgotten
        for(int i = 1; i < kHeldNotes; ++i)
            held_[i - 1] = held_[i];
        --held_count_;
    }
    held_[held_count_].id = static_cast<std::uint16_t>(key);
    held_[held_count_].note = static_cast<std::uint8_t>(note);
    held_[held_count_].velocity = static_cast<std::uint8_t>(velocity);
    ++held_count_;
    sounding_key_ = static_cast<int>(key);
    sounding_note_ = static_cast<int>(note);
    sounding_velocity_ = velocity;
    gate_ = true;
    // Every key strikes: the DSP needs to see the gate closed in between.
    gap_pending_ = last_gate_;
    strike_pending_ = true;
}

void Instrument::SoundingKeyReleased() {
    if(held_count_ > 0) {
        // The most recent key still held takes over; no new strike.
        sounding_key_ = held_[held_count_ - 1].id;
        sounding_note_ = held_[held_count_ - 1].note;
        sounding_velocity_ = held_[held_count_ - 1].velocity;
    } else {
        gate_ = false;
    }
}

void Instrument::NoteOffKey(unsigned key) {
    if(key > kMaxKey)
        return;
    RemoveKey(key);
    if(static_cast<int>(key) != sounding_key_ || !gate_)
        return;
    SoundingKeyReleased();
}

void Instrument::ReleaseKeys(unsigned first, unsigned last) {
    bool sounding = false;
    int kept = 0;
    for(int i = 0; i < held_count_; ++i) {
        if(held_[i].id >= first && held_[i].id <= last)
            sounding = sounding || static_cast<int>(held_[i].id) == sounding_key_;
        else
            held_[kept++] = held_[i];
    }
    held_count_ = kept;
    if(sounding && gate_)
        SoundingKeyReleased();
}

void Instrument::SetPitchOffset(float semitones) {
    if(std::isfinite(semitones))
        pitch_offset_ = Constrain(semitones, -64.0f, 64.0f);
}

void Instrument::Silence() {
    if(!prepared_)
        return;
    if(fault_ != Fault::NonFinite)
        fault_ = Fault::Silence;
    resume_after_quantum_ = false;
    ReleaseKeys();
    last_gate_ = false;
}

void Instrument::AllNotesOff() {
    ReleaseKeys();
}

void Instrument::SetPitchBend(float semitones) {
    if(std::isfinite(semitones))
        bend_target_ = Constrain(semitones, -24.0f, 24.0f);
}

void Instrument::JumpPitchBend(float semitones) {
    SetPitchBend(semitones);
    bend_ = bend_target_;
}

void Instrument::RaiseNonFinite() {
    // Should not happen. If it does, a filter holds a value it cannot leave
    // on its own: silence, keys up, and the DSP from scratch (RecoverDsp()).
    fault_ = Fault::NonFinite;
    resume_after_quantum_ = false;
    ReleaseKeys();
    last_gate_ = false;
    ++restarts_;
}

bool Instrument::RenderDry(float* left, float* right) {
    const int n = quantum_;
    if(!prepared_ || n <= 0)
        return false;

    UpdatePatch();

    // The gate of this quantum. A key that went down since the last one gets
    // a closed quantum first if the gate was open, then an open one even if
    // the key is up again already.
    bool gate = gate_;
    if(gap_pending_) {
        gate = false;
        gap_pending_ = false;
    } else if(strike_pending_) {
        gate = true;
        strike_pending_ = false;
    }
    last_gate_ = gate;

    bend_ += kBendSmoothing * (bend_target_ - bend_);
    pitch_ = static_cast<float>(sounding_note_ >= 0 ? sounding_note_ : 69)
             + static_cast<float>(CoarseSemitones(target_[Index(Control::Coarse)]))
             + static_cast<float>(FineSemitones(pot_[Index(Control::Fine)]));
    if(pitch_offset_ != 0.0f)
        pitch_ += pitch_offset_;
    strength_ = static_cast<float>(StrengthFor(sounding_velocity_, target_[Index(Control::Velocity)]));
    ++quanta_;

    if(fault_ != Fault::None) {
        // The DSP belongs to RecoverDsp() until Resume(): silence. For the
        // resonator's panic this is the pinned part's panic block.
        for(int i = 0; i < n; ++i)
            left[i] = right[i] = 0.0f;
        if(resume_after_quantum_) {
            resume_after_quantum_ = false;
            fault_ = Fault::None;
        }
        return false;
    }

    elements::Patch* patch = part_->mutable_patch();
    patch->exciter_envelope_shape = pot_[Index(Control::Contour)];
    patch->exciter_bow_level = pot_[Index(Control::BowLevel)];
    patch->exciter_blow_level = pot_[Index(Control::BlowLevel)];
    patch->exciter_strike_level = pot_[Index(Control::StrikeLevel)];
    patch->exciter_bow_timbre = Constrain(pot_[Index(Control::BowTimbre)], 0.0f, kPotTop);
    patch->exciter_blow_meta = blow_meta_;
    patch->exciter_blow_timbre = Constrain(pot_[Index(Control::BlowTimbre)], 0.0f, kPotTop);
    patch->exciter_strike_meta = strike_meta_;
    patch->exciter_strike_timbre = Constrain(pot_[Index(Control::StrikeTimbre)], 0.0f, kStrikeTimbreTop);
    patch->resonator_geometry = geometry_;
    patch->resonator_brightness = Constrain(pot_[Index(Control::Brightness)], 0.0f, kPotTop);
    patch->resonator_damping = Constrain(pot_[Index(Control::Damping)], 0.0f, kPotTop);
    patch->resonator_position = position_;
    patch->space = space_;

    PerformanceState performance;
    performance.gate = gate;
    performance.note = pitch_;
    performance.modulation = bend_;
    performance.strength = strength_;
    // `right` is the pinned part's `main`, `left` its `aux`.
    part_->Process(performance, silence_, silence_, right, left, static_cast<size_t>(n));

    if(inject_fault_) {
        inject_fault_ = false;
        right[0] = std::nanf("");
    }
    bool finite = true;
    for(int i = 0; i < n; ++i)
        finite = finite && std::isfinite(right[i]) && std::isfinite(left[i]);
    if(!finite) {
        RaiseNonFinite();
        for(int i = 0; i < n; ++i)
            left[i] = right[i] = 0.0f;
        return false;
    }
    if(part_->panic_pending()) {
        // This quantum is still sound, as in the pinned part; the next ones
        // are its panic block until the resonator has been reset.
        fault_ = Fault::ResonatorPanic;
        resume_after_quantum_ = false;
        ++panics_;
    }
    return true;
}

bool Instrument::ApplyOutput(float* left, float* right) {
    const int n = quantum_;
    if(!prepared_ || n <= 0)
        return false;
    bool finite = true;
    for(int i = 0; i < n; ++i)
        finite = finite && std::isfinite(right[i]) && std::isfinite(left[i]);
    if(!finite) {
        if(fault_ != Fault::NonFinite)
            RaiseNonFinite();
        for(int i = 0; i < n; ++i)
            left[i] = right[i] = 0.0f;
    }
    // The hardware's outputs, each through its converter (stmlib::SoftConvert,
    // without the rounding to 16 bits): half the level, limited softly, then
    // clipped at full scale.
    for(int i = 0; i < n; ++i) {
        if(volume_ramp_left_ > 0) {
            volume_ += volume_step_;
            if(--volume_ramp_left_ == 0)
                volume_ = target_[Index(Control::Volume)];
        }
        const float l = Constrain(stmlib::SoftLimit(left[i] * 0.5f), -1.0f, 1.0f);
        const float r = Constrain(stmlib::SoftLimit(right[i] * 0.5f), -1.0f, 1.0f);
        left[i] = l * volume_;
        right[i] = r * volume_;
    }
    return finite;
}

void Instrument::RecoverDsp(Fault fault) {
    if(!prepared_)
        return;
    if(fault == Fault::NonFinite || fault == Fault::Silence) {
        part_->Init(static_cast<float>(rate_));
        part_->mutable_rng()->Seed(seed_);
    } else if(fault == Fault::ResonatorPanic) {
        part_->ResetResonatorAfterPanic();
    }
}

void Instrument::Resume() {
    if(fault_ == Fault::NonFinite || fault_ == Fault::Silence)
        fault_ = Fault::None; // the pinned engine renders again in the next quantum
    else if(fault_ == Fault::ResonatorPanic)
        resume_after_quantum_ = true; // after one panic block, as in the pinned part
}

} // namespace mendelejew
