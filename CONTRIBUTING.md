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
CI also checks the GitHub workflows with [actionlint](https://github.com/rhysd/actionlint) and [zizmor](https://docs.zizmor.sh/).

## Documentation

- `uv run poe docs serve`

## Releasing

Publishing a release is final: neither the release nor PyPI takes it back.

1. Run the **Draft a release** workflow from `main`, with the version to release:
   `X.Y.Z`, or `X.Y.ZaN`, `X.Y.ZbN` or `X.Y.ZrcN` for a pre-release. It checks the
   version is free, builds and tests the release, attests that it built the release's
   files, tags the commit, and opens the release as a draft, whose notes list the pull
   requests merged since the previous release.
2. Rewrite the draft's notes for the package's users, review the draft, and publish it:
   **Publish to PyPI** uploads the files the draft carries.

To give up a draft, run the **Discard a draft release** workflow from `main` with its
version. Deleting the draft by hand leaves its tag, which only the workflow's App may
delete: the same workflow then deletes the tag.
