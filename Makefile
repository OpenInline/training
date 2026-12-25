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

.PHONY: download-validation preflight

download-validation:
	$(PYTHON) scripts/download.py validation

preflight:
	$(PYTHON) scripts/train.py

.PHONY: download-7b verify-7b download-markdown prepare-go verify-go prepare-markdown verify-markdown

download-7b:
	$(PYTHON) scripts/download.py model-7b

verify-7b:
	$(PYTHON) scripts/verify.py --model --size 7b

download-markdown:
	$(PYTHON) scripts/download.py markdown

prepare-go prepare-markdown:
	$(PYTHON) scripts/corpus.py $(patsubst prepare-%,%,$@)

verify-go verify-markdown:
	$(PYTHON) scripts/corpus.py $(patsubst verify-%,%,$@) --verify

.PHONY: test-offline
# Run before pip install. Keep this list limited to standard-library test modules.
test-offline:
	$(PYTHON) -B -S -m unittest -v \
		tests.test_docs tests.test_research tests.test_decisions tests.test_download \
		tests.test_go_action_outcomes tests.test_go_outcome_checks \
		tests.test_token_pool tests.test_token_pool_sqlite

.PHONY: test-decisions

test-decisions:
	$(PYTHON) -S -m unittest discover -s tests -p 'test_decisions.py' -v

.PHONY: test-docs

test-docs:
	$(PYTHON) -S -m unittest discover -s tests -p 'test_docs.py' -v

FIM_CONFIG ?= default
.PHONY: download-fim prepare-fim verify-fim

download-fim prepare-fim verify-fim:
	$(PYTHON) scripts/fim.py $(patsubst %-fim,%,$@) --config "$(FIM_CONFIG)"
