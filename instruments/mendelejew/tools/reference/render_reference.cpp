// SPDX-License-Identifier: MIT
// Renders the reference scores (tests/scenarios.h) with the pinned MENDELEJEW 0.1.4
// engine and nothing of the port. Built twice by make_reference.py:
//   pristine  the pinned sources as they are            -> <scenario>.full.f32
//   tap       part.cc with one line made conditional    -> <scenario>.full.f32, .dry.f32
// The tap skips the pinned part's reverb call, so the pinned output stage receives the
// signal as it is after the part's soft limit: the dry reference. With the flag off the
// tapped build must write the pristine build's files byte for byte.
//
//   render_reference <out-dir>
// Files are interleaved stereo float32, little endian, left first.
#include "engine.h"
#include "scenarios.h"

#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>

#ifdef REFERENCE_TAP
namespace elements {
extern bool g_reference_skip_reverb;
}
#endif

namespace {

void Write(const std::string& path, const std::vector<float>& left, const std::vector<float>& right) {
    std::FILE* f = std::fopen(path.c_str(), "wb");
    if(!f) {
        std::printf("cannot write %s\n", path.c_str());
        std::exit(1);
    }
    for(std::size_t i = 0; i < left.size(); ++i) {
        const float frame[2] = {left[i], right[i]};
        if(std::fwrite(frame, sizeof(float), 2, f) != 2)
            std::exit(1);
    }
    std::fclose(f);
}

void Render(const scenarios::Scenario& s, const char* kind, const std::string& out) {
    const std::string path = out + "/" + s.name + "." + kind + ".f32";
    elements_synth::Engine engine;
    if(!engine.Prepare(scenarios::kRate) || engine.Quantum() != scenarios::kQuantum)
        std::exit(1);
    engine.Reset(scenarios::kSeed);
    std::vector<float> left, right;
    scenarios::Play(engine, s, [&engine](float* l, float* r) { engine.Render(l, r); }, left, right);
    if(engine.RestartCount() != 0) {
        std::printf("%s: the engine's guard restarted the DSP\n", s.name);
        std::exit(1);
    }
    Write(path, left, right);
    std::printf("%-14s %-4s %7zu frames  fnv1a %016llx\n", s.name, kind, left.size(),
                static_cast<unsigned long long>(scenarios::Hash(left, right)));
}

} // namespace

int main(int argc, char** argv) {
    if(argc != 2) {
        std::printf("usage: render_reference <out-dir>\n");
        return 2;
    }
    const std::string out = argv[1];
    for(const scenarios::Scenario& s : scenarios::All()) {
        Render(s, "full", out);
#ifdef REFERENCE_TAP
        elements::g_reference_skip_reverb = true;
        Render(s, "dry", out);
        elements::g_reference_skip_reverb = false;
#endif
    }
    return 0;
}
