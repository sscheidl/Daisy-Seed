// SPDX-License-Identifier: MIT
// MENDELEJEW firmware for the Seed3 Desktop Dev Kit (docs/CONTRACT.md): the MENDELEJEW
// voice (one voice of MENDELEJEW 0.1.4) with a bypassed effect slot, one parameter
// register for pots/keys, MIDI CC and the SQ protocol (control app), and four note
// sources: USB MIDI, DIN MIDI, the kit's keys and CV/gate.
//
// Audio callback (48 frames = two quanta of the voice, 1 kHz control rate): controls,
// queued commands, CV and gates, DSP. Main loop: USB/DIN MIDI, SQ protocol, DSP rebuilds
// after a fault or a panic, LEDs, bootloader entry. Hand-over only through an SPSC queue,
// atomics and snapshots.
#include "version.h"
#include "mendelejew/version.h"
const char mendelejew_firmware_version[] = "MENDELEJEW-FW-VERSION=" MENDELEJEW_VERSION;
#include "desktop_devkit.h"
#include "bootloader_daisy.h"
#include "bootloader_midi.h"
#include "usbd_core.h"
#include "panel.h"
#include "product.h"
#include "register.h"
#include "sources.h"
#if MENDELEJEW_PACKED_SAMPLES
#include "mendelejew/rom.h"
#endif
#include "step_seq/device.h"
#include "step_seq/diagnostics.h"
#include "step_seq/spsc.h"
#include <atomic>
using namespace daisy;
extern "C" USBD_HandleTypeDef hUsbDeviceHS;

namespace fw {
using namespace mendelejew::product;
constexpr std::size_t kBlockSize = kMaxBlock; // 48 frames at 48 kHz: 1 kHz control rate
constexpr uint32_t kLedPeriodMs = 10;
constexpr uint32_t kPanicSettleMs = 5;
constexpr uint16_t kStartupDacCode = 0; // CV OUT 1/2 are not used: this code, never changed

struct Command {
    enum class Kind : uint8_t { Param, NoteOn, NoteOff, Bend, AllNotesOff, SourceLost, Panic };
    Kind kind = Kind::Param;
    uint8_t component = 0; // Param; the Source for the note kinds
    uint8_t note = 0, velocity = 0;
    bool counts_revision = false;
    uint16_t id = 0, revision = 0;
    int32_t value = 0; // Param: wire value; Bend: wheel value minus 8192
};
struct Snapshot {
    State state;
    uint16_t applied_revision = 0;
    bool muted = false;
};
} // namespace fw

static desktop_devkit::Hardware hw;
// The voice's DSP state (186 KB) does not fit DTCM next to libDaisy; it is placed in
// SDRAM, which nobody clears: Prepare() builds it.
static DSY_SDRAM_BSS mendelejew::DryPart voice_memory;
static fw::Product<> product;
static fw::Controls controls;
static fw::NoteRouter router;
static fw::CvInput cv_input;
static fw::State state; // audio callback only
static uint16_t applied_revision = 0;
static step_seq::SpscQueue<fw::Command, 64> commands;
static std::atomic<uint32_t> all_off_requests{0}; // releases a full queue could not take
static step_seq::TripleBuffer<fw::Snapshot> snapshots;
static std::atomic<uint32_t> led_state{0};
static std::atomic<uint32_t> panic_ack{0};
static bootloader::Request boot_request;
static MidiUsbHandler usb_midi;
static step_seq::CallbackMeter meter;
static uint32_t control_ms = 0, panic_count = 0, all_off_seen = 0;
static bool freeze_effective = false;

// ----- audio callback ---------------------------------------------------------------------
static void Panic() {
    router.Clear(product.Voice());
    cv_input.Disarm();
    product.Panic();
    ++panic_count;
}

static void ApplyCommand(const fw::Command& c) {
    using K = fw::Command::Kind;
    mendelejew::Instrument& voice = product.Voice();
    switch(c.kind) {
        case K::Param:
            if(fw::WriteParam(state, c.component, c.id, c.value))
                controls.Latch(c.component, c.id); // the pot must pick the new value up
            if(c.counts_revision)
                applied_revision = c.revision;
            break;
        case K::NoteOn: router.NoteOn(voice, fw::Source(c.component), c.note, c.velocity); break;
        case K::NoteOff: router.NoteOff(voice, fw::Source(c.component), c.note); break;
        case K::Bend: router.Bend(voice, fw::Source(c.component), c.value); break;
        case K::AllNotesOff: router.AllNotesOff(voice); break;
        case K::SourceLost: router.Lost(voice, fw::Source(c.component)); break;
        case K::Panic: Panic(); break;
    }
}

