PYTHON ?= .venv/bin/python
.PHONY: download download-data download-model prepare verify verify-model test pilot

download: download-data

download-data:
	$(PYTHON) scripts/download.py data

download-model:
	$(PYTHON) scripts/download.py model

verify-model:
	$(PYTHON) scripts/verify.py --model

prepare verify:
	$(PYTHON) scripts/$@.py

test:
	$(PYTHON) -m unittest discover -s tests -v

pilot:
	$(MAKE) download-data
	$(MAKE) prepare
	$(MAKE) verify
