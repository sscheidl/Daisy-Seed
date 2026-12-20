#pragma once
// KEKULÉ's sound parameters: the model, seven values the kit reports and five it only
// accepts (core/KekuleControls.h). These belong to the kit, not to the matrix patch.
#include "../core/KekuleControls.h"
#include "Theme.h"
#include <array>

namespace editor::ui {
class KekulePanel : public juce::Component {
  public:
    explicit KekulePanel(KekuleControls& controls) : controls_(controls) {
        for(int i = 0; i < kKekuleControlCount; ++i) {
            const KekuleControl& c = kKekuleControls[i];
            Row& r = rows_[std::size_t(i)];
            r.label.setText(U(c.label), juce::dontSendNotification);
            juce::String tip = U(c.note);
            tip << (tip.isEmpty() ? "" : "\n") << "CC " << int(c.cc);
            if(c.column < 0)
                tip << U("\nThe kit does not report this value: “?” until it is set here.");
            r.label.setTooltip(tip);
            r.slider.setTooltip(tip);
            r.slider.setSliderStyle(juce::Slider::LinearHorizontal);
            r.slider.setTextBoxStyle(juce::Slider::NoTextBox, false, 0, 0);
            r.slider.setRange(0, 127, 1);
            r.slider.onValueChange = [this, i] {
                controls_.Set(i, int(rows_[std::size_t(i)].slider.getValue()));
                Refresh();
            };
            r.value.setJustificationType(juce::Justification::centredRight);
            for(juce::Component* child : std::initializer_list<juce::Component*>{&r.label, &r.slider, &r.value})
                addAndMakeVisible(child);
        }
        model_label_.setText("Model", juce::dontSendNotification);
        addAndMakeVisible(model_label_);
        addAndMakeVisible(model_);
        model_.setTooltip(U("Selects the model over MIDI (CC 28). Moving SW17 or SW18 on the kit takes over again."));
        model_.onChange = [this] { controls_.SetModel(model_.getSelectedId() - 1); };
        note_.setColour(juce::Label::textColourId, colour::muted);
        note_.setJustificationType(juce::Justification::topLeft);
        note_.setText(U("These values live in the kit. They are not part of the patch file or of the song, and a restart of the kit "
                        "resets them. A pot on the kit takes over as soon as it is moved."),
                      juce::dontSendNotification);
        addAndMakeVisible(note_);
    }

    void SetModels(const std::vector<DeviceInfo::Mode>& modes) {
        juce::StringArray names;
        for(std::size_t i = 0; i < modes.size() && i < std::size_t(kKekuleModels); ++i)
            names.add(modes[i].name.empty() ? "Model " + juce::String(int(i) + 1) : U(modes[i].name));
        if(names == names_)
            return;
        names_ = names;
        model_.clear(juce::dontSendNotification);
        for(int i = 0; i < names_.size(); ++i)
            model_.addItem(names_[i], i + 1);
        Refresh();
    }
    void Refresh() {
        for(int i = 0; i < kKekuleControlCount; ++i) {
            Row& r = rows_[std::size_t(i)];
            const std::optional<double> v = controls_.Value(i);
            if(v && !r.slider.isMouseButtonDown())
                r.slider.setValue(*v, juce::dontSendNotification);
            r.slider.setAlpha(v ? 1.0f : 0.5f);
            r.value.setText(v ? U(KekuleText(i, *v)) : juce::String("?"), juce::dontSendNotification);
        }
        if(!model_.isPopupActive())
            model_.setSelectedId(controls_.Model() + 1, juce::dontSendNotification);
    }
    juce::Slider& Control(int i) { return rows_[std::size_t(i)].slider; } // self-test
    juce::String ValueText(int i) const { return rows_[std::size_t(i)].value.getText(); }
    juce::ComboBox& ModelBox() { return model_; }

    void paint(juce::Graphics& g) override {
        g.fillAll(colour::bg);
        PaintCard(g, sound_card_, "Sound");
        PaintCard(g, reverb_card_, "Reverb and output");
    }
    void resized() override {
        juce::Rectangle<int> r = getLocalBounds().reduced(14);
        note_.setBounds(r.removeFromBottom(48));
        r.removeFromBottom(14);
        const int w = (r.getWidth() - 14) / 2, h = std::min(r.getHeight(), 420);
        r = r.removeFromTop(h);
        sound_card_ = r.removeFromLeft(w);
        r.removeFromLeft(14);
        reverb_card_ = r;
        juce::Rectangle<int> left = sound_card_.reduced(14, 10).withTrimmedTop(28);
        juce::Rectangle<int> right = reverb_card_.reduced(14, 10).withTrimmedTop(28);
        juce::Rectangle<int> top = left.removeFromTop(44).withTrimmedBottom(12);
        model_label_.setBounds(top.removeFromLeft(130));
        model_.setBounds(top);
        for(int i = 0; i < kKekuleControlCount; ++i) {
            juce::Rectangle<int> row = (i < 6 ? left : right).removeFromTop(44).withTrimmedBottom(12);
            Row& c = rows_[std::size_t(i)];
            c.label.setBounds(row.removeFromLeft(130));
            c.value.setBounds(row.removeFromRight(80));
            c.slider.setBounds(row);
        }
    }

  private:
    struct Row {
        juce::Label label, value;
        juce::Slider slider;
    };
    KekuleControls& controls_;
    std::array<Row, std::size_t(kKekuleControlCount)> rows_;
    juce::Label model_label_, note_;
    juce::ComboBox model_;
    juce::StringArray names_;
    juce::Rectangle<int> sound_card_, reverb_card_;
};
} // namespace editor::ui
