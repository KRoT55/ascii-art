run:
	python -m ascii_art.pipeline
demo:
	python -m ascii_art data/raw/torus.mp4 --reel --code-panel -o reports/demo_reel.mp4
test:
	pytest -q
lint:
	ruff check src tests
