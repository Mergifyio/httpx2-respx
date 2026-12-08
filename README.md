# httpx2-respx

[![CI](https://img.shields.io/github/actions/workflow/status/Mergifyio/httpx2-respx/ci.yml?branch=main&label=ci&logo=github&logoColor=white&style=for-the-badge)](https://github.com/Mergifyio/httpx2-respx/actions/workflows/ci.yml)
[![PyPi Version](https://img.shields.io/pypi/v/httpx2-respx?logo=pypi&logoColor=white&style=for-the-badge)](https://pypi.org/project/httpx2-respx/)
[![Python Versions](https://img.shields.io/pypi/pyversions/httpx2-respx?logo=python&logoColor=white&style=for-the-badge)](https://pypi.org/project/httpx2-respx/)

Mock [httpx2](https://pypi.org/project/httpx2/) with request patterns and response side
effects.

httpx2-respx is a fork of [RESPX](https://github.com/lundberg/respx), by Jonas Lundberg,
that mocks httpx2 and its transport, httpcore2, instead of HTTPX and HTTP Core. Read
[its documentation](https://mergifyio.github.io/httpx2-respx/), and
[Migrate from RESPX](https://mergifyio.github.io/httpx2-respx/migrate-from-respx/) for
what changes coming from RESPX. The
[changelog](https://github.com/Mergifyio/httpx2-respx/blob/main/CHANGELOG.md) lists what
each release changes.

## QuickStart

Patch httpx2 with `httpx2_respx.mock`, then add request routes to mock responses.

```python
import httpx2
import httpx2_respx

from httpx2 import Response


@httpx2_respx.mock
def test_example():
    my_route = httpx2_respx.get("https://example.org/").mock(return_value=Response(204))
    response = httpx2.get("https://example.org/")
    assert my_route.called
    assert response.status_code == 204
```

### pytest

httpx2-respx includes a `respx_mock` _fixture_, along with an optional `respx` _marker_
to fine-tune the mock [settings](https://mergifyio.github.io/httpx2-respx/api/#configuration).

```python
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

RESPX's pytest plugin defines a `respx_mock` fixture too: where RESPX is also installed,
run pytest with `-p no:respx` to get httpx2-respx's.

## Installation

Install with pip:

```console
$ pip install httpx2-respx
```

Requires Python 3.11+ and httpx2 2.16.2+.

## License

BSD-3-Clause, as RESPX: see [LICENSE.md](LICENSE.md).
