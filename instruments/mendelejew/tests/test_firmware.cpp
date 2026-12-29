// SPDX-License-Identifier: MIT
// The production MENDELEJEW firmware (src/main.cpp) on host fakes: SQ 1.1 identity and
// components, read-first parameter state, SET_PARAM with clamping and read-only refusal,
// the MIDI contract over USB and DIN (channel and omni, velocity 0, the wheel, the six
// CCs, CC 123 and CC 120), keys per source, kit pots with pickup, SW17/SW18, CV and
// gates, USB loss, queue overflow without hanging notes, a DSP fault served by the main
// loop, the bootloader request after a panic, the idle CV outputs, and no allocation in
// the audio callback.
#define main FirmwareMain
#include "../src/main.cpp"
#undef main
extern "C" {
USBD_HandleTypeDef hUsbDeviceHS;
}
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <new>
#include <string>
#include <vector>

static bool in_audio = false;
static unsigned allocations = 0;
[[gnu::noinline]] void* operator new(std::size_t n) {
    if(in_audio)
        ++allocations;
    if(void* p = std::malloc(n ? n : 1))
        return p;
    throw std::bad_alloc();
}
[[gnu::noinline]] void operator delete(void* p) noexcept { std::free(p); }
[[gnu::noinline]] void operator delete(void* p, std::size_t) noexcept { std::free(p); }

static int failures = 0;
#define CHECK(cond)                                                                                \
    do {                                                                                           \
        if(!(cond)) {                                                                              \
            std::printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);                            \
            ++failures;                                                                            \
        }                                                                                          \
    } while(0)

static float out_l[48], out_r[48];
static double energy = 0;
static bool bounded = true;

static void Tick(unsigned count = 1, bool serve = true) {
    for(unsigned b = 0; b < count; ++b) {
        const float* in[2] = {out_l, out_r};
        float* out[2] = {out_l, out_r};
        in_audio = true;
        AudioCallback(in, out, 48);
        in_audio = false;
        for(unsigned i = 0; i < 48; ++i) {
            energy += double(out_l[i]) * out_l[i] + double(out_r[i]) * out_r[i];
            bounded = bounded && std::isfinite(out_l[i]) && std::isfinite(out_r[i]) && std::fabs(out_l[i]) <= 1.f
                      && std::fabs(out_r[i]) <= 1.f;
        }
        ++daisy::System::now;
        if(serve)
            ServiceMain();
    }
}
static double Energy(unsigned blocks) {
    energy = 0;
    Tick(blocks);
    return energy;
}

