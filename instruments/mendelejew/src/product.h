#pragma once
// SPDX-License-Identifier: MIT
// MENDELEJEW as a product: the voice component, the effect slot between its two render
// steps, and the hand-over that keeps every bulk operation out of the audio callback.
// Host-tested, no libDaisy.
//
//   voice.RenderDry -> slot (in place) -> voice.ApplyOutput (level, soft limit, volume)
//
// The slot sees the pinned pre-reverb stereo signal, left and right as they leave the
// kit, and SPACE as the pinned patch has it. `BypassSlot` is the dry build: no effect
// code runs, the signal is not touched. A wet composition names another slot type here;
// the voice does not change (docs/CONTRACT.md, "Effect slot").
//
// Faults and panic. The voice only reports that its DSP needs to be rebuilt (a
// non-finite sample, the resonator's level running away, or Silence() after a panic)
// and renders silence meanwhile. The rebuild clears about 186 KB and belongs to
// Service(), which the main loop calls:
//
//   audio  Render(): voice.PendingFault() -> request_ ............ waits, silence
//   main   Service(): voice.RecoverDsp(), slot.Recover() -> done_
//   audio  Render(): voice.Resume()
//
// Between the request and Resume() the audio side does not touch the DSP state, so the
// two sides never work on the same memory. A fault that changes while the main loop is
// busy (a panic during a recovery) is requested again.
#include "mendelejew/instrument.h"
#include <atomic>
#include <cstddef>
#include <cstdint>

namespace mendelejew::product {

constexpr std::size_t kQuantum = 24;   // samples per render of the voice at 48 kHz
constexpr std::size_t kMaxBlock = 48;  // the audio callback: two quanta, 1 kHz

// The dry build's effect slot.
struct BypassSlot {
    static constexpr bool kProcesses = false;
    bool Prepare(float) { return true; }
    void Process(float*, float*, std::size_t, float /*space*/) {}
    void Recover() {}
};

struct ProductStats {
    uint32_t non_finite = 0;  // DSP rebuilt after a non-finite sample
    uint32_t resonator = 0;   // resonator rebuilt after its level ran away
    uint32_t silences = 0;    // DSP rebuilt on request (panic)
    uint32_t muted_quanta = 0; // quanta rendered as silence while waiting
};

template <typename Slot = BypassSlot>
class Product {
  public:
    // Startup: binds and builds the DSP in `storage`. False for a failure.
    bool Prepare(float sample_rate, DryPart& storage) {
        if(!voice_.Prepare(double(sample_rate), storage) || voice_.Quantum() != int(kQuantum))
            return false;
        return slot_.Prepare(sample_rate);
    }
    Instrument& Voice() { return voice_; }
    const Instrument& Voice() const { return voice_; }
    Slot& Effect() { return slot_; }

    // Audio: `n` samples, a multiple of the quantum (the callback's 48). False if `n` is
    // not; the buffers are then silence.
    bool Render(float* left, float* right, std::size_t n) {
        if(n == 0 || n % kQuantum != 0 || !voice_.Prepared()) {
            for(std::size_t i = 0; i < n; ++i)
                left[i] = right[i] = 0.f;
            return false;
        }
        for(std::size_t offset = 0; offset < n; offset += kQuantum) {
            float* l = left + offset;
            float* r = right + offset;
            HandOver();
            const bool sound = voice_.RenderDry(l, r);
            resumed_ = false;
            if(Slot::kProcesses)
                slot_.Process(l, r, kQuantum, voice_.Space());
            voice_.ApplyOutput(l, r);
            if(!sound)
                ++muted_quanta_;
            if(fade_out_) {
                // The last quantum before a panic's silence leaves without a step.
                for(std::size_t i = 0; i < kQuantum; ++i) {
                    const float g = float(kQuantum - 1 - i) / float(kQuantum);
                    l[i] *= g;
                    r[i] *= g;
                }
                fade_out_ = false;
                voice_.Silence();
            }
        }
        HandOver();
        return true;
    }
    // Audio: silence after the next quantum, which fades out; no key is held afterwards.
    void Panic() { fade_out_ = true; }
    // Audio: true while a rebuild is pending or running (the voice is silent).
    bool Muted() const { return waiting_ || voice_.PendingFault() != Fault::None; }

    // Main loop: runs a requested rebuild. True if one ran.
    bool Service() {
        const Fault fault = Fault(request_.load(std::memory_order_acquire));
        if(fault == Fault::None)
            return false;
        voice_.RecoverDsp(fault);
        if(fault != Fault::ResonatorPanic)
            slot_.Recover(); // its state may hold what made the sample non-finite
        switch(fault) {
            case Fault::NonFinite: non_finite_.fetch_add(1, std::memory_order_relaxed); break;
            case Fault::ResonatorPanic: resonator_.fetch_add(1, std::memory_order_relaxed); break;
            default: silences_.fetch_add(1, std::memory_order_relaxed); break;
        }
        request_.store(uint8_t(Fault::None), std::memory_order_relaxed);
        done_.store(true, std::memory_order_release);
        return true;
    }
    // Either side; the counters are atomic.
    ProductStats Stats() const {
        ProductStats s;
        s.non_finite = non_finite_.load(std::memory_order_relaxed);
        s.resonator = resonator_.load(std::memory_order_relaxed);
        s.silences = silences_.load(std::memory_order_relaxed);
        s.muted_quanta = muted_quanta_.load(std::memory_order_relaxed);
        return s;
    }
    // Rebuilds that were not asked for: what a diagnostics reader wants to see at zero.
    uint32_t Recoveries() const {
        return non_finite_.load(std::memory_order_relaxed) + resonator_.load(std::memory_order_relaxed);
    }

  private:
    // Audio, between quanta.
    void HandOver() {
        if(waiting_) {
            if(!done_.exchange(false, std::memory_order_acquire))
                return;
            waiting_ = false;
            if(voice_.PendingFault() == requested_) {
                voice_.Resume();
                resumed_ = true; // the voice may keep its fault for the one quantum that follows
                return;
            }
            // The fault changed while the main loop was busy: once more, for the new one.
        }
        const Fault fault = voice_.PendingFault();
        if(fault == Fault::None || resumed_)
            return;
        requested_ = fault;
        waiting_ = true;
        request_.store(uint8_t(fault), std::memory_order_release);
    }

    Instrument voice_;
    Slot slot_;
    bool waiting_ = false, resumed_ = false, fade_out_ = false; // audio only
    Fault requested_ = Fault::None;           // audio only
    std::atomic<uint8_t> request_{uint8_t(Fault::None)};
    std::atomic<bool> done_{false};
    std::atomic<uint32_t> non_finite_{0}, resonator_{0}, silences_{0}, muted_quanta_{0};
};
static_assert(std::atomic<uint8_t>::is_always_lock_free && std::atomic<bool>::is_always_lock_free
                  && std::atomic<uint32_t>::is_always_lock_free,
              "the hand-over must be lock-free");

} // namespace mendelejew::product
