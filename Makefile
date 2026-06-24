# Makefile for Nifty100 Data Foundation

.PHONY: setup test load clean validate

setup:
	python -m venv venv
	.\venv\Scripts\activate && pip install -r requirements.txt

test:
	pytest tests/etl/

load:
	python src/etl/loader.py

validate:
	python src/etl/validator.py

clean:
	rm -rf output/* db/* __pycache__ .pytest_cache