static daisy::MidiEvent SysEx(const uint8_t* frame, std::size_t n) {
    daisy::MidiEvent e;
    e.type = daisy::SystemCommon;
    e.sc_type = daisy::SystemExclusive;
    e.sysex_message_len = uint8_t(n - 2);
    for(std::size_t i = 1; i + 1 < n; ++i)
        e.sysex_data[i - 1] = frame[i];
    return e;
}
static std::vector<uint8_t> SqFrame(uint8_t type, uint8_t rid, const std::vector<uint8_t>& payload) {
    uint8_t buffer[sq::kMaxFrame];
    sq::Writer w(buffer, sizeof(buffer));
    w.Begin(type, rid);
    for(uint8_t b : payload)
        w.U7(b);
    return std::vector<uint8_t>(buffer, buffer + w.End());
}
static void Send(const std::vector<uint8_t>& frame) { usb_midi.incoming.push_back(SysEx(frame.data(), frame.size())); }
static std::vector<uint8_t> SetParamPayload(uint8_t component, uint16_t pid, int32_t value) {
    std::vector<uint8_t> p = {component, uint8_t(pid & 0x7F), uint8_t(pid >> 7)};
    for(int i = 0; i < 5; ++i)
        p.push_back(uint8_t((uint32_t(value) >> (7 * i)) & 0x7F));
    return p;
}
// The SQ reply with this type and request ID (or the last SQ frame of that type).
static std::vector<uint8_t> SqReply(uint8_t type, int rid = -1) {
    for(auto it = usb_midi.sent.rbegin(); it != usb_midi.sent.rend(); ++it)
        if(it->size() > 8 && (*it)[0] == 0xF0 && (*it)[2] == 0x53 && (*it)[5] == type && (rid < 0 || (*it)[6] == rid))
            return *it;
    return {};
}
static int CountSq(uint8_t type) {
    int n = 0;
    for(auto& m : usb_midi.sent)
        n += m.size() > 8 && m[0] == 0xF0 && m[2] == 0x53 && m[5] == type;
    return n;
}
static bool Contains(const std::vector<uint8_t>& bytes, const std::string& text) {
    return std::search(bytes.begin(), bytes.end(), text.begin(), text.end()) != bytes.end();
}
static int32_t ReadI32(const std::vector<uint8_t>& m, std::size_t at) {
    uint32_t v = 0;
    for(int i = 0; i < 5; ++i)
        v |= uint32_t(m[at + std::size_t(i)] & 0x7F) << (7 * i);
    return int32_t(v);
}
static daisy::MidiEvent Note(bool on, uint8_t note, uint8_t channel, uint8_t velocity = 100) {
    daisy::MidiEvent e;
    e.type = on ? daisy::NoteOn : daisy::NoteOff;
    e.channel = channel - 1;
    e.data[0] = note;
    e.data[1] = velocity;
    return e;
}
static daisy::MidiEvent Cc(uint8_t cc, uint8_t value, uint8_t channel) {
    daisy::MidiEvent e;
    e.type = daisy::ControlChange;
    e.channel = channel - 1;
    e.data[0] = cc;
    e.data[1] = value;
    return e;
}
static daisy::MidiEvent Wheel(int value, uint8_t channel) { // -8192..8191
    daisy::MidiEvent e;
    e.type = daisy::PitchBend;
    e.channel = channel - 1;
    e.data[0] = uint8_t((value + 8192) & 0x7F);
    e.data[1] = uint8_t(((value + 8192) >> 7) & 0x7F);
    return e;
}
static const mendelejew::Instrument& Voice() { return product.Voice(); }
static int32_t Param(uint8_t component, uint16_t pid) { return fw::Get(state, component, pid); }
static uint32_t Led(int index) { return (led_state.load() >> (2 * index)) & 3u; }

