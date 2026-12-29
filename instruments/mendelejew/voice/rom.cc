// SPDX-License-Identifier: MIT
// See mendelejew/rom.h. Only part of builds with MENDELEJEW_PACKED_SAMPLES, in which
// pinned/core/elements/dsp/exciter.cc is compiled with
//   -Dsmp_sample_data=smp_sample_data_ram -Dsmp_noise_sample=smp_noise_sample_ram
// so that it reads the tables defined here instead of the pinned constants.
#include "mendelejew/rom.h"

// SMP_*_SIZE; included without the two macros above, so the names are the pinned ones.
#include "elements/resources.h"

#if defined(__arm__)
#define MENDELEJEW_SAMPLE_RAM __attribute__((section(".sdram_bss")))
#else
#define MENDELEJEW_SAMPLE_RAM
#endif

namespace mendelejew::rom {

// The DSP declares these `extern const int16_t[]` in namespace elements; the symbol names
// are spelled out because a const array cannot be defined without its values. Written
// once by Expand(), read-only afterwards.
MENDELEJEW_SAMPLE_RAM std::int16_t g_sample_data[SMP_SAMPLE_DATA_SIZE] __asm__("_ZN8elements19smp_sample_data_ramE");
MENDELEJEW_SAMPLE_RAM std::int16_t g_noise_sample[SMP_NOISE_SAMPLE_SIZE] __asm__("_ZN8elements20smp_noise_sample_ramE");

namespace {
bool g_expanded = false;
}

bool Expand() {
    g_expanded = kSampleData.count == SMP_SAMPLE_DATA_SIZE && kNoiseSample.count == SMP_NOISE_SAMPLE_SIZE
                 && Unpack(kSampleData, g_sample_data) && Unpack(kNoiseSample, g_noise_sample);
    return g_expanded;
}

bool Expanded() {
    return g_expanded;
}

} // namespace mendelejew::rom
