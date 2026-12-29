#pragma once
// The patch the VST3 keeps in the song (README "Patch in the project"). One rule: a patch in
// the song is replaced only by an edit on the device it belongs to, by an edit made offline,
// or by an explicit choice. A kit that restarts, disappears, is still being read, or is
// another instrument never replaces it. No JUCE; tests/test_song_state.cpp.
//
// The owner calls Observe() with the link and the current patch text whenever something may
// have changed, stores Text() in the song, and carries out the returned action.
#include "AcidPatch.h"
#include "PatchFile.h"
#include <optional>
#include <string>
#include <utility>

namespace editor {

// What a patch text is, as far as the song needs to know.
struct SongPatch {
    enum class Kind { None, Unreadable, Matrix, Product } kind = Kind::None;
    std::string device; // instrument key or SQ product; empty: not stored in the text
    bool blank = true;  // nothing worth protecting: no connection and no name
    std::optional<LoadedPatch> matrix;
    std::optional<AcidPatch> product;

    static SongPatch Read(const std::string& text) {
        SongPatch s;
        if(text.empty())
            return s;
        s.blank = false;
        std::string error;
        if(text.find("\"acid-seq-patch\"") != std::string::npos || text.find("\"streichwurst-patch\"") != std::string::npos) {
            s.product = ParseAcidPatch(text, error);
            s.kind = s.product ? Kind::Product : Kind::Unreadable;
            if(s.product)
                s.device = s.product->product;
            return s;
        }
        LoadedPatch loaded = LoadPatch(text, Model()); // every cell allowed: nothing is dropped
        if(!loaded.ok) {
            s.kind = Kind::Unreadable;
            return s;
        }
        s.kind = Kind::Matrix;
        s.device = loaded.instrument_key;
        s.blank = !HasCells(loaded.patch) && loaded.patch.name[0] == '\0';
        s.matrix = std::move(loaded);
        return s;
    }
    static bool HasCells(const mod::Patch& p) {
        for(const auto& row : p.depth)
            for(int8_t d : row)
                if(d != 0)
                    return true;
        return p.EnabledMask() != 0;
    }
};

// True when `device` already holds everything that is in `song`: replacing the song's text by
// the device's loses nothing. Values are compared as the files store them.
inline bool SongCovered(const SongPatch& song, const SongPatch& device) {
    if(song.kind != device.kind)
        return false;
    if(song.matrix)
        return mod::PatchCrc(song.matrix->patch) == mod::PatchCrc(device.matrix->patch)
               && std::equal(std::begin(song.matrix->patch.name), std::end(song.matrix->patch.name),
                             std::begin(device.matrix->patch.name));
    if(!song.product || song.product->product != device.product->product)
        return false;
    const AcidPatch &a = *song.product, &b = *device.product;
    for(const AcidPatchComponent& c : a.components) {
        const AcidPatchComponent* other = nullptr;
        for(const AcidPatchComponent& d : b.components)
            if(d.id == c.id && d.schema == c.schema)
                other = &d;
        if(!other)
            return false;
        for(const auto& [key, value] : c.params) {
            const auto it = other->params.find(key);
            if(it == other->params.end() || acid_json::Number(it->second) != acid_json::Number(value))
                return false;
        }
    }
    if(a.has_pattern && !(b.has_pattern && a.pattern == b.pattern))
        return false;
    return a.matrix.empty() || (!b.matrix.empty() && SongCovered(SongPatch::Read(a.matrix), SongPatch::Read(b.matrix)));
}

enum class SongLink { Offline, Busy, Ready }; // Busy: connecting, or the device state is not complete
enum class SongHold {
    None,        // the song follows the device
    Differs,     // same instrument, other content: the user decides
    OtherDevice, // the patch belongs to another instrument
    Partial,     // sent, but only part of it fits this device
    Unreadable   // the stored text is not a patch this version reads
};
enum class SongAction {
    None,
    Send,       // send Text() to the device, then call Sending()
    Ask,        // ask whether to send Text()
    ShowOffline // show Text() in the offline editor, then call Baseline()
};

class SongState {
  public:
    const std::string& Text() const { return text_; }
    const SongPatch& Patch() const { return song_; }
    SongHold Hold() const { return hold_; }
    bool IsSending() const { return sending_; }