int main() {
    using namespace fw;
    for(auto& p : hw.pot)
        p.value = 0.9f;
    hw.tog_sw18.position = daisy::Switch3::POS_UP; // MIDI + kit
    CHECK(Initialize());
    hUsbDeviceHS.dev_state = USBD_STATE_CONFIGURED;
    CHECK(Energy(50) == 0.0);                          // silent without notes
    CHECK(CountSq(sq::Identify | sq::kResponse) == 0); // the device never talks first
    // CV OUT 1/2: one write at startup, code 0, both channels.
    CHECK(hw.dac_init.size() == 1 && hw.dac_init[0].second == 0
          && hw.dac_init[0].first == int(daisy::DacHandle::Channel::BOTH));
    CHECK(usb_midi.periph == daisy::MidiUsbTransport::Config::EXTERNAL && usb_midi.receiving && hw.midi.receiving);

    // ----- SQ 1.1 identity: product, version, capabilities, two components -----
    Send(SqFrame(sq::Identify, 1, {}));
    Tick();
    std::vector<uint8_t> r = SqReply(sq::Identify | sq::kResponse, 1);
    CHECK(!r.empty() && r[8] == 1 && r[9] == 1); // protocol 1.1
    CHECK(Contains(r, "mendelejew") && Contains(r, MENDELEJEW_VERSION));
    const std::size_t caps_at = r.size() - 6; // u14 capabilities, u7 count, crc_hi, crc_lo, F7
    const uint16_t caps = uint16_t(r[caps_at] | (r[caps_at + 1] << 7));
    CHECK((caps & sq::CapVoice) && (caps & sq::CapDin) && (caps & sq::CapMonitor));
    CHECK(!(caps & sq::CapPattern) && !(caps & sq::CapCalibration) && !(caps & sq::CapModMatrix) && !(caps & sq::CapCv));
    CHECK(r[r.size() - 4] == kComponents);
    const char* names[] = {"mendelejew-voice", "mendelejew"};
    const char* versions[] = {MENDELEJEW_VOICE_VERSION, MENDELEJEW_VERSION};
    const uint8_t kinds[] = {sq::KindInstrument, sq::KindProduct};
    for(uint8_t k = 0; k < kComponents; ++k) {
        Send(SqFrame(sq::GetComponent, uint8_t(10 + k), {k}));
        Tick();
        r = SqReply(sq::GetComponent | sq::kResponse, 10 + k);
        CHECK(Contains(r, names[k]) && Contains(r, versions[k]));
        const std::size_t name_len = r[10];
        CHECK(r[11 + name_len] == kinds[k]);
    }
    Send(SqFrame(sq::GetParamDesc, 20, {0, 13}));
    Tick();
    CHECK(Contains(SqReply(sq::GetParamDesc | sq::kResponse, 20), "damping"));
    // Read first: GET_PARAMS reports the defaults of the contract.
    Send(SqFrame(sq::GetParams, 21, {0, 0}));
    Tick();
    r = SqReply(sq::GetParams | sq::kResponse, 21);
    CHECK(!r.empty() && r[10] == 19);
    CHECK(ReadI32(r, 14) == 100000); // contour 100 %

    // ----- SET_PARAM: ACK with the clamped value; read-only and unknown are refused -----
    Send(SqFrame(sq::SetParam, 30, SetParamPayload(kVoice, id::Geometry, 65000)));
    Tick(2);
    r = SqReply(sq::SetParam | sq::kResponse, 30);
    CHECK(!r.empty() && r[8] == 0 && ReadI32(r, 11) == 65000);
    CHECK(Param(kVoice, id::Geometry) == 65000 && Voice().ControlTarget(mendelejew::Control::Geometry) == 0.65f);
    Send(SqFrame(sq::SetParam, 31, SetParamPayload(kVoice, id::Volume, 250000)));
    Tick(2);
    CHECK(ReadI32(SqReply(sq::SetParam | sq::kResponse, 31), 11) == 100000);
    Send(SqFrame(sq::SetParam, 32, SetParamPayload(kVoice, 99, 0)));
    Tick();
    r = SqReply(sq::kNak, 32);
    CHECK(!r.empty() && r[9] == sq::ErrBadArgument);
    Send(SqFrame(sq::SetParam, 33, SetParamPayload(kProduct, id::InputMode, 2000)));
    Tick(2);
    CHECK(!SqReply(sq::kNak, 33).empty() && Param(kProduct, id::InputMode) == 0);
    // Damping from the app has the plug-in's sense; the voice gets the mirror image.
    Send(SqFrame(sq::SetParam, 34, SetParamPayload(kVoice, id::Damping, 90000)));
    Tick(2);
    CHECK(std::fabs(Voice().ControlTarget(mendelejew::Control::Damping) - 0.1f) < 1e-6f);
    Send(SqFrame(sq::SetParam, 35, SetParamPayload(kVoice, id::Damping, 75000)));
    Send(SqFrame(sq::SetParam, 36, SetParamPayload(kVoice, id::Geometry, 20000)));
    Tick(3);

    // ----- MIDI over USB and DIN, omni -----
    usb_midi.incoming.push_back(Note(true, 60, 1));
    CHECK(Energy(100) > 1e-4 && Voice().Gate() && Voice().SoundingNote() == 60);
    hw.midi.incoming.push_back(Note(true, 60, 5, 64)); // the same note from DIN, another channel
    Tick(2);
    CHECK(Voice().HeldCount() == 2 && Voice().SoundingKey() == int(KeyOf(SourceDin, 60)));
    CHECK(std::fabs(Voice().Strength() - float(elements_synth::StrengthFor(64, 0.5))) < 1e-6f);
    usb_midi.incoming.push_back(Note(false, 60, 1));
    Tick(2);
    CHECK(Voice().Gate() && Voice().HeldCount() == 1); // DIN still holds its key
    hw.midi.incoming.push_back(Note(true, 60, 5, 0)); // velocity 0 is the release
    Tick(2);
    CHECK(!Voice().Gate() && Voice().HeldCount() == 0);
    // The wheel: +-2 semitones.
    usb_midi.incoming.push_back(Wheel(8191, 1));
    usb_midi.incoming.push_back(Note(true, 64, 1));
    Tick(40);
    CHECK(Voice().Gate() && Voice().SoundingNote() == 64);
    usb_midi.incoming.push_back(Wheel(0, 1));
    // The six controllers of the plug-in.
    const struct {
        uint8_t cc;
        uint16_t pid;
    } plan[] = {{21, id::Geometry}, {22, id::Brightness}, {23, id::Damping}, {24, id::Position}, {33, id::Volume},
                {91, id::Space}};
    for(const auto& p : plan) {
        usb_midi.incoming.push_back(Cc(p.cc, 127, 1));
        Tick(2);
        CHECK(Param(kVoice, p.pid) == 100000);
        hw.midi.incoming.push_back(Cc(p.cc, 0, 9));
        Tick(2);
        CHECK(Param(kVoice, p.pid) == 0);
    }
    CHECK(Voice().ControlTarget(mendelejew::Control::Damping) == 1.f); // CC 23 at 0: rings longest
    usb_midi.incoming.push_back(Cc(1, 127, 1)); // not in the plan: ignored
    const fw::State before_cc = state;
    Tick(2);
    CHECK(std::memcmp(&before_cc.value[kVoice], &state.value[kVoice], sizeof(before_cc.value[kVoice])) == 0);
    for(const auto& p : plan) // back to the defaults
        Send(SqFrame(sq::SetParam, uint8_t(40 + p.cc % 20), SetParamPayload(kVoice, p.pid,
                                                                             Table(kVoice).params[p.pid - 1].def)));
    Tick(4);
    CHECK(Param(kVoice, id::Damping) == 75000 && Param(kVoice, id::Volume) == 100000);
    // CC 123: keys up, the sound rings out. CC 120: silence.
    usb_midi.incoming.push_back(Note(true, 67, 1));
    Tick(20);
    CHECK(Voice().Gate());
    usb_midi.incoming.push_back(Cc(123, 0, 1));
    Tick(2);
    CHECK(!Voice().Gate() && Voice().HeldCount() == 0);
    CHECK(Energy(20) > 0.0); // still ringing
    usb_midi.incoming.push_back(Note(true, 67, 1));
    Tick(20);
    daisy::MidiEvent sound_off;
    sound_off.type = daisy::ChannelMode;
    sound_off.cm_type = daisy::AllSoundOff;
    usb_midi.incoming.push_back(sound_off);
    Tick(3);
    CHECK(Voice().HeldCount() == 0 && Energy(50) == 0.0);
    CHECK(product.Stats().silences == 1 && product.Recoveries() == 0);

    // ----- MIDI channel: only that channel plays; changing it releases the old notes -----
    usb_midi.incoming.push_back(Note(true, 60, 2));
    Tick(3);
    CHECK(Voice().Gate());
    Send(SqFrame(sq::SetParam, 60, SetParamPayload(kProduct, id::MidiChannel, 3000)));
    Tick(4);
    CHECK(!Voice().Gate() && Voice().HeldCount() == 0);
    usb_midi.incoming.push_back(Note(true, 62, 2));
    hw.midi.incoming.push_back(Cc(21, 127, 2));
    Tick(3);
    CHECK(!Voice().Gate() && Param(kVoice, id::Geometry) == 20000);
    hw.midi.incoming.push_back(Note(true, 62, 3));
    Tick(3);
    CHECK(Voice().Gate() && Voice().SoundingNote() == 62);
    hw.midi.incoming.push_back(Note(false, 62, 3));
    Send(SqFrame(sq::SetParam, 61, SetParamPayload(kProduct, id::MidiChannel, 0)));
    Tick(4);
    CHECK(!Voice().Gate());

    // ----- kit: keys, octaves, pots with pickup, SW17, Freeze, LEDs -----
    hw.pressed[0] = true;
    Tick(30); // debounce
    CHECK(Voice().Gate() && Voice().SoundingNote() == 60 && Led(0) == 3);
    hw.pressed[10] = true; // S11: octave up
    Tick(30);
    hw.pressed[10] = false;
    hw.pressed[7] = true; // S8 an octave up: C6
    Tick(30);
    CHECK(Voice().SoundingNote() == 84 && Voice().HeldCount() == 2 && Param(kProduct, id::Octave) == 1000 && Led(10) == 1);
    hw.pressed[7] = false;
    Tick(30);
    CHECK(Voice().Gate() && Voice().SoundingNote() == 60); // S1 still holds its C4
    hw.pressed[0] = false;
    hw.pressed[9] = true; // S10: back down
    Tick(30);
    hw.pressed[9] = false;
    Tick(30);
    CHECK(!Voice().Gate() && Param(kProduct, id::Octave) == 0);
    // Pots: 0.9 at power-up, off every parameter. VR5 (Brightness, 50 %) comes down to it.
    CHECK(Param(kVoice, id::Brightness) == 50000);
    for(float pot = 0.9f; pot >= 0.3f; pot -= 0.02f) {
        hw.pot[4].value = pot;
        Tick(2);
    }
    CHECK(std::abs(Param(kVoice, id::Brightness) - 30000) < 2500);
    // The app moves Brightness: the pot does not write back, the monitor reports the change.
    Send(SqFrame(sq::Monitor, 70, {1}));
    Tick(2);
    Send(SqFrame(sq::SetParam, 71, SetParamPayload(kVoice, id::Brightness, 80000)));
    Tick(50);
    CHECK(Param(kVoice, id::Brightness) == 80000);
    // A pot the hand moves is reported too: VR8 picks Volume up at the top and turns it down.
    hw.pot[7].value = 1.f;
    Tick(3);
    hw.pot[7].value = 0.5f;
    Tick(400); // one monitor frame per 20 ms; the changes from before come first
    CHECK(Param(kVoice, id::Volume) == 50000);
    bool reported = false;
    for(auto& m : usb_midi.sent)
        if(m.size() > 12 && m[2] == 0x53 && m[5] == sq::kMonitorEvent && m[8] == sq::EvParam && m[9] == kVoice
           && m[10] == id::Volume)
            reported = reported || ReadI32(m, 12) == 50000;
    CHECK(reported);
    hw.pot[7].value = 1.f;
    Tick(30);
    CHECK(Param(kVoice, id::Volume) == 100000);
    // SW17 (map B): Edit page, D9; VR5 is Blow timbre there and has to be picked up.
    hw.tog_sw17.pressed = true;
    Tick(3);
    CHECK(Param(kProduct, id::PotPage) == 1000 && Led(8) == 3);
    hw.pot[4].value = 0.35f;
    Tick(3);
    CHECK(Param(kVoice, id::BlowTimbre) == 50000 && Param(kVoice, id::Brightness) == 80000);
    hw.pot[4].value = 0.6f; // across 50 %
    Tick(3);
    hw.pot[4].value = 0.7f;
    Tick(3);
    CHECK(std::abs(Param(kVoice, id::BlowTimbre) - 70000) < 1000 && Param(kVoice, id::Brightness) == 80000);
    hw.tog_sw17.pressed = false;
    Tick(3);
    CHECK(Param(kProduct, id::PotPage) == 0 && Led(8) == 0);
    // Map A from the app: SW17 is ignored.
    Send(SqFrame(sq::SetParam, 72, SetParamPayload(kProduct, id::PanelMap, 0)));
    hw.tog_sw17.pressed = true;
    Tick(4);
    CHECK(Param(kProduct, id::PotPage) == 0);
    hw.tog_sw17.pressed = false;
    Send(SqFrame(sq::SetParam, 73, SetParamPayload(kProduct, id::PanelMap, 1000)));
    Tick(4);
    // S12: Freeze, shown on D12.
    hw.pressed[11] = true;
    Tick(30);
    hw.pressed[11] = false;
    Tick(30);
    CHECK(Param(kVoice, id::Freeze) == 1000 && Led(11) == 3 && Voice().Space() > 0.5f);
    hw.pressed[11] = true;
    Tick(30);
    hw.pressed[11] = false;
    Tick(30);
    CHECK(Param(kVoice, id::Freeze) == 0 && Led(11) == 0);

    // ----- SW18, CV and gates -----
    CHECK(Led(12) == 2 && Led(13) == 0 && Led(14) == 0);
    hw.gate_in[0].high = true;
    hw.cv[0].value = 0.4f; // 2 V: C6
    hw.gate_in[1].high = true;
    hw.cv[1].value = 1.f;
    Tick(5);
    CHECK(!Voice().Gate() && Led(11) == 0); // MIDI + kit: jacks do nothing
    CHECK(Voice().ControlTarget(mendelejew::Control::Brightness) == 0.8f);
    hw.tog_sw18.position = daisy::Switch3::POS_CENTER; // MIDI + CV + kit
    Tick(5);
    CHECK(Param(kProduct, id::InputMode) == 1000 && Led(13) == 2 && Led(12) == 0);
    CHECK(!Voice().Gate());        // the gate was high already: armed by its next edge
    CHECK(Led(11) == 3);           // GATE IN 2 holds Freeze, D12 shows it
    CHECK(Param(kVoice, id::Freeze) == 0); // and the register is not written
    CHECK(Voice().ControlTarget(mendelejew::Control::Brightness) == 1.f); // 80 % + 50 % of full scale, limited
    CHECK(Param(kVoice, id::Brightness) == 80000);
    hw.gate_in[1].high = false;
    hw.cv[1].value = 0.f;
    hw.gate_in[0].high = false;
    Tick(2);
    CHECK(Led(11) == 0 && Voice().ControlTarget(mendelejew::Control::Brightness) == 0.8f);
    hw.gate_in[0].high = true;
    Tick(2);
    CHECK(Voice().Gate() && Voice().SoundingNote() == 84 && std::fabs(Voice().Pitch() - 84.f) < 1e-3f);
    hw.cv[0].value = 0.2f; // slides to 1 V: C5, no new note
    Tick(2);
    CHECK(Voice().SoundingNote() == 84 && std::fabs(Voice().Pitch() - 72.f) < 1e-3f);
    usb_midi.incoming.push_back(Note(true, 50, 1)); // MIDI on top: last onset wins, untouched by the CV
    Tick(2);
    CHECK(Voice().SoundingNote() == 50 && std::fabs(Voice().Pitch() - 50.f) < 1e-6f);
    hw.tog_sw18.position = daisy::Switch3::POS_DOWN; // CV + kit: the MIDI key goes, the CV key is back
    Tick(2);
    CHECK(Param(kProduct, id::InputMode) == 2000 && Led(14) == 2);
    CHECK(Voice().Gate() && Voice().HeldCount() == 1 && std::fabs(Voice().Pitch() - 72.f) < 1e-3f);
    usb_midi.incoming.push_back(Note(true, 40, 1)); // no MIDI notes here ...
    usb_midi.incoming.push_back(Cc(24, 127, 1));    // ... but MIDI still moves parameters
    Tick(3);
    CHECK(Voice().HeldCount() == 1 && Param(kVoice, id::Position) == 100000);
    usb_midi.incoming.push_back(Cc(24, 38, 1));
    hw.pressed[2] = true; // the kit always plays
    Tick(30);
    CHECK(Voice().SoundingNote() == 64 && Voice().HeldCount() == 2);
    hw.pressed[2] = false;
    hw.gate_in[0].high = false;
    Tick(30);
    CHECK(!Voice().Gate());
    hw.tog_sw18.position = daisy::Switch3::POS_UP;
    hw.cv[0].value = 0.f;
    Tick(3);

    // ----- USB unplugged: its keys go up, DIN's stay -----
    usb_midi.incoming.push_back(Note(true, 60, 1));
    hw.midi.incoming.push_back(Note(true, 48, 1));
    Tick(3);
    CHECK(Voice().HeldCount() == 2);
    hUsbDeviceHS.dev_state = USBD_STATE_ADDRESSED;
    Tick(3);
    CHECK(Voice().HeldCount() == 1 && Voice().Gate() && Voice().SoundingNote() == 48);
    hw.midi.incoming.push_back(Note(false, 48, 1));
    hUsbDeviceHS.dev_state = USBD_STATE_CONFIGURED;
    Tick(3);
    CHECK(!Voice().Gate());

    // ----- queue overflow: a release that finds no room becomes All Notes Off -----
    const uint32_t overflow_before = device.counters[sq::CntMidiQueueOverflow];
    hw.midi.incoming.push_back(Note(true, 55, 1));
    Tick(3);
    CHECK(Voice().Gate());
    for(int i = 0; i < 200; ++i) { // the main loop runs without the audio callback
        usb_midi.incoming.push_back(Cc(21, uint8_t(i & 127), 1));
        ServiceMain();
    }
    CHECK(commands.Size() + kQueueReserve >= commands.Capacity()); // input waits for room
    fw::Command filler;
    while(commands.Push(filler)) {
    }
    fw::PushNote(SourceDin, false, 55, 0); // no room at all
    Tick(8);
    CHECK(!Voice().Gate() && Voice().HeldCount() == 0);
    CHECK(device.counters[sq::CntMidiQueueOverflow] > overflow_before);
    CHECK(device.counters[sq::CntQueueHighWater] >= 60);
    Tick(300); // the waiting CCs drain
    CHECK(usb_midi.incoming.empty());
    Send(SqFrame(sq::SetParam, 80, SetParamPayload(kVoice, id::Geometry, 20000)));
    Tick(3);

    // ----- a DSP fault: silence, the main loop rebuilds, the voice plays again -----
    usb_midi.incoming.push_back(Note(true, 60, 1));
    Tick(20);
    product.Voice().InjectFaultForTest();
    Tick(1, false);
    CHECK(product.Muted());
    Tick(1, false);
    CHECK(Led(15) == 3); // D16 shows it
    energy = 0;
    Tick(10, false);
    CHECK(energy == 0.0 && product.Muted());
    Tick(3);
    CHECK(!product.Muted() && Led(15) == 0 && product.Recoveries() == 1);
    CHECK(Param(kProduct, id::DspRecoveries) == 1000);
    usb_midi.incoming.push_back(Note(false, 60, 1));
    usb_midi.incoming.push_back(Note(true, 62, 1));
    CHECK(Energy(60) > 1e-4);
    usb_midi.incoming.push_back(Note(false, 62, 1));
    Tick(3);

    // ----- S16: panic on release; diagnostics counters; no allocation in audio -----
    usb_midi.incoming.push_back(Note(true, 45, 1));
    Tick(50);
    hw.pressed[15] = true;
    Tick(30);
    CHECK(Voice().Gate());
    hw.pressed[15] = false;
    Tick(30);
    CHECK(!Voice().Gate() && Voice().HeldCount() == 0 && Energy(30) == 0.0);
    CHECK(product.Stats().silences == 2);
    fakeDwt.CYCCNT.step = 1000;
    Tick(3);
    CHECK(device.counters[sq::CntCallbackPeak] > 0 && device.counters[sq::CntCallbackOverruns] == 0);
    CHECK(allocations == 0);
    CHECK(bounded);
    CHECK(hw.dac_init.size() == 1); // the CV outputs were never written again
    CHECK(hw.ledUpdates > 0);

    // ----- bootloader: SysEx request, and the S9+S16 chord; silence first -----
    usb_midi.incoming.push_back(Note(true, 60, 1));
    Tick(20);
    const unsigned resets = daisy::System::bootloader_resets;
    const uint32_t silences = product.Stats().silences;
    usb_midi.incoming.push_back(SysEx(bootloader::kRequest, sizeof(bootloader::kRequest)));
    // The main loop waits for the audio callback's panic; here both run in one thread.
    ServiceMain();
    CHECK(daisy::System::bootloader_resets == resets + 1);
    bool acked = false;
    for(auto& m : usb_midi.sent)
        acked = acked || (m.size() == sizeof(bootloader::kAck) && std::equal(m.begin(), m.end(), bootloader::kAck));
    CHECK(acked);
    Tick(5);
    CHECK(!Voice().Gate() && product.Stats().silences == silences + 1);
    hw.pressed[8] = hw.pressed[15] = true;
    Tick(4000);
    CHECK(daisy::System::bootloader_resets == resets + 1); // not yet
    Tick(1200);
    CHECK(daisy::System::bootloader_resets == resets + 2);
    hw.pressed[8] = hw.pressed[15] = false;
    Tick(40);

    if(failures) {
        std::printf("FAIL test_firmware: %d\n", failures);
        return 1;
    }
    std::printf("PASS test_firmware\n");
    return 0;
}
