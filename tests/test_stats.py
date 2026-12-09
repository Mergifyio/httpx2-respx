import re

import httpx2
import pytest

import httpx2_respx as respx
from httpx2_respx.router import MockRouter


async def test_named_route():
    async with MockRouter(assert_all_called=False) as respx_mock:
        request = respx_mock.get("https://foo.bar/", name="foobar")
        assert "foobar" not in respx.routes
        assert "foobar" in respx_mock.routes
        assert respx_mock.routes["foobar"] is request
        assert respx_mock["foobar"] is request


@respx.mock
async def backend_test():
    url = "https://foo.bar/1/"
    respx.get(re.compile("https://some.thing"))
    respx.delete("https://some.thing")

    foobar1 = respx.get(url, name="get_foobar") % dict(status_code=202, text="get")
    foobar2 = respx.delete(url, name="del_foobar") % dict(text="del")

    assert foobar1.called == False  # noqa: E712
    assert foobar1.call_count == len(foobar1.calls)
    assert foobar1.call_count == 0
    with pytest.raises(IndexError):
        _ = foobar1.calls.last
    assert respx.calls.call_count == len(respx.calls)
    assert respx.calls.call_count == 0

    with pytest.raises(AssertionError, match="Expected 'respx' to have been called"):
        respx.calls.assert_called_once()

    with pytest.raises(AssertionError, match="Expected '<Route name='get_foobar'"):
        foobar1.calls.assert_called_once()

    async with httpx2.AsyncClient() as client:
        get_response = await client.get(url)
        del_response = await client.delete(url)

    assert foobar1.called == True  # noqa: E712
    assert foobar2.called == True  # noqa: E712
    assert foobar1.call_count == 1
    assert foobar2.call_count == 1
    assert foobar1.calls.call_count == 1

    _request, _response = foobar1.calls[-1]
    assert isinstance(_request, httpx2.Request)
    assert isinstance(_response, httpx2.Response)
    assert foobar1.calls.last.request is _request
    assert foobar1.calls.last.response is _response
    assert _request.method == "GET"
    assert _request.url == url
    assert _response.status_code == get_response.status_code == 202
    assert _response.content == get_response.content == b"get"
    assert tuple(_response.headers.raw) == tuple(get_response.headers.raw)
    assert _response.extensions == get_response.extensions
    assert id(_response) != id(get_response)

    _request, _response = foobar2.calls[-1]
    assert isinstance(_request, httpx2.Request)
    assert isinstance(_response, httpx2.Response)
    assert _request.method == "DELETE"
    assert _request.url == url
    assert _response.status_code == del_response.status_code == 200
    assert _response.content == del_response.content == b"del"
    assert tuple(_response.headers.raw) == tuple(del_response.headers.raw)
    assert _response.extensions == del_response.extensions
    assert id(_response) != id(del_response)

    assert respx.calls.call_count == 2
    assert respx.calls[0] == foobar1.calls[-1]
    assert respx.calls[1] == foobar2.calls[-1]

    assert respx.mock.calls.call_count == 2
    assert respx.calls.call_count == 2

    route = respx.routes["get_foobar"]
    assert route == foobar1
    assert route.name == foobar1.name

    route = respx.routes["del_foobar"]
    assert route == foobar2
    assert route.name == foobar2.name


@pytest.mark.parametrize(
    "refused",
    [
        lambda calls: calls.call_args,
        lambda calls: calls.call_args_list,
        lambda calls: calls.mock_calls,
        lambda calls: calls.method_calls,
        lambda calls: calls.assert_called_with(),
        lambda calls: calls.assert_called_once_with(),
        lambda calls: calls.assert_any_call(),
        lambda calls: calls.assert_has_calls([]),
    ],
)
def test_calls_refuse_call_arguments(refused):
    with respx.mock as respx_mock:
        route = respx_mock.get("https://foo.bar/")
        httpx2.get("https://foo.bar/")

        route.calls.assert_called_once()
        with pytest.raises(NotImplementedError, match=r"calls\.last\.request"):
            refused(route.calls)


def test_calls_reset_mock():
    with respx.mock(assert_all_called=False) as respx_mock:
        route = respx_mock.get("https://foo.bar/")
        httpx2.get("https://foo.bar/")

        route.calls.reset_mock()
        route.calls.assert_not_called()
        assert respx_mock.calls.call_count == 1


def test_calls_count_assertions_list_the_requests():
    with respx.mock as respx_mock:
        route = respx_mock.get("https://foo.bar/")
        with pytest.raises(AssertionError, match=r"0 times\.$"):
            route.calls.assert_called_once()
        httpx2.get("https://foo.bar/")
        httpx2.get("https://foo.bar/?page=2")
        requests = r"\[<Request\('GET', 'https://foo\.bar/'\)>, <Request\('GET', 'https://foo\.bar/\?page=2'\)>\]"
        with pytest.raises(AssertionError, match=rf"2 times\.\nCalls: {requests}\.$"):
            route.calls.assert_called_once()
        with pytest.raises(AssertionError, match=rf"2 times\.\nCalls: {requests}\.$"):
            route.calls.assert_not_called()


def test_calls_refuse_unknown_attributes():
    with pytest.raises(AttributeError, match="was_called"):
        _ = respx.calls.was_called


def test_asyncio():
    import asyncio

    loop = asyncio.new_event_loop()
    try:
        loop.run_until_complete(backend_test())
    finally:
        loop.close()


def test_trio():  # pragma: nocover
    import trio

    trio.run(backend_test)
