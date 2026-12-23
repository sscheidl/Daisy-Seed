// Copyright 2014 Emilie Gillet.
//
// Author: Emilie Gillet (emilie.o.gillet@gmail.com)
//
// Permission is hereby granted, free of charge, to any person obtaining a copy
// of this software and associated documentation files (the "Software"), to deal
// in the Software without restriction, including without limitation the rights
// to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
// copies of the Software, and to permit persons to whom the Software is
// furnished to do so, subject to the following conditions:
//
// The above copyright notice and this permission notice shall be included in
// all copies or substantial portions of the Software.
//
// THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
// IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
// FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
// AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
// LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
// OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
// THE SOFTWARE.
//
// See http://creativecommons.org/licenses/MIT/ for more information.
//
// -----------------------------------------------------------------------------
//
// Group of voices, up to the pre-reverb stereo signal.
//
// Modified 2026 for Daisy-Seed (TAUREON): `elements::Part` of MENDELEJEW 0.1.4
// (pinned/core/elements/dsp/part.{h,cc}) without its reverb. Everything up to
// and including the soft limit and the level meters is the pinned code line
// for line; the reverb, which the pinned part applies in place afterwards, is
// the effect slot of the firmware product. Two further differences, both in
// the fault path only:
//  * the pinned part resets its resonator inside Process() when its level
//    meter runs away; this one only reports it (panic_pending()) and leaves
//    the bulk reset (ResetResonatorAfterPanic()) to a caller outside audio;
//  * there is no bypass mode.
// See ../../UPSTREAM.md.

#ifndef MENDELEJEW_DRY_PART_H_
#define MENDELEJEW_DRY_PART_H_

#include "stmlib/stmlib.h"

#include "elements/dsp/patch.h"
#include "elements/dsp/rng.h"
#include "elements/dsp/sample_rate.h"
#include "elements/dsp/voice.h"

namespace mendelejew {

struct PerformanceState {
  bool gate;
  float note;
  float modulation;
  float strength;
};

// What the pinned part derives from the SPACE value for its reverb. The
// voice keeps SPACE's raw exciter gain and stereo spread; this half belongs
// to the effect composition.
struct SpaceReverbMapping {
  float amount;
  float time;
  bool freeze;
};

inline SpaceReverbMapping MapSpaceToReverb(float patch_space) {
  float space = patch_space >= 1.0f ? 1.0f : patch_space;
  space = space >= 0.1f ? space - 0.1f : 0.0f;
  SpaceReverbMapping m;
  m.amount = space >= 0.5f ? 1.0f * (space - 0.5f) : 0.0f;
  m.time = 0.35f + 1.2f * m.amount;
  m.freeze = patch_space >= 1.75f;
  return m;
}

class DryPart {
 public:
  DryPart() { }
  ~DryPart() { }

  // `sample_rate` is 32000 (the hardware's rate), 48000 or 96000. False,
  // with the part unusable, for any other rate. Computes tables on the
  // first call for a rate and writes every delay line: not for audio.
  bool Init(float sample_rate);

  // Samples per call of Process(): 0.5 ms, i.e. 16 at 32 kHz, 24 at 48 kHz,
  // 48 at 96 kHz.
  inline size_t block_size() const { return sample_rate_.block_size(); }
  inline const elements::SampleRate& sample_rate() const {
    return sample_rate_;
  }

  // `size` is block_size(). `main` and `aux` are the pinned part's outputs
  // as they enter its reverb: `aux` is the left output, `main` the right.
  // While a panic is pending the outputs are the inputs and nothing else
  // happens, as in the pinned part's panic block.
  void Process(
      const PerformanceState& performance_state,
      const float* blow_in,
      const float* strike_in,
      float* main,
      float* aux,
      size_t size);

  inline elements::Patch* mutable_patch() { return &patch_; }
  inline elements::Rng* mutable_rng() { return &rng_; }

  // True from the Process() call in which the resonator's level ran away.
  inline bool panic_pending() const { return panic_; }
  // The pinned part's corrective action: the resonator from scratch. Writes
  // every bowed delay line: not for audio.
  void ResetResonatorAfterPanic();
  // For tests only: as if the resonator's level had run away.
  inline void ForcePanicForTest() { panic_ = true; }

  // For metering.
  inline float exciter_level() const { return scaled_exciter_level_; }
  inline float resonator_level() const { return scaled_resonator_level_; }
  inline bool gate() const { return previous_gate_; }

 private:
  elements::SampleRate sample_rate_;
  elements::Rng rng_;
  // The followers of the level meter, as they are at this sample rate.
  float meter_attack_;
  float meter_decay_;

  elements::Patch patch_;
  elements::Voice voice_;

  bool panic_;
  bool previous_gate_;
  float note_;

  float silence_[elements::kMaxBlockSize];

  float raw_buffer_[elements::kMaxBlockSize];
  float center_buffer_[elements::kMaxBlockSize];
  float sides_buffer_[elements::kMaxBlockSize];

  float scaled_exciter_level_;
  float scaled_resonator_level_;
  float resonator_level_;

  DISALLOW_COPY_AND_ASSIGN(DryPart);
};

}  // namespace mendelejew

#endif  // MENDELEJEW_DRY_PART_H_