static void AudioCallback(AudioHandle::InputBuffer, AudioHandle::OutputBuffer out, size_t n) {
    meter.Begin(DWT->CYCCNT);
    if(n != fw::kBlockSize) {
        for(size_t i = 0; i < n; ++i)
            out[0][i] = out[1][i] = 0.f;
        return;
    }
    ++control_ms;
    hw.UpdateAllControls();
    mendelejew::Instrument& voice = product.Voice();
    // A release the full queue could not take becomes All Notes Off after everything that
    // was queued before it, once the queue is drained (never before a queued Note-On).
    const uint32_t all_off = all_off_requests.load(std::memory_order_acquire);
    fw::Command c;
    bool drained = false;
    for(int i = 0; i < 64; ++i) {
        if(!commands.Pop(c)) {
            drained = true;
            break;
        }
        ApplyCommand(c);
    }
    if(drained && all_off != all_off_seen) {
        all_off_seen = all_off;
        router.AllNotesOff(voice);
    }

    fw::ControlFrame frame;
    for(int i = 0; i < fw::kPots; ++i)
        frame.pots[i] = hw.pot[i].Value();
    for(int i = 0; i < fw::kKeys; ++i)
        if(hw.button[i].Pressed())
            frame.keys |= uint16_t(1u << i);
    frame.sw17 = hw.tog_sw17.Pressed();
    const int sw = hw.tog_sw18.Read();
    frame.sw18 = sw == Switch3::POS_UP ? 0 : (sw == Switch3::POS_DOWN ? 2 : 1);
    frame.freeze = freeze_effective;
    frame.muted = product.Muted();
    frame.ms = control_ms;
    const fw::ControlOutput ctl = controls.Process(frame, state);
    router.SetMode(voice, fw::Whole(fw::Get(state, fw::kProduct, fw::id::InputMode)));
    for(int i = 0; i < ctl.key_count; ++i) {
        if(ctl.keys[i].on)
            router.KeyOn(voice, fw::SourcePanel, ctl.keys[i].key, ctl.keys[i].note, fw::kLocalVelocity);
        else
            router.KeyOff(voice, fw::SourcePanel, ctl.keys[i].key);
    }
    if(ctl.panic)
        Panic();
    if(ctl.bootloader) {
        Panic();
        boot_request.Set(bootloader::Request::kKeys);
    }
    if(panic_count)
        panic_ack.store(panic_count, std::memory_order_release);

    fw::CvFrame cv;
    cv.cv1 = hw.cv[0].Value();
    cv.cv2 = hw.cv[1].Value();
    cv.gate1 = hw.gate_in[0].State();
    cv.gate2 = hw.gate_in[1].State();
    const fw::CvInput::Output cv_out = cv_input.Process(cv, state, router, voice);

    // The register is the voice's controls; CV IN 2 and GATE IN 2 act on top of it and are
    // never written back.
    for(unsigned i = 0; i < mendelejew::kControlCount; ++i) {
        const mendelejew::Control control = mendelejew::Control(i);
        float value = fw::EngineControl(state, control);
        if(control == mendelejew::Control::Brightness)
            value += cv_out.brightness_offset; // the voice limits it to 0..1
        else if(control == mendelejew::Control::Freeze && cv_out.freeze)
            value = 1.f;
        voice.SetControl(control, value);
    }
    freeze_effective = voice.ControlTarget(mendelejew::Control::Freeze) >= 0.5f;
    product.Render(out[0], out[1], n);

    fw::WriteParam(state, fw::kProduct, fw::id::DspRecoveries, int32_t(product.Recoveries() % 10000u) * 1000, true);
    fw::Snapshot& s = snapshots.Back();
    s.state = state;
    s.applied_revision = applied_revision;
    s.muted = product.Muted();
    snapshots.Publish();
    led_state.store(controls.LedFrame(), std::memory_order_relaxed);
    meter.End(DWT->CYCCNT);
}

