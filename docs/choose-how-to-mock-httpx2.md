---
title: "Mock httpx2 in pytest: httpx2-respx, respx2, pytest-httpx2, httpx2-pytest or MockTransport"
description: "What httpx2-respx, respx2, pytest-httpx2, httpx2-pytest and a hand-written httpx2.MockTransport each do, what they install, and which mistakes in a test each one fails."
---

# Choose how to mock httpx2

Tests of code that sends its requests with [httpx2](https://pydantic.dev/docs/httpx2/get-started/)
can mock them with httpx2-respx, [respx2](https://github.com/ods/respx2),
[pytest-httpx2](https://github.com/lundberg/pytest-httpx2),
[httpx2-pytest](https://github.com/angryfoxx/httpx2-pytest), or a handler of their own given
to httpx2's [`MockTransport`](https://pydantic.dev/docs/httpx2/advanced/transports/#mock-transports).
This page describes respx2 2.0.0, pytest-httpx2 1.0.0 and httpx2-pytest 2.0.0.

Tests written for RESPX, pytest-httpx2 or respx2 keep their routes with httpx2-respx, and its
`respx_mock` fixture keeps RESPX's name: [Migrate from RESPX](migrate-from-respx.md) lists what
changes. Tests written for [pytest-httpx](https://github.com/Colin-b/pytest_httpx)'s
`httpx_mock` keep their API with httpx2-pytest.

| | httpx2-respx | respx2 | pytest-httpx2 | httpx2-pytest | A hand-written `MockTransport` |
| --- | --- | --- | --- | --- | --- |
| Mocks with | RESPX's routes | RESPX's routes | RESPX's routes, on httpx's types | pytest-httpx's `add_response` | Your handler |
| pytest fixture and marker | `respx_mock`, `respx` | `respx2_mock`, `respx2` | `httpx2_mock`, `httpx2` | `httpx2_mock`, `httpx2_mock` | Your own |
| Mocks the requests of | Every httpx2 client | Every httpx2 client | Every httpx2 client | Every httpx2 client | The clients built with the transport |
| A request no mock matches | Fails the test | Raises `AllMockedAssertionError` | Raises `AllMockedAssertionError` | Raises `httpx2.TimeoutException`, and fails the test at teardown | Gets your handler's fallback |
| A mock no request used | Fails a test with a `respx` marker | Fails a test with a `respx2` marker | Fails the test | Fails the test | Goes unnoticed |
| Requires | Python 3.10+ | Python 3.11+ | Python 3.10+, and RESPX, which installs httpx and httpcore | Python 3.10+, and pytest 9 | httpx2 alone |

## httpx2-respx

httpx2-respx is a fork of [RESPX](https://github.com/lundberg/respx) 0.23.1 for httpx2,
maintained by [Mergify](https://mergify.com). A test adds routes that match requests by
method, URL, query parameters, headers, cookies or body, and gives each a response, an
exception or a function to call. The `respx_mock` fixture, and the `httpx2_respx.mock`
decorator and context manager, patch httpcore2: every httpx2 client is mocked, the ones the
code under test builds itself included. Each route records the requests it matched, for the
test to assert on.

Under `respx_mock`, a request no route matches fails the test with `pytest.fail`, even when
the code under test catches every exception its client raises. With a `respx` marker, a route
no request called fails the test too. httpx2-respx installs httpx2 alone, with no httpx or
httpcore.

## respx2

[respx2](https://github.com/ods/respx2) is another fork of RESPX 0.23.1 for httpx2. Its routes
work as httpx2-respx's, under names of its own: `import respx2`, the `respx2_mock` fixture and
the `respx2` marker. It requires Python 3.11+.

A request no route matches raises `AllMockedAssertionError`, an `AssertionError`, from the
client. Code that catches every `Exception` its client raises turns it into an error of its
own, and a test expecting that error passes. [respx2](migrate-from-respx.md#respx2) maps its
names onto httpx2-respx's.

## pytest-httpx2

[pytest-httpx2](https://github.com/lundberg/pytest-httpx2), by RESPX's author, runs RESPX
itself on httpx2. Its `httpx2_mock` fixture gives each test a new RESPX router, configured by
its `httpx2` marker, that patches httpcore2 and fails the test on a route no request called. A
request no route matches raises `AllMockedAssertionError`, as with respx2.

RESPX's routes take httpx's `Request` and `Response`, not httpx2's: a route given an
`httpx2.Response` raises `TypeError`, and RESPX keeps httpx and httpcore installed next to
httpx2. RESPX's pytest plugin comes with it, whose `respx_mock` fixture mocks httpx, not
httpx2. [pytest-httpx2](migrate-from-respx.md#pytest-httpx2) shows what its fixture and marker
become with httpx2-respx.

## httpx2-pytest

[httpx2-pytest](https://github.com/angryfoxx/httpx2-pytest) is a fork of
[pytest-httpx](https://github.com/Colin-b/pytest_httpx) for httpx2. Its `httpx2_mock` fixture
keeps pytest-httpx's API: `add_response`, `add_callback` and `add_exception` register what to
answer, and `get_requests` returns the requests sent. Its `httpx2_mock` marker configures it.
It patches the transports of httpx2's clients, `httpx2.HTTPTransport` and
`httpx2.AsyncHTTPTransport`. A registered response answers one request, unless registered with
`is_reusable=True`.

A request no response matches raises `httpx2.TimeoutException`. At the test's teardown, the
fixture fails on any such request, even one the code under test caught, and on any response no
request used. It requires pytest 9.

It installs a module named `pytest_httpx2`, as pytest-httpx2 does, and both define an
`httpx2_mock` fixture: install one or the other.

## A hand-written MockTransport

httpx2's [`MockTransport`](https://pydantic.dev/docs/httpx2/advanced/transports/#mock-transports)
sends each request of a client to a function that returns its response, and needs nothing
besides httpx2. It mocks only the clients built with it: a client the code under test builds
itself sends its requests to the network, unless the test patches `httpx2.AsyncClient` and
the like to give it the transport. The handler matches requests with conditions of its own, and
keeps the requests it saw in a list of its own if the test needs them.

## What httpx2-respx checks that a hand-written MockTransport does not

Take code that lists users through the client it is given:

``` python
def list_users(client: httpx2.Client) -> list[dict]:
    response = client.get("/users/")
    if response.status_code == 404:
        return []
    response.raise_for_status()
    return response.json()
```

A test with a hand-written handler:

``` python
def handler(request: httpx2.Request) -> httpx2.Response:
    if request.method == "GET" and request.url.path == "/users/":
        return httpx2.Response(200, json=[])
    return httpx2.Response(404)


def test_users():
    transport = httpx2.MockTransport(handler)
    with httpx2.Client(base_url="https://example.org", transport=transport) as client:
        assert list_users(client) == []
```

The same test with httpx2-respx:

``` python
@pytest.mark.respx(base_url="https://example.org")
def test_users(respx_mock):
    respx_mock.get("/users/").respond(json=[])
    with httpx2.Client(base_url="https://example.org") as client:
        assert list_users(client) == []
```

Both pass. Change `list_users` to request `/user/` and the first test still passes: the handler
answers 404, which `list_users` turns into `[]`. The second fails on that request, which no route
matches, and again at teardown on the route for `/users/`, which no request called.

httpx2-respx checks what a handler leaves to the test:

* **A request no route matches fails the test.** Under `respx_mock`, it fails with
  `pytest.fail`, which code that catches every `Exception` of its client cannot turn into a
  result the test expects. A handler answers it with its fallback, or raises an exception that
  such code catches.
* **A route no request called fails the test**, with a `respx` marker, or with
  `httpx2_respx.mock` given settings. A handler keeps no record of the conditions that matched.
* **Every httpx2 client is mocked.** The routes catch the requests of a client the code under
  test builds itself, with no `transport=` to pass and no `httpx2.AsyncClient` to patch, and a
  request of that client that no route matches fails the test before it reaches the network.
* **Each route records its calls.** `route.called`, `route.call_count` and
  `route.calls.last.request` assert on what the code sent, where a handler appends to a list of
  its own.

A test that keeps its own transport can still use httpx2-respx's routes: give a router's
`handler` to `httpx2.MockTransport`, as in
[Mock without patching httpx2](guide.md#mock-without-patching-httpx2). A request no route
matches then raises `AllMockedAssertionError`, and `router.assert_all_called()` checks the
routes when the test calls it.
