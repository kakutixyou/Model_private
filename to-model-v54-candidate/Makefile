.PHONY: test test-python test-go test-rust build-go build-rust
PYTHON ?= python
export PYTHONPATH := src
test: test-python test-go
test-python:
	$(PYTHON) -m unittest discover -s tests -v
test-go:
	cd native/go-host && go test -v ./...
test-rust:
	cargo test --manifest-path native/Cargo.toml
build-go:
	cd native/go-host && go build .
build-rust:
	cargo build --manifest-path native/Cargo.toml

.PHONY: test-gas
test-gas:
	node tests/gas_generated_test.cjs