// ----- main loop: MIDI, SQ protocol, DSP rebuilds, LEDs, bootloader -----------------------
namespace fw {
static bool usb_connected = false;
static uint32_t input_dropped = 0; // Note-Ons, bends and CCs a full queue dropped (main only)
static uint8_t channel = 0;        // 0 = omni, from the latest snapshot
static void SendUsb(const uint8_t* bytes, std::size_t size) {
    if(usb_connected)
        usb_midi.SendMessage(const_cast<uint8_t*>(bytes), size);
}
static int32_t values[kComponents][32];
static sq::Component components[kComponents] = {
    {"mendelejew-voice", sq::KindInstrument, MENDELEJEW_VOICE_VERSION, &sq::kMendelejewVoiceComponent, values[kVoice]},
    {"mendelejew", sq::KindProduct, MENDELEJEW_VERSION, &sq::kMendelejewComponent, values[kProduct]},
};

class Host : public sq::Host {
  public:
    bool PushParam(uint8_t component, uint16_t pid, int32_t value, uint16_t revision) override {
        Command c;
        c.kind = Command::Kind::Param;
        c.component = component;
        c.id = pid;
        c.value = value;
        c.revision = revision;
        c.counts_revision = true;
        return commands.Push(c);
    }
    // MENDELEJEW has no pattern, transport or CV output calibration (capabilities).
    bool PushPattern(const step_seq::Pattern&, uint16_t) override { return false; }
    bool PushStep(uint8_t, const step_seq::Step&, uint16_t) override { return false; }
    bool PushTransport(uint8_t) override { return false; }
    bool PushCal(uint8_t, const step_seq::OutputCal&) override { return false; }
    bool PushCvEnable(bool) override { return false; }
    void Send(const uint8_t* bytes, std::size_t size) override { SendUsb(bytes, size); }
};
static Host host;
static sq::Device device(host);
static Snapshot last;

// A command that must not be lost (a release, a panic) becomes All Notes Off if the queue
// is full; anything else is counted as dropped.
static void Push(const Command& c, bool release) {
    if(commands.Push(c))
        return;
    if(release)
        all_off_requests.fetch_add(1, std::memory_order_release); // never a hanging note
    else
        ++input_dropped;
}
static void PushNote(Source source, bool on, uint8_t note, uint8_t velocity) {
    Command c;
    c.kind = on ? Command::Kind::NoteOn : Command::Kind::NoteOff;
    c.component = source;
    c.note = note;
    c.velocity = velocity;
    Push(c, !on);
}
static void PushKind(Command::Kind kind, Source source = SourceUsb) {
    Command c;
    c.kind = kind;
    c.component = source;
    Push(c, true);
}

// Back-pressure: MIDI input stops at this many free queue entries and stays in libDaisy's
// event FIFO (256) until the audio callback has drained the queue. A burst after a
// main-loop stall is delayed by a few ms instead of dropped; the reserve keeps room for
// releases, panics and SQ parameter writes.
constexpr std::size_t kQueueReserve = 8;
static bool InputHasRoom() { return commands.Size() + kQueueReserve < commands.Capacity(); }

// Musical MIDI and the CC plan on the selected channel (0 = omni).
static void Route(const MidiEvent& e, Source source) {
    if(channel && e.channel + 1 != channel)
        return;
    switch(e.type) {
        case NoteOn:
            if(e.data[1])
                PushNote(source, true, e.data[0], e.data[1]);
            else
                PushNote(source, false, e.data[0], 0); // velocity 0 is a release
            break;
        case NoteOff: PushNote(source, false, e.data[0], 0); break;
        case PitchBend: {
            Command c;
            c.kind = Command::Kind::Bend;
            c.component = source;
            c.value = (int(e.data[0]) | (int(e.data[1]) << 7)) - 8192;
            Push(c, false);
            break;
        }
        case ControlChange: {
            if(e.data[0] == 120 || e.data[0] == 123) { // as ChannelMode below, other parsers
                PushKind(e.data[0] == 120 ? Command::Kind::Panic : Command::Kind::AllNotesOff);
                break;
            }
            const CcTarget t = ParamOfCc(e.data[0]);
            if(!t.desc)
                break;
            Command c;
            c.kind = Command::Kind::Param;
            c.component = t.component;
            c.id = t.desc->id;
            c.value = FromCc(*t.desc, e.data[1]);
            Push(c, false);
            break;
        }
        case ChannelMode: // libDaisy parses CC120..127 as channel mode messages
            if(e.cm_type == AllSoundOff)
                PushKind(Command::Kind::Panic);
            else if(e.cm_type == AllNotesOff)
                PushKind(Command::Kind::AllNotesOff);
            break;
        default: break;
    }
}

static void ServiceInput() {
    usb_midi.Listen();
    while(usb_midi.HasEvents() && InputHasRoom()) {
        MidiEvent e = usb_midi.PopEvent();
        if(e.type == SystemCommon && e.sc_type == SystemExclusive) {
            if(bootloader::IsRequest(e)) {
                boot_request.Set(bootloader::Request::kSysEx);
                continue;
            }
            uint8_t frame[sq::kMaxFrame + 16];
            const std::size_t n = sq::FromSysExBody(e.sysex_data, e.sysex_message_len, frame, sizeof(frame));
            if(n)
                device.Handle(frame, n, System::GetNow());
            continue;
        }
        if(e.type == SystemCommon || e.type == SystemRealTime)
            continue;
        Route(e, SourceUsb);
    }
    hw.midi.Listen();
    while(hw.midi.HasEvents() && InputHasRoom()) {
        MidiEvent e = hw.midi.PopEvent();
        if(e.type == SystemCommon || e.type == SystemRealTime)
            continue; // SysEx over DIN is not part of this version
        Route(e, SourceDin);
    }
}

static void ServiceSnapshot() {
    if(!snapshots.Update())
        return;
    const Snapshot& s = snapshots.Front();
    device.view.applied_revision = s.applied_revision;
    device.view.usb_connected = usb_connected;
    device.view.sw17 = uint8_t(Whole(Get(s.state, kProduct, id::PotPage)));
    device.view.sw18 = uint8_t(Whole(Get(s.state, kProduct, id::InputMode)));
    for(uint8_t k = 0; k < kComponents; ++k)
        for(uint8_t i = 0; i < Table(k).count; ++i) {
            values[k][i] = s.state.value[k][i];
            if(s.state.value[k][i] != last.state.value[k][i])
                device.ParamChanged(k, Table(k).params[i].id); // pot, key or CC: visible in the app
        }
    const uint8_t now_channel = uint8_t(Whole(Get(s.state, kProduct, id::MidiChannel)));
    if(now_channel != channel) {
        // Notes and the wheel of the old channel must not hang.
        PushKind(Command::Kind::SourceLost, SourceUsb);
        PushKind(Command::Kind::SourceLost, SourceDin);
    }
    channel = now_channel;
    last = s;
}

static void ServiceUsbState() {
    const bool connected = hUsbDeviceHS.dev_state == USBD_STATE_CONFIGURED;
    if(connected == usb_connected)
        return;
    usb_connected = connected;
    if(!connected)
        PushKind(Command::Kind::SourceLost, SourceUsb); // notes from a vanished host must not hang
}

#ifdef STEP_SEQ_HOST_TEST
static void StackPaint() {}
static uint32_t StackFreeBytes() { return 0; }
#else
extern "C" uint32_t _edtcmram_bss;
static uint32_t *stack_low = nullptr, *stack_high = nullptr;
static void StackPaint() {
    uint32_t sp;
    asm volatile("mov %0, sp" : "=r"(sp));
    stack_low = &_edtcmram_bss;
    stack_high = reinterpret_cast<uint32_t*>((sp - 512u) & ~3u);
    if(stack_high > stack_low)
        step_seq::StackProbe::Paint(stack_low, stack_high);
}
static uint32_t StackFreeBytes() {
    return stack_high > stack_low ? step_seq::StackProbe::FreeBytes(stack_low, stack_high) : 0;
}
#endif

static void ServiceStats() {
    device.counters[sq::CntNoteOnDropped] = input_dropped;
    device.counters[sq::CntMidiQueueOverflow] = input_dropped + all_off_requests.load(std::memory_order_relaxed);
    device.counters[sq::CntCallbackOverruns] = meter.Overruns();
    device.counters[sq::CntCallbackPeak] = meter.Peak();
    device.counters[sq::CntQueueHighWater] = commands.HighWater();
    static uint32_t last_scan = 0;
    if(System::GetNow() - last_scan >= 500) {
        last_scan = System::GetNow();
        device.counters[sq::CntStackFree] = StackFreeBytes();
    }
}

static void ServiceLeds(uint32_t now) {
    static uint32_t last_led = 0, shown = ~0u;
    if(now - last_led < kLedPeriodMs)
        return;
    last_led = now;
    const uint32_t leds = led_state.load(std::memory_order_relaxed);
    if(leds == shown)
        return;
    static constexpr float kLevels[4] = {0.f, 0.08f, 0.3f, 0.8f};
    for(int i = 0; i < 16; ++i)
        hw.SetLed(i, kLevels[(leds >> (2 * i)) & 3]);
    hw.UpdateLeds(); // I2C LED driver stays out of the audio interrupt
    shown = leds;
}

static void ServiceBootloader() {
    if(!boot_request.Pending())
        return;
    // Silence first: a panic, then the reset.
    const uint32_t before = panic_ack.load(std::memory_order_acquire);
    PushKind(Command::Kind::Panic);
    const uint32_t start = System::GetNow();
    while(panic_ack.load(std::memory_order_acquire) == before && System::GetNow() - start < 50)
        System::Delay(1);
    System::Delay(kPanicSettleMs);
    bootloader::Service(boot_request, hw, [](uint8_t* bytes, size_t size) { SendUsb(bytes, size); });
}

static uint32_t ReadUid(int word) {
    return word == 0 ? HAL_GetUIDw0() : (word == 1 ? HAL_GetUIDw1() : HAL_GetUIDw2());
}
} // namespace fw

