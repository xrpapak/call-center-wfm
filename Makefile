.PHONY: setup pipeline test dashboard all clean

PY := .venv/bin/python
export PYTHONPATH := src

setup:
	python3 -m venv .venv
	.venv/bin/pip install --upgrade pip
	.venv/bin/pip install -r requirements.txt

pipeline:
	$(PY) pipeline.py

test:
	$(PY) -m pytest tests -q

dashboard:
	$(PY) -m streamlit run dashboard/app.py

all: pipeline test

clean:
	rm -rf data/processed reports .pytest_cache
	find . -name "__pycache__" -type d -prune -exec rm -rf {} +
