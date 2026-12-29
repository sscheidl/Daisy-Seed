// Host test of the rule that protects the patch in the song (core/SongState.h). No JUCE.
// make -C editors/mod-on-daisy test
#include "../src/core/SongState.h"
#include <cstdio>

using namespace editor;

static int failures = 0;
#define CHECK(cond)                                                                 \
    do {                                                                            \
        if(!(cond)) {                                                               \
            std::printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);              \
            ++failures;                                                             \
        }                                                                           \
    } while(0)

static std::string Matrix(int depth, const char* key = "kit-a", const char* name = "") {
    Model m;
    if(depth)
        m.SetDepth(3, depth, true);
    m.SetName(name);
    DeviceInfo d;
    d.key = key;
    d.schema = 0x1234;
    d.caps = 0x40;
    return SavePatch(m, &d);
}
static std::string Product(double cutoff, const std::string& matrix = {}, const char* product = "acid-seq", const char* version = "1.0") {
    AcidPatch p;
    p.product = product;
    AcidPatchComponent c;
    c.id = "voice";
    c.version = version;
    c.schema = 1;
    c.params["cutoff"] = cutoff;
    p.components.push_back(c);
    p.matrix = matrix;
    return SerializeAcidPatch(p);
}

static void Edits() {
    SongState s;
    CHECK(s.Observe(SongLink::Offline, Matrix(0), 0, true) == SongAction::None && s.Text() == Matrix(0));
    s.Observe(SongLink::Offline, Matrix(5), 0, true); // edited offline
    CHECK(s.Text() == Matrix(5));
    SongState t; // a new plugin takes over what the device holds
    t.Observe(SongLink::Offline, Matrix(0), 0, true);
    CHECK(t.Observe(SongLink::Ready, Matrix(20), 1, true) == SongAction::None && t.Text() == Matrix(20));
    t.Observe(SongLink::Ready, Matrix(21), 1, true); // an edit
    CHECK(t.Text() == Matrix(21) && t.Hold() == SongHold::None);
    t.Observe(SongLink::Ready, Matrix(22), 2, true); // changed on the kit, read again
    CHECK(t.Text() == Matrix(22));
    t.Observe(SongLink::Ready, Matrix(0), 2, true); // cleared here: the user's edit
    CHECK(t.Text() == Matrix(0));
}

static void MatrixRestart() {
    SongState s;
    const std::string song = Matrix(40, "kit-a", "MYSONG");
    s.Observe(SongLink::Ready, song, 1, true);
    CHECK(s.Observe(SongLink::Offline, song, 1, true) == SongAction::None);
    s.Observe(SongLink::Busy, Matrix(0), 1, false);
    CHECK(s.Text() == song);
    CHECK(s.Observe(SongLink::Ready, Matrix(0), 2, true) == SongAction::Send && s.Text() == song); // empty: sent
    s.Sending(true);
    s.Observe(SongLink::Ready, Matrix(10), 2, false); // half-way: not the song's
    CHECK(s.Text() == song);
    s.Observe(SongLink::Ready, song, 2, true);
    CHECK(s.Text() == song && s.Hold() == SongHold::None);
    // Back with another matrix: asked; not answered: the song keeps its patch, edits included.
    s.Observe(SongLink::Offline, song, 2, true);
    CHECK(s.Observe(SongLink::Ready, Matrix(7), 3, true) == SongAction::Ask && s.Hold() == SongHold::Differs);
    s.Observe(SongLink::Ready, Matrix(8), 3, true);
    CHECK(s.Text() == song);
    s.Replace(Matrix(8));
    s.Observe(SongLink::Ready, Matrix(9), 3, true);
    CHECK(s.Text() == Matrix(9) && s.Hold() == SongHold::None);
    // The port survived the restart: the matrix is read again and is empty.
    CHECK(s.Observe(SongLink::Ready, Matrix(0), 4, true) == SongAction::Ask && s.Text() == Matrix(9));
    // Unplugged while being sent: shown offline again, complete.
    s.Sending(true);
    CHECK(s.Observe(SongLink::Offline, Matrix(3), 4, true) == SongAction::ShowOffline);
    s.Baseline(Matrix(9));
    s.Observe(SongLink::Offline, Matrix(9), 4, true);
    CHECK(s.Text() == Matrix(9));
    s.Observe(SongLink::Offline, Matrix(11), 4, true); // and can be edited
    CHECK(s.Text() == Matrix(11));
}

