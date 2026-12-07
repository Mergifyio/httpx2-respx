# Contributing to RESPX

As an open source project, RESPX welcomes contributions of many forms.

Examples of contributions include:

- Code patches
- Documentation improvements
- Bug reports and patch reviews

## Running Tests

Tests reside in the `tests/` directory. Run them with [uv](https://docs.astral.sh/uv/)
from the root of the project:

- `uv run poe test`

Options go to pytest: add `--no-cov` when running part of the suite, such as with `-k`,
since its coverage gate expects all of it. `uv run --python 3.15 poe test` runs it on
another version of Python.

## Linting

Any contributions should pass the linters and the type checker setup in this project.

- `uv run poe lint`

`uv run ruff format .` and `uv run ruff check --fix .` fix most of what they report.
Linters will also be run through github CI on your PR automatically.

## Documentation

- `uv run poe docs serve`
