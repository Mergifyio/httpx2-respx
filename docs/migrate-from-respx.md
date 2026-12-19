---
title: "Migrate from RESPX, pytest-httpx2 or respx2"
description: "Move tests from RESPX to httpx2-respx: imports, the respx_mock fixture, mockers and removed APIs, then what changes coming from pytest-httpx2, respx2, a vendored copy of RESPX or httpx aliased to httpx2."
---

# Migrate from RESPX

httpx2-respx keeps RESPX's API: routes, patterns, side effects and the call history work
as they do in RESPX. What changes is the package, the library it mocks, and what RESPX
had deprecated.

## Install and import

``` console
$ pip install httpx2-respx
```

httpx2-respx requires Python 3.10+ and httpx2 2.0.0+.

Import `httpx2_respx` where you imported `respx`, and `httpx2` where you imported `httpx`:

``` python
# Previously
import httpx
import respx

# Now
import httpx2
import httpx2_respx
```

Routes and side effects receive an `httpx2.Request`, and return an `httpx2.Response`.

## pytest

The `respx_mock` fixture and the `respx` marker keep their names. The pytest plugin
registers as `httpx2_respx`, so httpx2-respx installs next to RESPX. With both installed,
both plugins define `respx_mock`: disable RESPX's to get httpx2-respx's.

``` console
$ pytest -p no:respx
```

A request that no route matches fails a `respx_mock` test with `pytest.fail`, where RESPX
raised `AllMockedAssertionError`. A client that turns every `Exception` of its transport
into an error of its own hid that one, and a test expecting the client's error passed. A
test that expects `AllMockedAssertionError` from `respx_mock` now fails: there, use
`httpx2_respx.mock` as a decorator or context manager, which still raises it.

## Mockers

The default mocker, now named `httpcore2`, patches httpcore2's connections, connection
pools and proxies. The `httpx2` mocker patches the transport of httpx2's clients.
`httpcore` and `httpx` still name them.

``` python
# Previously
@respx.mock(using="httpx")

# Now
@httpx2_respx.mock(using="httpx2")
```

A `using=` name, or a `DEFAULT_MOCKER`, that no mocker has raises `ValueError`, where RESPX
patched nothing and let the requests reach the network.

## MockTransport

