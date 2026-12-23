// SPDX-License-Identifier: MIT
// The MENDELEJEW voice as an instrument component for firmware: the engine of
// MENDELEJEW 0.1.4 (pinned/engine/engine.{h,cpp}) with caller-owned state, the
// stereo signal handed out before the reverb, and fault recovery moved out of
// the audio path. Free of board, MIDI transport and editor code.
//
// What is the pinned engine's, unchanged: one voice with last-note priority,
// the retrigger gap of one quantum, the hardware's smoothing of its pots, key
// velocity as STRENGTH, the pitch wheel, the output conversion and the volume
// ramp. The controls and their meaning are pinned/engine/controls.h.
//
// What differs:
//  * The DSP state is a `DryPart` the caller owns and places; Prepare() is the
//    only call that needs to know where it is. Nothing allocates.
//  * A quantum is rendered in two steps with the effect slot between them:
//        RenderDry(left, right);      // the pinned pre-reverb signal
//        ... effect or bypass, in place ...
//        ApplyOutput(left, right);    // half level, soft limit, clip, volume
//    `left` is the pinned part's `aux`, `right` its `main`.
//  * A key has an identity of its own (NoteOnKey), so that a product can tell
//    the same note from several sources apart, and the pitch takes an offset
//    in semitones for a source that is not a keyboard (SetPitchOffset).
//    NoteOn()/NoteOff() use the note as the key and the offset rests at 0:
//    the pinned engine.
//  * A fault (a non-finite sample, or the resonator's level running away)
//    only mutes and is reported; the bulk reinitialization the pinned code
//    does on the spot is RecoverDsp(), for a caller outside audio:
//        audio:  fault = PendingFault()            -> hand over to main
//        main:   RecoverDsp(fault)                 -> hand back to audio
//        audio:  Resume()
//    Between the fault and Resume() the audio side never touches the DryPart,
//    so RecoverDsp() may run while audio keeps rendering silence. Served
//    before the next quantum, the output is the pinned engine's.
//
// Everything except Prepare(), Reset() and RecoverDsp() is bounded and meant
// for the audio thread; the class itself is single-threaded.
#pragma once

#include "engine/controls.h"
#include "mendelejew/dry_part.h"

#include <cstddef>
#include <cstdint>

namespace mendelejew {

using elements_synth::Control;
using elements_synth::kControlCount;

enum class Fault : std::uint8_t {
    None = 0,
    ResonatorPanic, // the pinned part's panic: only the resonator restarts, keys stay
    NonFinite,      // the pinned engine's guard: the DSP from scratch, keys up
    Silence,        // asked for with Silence(): the DSP from scratch, keys up; not a defect
};

class Instrument {
  public:
    // The largest quantum: 48 samples at 96 kHz.
    static constexpr int kMaxQuantum = 48;
    // Notes held down at once that are remembered for last-note priority.
    static constexpr int kHeldNotes = 16;
    static constexpr std::uint32_t kDefaultSeed = 0x21; // of the exciters' random generator
    // The pots glide like the hardware's: this much of the way per quantum.
    static constexpr float kPotSmoothing = 0.01f;
    // The pitch wheel, like the hardware's FM input.
    static constexpr float kBendSmoothing = 0.5f;
    // The volume reaches its value over this many quanta, linearly.
    static constexpr int kVolumeRampQuanta = 10;

    Instrument();
    Instrument(const Instrument&) = delete;
    Instrument& operator=(const Instrument&) = delete;

    static bool SupportedRate(double sample_rate);

    // Binds `storage`, constructs the DSP in it and resets. False for an
    // unsupported rate; the instrument then stays as it was. Computes tables
    // and writes all of `storage`: startup only.
    bool Prepare(double sample_rate, DryPart& storage);
    bool Prepared() const { return prepared_; }
    double SampleRate() const { return rate_; }
    // Samples per quantum: 24 at 48 kHz, 48 at 96 kHz, 16 at 32 kHz.
    int Quantum() const { return quantum_; }

    // Silence: the DSP from scratch, no key held, the wheel centred, every
    // control at its target, the random generator at `seed`, no fault.
    // Writes all of the storage: not for audio.
    void Reset(std::uint32_t seed = kDefaultSeed);

    void SetControl(Control control, float value);
    void JumpControl(Control control, float value);
    float ControlTarget(Control control) const;