    // The patch stored in the project. A matrix goes to the device on connecting (the project
    // wins); a product patch is asked for (device first, D13). False: not readable, kept as is.
    bool Load(const std::string& text) {
        Set(text);
        settled_ = sending_ = false;
        loaded_ = true;
        hold_ = song_.kind == SongPatch::Kind::Unreadable ? SongHold::Unreadable : SongHold::None;
        return hold_ == SongHold::None;
    }

    // device_reads counts complete reads of the matrix from the device (Session::DeviceReads);
    // idle: no request or edit is open.
    SongAction Observe(SongLink link, const std::string& text, uint32_t device_reads, bool idle) {
        if(link != SongLink::Ready) {
            settled_ = sending_ = false;
            return link == SongLink::Busy ? Busy() : Offline(text);
        }
        link_ = link;
        const bool read_again = std::exchange(device_reads_, device_reads) != device_reads;
        if(sending_) {
            if(!idle)
                return SongAction::None; // a half-sent patch is never the song's
            sending_ = false;
            settled_ = true;
            if(SongCovered(song_, SongPatch::Read(text)))
                Adopt(text);
            else
                hold_ = fits_ ? SongHold::Differs : SongHold::Partial;
            return SongAction::None;
        }
        if(!settled_)
            return Settle(text);
        if(hold_ != SongHold::None || text == text_)
            return SongAction::None;
        const SongPatch now = SongPatch::Read(text);
        // The matrix came back empty although nobody cleared it here: the kit restarted
        // without its port disappearing.
        if(read_again && now.matrix && now.blank && !song_.blank) {
            hold_ = SongHold::Differs;
            return SongAction::Ask;
        }
        // Streichwurst: the matrix part is not connected (any more).
        if(song_.product && now.product && !song_.product->matrix.empty() && now.product->matrix.empty()) {
            hold_ = SongHold::Differs;
            return SongAction::None;
        }
        Adopt(text);
        return SongAction::None;
    }

    // Text() is on its way to the device; fits: every part of it has a place there.
    void Sending(bool fits) {
        sending_ = settled_ = true;
        fits_ = fits;
    }
    // Explicit choice: what is connected (or edited offline) becomes the song's patch.
    void Replace(const std::string& text) {
        loaded_ = sending_ = false;
        settled_ = link_ == SongLink::Ready;
        base_ = text;
        Adopt(text);
    }
    // The offline editor now shows this; only a later difference is an edit.
    void Baseline(const std::string& text) { base_ = text; }

  private:
    void Set(const std::string& text) {
        text_ = text;
        song_ = SongPatch::Read(text);
    }
    void Adopt(const std::string& text) {
        hold_ = SongHold::None;
        if(text != text_)
            Set(text);
    }
    SongAction Busy() {
        link_ = SongLink::Busy;
        return SongAction::None;
    }
    SongAction Offline(const std::string& text) {
        const bool entered = link_ != SongLink::Offline;
        link_ = SongLink::Offline;
        if(entered) {
            base_ = text;
            if(hold_ != SongHold::Unreadable)
                hold_ = SongHold::None;
            return song_.matrix && !SongCovered(song_, SongPatch::Read(text)) ? SongAction::ShowOffline : SongAction::None;
        }
        if(text_.empty() || (text != base_ && song_.kind == SongPatch::Kind::Matrix))
            Adopt(text); // the matrix is what can be edited offline
        base_ = text;
        return SongAction::None;
    }
    // The device state has just been read completely.
    SongAction Settle(const std::string& text) {
        settled_ = true;
        if(hold_ == SongHold::Unreadable)
            return SongAction::None;
        const SongPatch device = SongPatch::Read(text);
        const bool same_device = song_.kind == device.kind && (song_.device.empty() || song_.device == device.device);
        if(song_.blank && !(loaded_ && same_device)) {
            loaded_ = false;
            Adopt(text);
            return SongAction::None;
        }
        if(!same_device) {
            hold_ = SongHold::OtherDevice; // `loaded_` stays: the right kit may still come
            return SongAction::None;
        }
        const bool loaded = std::exchange(loaded_, false);
        if(SongCovered(song_, device)) {
            Adopt(text);
            return SongAction::None;
        }
        hold_ = SongHold::Differs;
        return song_.matrix && (loaded || !SongPatch::HasCells(device.matrix->patch)) ? SongAction::Send : SongAction::Ask;
    }

    std::string text_, base_;
    SongPatch song_;
    SongLink link_ = SongLink::Offline;
    SongHold hold_ = SongHold::None;
    bool settled_ = false, sending_ = false, loaded_ = false, fits_ = true;
    uint32_t device_reads_ = 0;
};
} // namespace editor