`respx.MockTransport`, deprecated since RESPX 0.18.0, is gone. Give a router's `handler`, or
`async_handler`, to `httpx2.MockTransport`, as in
[Mock without patching httpx2](guide.md#mock-without-patching-httpx2), or use
`httpx2_respx.mock` to assert that every route was called.

``` python
# Previously
transport = respx.MockTransport(router=router)

# Now
transport = httpx2.MockTransport(router.handler)
```

## session_event_loop

The `session_event_loop` fixture is gone: its `asyncio.get_event_loop_policy()` is
deprecated since Python 3.14. Give a session scoped async fixture `pytest-asyncio`'s
`loop_scope="session"` instead, as in [Custom Fixtures](examples.md#custom-fixtures).

## Coming from RESPX on httpx2

A project that already runs on httpx2 may have kept RESPX working with one of the setups
below. With httpx2-respx installed, each setup comes out or changes as shown. `import respx`
becomes `import httpx2_respx`, as in [Install and import](#install-and-import).

### pytest-httpx2

pytest-httpx2 bridged RESPX to httpx2 during the transition. Its `httpx2_mock` fixture
becomes `respx_mock`, and its `httpx2` marker becomes `respx`:

``` python
# Previously
@pytest.mark.httpx2(base_url="https://example.org")
def test_users(httpx2_mock):
    httpx2_mock.get("/users/").respond(json=[])
    assert httpx2.get("https://example.org/users/").json() == []


# Now
@pytest.mark.respx(base_url="https://example.org")
def test_users(respx_mock):
    respx_mock.get("/users/").respond(json=[])
    assert httpx2.get("https://example.org/users/").json() == []
```

Then uninstall pytest-httpx2, and remove what served it, such as `-p pytest_httpx2` in
your pytest options or a `respx_mock` fixture that returned `httpx2_mock`. httpx2-respx's
plugin loads on its own; when `PYTEST_DISABLE_PLUGIN_AUTOLOAD` is set, name it with
`-p httpx2_respx`.

Tests can move one module at a time: while pytest-httpx2 is installed, `httpx2_mock` and
`respx_mock` work in the same run, given `-p no:respx` as in
[RESPX installed by another dependency](#respx-installed-by-another-dependency).

#### Routes that are never called

`httpx2_mock` gives every test a new router, which fails the test when one of its routes
was never called. `respx_mock` gives a new router, with the same check, only to a test that
has a `respx` marker. Without a marker it hands out the global router, which skips the
check. A test that moves from `httpx2_mock` to `respx_mock`, or loses a `respx_mock`
fixture that returned `httpx2_mock`, then passes with a route it never calls.

Turn the check back on for a module with the marker:

``` python
pytestmark = pytest.mark.respx(assert_all_called=True)
```

Or for every test, with a hook in your `conftest.py` that gives the marker to each test
that has none:

``` python
# conftest.py
import pytest


def pytest_collection_modifyitems(items):
    for item in items:
        if item.get_closest_marker("respx") is None:
            item.add_marker(pytest.mark.respx(assert_all_called=True))
```

The plugin's `respx_mock` stays in charge, so a request that no route matches still fails
the test, even through a client that catches every exception, and
`@pytest.mark.respx(assert_all_called=False)` turns the check off for one test.

To change only the imports at first, the same hook can read pytest-httpx2's `httpx2`
marker, and an `httpx2_mock` fixture can hand out `respx_mock`; the rename can come later.
Register the `httpx2` marker, as pytest-httpx2 did:

``` python
# conftest.py
import pytest


def pytest_configure(config):
    config.addinivalue_line("markers", "httpx2: configure the httpx2_mock fixture")


def pytest_collection_modifyitems(items):
    for item in items:
        if item.get_closest_marker("respx") is None:
            marker = item.get_closest_marker("httpx2")
            settings = {"assert_all_called": True, **(marker.kwargs if marker else {})}
            item.add_marker(pytest.mark.respx(**settings))


@pytest.fixture
def httpx2_mock(respx_mock):
    return respx_mock
```

### DEFAULT_MOCKER set to httpcore2

`httpcore2` is httpx2-respx's default mocker, so remove the line that set RESPX's
`DEFAULT_MOCKER` to it, and any version check around it:

``` python
# Previously
respx.mocks.DEFAULT_MOCKER = "httpcore2"


@respx.mock
def test_users():
    respx.get("https://example.org/users/").respond(json=[])
    assert httpx2.get("https://example.org/users/").json() == []


# Now
@httpx2_respx.mock
def test_users():
    httpx2_respx.get("https://example.org/users/").respond(json=[])
    assert httpx2.get("https://example.org/users/").json() == []
```

### httpcore2 classes added to RESPX's mocker

Remove a `pytest_configure` hook that adds httpcore2's classes to RESPX's `HTTPCoreMocker`,
and any test that pins those targets: httpx2-respx's default mocker patches these classes,
as in [Mockers](#mockers), for sync and async clients.

``` python
# Previously, in conftest.py
from respx.mocks import HTTPCoreMocker


def pytest_configure(config):
    HTTPCoreMocker.add_targets(
        "httpcore2._sync.connection_pool.ConnectionPool",
        "httpcore2._async.connection_pool.AsyncConnectionPool",
    )


# Now, with no hook
async def test_users(respx_mock):
    respx_mock.get("https://example.org/users/").respond(json=[])
    async with httpx2.AsyncClient() as client:
        response = await client.get("https://example.org/users/")
    assert response.json() == []
```

### httpx aliased to httpx2

httpx2-respx imports httpx2 and httpcore2 under their own names, so it does not need
`import httpx` to load httpx2, whether through `httpx2.alias_httpx()` or a `sys.modules`
entry. When only RESPX needed that alias, remove it along with the early pytest plugin
that set it, and any stub package written so type checkers accept `import httpx`. Tests
then write `httpx2` where they wrote `httpx`:

``` python
# Previously, with httpx aliased to httpx2
@respx.mock
def test_users():
    respx.get("https://example.org/users/").mock(return_value=httpx.Response(204))
    assert httpx.get("https://example.org/users/").status_code == 204


# Now
@httpx2_respx.mock
def test_users():
    httpx2_respx.get("https://example.org/users/").mock(
        return_value=httpx2.Response(204)
    )
    assert httpx2.get("https://example.org/users/").status_code == 204
```

Keep the alias when the application relies on it too, such as through a library that
still imports `httpx`: removing it there is not safe. httpx2-respx works with the alias in
place, and mocks that library's requests through it. Without the alias, the library loads
httpx itself, whose requests httpx2-respx does not mock, or fails to import when httpx is
not installed.

### Responses built for RESPX's checks

Routes and side effects that build an `httpx.Response`, or RESPX's `MockResponse`, to pass
RESPX's checks now build an `httpx2.Response`, or `httpx2_respx.MockResponse`, which
subclasses it. Side effects receive an `httpx2.Request` and the router is an
`httpx2_respx.MockRouter`, so the `Any` annotations and `# type: ignore` comments written
around the mismatch can go:

``` python
# Previously
def list_users(request: Any) -> Any:
    return httpx.Response(200, json=[])


def test_users(httpx2_mock: Any) -> None:
    httpx2_mock.get("https://example.org/users/").mock(side_effect=list_users)
    httpx2_mock.get("https://example.org/teams/").mock(
        return_value=respx.MockResponse(200, json=[]),
    )
    assert httpx2.get("https://example.org/users/").json() == []
    assert httpx2.get("https://example.org/teams/").json() == []


# Now
def list_users(request: httpx2.Request) -> httpx2.Response:
    return httpx2.Response(200, json=[])


def test_users(respx_mock: httpx2_respx.MockRouter) -> None:
    respx_mock.get("https://example.org/users/").mock(side_effect=list_users)
    respx_mock.get("https://example.org/teams/").mock(
        return_value=httpx2_respx.MockResponse(200, json=[]),
    )
    assert httpx2.get("https://example.org/users/").json() == []
    assert httpx2.get("https://example.org/teams/").json() == []
```

An `httpx.Response` left behind raises a `TypeError` that names `httpx2.Response`.

### A vendored copy of RESPX

Delete the copy, and the `pytest_plugins` entry or `-p` option that loaded its plugin.
Install httpx2-respx, whose plugin loads on its own, and import it where you imported the
copy:

``` python
# Previously
from tests.vendor import respx

# Now
import httpx2_respx
```

If the copy changed more than the move to httpx2 needed, check that httpx2-respx covers
those changes before deleting it. A copy that renamed the `respx_mock` fixture and the
`respx` marker to `respx2_mock` and `respx2` moves as in [respx2](#respx2).

### respx2

[respx2](https://github.com/ods/respx2), published on PyPI as `respx2`, is another fork of
RESPX 0.23.1 for httpx2. It names its package, its pytest plugin, its fixture and its
marker after `respx2`, where httpx2-respx keeps RESPX's `respx_mock` fixture and `respx`
marker. Its names, and those of a vendored copy of RESPX renamed the same way, such as one
under `tests/respx2`, become:

| respx2 | httpx2-respx |
| --- | --- |
| `pip install respx2` | `pip install httpx2-respx` |
| `import respx2`, or `from tests import respx2` | `import httpx2_respx` |
| `respx2.models` and its other modules, except `respx2.transports.MockTransport` and `respx2.fixtures` | The same modules of `httpx2_respx`, such as `httpx2_respx.models` |
| The `respx2_mock` fixture | `respx_mock` |
| The `respx2` marker | `respx` |
| The `respx2` plugin, as in `-p respx2` | `httpx2_respx`, as in `-p httpx2_respx` |
| `pytest_plugins = ["tests.respx2.plugin"]` | Nothing: httpx2-respx's plugin loads on its own |
| The `httpx2` and `httpcore2` mockers | The same names |
| `respx2.transports.MockTransport` | `httpx2.MockTransport`, as in [MockTransport](#mocktransport) |
| `respx2.fixtures` and its `session_event_loop` | None, as in [session_event_loop](#session_event_loop) |

``` python
# Previously
@pytest.mark.respx2(base_url="https://example.org")
def test_users(respx2_mock: respx2.MockRouter) -> None:
    respx2_mock.get("/users/").respond(json=[])
    assert httpx2.get("https://example.org/users/").json() == []


# Now
@pytest.mark.respx(base_url="https://example.org")
def test_users(respx_mock: httpx2_respx.MockRouter) -> None:
    respx_mock.get("/users/").respond(json=[])
    assert httpx2.get("https://example.org/users/").json() == []
```

`respx_mock` hands out routers as `respx2_mock` did: the global router to a test without a
marker, and a new router, configured by the marker, to a test with one. A request that no
route matches fails a `respx_mock` test with `pytest.fail`, where `respx2_mock` raised
`AllMockedAssertionError`, as in [pytest](#pytest).

respx2's plugin and httpx2-respx's define fixtures and markers of different names, so
respx2, or the copy, can stay installed while the tests move one module at a time, with no
`-p` option. Once no test uses `respx2_mock`, uninstall respx2 or delete the copy.

### RESPX installed by another dependency

When another dependency installs RESPX, pytest-httpx2 among them, RESPX's pytest plugin
loads next to httpx2-respx's, and both define the `respx_mock` fixture and the `respx`
marker. A test can then get RESPX's `respx_mock`, which does not patch httpx2, and send
its requests to the network. Keep `-p no:respx` in your pytest options, or add it. It turns
off RESPX's plugin only: httpx2-respx's registers as `httpx2_respx` and stays on.

``` toml
# pyproject.toml
[tool.pytest.ini_options]
addopts = ["-p", "no:respx"]
```

Once nothing installs RESPX, the option does nothing and can go.
