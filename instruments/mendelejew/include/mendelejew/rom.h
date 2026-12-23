// SPDX-License-Identifier: MIT
// The sampled strikes and noise of the pinned resources.cc, stored losslessly packed in
// the firmware image and expanded into RAM before audio starts. The pinned tables alone
// (338 KB) leave no room for the firmware in a 480 KB BOOT_SRAM image; packed they take
// about 240 KB. The expanded tables are the pinned ones bit for bit: Expand() checks their
// hash, and the host tests render the reference scores through this path.
//
// Format (tools/pack_resources.py writes it): blocks of kBlock samples. One header byte
// per block, predictor order (0..4, FLAC's fixed predictors) in the high nibble and the
// Rice parameter k (0..15) in the low one; then per sample the zigzag residual as a unary
// quotient (ones, then a zero) and k remainder bits, most significant bit first. The
// predictor's history runs on across blocks; a block starts on a byte boundary.
#pragma once

#include <cstddef>
#include <cstdint>

namespace mendelejew::rom {

constexpr std::size_t kBlock = 128;

struct PackedTable {
    const std::uint8_t* data;
    std::size_t size;       // bytes
    std::size_t count;      // samples
    std::uint64_t fnv1a;    // of the expanded samples, as little-endian bytes
};

inline std::uint64_t Fnv1a(const std::int16_t* samples, std::size_t count) {
    std::uint64_t h = 14695981039346656037ull;
    for(std::size_t i = 0; i < count; ++i) {
        const std::uint16_t v = static_cast<std::uint16_t>(samples[i]);
        h = (h ^ (v & 0xffu)) * 1099511628211ull;
        h = (h ^ (v >> 8)) * 1099511628211ull;
    }
    return h;
}

// Expands `table` into `out` (table.count samples). False for a stream that ends early,
// holds an invalid header or leaves the 16-bit range; `out` is then not to be used.
inline bool Unpack(const PackedTable& table, std::int16_t* out) {
    const std::uint8_t* p = table.data;
    const std::uint8_t* const end = table.data + table.size;
    std::int32_t h0 = 0, h1 = 0, h2 = 0, h3 = 0; // the last four samples, newest first
    std::size_t done = 0;
    while(done < table.count) {
        if(p >= end)
            return false;
        const unsigned order = *p >> 4, k = *p & 15u;
        ++p;
        if(order > 4)
            return false;
        const std::size_t n = table.count - done < kBlock ? table.count - done : kBlock;
        std::uint32_t bits = 0;
        unsigned available = 0;
        for(std::size_t i = 0; i < n; ++i) {
            std::uint32_t quotient = 0;
            for(;;) {
                if(!available) {
                    if(p >= end)
                        return false;
                    bits = *p++;
                    available = 8;
                }
                --available;
                if(!((bits >> available) & 1u))
                    break;
                if(++quotient > 4096)
                    return false;
            }
            std::uint32_t remainder = 0;
            for(unsigned b = 0; b < k; ++b) {
                if(!available) {
                    if(p >= end)
                        return false;
                    bits = *p++;
                    available = 8;
                }
                --available;
                remainder = (remainder << 1) | ((bits >> available) & 1u);
            }
            const std::uint32_t u = (quotient << k) | remainder;
            const std::int32_t residual = (u & 1u) ? -static_cast<std::int32_t>((u + 1) >> 1)
                                                   : static_cast<std::int32_t>(u >> 1);
            std::int32_t prediction = 0;
            switch(order) {
                case 1: prediction = h0; break;
                case 2: prediction = 2 * h0 - h1; break;
                case 3: prediction = 3 * h0 - 3 * h1 + h2; break;
                case 4: prediction = 4 * h0 - 6 * h1 + 4 * h2 - h3; break;
                default: break;
            }
            const std::int32_t value = prediction + residual;
            if(value < -32768 || value > 32767)
                return false;
            out[done + i] = static_cast<std::int16_t>(value);
            h3 = h2;
            h2 = h1;
            h1 = h0;
            h0 = value;
        }
        done += n;
    }
    return Fnv1a(out, table.count) == table.fnv1a;
}

// The two tables and where they are expanded to (rom_tables.cc, generated per build by
// tools/pack_resources.py, and rom.cc). In a packed build the pinned exciter reads
// elements::smp_sample_data_ram and elements::smp_noise_sample_ram, which are these.
extern const PackedTable kSampleData;
extern const PackedTable kNoiseSample;

// Expands both tables. Writes 338 KB: startup only, before the voice is prepared.
bool Expand();
// True once Expand() has succeeded.
bool Expanded();

} // namespace mendelejew::rom
