# httpx2-respx

Mock [httpx2](https://github.com/pydantic/httpx2) with awesome request patterns and response side effects.

[![CI](https://img.shields.io/github/actions/workflow/status/Mergifyio/httpx2-respx/ci.yml?branch=main&label=ci&logo=github&logoColor=white&style=flat-square)](https://github.com/Mergifyio/httpx2-respx/actions/workflows/ci.yml) [![PyPi Version](https://img.shields.io/pypi/v/httpx2-respx?logo=pypi&logoColor=white&style=flat-square)](https://pypi.org/project/httpx2-respx/) [![Python Versions](https://img.shields.io/pypi/pyversions/httpx2-respx?logo=python&logoColor=white&style=flat-square)](https://pypi.org/project/httpx2-respx/)

httpx2-respx is a fork of [RESPX](https://github.com/lundberg/respx), by Jonas Lundberg,
that mocks httpx2 and its transport, httpcore2, instead of HTTPX and HTTP Core.
Coming from RESPX? [Migrate from RESPX](migrate-from-respx.md) lists what changes.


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

Requires Python 3.11+ and httpx2 2.16.2+.
See the [Changelog](https://github.com/Mergifyio/httpx2-respx/blob/main/CHANGELOG.md) for what each release changes.
