.DEFAULT_GOAL := all
# Product version (src/version.h); the voice component keeps its own (include/mendelejew/version.h).
VERSION := $(shell sed -n 's/.*MENDELEJEW_VERSION "\(.*\)".*/\1/p' src/version.h | head -n 1)
$(if $(VERSION),,$(error Could not read the version from src/version.h))

# The pinned MENDELEJEW 0.1.4 sources (pinned/, byte-identical, see UPSTREAM.md) and the
# voice component built on them. pinned/core/elements/dsp/part.cc and pinned/engine are the
# test oracle only: the firmware contains neither.
PINNED = pinned
PINNED_DSP = exciter multistage_envelope resonator sample_rate tube voice
PINNED_CC = $(addprefix $(PINNED)/core/elements/dsp/,$(addsuffix .cc,$(PINNED_DSP))) \
	$(PINNED)/core/elements/resources.cc $(PINNED)/core/stmlib/dsp/units.cc
VOICE_CC = voice/dry_part.cc voice/instrument.cc
ORACLE_SOURCES = $(PINNED)/core/elements/dsp/part.cc $(PINNED)/engine/engine.cpp
# -isystem: the pinned headers are included as they are, without our warning set.
VOICE_INCLUDES = -Iinclude -I$(PINNED) -isystem $(PINNED)/core
HOST_PYTHON ?= python3


# ----- firmware (Seed3 Desktop Dev Kit, BOOT_SRAM) ------------------------------------------
# The sampled strikes and noise go into the image packed and are expanded at startup
# (include/mendelejew/rom.h): the pinned tables as they are would not leave room for the
# firmware in the 480 KB a BOOT_SRAM image may have.
TARGET = Mendelejew-v$(VERSION)
CPP_SOURCES = src/main.cpp
STEP_SEQ = ../../sequencers/step-seq
PACK_DEFS = -DMENDELEJEW_PACKED_SAMPLES=1
EXCITER_RAM_DEFS = -Dsmp_sample_data=smp_sample_data_ram -Dsmp_noise_sample=smp_noise_sample_ram
GEN_DIR ?= build/gen
C_DEFS += $(PACK_DEFS)
C_INCLUDES = $(VOICE_INCLUDES) -Isrc -I$(STEP_SEQ)/include
include ../../common/desktop.mk
# libDaisy's Makefile builds .c and .cpp; the pinned sources are .cc.
FIRMWARE_CC = $(PINNED_CC) $(VOICE_CC) voice/rom.cc $(GEN_DIR)/rom_tables.cc
FIRMWARE_CC_OBJECTS = $(addprefix $(BUILD_DIR)/,$(notdir $(FIRMWARE_CC:.cc=.o)))
OBJECTS += $(FIRMWARE_CC_OBJECTS)
$(BUILD_DIR)/$(TARGET).elf: $(FIRMWARE_CC_OBJECTS)
vpath %.cc $(sort $(dir $(FIRMWARE_CC)))
$(BUILD_DIR)/%.o: %.cc Makefile | $(BUILD_DIR)
	$(CXX) -c $(CPPFLAGS) $(CPP_STANDARD) $< -o $@
# The pinned exciter reads the expanded tables (voice/rom.cc) instead of the constants.
$(BUILD_DIR)/exciter.o: CPPFLAGS += $(EXCITER_RAM_DEFS)
# The pinned sources are compiled as they are: their warnings are not ours to fix.
$(addprefix $(BUILD_DIR)/,$(notdir $(PINNED_CC:.cc=.o))): CPPFLAGS += -w
$(GEN_DIR)/rom_tables.cc: $(PINNED)/core/elements/resources.cc tools/pack_resources.py
	$(HOST_PYTHON) tools/pack_resources.py $< $@

# ----- host tests ----------------------------------------------------------------------------
.PHONY: test test-provenance test-voice test-voice-packed test-product test-firmware test-sanitize test-thread reference version
version:
	@echo $(VERSION)

HOST_CXX ?= g++
HOST_FLAGS = -std=c++17 -O2 -Wall -Wextra -Werror -pthread
# The pinned sources are compiled as they are: their warnings are not ours to fix.
PINNED_FLAGS = $(filter-out -Wall -Wextra -Werror,$(HOST_FLAGS)) -w
# TEST selects stmlib's portable C++ instead of ARM assembly, as the pinned build does.
HOST_INCLUDES = -DTEST -D_USE_MATH_DEFINES $(VOICE_INCLUDES) -I$(PINNED)/engine -Itests
HOST_DIR ?= build/host
HOST_PINNED_OBJECTS = $(addprefix $(HOST_DIR)/pinned/,$(addsuffix .o,$(PINNED_DSP) resources units part engine))

$(HOST_DIR)/pinned/%.o: $(PINNED)/core/elements/dsp/%.cc
	@mkdir -p $(HOST_DIR)/pinned
	$(HOST_CXX) $(PINNED_FLAGS) $(HOST_INCLUDES) -c $< -o $@
