#pragma once
// The control-change side of the KEKULÉ simulator: the firmware's own MIDI mapping and
// parameter targets, without the synthesis.
#if defined(__GNUC__)
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wfloat-equal" // firmware headers, built with other warnings
#endif
#include "../../../../instruments/kekule/src/midi_control.h"
#if defined(__GNUC__)
#pragma GCC diagnostic pop
#endif

namespace editor {
struct KekuleSim {
    physical_modeling::ParameterManager parameters;
    void NoteOn(uint8_t, uint8_t) {}
    void Midi(uint8_t status, uint8_t data0, uint8_t data1) {
        physical_modeling::HandleMidi(*this, {status, data0, data1});
    }
};
} // namespace editor