// False if the firmware cannot run: the sample tables do not expand to what was packed,
// or the voice refuses the rate. Nothing sounds then; the bootloader chord is not served
// either, so the image has to be replaced through the bootloader's own entry (BOOT/RESET).
static bool Initialize() {
    hw.Init();
    hw.seed.SetAudioSampleRate(SaiHandle::Config::SampleRate::SAI_48KHZ);
    hw.seed.SetAudioBlockSize(fw::kBlockSize);
    for(auto& p : hw.pot)
        p.SetSampleRate(hw.seed.AudioCallbackRate());
    for(auto& c : hw.cv)
        c.SetSampleRate(hw.seed.AudioCallbackRate());
    // CV OUT 1/2 are reserved: one write at startup, none afterwards (a panic leaves them).
    hw.SetDacOut(DacHandle::Channel::BOTH, fw::kStartupDacCode);
    Random::Init();
    for(int i = 0; i < 3; ++i)
        fw::device.uid[i] = fw::ReadUid(i);
    fw::device.boot_id = Random::GetValue() ^ fw::device.uid[0];
    fw::device.product = "mendelejew";
    fw::device.version = MENDELEJEW_VERSION;
    fw::device.protocol_minor = 1; // SQ 1.1: KindProduct
    fw::device.capabilities = sq::CapVoice | sq::CapDin | sq::CapMonitor;
    fw::device.components = fw::components;
    fw::device.component_count = fw::kComponents;
#if MENDELEJEW_PACKED_SAMPLES
    if(!mendelejew::rom::Expand())
        return false;
#endif
    if(!product.Prepare(48000.f, voice_memory))
        return false;
    fw::last.state = state;
    for(uint8_t k = 0; k < fw::kComponents; ++k)
        for(uint8_t i = 0; i < fw::Table(k).count; ++i)
            fw::values[k][i] = state.value[k][i];
    meter.Init((SystemCoreClock / 48000u) * uint32_t(fw::kBlockSize));
    CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
    DWT->CYCCNT = 0;
    DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk;
    MidiUsbHandler::Config usb_config;
    usb_config.transport_config.periph = MidiUsbTransport::Config::EXTERNAL;
    usb_midi.Init(usb_config);
    usb_midi.StartReceive();
    hw.midi.StartReceive();
    fw::StackPaint();
    return true;
}

// One pass of the main loop.
static void ServiceMain() {
    const uint32_t now = System::GetNow();
    product.Service(); // a DSP rebuild the audio callback asked for
    fw::ServiceUsbState();
    fw::ServiceInput();
    fw::ServiceSnapshot();
    fw::ServiceStats();
    fw::device.Service(now);
    fw::ServiceLeds(now);
    fw::ServiceBootloader();
}

int main() {
    asm volatile("" : : "r"(mendelejew_firmware_version)); // Keep the version in the BIN.
    if(!Initialize()) {
        // D16 alone, blinking: the image cannot run (see Initialize()).
        for(uint32_t i = 0;; ++i) {
            hw.SetLed(15, (i & 1u) ? 0.8f : 0.f);
            hw.UpdateLeds();
            System::Delay(250);
        }
    }
    hw.seed.StartAudio(AudioCallback);
    while(true)
        ServiceMain();
}
