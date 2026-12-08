# Migrate from RESPX

httpx2-respx keeps RESPX's API: routes, patterns, side effects and the call history work
as they do in RESPX. What changes is the package, the library it mocks, and what RESPX
had deprecated.

## Install and import

``` console
$ pip install httpx2-respx
```

httpx2-respx requires Python 3.11+ and httpx2 2.16.2+.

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