static void OtherDevice() {
    SongState s;
    const std::string song = Product(1234);
    CHECK(s.Load(song));
    s.Observe(SongLink::Offline, Matrix(0), 0, true);
    s.Observe(SongLink::Busy, Matrix(0), 0, false);
    s.Observe(SongLink::Ready, Matrix(5), 1, true);
    CHECK(s.Text() == song && s.Hold() == SongHold::OtherDevice);
    s.Observe(SongLink::Ready, Matrix(6), 1, true);
    s.Observe(SongLink::Offline, Matrix(6), 1, true);
    CHECK(s.Text() == song && s.Hold() == SongHold::None);
    s.Observe(SongLink::Offline, Matrix(9), 1, true); // the offline matrix page is not this song's patch
    CHECK(s.Text() == song);
    CHECK(s.Observe(SongLink::Ready, Product(800), 1, true) == SongAction::Ask && s.Text() == song);
    SongState m; // a matrix of another instrument
    m.Load(Matrix(5, "kit-a"));
    CHECK(m.Observe(SongLink::Ready, Matrix(0, "kit-b"), 1, true) == SongAction::None && m.Hold() == SongHold::OtherDevice);
    m.Observe(SongLink::Offline, Matrix(5), 1, true);
    CHECK(m.Observe(SongLink::Ready, Matrix(1), 2, true) == SongAction::Send); // the right kit: the project wins
    SongState blank; // nothing to protect
    blank.Load(Matrix(0));
    blank.Observe(SongLink::Ready, song, 0, true);
    CHECK(blank.Text() == song);
}

static void ProductParts() {
    SongState s;
    s.Load(Product(1234, {}, "acid-seq", "1.0"));
    // Same values from newer firmware: in step without a question.
    CHECK(s.Observe(SongLink::Ready, Product(1234, {}, "acid-seq", "1.1"), 0, true) == SongAction::None);
    CHECK(s.Hold() == SongHold::None && s.Text() == Product(1234, {}, "acid-seq", "1.1"));
    const std::string both = Product(5, Matrix(30), "streichwurst");
    SongState w;
    w.Load(both);
    w.Observe(SongLink::Ready, both, 1, true);
    w.Observe(SongLink::Ready, Product(5, {}, "streichwurst"), 1, true); // matrix connection lost
    CHECK(w.Text() == both && w.Hold() == SongHold::Differs);
    SongState p; // only part of it fits
    p.Load(both);
    CHECK(p.Observe(SongLink::Ready, Product(1, Matrix(0), "streichwurst"), 1, true) == SongAction::Ask);
    p.Sending(false);
    p.Observe(SongLink::Ready, Product(5, Matrix(1), "streichwurst"), 1, true);
    CHECK(p.Text() == both && p.Hold() == SongHold::Partial);
}

static void Unreadable() {
    for(const char* text : {"{\"format\": \"acid-seq-patch\", \"format_version\": 99}", "something else"}) {
        SongState s;
        CHECK(!s.Load(text));
        s.Observe(SongLink::Offline, Matrix(0), 0, true);
        s.Observe(SongLink::Offline, Matrix(4), 0, true);
        s.Observe(SongLink::Ready, Matrix(5), 1, true);
        s.Observe(SongLink::Offline, Matrix(5), 1, true);
        CHECK(s.Text() == text && s.Hold() == SongHold::Unreadable);
        s.Replace(Matrix(5));
        CHECK(s.Text() == Matrix(5) && s.Hold() == SongHold::None);
    }
}

int main() {
    Edits();
    MatrixRestart();
    OtherDevice();
    ProductParts();
    Unreadable();
    if(failures) {
        std::printf("FAIL: %d checks\n", failures);
        return 1;
    }
    std::printf("PASS: song state (edits, restart, other instrument, partial, unreadable) keeps the song's patch\n");
    return 0;
}