$(HOST_DIR)/pinned/resources.o: $(PINNED)/core/elements/resources.cc
	@mkdir -p $(HOST_DIR)/pinned
	$(HOST_CXX) $(PINNED_FLAGS) $(HOST_INCLUDES) -c $< -o $@
$(HOST_DIR)/pinned/units.o: $(PINNED)/core/stmlib/dsp/units.cc
	@mkdir -p $(HOST_DIR)/pinned
	$(HOST_CXX) $(PINNED_FLAGS) $(HOST_INCLUDES) -c $< -o $@
$(HOST_DIR)/pinned/engine.o: $(PINNED)/engine/engine.cpp
	@mkdir -p $(HOST_DIR)/pinned
	$(HOST_CXX) $(PINNED_FLAGS) $(HOST_INCLUDES) -c $< -o $@

test: test-provenance test-voice test-voice-packed test-product test-firmware
# pinned/ is the pinned source, file for file.
test-provenance:
	$(HOST_PYTHON) tools/verify_pinned.py
# The voice component against the pinned engine, sample for sample (docs/REFERENCE.md).
test-voice: $(HOST_PINNED_OBJECTS)
	$(HOST_CXX) $(HOST_FLAGS) $(HOST_INCLUDES) tests/test_voice.cpp $(VOICE_CC) $(HOST_PINNED_OBJECTS) -o $(HOST_DIR)/test_voice
	./$(HOST_DIR)/test_voice

# The firmware's resource path: the sampled strikes and noise packed into the image and
# expanded at startup (include/mendelejew/rom.h). The expanded tables are compared with the
# pinned constants, then the scores of the unpacked build must come out sample for sample.
$(HOST_DIR)/packed/exciter.o: $(PINNED)/core/elements/dsp/exciter.cc
	@mkdir -p $(HOST_DIR)/packed
	$(HOST_CXX) $(PINNED_FLAGS) $(HOST_INCLUDES) $(EXCITER_RAM_DEFS) -c $< -o $@
test-voice-packed: test-voice $(HOST_DIR)/packed/exciter.o $(GEN_DIR)/rom_tables.cc
	$(HOST_CXX) $(HOST_FLAGS) $(HOST_INCLUDES) $(PACK_DEFS) tests/test_voice.cpp $(VOICE_CC) voice/rom.cc $(GEN_DIR)/rom_tables.cc \
		$(HOST_DIR)/packed/exciter.o $(filter-out %/exciter.o,$(HOST_PINNED_OBJECTS)) -o $(HOST_DIR)/test_voice_packed
	@mkdir -p $(HOST_DIR)/takes
	./$(HOST_DIR)/test_voice --write $(HOST_DIR)/takes > $(HOST_DIR)/takes/unpacked.log
	./$(HOST_DIR)/test_voice_packed --compare $(HOST_DIR)/takes

# Register, note sources, panel and the composition with its hand-over of DSP rebuilds.
PRODUCT_INCLUDES = -Isrc -I$(STEP_SEQ)/include
test-product: $(HOST_PINNED_OBJECTS)
	$(HOST_CXX) $(HOST_FLAGS) $(HOST_INCLUDES) $(PRODUCT_INCLUDES) tests/test_product.cpp $(VOICE_CC) $(HOST_PINNED_OBJECTS) -o $(HOST_DIR)/test_product
	./$(HOST_DIR)/test_product
# The production src/main.cpp on host fakes (desktop kit, USB and DIN MIDI).
test-firmware: $(HOST_PINNED_OBJECTS)
	$(HOST_CXX) $(HOST_FLAGS) -I$(STEP_SEQ)/tests/fakes $(HOST_INCLUDES) $(PRODUCT_INCLUDES) -I$(BOOTLOADER_DIR) \
		-I$(LIBDAISY_DIR)/src tests/test_firmware.cpp $(VOICE_CC) $(HOST_PINNED_OBJECTS) -o $(HOST_DIR)/test_firmware
	./$(HOST_DIR)/test_firmware

# The reference renders from the pinned tree alone, and the port against them
# (docs/REFERENCE.md). REFERENCE_TREE names a checkout of the pin; default: pinned/.
REFERENCE_TREE ?= $(PINNED)
reference: test-voice
	$(HOST_PYTHON) tools/reference/make_reference.py --out build/reference --cxx $(HOST_CXX) --tree $(REFERENCE_TREE)
	./$(HOST_DIR)/test_voice --compare build/reference

test-sanitize:
	"$(MAKE)" test HOST_DIR=build/host-sanitize HOST_FLAGS="-std=c++17 -O1 -g -Wall -Wextra -Werror -pthread -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer"

# The audio/main hand-over (product.h, SPSC queue, snapshots) under ThreadSanitizer, where
# the host has it.
test-thread:
	"$(MAKE)" test-product test-firmware HOST_DIR=build/host-thread HOST_FLAGS="-std=c++17 -O1 -g -Wall -Wextra -Werror -pthread -fsanitize=thread"
