PYTHON := .venv/bin/python
FONT_NAME := FetteMetropolis
UFO_DIR := $(FONT_NAME).ufo
BUILD_DIR := build
TAG ?= $(shell date +%Y%m%d-%H%M%S)

.PHONY: all setup ufo font oblique woff2 proof qa sample reference segment compare history clean

all: ufo font oblique woff2 proof qa reference

setup:
	uv venv --python 3.12 .venv
	uv pip install -p .venv -r requirements.txt

$(UFO_DIR): scripts/build_ufo.py $(wildcard scripts/fm/*.py)
	$(PYTHON) scripts/build_ufo.py

ufo: $(UFO_DIR)

font: ufo $(BUILD_DIR)/$(FONT_NAME).ttf $(BUILD_DIR)/$(FONT_NAME).otf

$(BUILD_DIR)/$(FONT_NAME).ttf $(BUILD_DIR)/$(FONT_NAME).otf: $(UFO_DIR) scripts/compile.py
	$(PYTHON) scripts/compile.py

oblique: $(UFO_DIR) scripts/build_oblique.py
	$(PYTHON) scripts/build_oblique.py
	$(PYTHON) scripts/compile.py

woff2: font oblique $(BUILD_DIR)/$(FONT_NAME).woff2 $(BUILD_DIR)/$(FONT_NAME)-Oblique.woff2

$(BUILD_DIR)/$(FONT_NAME).woff2: $(BUILD_DIR)/$(FONT_NAME).ttf
	woff2_compress $(BUILD_DIR)/$(FONT_NAME).ttf

$(BUILD_DIR)/$(FONT_NAME)-Oblique.woff2: $(BUILD_DIR)/$(FONT_NAME)-Oblique.ttf
	woff2_compress $(BUILD_DIR)/$(FONT_NAME)-Oblique.ttf

proof: $(BUILD_DIR)/$(FONT_NAME).ttf
	$(PYTHON) scripts/proof.py $(TAG)

qa: $(BUILD_DIR)/$(FONT_NAME).ttf
	$(PYTHON) scripts/qa_grid.py 150 $(TAG)

reference:
	$(PYTHON) scripts/reference.py

segment:
	python3 scripts/segment.py $(SEGMENT_ARGS)

compare: $(BUILD_DIR)/$(FONT_NAME).ttf
	python3 scripts/compare.py $(COMPARE_ARGS)

history: proof qa

sample: all
	open sample/index.html

clean:
	rm -rf $(UFO_DIR) $(BUILD_DIR) __pycache__
