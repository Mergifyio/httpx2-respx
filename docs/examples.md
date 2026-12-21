---
title: "Test Case Examples for pytest and unittest"
description: "httpx2-respx in pytest and unittest test cases: the respx_mock fixture and respx marker, custom and session scoped fixtures, setUp and tearDown, and async tests."
---

# Test Case Examples

Here's some test case examples, not exactly *how-to*, but to be inspired from.

## pytest

### Built-in Fixture

httpx2-respx includes the `respx_mock` pytest httpx2 *fixture*.

``` python
import httpx2


def test_fixture(respx_mock):
    respx_mock.get("https://foo.bar/").mock(return_value=httpx2.Response(204))
    response = httpx2.get("https://foo.bar/")
    assert response.status_code == 204
```

### Built-in Marker

To configure the `respx_mock` fixture, use the `respx` *marker*.

``` python
import httpx2
import pytest


@pytest.mark.respx(base_url="https://foo.bar")
def test_configured_fixture(respx_mock):
    respx_mock.get("/baz/").mock(return_value=httpx2.Response(204))
    response = httpx2.get("https://foo.bar/baz/")
    assert response.status_code == 204
```

> See router [configuration](api.md#configuration) reference for more details.


### Custom Fixtures
``` python
# conftest.py
import pytest
import httpx2_respx

from httpx2 import Response


@pytest.fixture
def mocked_api():
    with httpx2_respx.mock(
        base_url="https://foo.bar", assert_all_called=False
    ) as respx_mock:
        users_route = respx_mock.get("/users/", name="list_users")
        users_route.return_value = Response(200, json=[])
        ...
        yield respx_mock
```

``` python
# test_api.py
import httpx2


def test_list_users(mocked_api):
    response = httpx2.get("https://foo.bar/users/")
    assert response.status_code == 200
    assert response.json() == []
    assert mocked_api["list_users"].called
```

**Session Scoped Fixtures**

If a session scoped httpx2-respx fixture is used in an async context, it needs an event loop that lives
as long as it does: give it `pytest-asyncio`'s session `loop_scope`.

``` python
# conftest.py
import pytest_asyncio

import httpx2_respx


@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def mocked_api():
    async with httpx2_respx.mock(base_url="https://foo.bar") as respx_mock:
        ...
        yield respx_mock
```

### Async Test Cases
``` python
import httpx2
import httpx2_respx


@httpx2_respx.mock
async def test_async_decorator():
    async with httpx2.AsyncClient() as client:
        route = httpx2_respx.get("https://example.org/")
        response = await client.get("https://example.org/")
        assert route.called
        assert response.status_code == 200


async def test_async_ctx_manager():
    async with httpx2_respx.mock:
        async with httpx2.AsyncClient() as client:
            route = httpx2_respx.get("https://example.org/")
            response = await client.get("https://example.org/")
            assert route.called
            assert response.status_code == 200
```


## unittest

### Regular Decoration

``` python
# test_api.py
import httpx2
import httpx2_respx
import unittest


class APITestCase(unittest.TestCase):
    @httpx2_respx.mock
    def test_some_endpoint(self):
        httpx2_respx.get("https://example.org/") % 202
        response = httpx2.get("https://example.org/")
        self.assertEqual(response.status_code, 202)
```

### Reuse SetUp & TearDown

``` python
# testcases.py
import httpx2_respx

from httpx2 import Response


class MockedAPIMixin:
    @classmethod
    def setUpClass(cls):
        cls.mocked_api = httpx2_respx.mock(
            base_url="https://foo.bar", assert_all_called=False
        )
        users_route = cls.mocked_api.get("/users/", name="list_users")
        users_route.return_value = Response(200, json=[])
        ...

    def setUp(self):
        self.mocked_api.start()
        self.addCleanup(self.mocked_api.stop)
```
``` python
# test_api.py
import httpx2
import unittest

from .testcases import MockedAPIMixin


class APITestCase(MockedAPIMixin, unittest.TestCase):
    def test_list_users(self):
        response = httpx2.get("https://foo.bar/users/")
        self.assertEqual(response.status_code, 200)
        self.assertListEqual(response.json(), [])
        self.assertTrue(self.mocked_api["list_users"].called)
```

### Async Test Cases
``` python
import asynctest
import httpx2
import httpx2_respx


class MyTestCase(asynctest.TestCase):
    @httpx2_respx.mock
    async def test_async_decorator(self):
        async with httpx2.AsyncClient() as client:
            route = httpx2_respx.get("https://example.org/")
            response = await client.get("https://example.org/")
            assert route.called
            assert response.status_code == 200

    async def test_async_ctx_manager(self):
        async with httpx2_respx.mock:
            async with httpx2.AsyncClient() as client:
                route = httpx2_respx.get("https://example.org/")
                response = await client.get("https://example.org/")
                assert route.called
                assert response.status_code == 200
```
