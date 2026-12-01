PY ?= python3
OUT ?= out

.PHONY: help install check check-postcards prompt refuse clean

help:            ## list targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*##/ -/'

install:         ## install the three dependencies
	$(PY) -m pip install -r requirements.txt

check:           ## run the ink checker on the whole gallery (writes stray maps to out/)
	-$(PY) tools/ink_check.py gallery/college-station.png --bg FFFFFF --ink 500000 --ink B58B42 --stray-map $(OUT)/college-station_stray.png
	-$(PY) tools/ink_check.py gallery/moscow-idaho.png   --bg FFFFFF --ink 303030 --ink B3A369 --stray-map $(OUT)/moscow-idaho_stray.png
	-$(PY) tools/ink_check.py gallery/yantai.png         --bg F8F0DF --ink 315E78 --ink AD493D --stray-map $(OUT)/yantai_stray.png
	-$(PY) tools/ink_check.py gallery/ulsan.png          --bg F8F0DF --ink 315E78 --ink AD493D --stray-map $(OUT)/ulsan_stray.png

check-postcards: ## ink-check the Dec 1 postcard batch (palette guessed per card)
	-@for f in gallery/2026-12-01/*.png; do $(PY) tools/ink_check.py $$f --auto; done

prompt:          ## compile the Moscow example into a prompt
	$(PY) tools/compile_prompt.py examples/moscow-idaho.yaml

refuse:          ## watch the compiler reject the cloned-student roster
	-$(PY) tools/compile_prompt.py examples/college-station-v3.1.yaml

clean:
	rm -rf $(OUT)
