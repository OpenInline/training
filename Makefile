PYTHON ?= .venv/bin/python
.PHONY: download prepare verify test pilot

download prepare verify:
	$(PYTHON) scripts/$@.py

test:
	$(PYTHON) -m unittest discover -s tests -v

pilot:
	$(MAKE) download
	$(MAKE) prepare
	$(MAKE) verify
