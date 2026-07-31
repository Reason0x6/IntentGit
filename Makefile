.PHONY: install test demo build clean
install:
	python3 -m pip install -e .
test:
	python3 -m pytest -q
demo:
	cd examples/payment-demo && git init -q && intent check
build:
	python3 -m pip install build && python3 -m build
clean:
	rm -rf dist build .pytest_cache src/*.egg-info
