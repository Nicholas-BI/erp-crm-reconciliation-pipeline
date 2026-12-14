all: data run test

data:
	python generate/generate_data.py

run:
	python -m pipeline.run

test:
	python -m pytest -q

.PHONY: all data run test
