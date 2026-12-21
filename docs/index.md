---
title: "Mock httpx2 in pytest"
---

# httpx2-respx

Mock [httpx2](https://github.com/pydantic/httpx2) with awesome request patterns and response side effects.

[![CI](https://img.shields.io/github/actions/workflow/status/Mergifyio/httpx2-respx/ci.yml?branch=main&label=ci&logo=github&logoColor=white&style=flat-square)](https://github.com/Mergifyio/httpx2-respx/actions/workflows/ci.yml) [![PyPi Version](https://img.shields.io/pypi/v/httpx2-respx?logo=pypi&logoColor=white&style=flat-square)](https://pypi.org/project/httpx2-respx/) [![Python Versions](https://img.shields.io/pypi/pyversions/httpx2-respx?logo=python&logoColor=white&style=flat-square)](https://pypi.org/project/httpx2-respx/)

httpx2-respx is a fork of [RESPX](https://github.com/lundberg/respx), by Jonas Lundberg,
that mocks httpx2 and its transport, httpcore2, instead of HTTPX and HTTP Core.
[Mergify](https://mergify.com) maintains and publishes httpx2-respx.
Coming from RESPX? [Migrate from RESPX](migrate-from-respx.md) lists what changes.
[Choose how to mock httpx2](choose-how-to-mock-httpx2.md) compares httpx2-respx with respx2,
pytest-httpx2, httpx2-pytest and a hand-written `httpx2.MockTransport`.


## QuickStart

httpx2-respx is a simple, *yet powerful*, utility for mocking out the [httpx2](https://github.com/pydantic/httpx2) library, *and its transport, [httpcore2](https://github.com/pydantic/httpx2/tree/main/src/httpcore2)*.

Start by [patching](guide.md#mock-httpx2) `httpx2`, using `httpx2_respx.mock`, then add request [routes](guide.md#routing-requests) to mock [responses](guide.md#mocking-responses).

``` python
import httpx2
import httpx2_respx

from httpx2 import Response


@httpx2_respx.mock
def test_example():
    my_route = httpx2_respx.get("https://foo.bar/").mock(return_value=Response(204))
    response = httpx2.get("https://foo.bar/")
    assert my_route.called
    assert response.status_code == 204
```

> Read the [User Guide](guide.md) for a complete walk-through.


### pytest + httpx2

For a neater `pytest` experience, httpx2-respx includes a `respx_mock` *fixture* for easy `httpx2` mocking, along with an optional `respx` *marker* to fine-tune the mock [settings](api.md#configuration).

``` python
import httpx2
import pytest


def test_default(respx_mock):
    respx_mock.get("https://foo.bar/").mock(return_value=httpx2.Response(204))
    response = httpx2.get("https://foo.bar/")
    assert response.status_code == 204


@pytest.mark.respx(base_url="https://foo.bar")
def test_with_marker(respx_mock):
    respx_mock.get("/baz/").mock(return_value=httpx2.Response(204))
    response = httpx2.get("https://foo.bar/baz/")
    assert response.status_code == 204
```


## Installation

Install with pip:

``` console
$ pip install httpx2-respx
```

Requires Python 3.10+ and httpx2 2.0.0+.
httpx2-respx's [releases](https://github.com/Mergifyio/httpx2-respx/releases) list what each one changes.


## Verify a release

The GitHub workflows of [httpx2-respx's repository](https://github.com/Mergifyio/httpx2-respx) build each release and upload its files to PyPI through [trusted publishing](https://docs.pypi.org/trusted-publishers/).
Three checks tie a file to that repository: the first two hold for every release, the third from the release after 1.2.1.

On PyPI, each file's details show its provenance: an attestation PyPI checked when the file was uploaded, which names its publisher, the `release.yml` workflow of `Mergifyio/httpx2-respx`.

Each [GitHub release](https://github.com/Mergifyio/httpx2-respx/releases) is immutable and carries the files uploaded to PyPI.
The [GitHub CLI](https://cli.github.com/) checks a file downloaded from PyPI against the release's attestation, and prints the commit the release's tag points to.
For 1.2.1:

``` console
$ pip download httpx2-respx==1.2.1 --no-deps
$ gh release verify-asset 1.2.1 httpx2_respx-1.2.1-py3-none-any.whl --repo Mergifyio/httpx2-respx
```

These two checks attest where a file was uploaded from and which release carries it, not where it was built.
From the release after 1.2.1, the `draft-release.yml` workflow that builds a release's files also attests their build provenance, and the GitHub CLI checks that a file was built by that workflow from the commit the release's tag points to.
For the wheel of a release `X.Y.Z`, downloaded as above:

``` console
$ gh attestation verify httpx2_respx-X.Y.Z-py3-none-any.whl --repo Mergifyio/httpx2-respx \
    --signer-workflow Mergifyio/httpx2-respx/.github/workflows/draft-release.yml \
    --source-digest "$(gh api repos/Mergifyio/httpx2-respx/commits/X.Y.Z --jq .sha)"
```

Releases up to 1.2.1 carry no build provenance: for their files, the command finds no attestation, and the first two checks are all there is.