    void NoteOn(unsigned note, unsigned velocity) { NoteOnKey(note, note, velocity); }
    void NoteOff(unsigned note) { if(note <= 127) NoteOffKey(note); }
    void AllNotesOff();
    // The same with a key identity chosen by the caller (0..kMaxKey): a key
    // pressed again strikes again, a released one hands over to the most
    // recent key still held, without a strike.
    static constexpr unsigned kMaxKey = 0xfffe;
    void NoteOnKey(unsigned key, unsigned note, unsigned velocity);
    void NoteOffKey(unsigned key);
    // Releases every held key from `first` to `last`.
    void ReleaseKeys(unsigned first, unsigned last);
    // The key that sounds or sounded last; -1 before the first one.
    int SoundingKey() const { return sounding_key_; }
    // Added to the pitch from the next quantum on, in semitones (-64..64).
    void SetPitchOffset(float semitones);
    // Silence on request: from the next quantum on nothing sounds, no key is
    // held, and PendingFault() is Fault::Silence until the recovery has run.
    void Silence();
    void SetPitchBend(float semitones);
    void JumpPitchBend(float semitones);

    // The next Quantum() samples of the pre-reverb signal. False if they are
    // silence because of a fault.
    bool RenderDry(float* left, float* right);
    // SPACE as the pinned patch has it in this quantum, for the effect slot:
    // the smoothed control, 2.0 while Freeze is on. With the pinned part's
    // fixed reverb diffusion and damping.
    float Space() const { return space_; }
    static constexpr float kReverbDiffusion = 0.625f;
    static constexpr float kReverbLp = 0.7f;
    // The pinned output stage on Quantum() samples, in place. A non-finite
    // sample (from the effect slot) raises the NonFinite fault: the quantum
    // becomes silence and false is returned.
    bool ApplyOutput(float* left, float* right);

    Fault PendingFault() const { return fault_; }
    // Outside audio: what the pinned code reinitializes for `fault`. Touches
    // the DryPart only.
    void RecoverDsp(Fault fault);
    // Audio, after RecoverDsp() has returned.
    void Resume();

    // For tests and diagnostics.
    bool Gate() const { return last_gate_; }
    int SoundingNote() const { return sounding_note_; }
    int HeldCount() const { return held_count_; }
    float Strength() const { return strength_; }
    float Pitch() const { return pitch_; }
    float ExciterLevel() const { return prepared_ ? part_->exciter_level() : 0.0f; }
    float ResonatorLevel() const { return prepared_ ? part_->resonator_level() : 0.0f; }
    std::uint64_t RestartCount() const { return restarts_; } // NonFinite faults
    std::uint64_t PanicCount() const { return panics_; }     // ResonatorPanic faults
    std::uint64_t RenderedQuanta() const { return quanta_; }
    static std::size_t StateBytes() { return sizeof(DryPart); }

    // For tests only: makes the next RenderDry() see a non-finite sample.
    void InjectFaultForTest() { inject_fault_ = true; }

  private:
    struct Key {
        std::uint16_t id = 0;
        std::uint8_t note = 0;
        std::uint8_t velocity = 0;
    };

    float SpaceTarget() const;
    void SettleControls();
    void ReleaseKeys();
    void RemoveKey(unsigned key);
    void SoundingKeyReleased();
    void UpdatePatch();
    void RaiseNonFinite();

    DryPart* part_ = nullptr;
    bool prepared_ = false;
    double rate_ = 0.0;
    int quantum_ = 0;

    // Controls: where they are set, the hardware's first smoothing of them,
    // and its second one for the five controls that have it.
    float target_[kControlCount] = {};
    float pot_[kControlCount] = {};
    float blow_meta_ = 0.0f, strike_meta_ = 0.0f, geometry_ = 0.0f, position_ = 0.0f, space_ = 0.0f;
    float volume_ = 1.0f, volume_step_ = 0.0f;
    int volume_ramp_left_ = 0;

    // Keys held down, oldest first.
    Key held_[kHeldNotes] = {};
    int held_count_ = 0;
    int sounding_note_ = -1;
    int sounding_key_ = -1;
    float pitch_offset_ = 0.0f;
    unsigned sounding_velocity_ = 64;
    bool gate_ = false;           // a key holds the gate open
    bool gap_pending_ = false;    // one quantum with the gate closed comes first
    bool strike_pending_ = false; // then at least one with the gate open
    bool last_gate_ = false;      // what the DSP saw in the last quantum

    float bend_target_ = 0.0f, bend_ = 0.0f;
    float pitch_ = 69.0f;
    float strength_ = 0.5f;

    std::uint32_t seed_ = kDefaultSeed;
    std::uint64_t restarts_ = 0;
    std::uint64_t panics_ = 0;
    std::uint64_t quanta_ = 0;
    bool inject_fault_ = false;

    Fault fault_ = Fault::None;
    bool resume_after_quantum_ = false;

    float silence_[kMaxQuantum] = {};
};

} // namespace mendelejew
