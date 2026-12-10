from textwrap import dedent

INI = """
[pytest]
asyncio_mode = auto
asyncio_default_fixture_loop_scope = session
"""

# A client that turns every error of its transport into one of its own, as
# some SDKs do: an AllMockedAssertionError would come out as a ClientError.
CLIENT = """
import httpx2
import pytest

import httpx2_respx
from httpx2_respx.models import AllMockedAssertionError


class ClientError(Exception):
    pass


def get(url):
    try:
        return httpx2.get(url)
    except Exception as error:
        raise ClientError() from error


async def async_get(url):
    try:
        async with httpx2.AsyncClient() as client:
            return await client.get(url)
    except Exception as error:
        raise ClientError() from error


def get_or_none(url):
    try:
        return httpx2.get(url)
    except Exception:
        return None
"""


def test_respx_mock_fixture(testdir):
    testdir.makepyfile(
        """
        import httpx2
        import pytest

        @pytest.fixture
        def some_fixture():
            yield "foobar"

        def test_plain_fixture(respx_mock):
            route = respx_mock.get("https://foo.bar/") % 204
            response = httpx2.get("https://foo.bar/")
            assert response.status_code == 204


        @pytest.mark.respx(base_url="https://foo.bar", assert_all_mocked=False)
        def test_marked_fixture(respx_mock):
            route = respx_mock.get("/") % 204
            response = httpx2.get("https://foo.bar/")
            assert response.status_code == 204
            response = httpx2.get("https://example.org/")
            assert response.status_code == 200


        def test_with_extra_fixture(respx_mock, some_fixture):
            import httpx2_respx as respx
            assert isinstance(respx_mock, respx.Router)
            assert some_fixture == "foobar"


        @pytest.mark.respx(assert_all_mocked=False)
        def test_marked_with_extra_fixture(respx_mock, some_fixture):
            import httpx2_respx as respx
            assert isinstance(respx_mock, respx.Router)
            assert some_fixture == "foobar"
        """
    )
    testdir.makeini(
        dedent(
            """
            [pytest]
            asyncio-mode = auto
            asyncio_default_fixture_loop_scope = session
            """
        )
    )
    result = testdir.runpytest("-p", "httpx2_respx")
    result.assert_outcomes(passed=4)


def test_respx_mock_fixture_fails_test_on_not_mocked_request(pytester):
    pytester.makepyfile(
        CLIENT
        + dedent(
            """
            def test_fixture(respx_mock):
                with pytest.raises(ClientError):
                    get("https://foo.bar/")


            @pytest.mark.respx(base_url="https://example.org")
            def test_marked_fixture(respx_mock):
                with pytest.raises(ClientError):
                    get("https://foo.bar/")


            async def test_async_fixture(respx_mock):
                with pytest.raises(ClientError):
                    await async_get("https://foo.bar/")


            @pytest.mark.respx(using="httpx2")
            async def test_async_marked_fixture(respx_mock):
                with pytest.raises(ClientError):
                    await async_get("https://foo.bar/")


            def test_swallowed(respx_mock):
                assert get_or_none("https://foo.bar/") is None
            """
        )
    )
    pytester.makeini(INI)
    result = pytester.runpytest("-p", "httpx2_respx", "-vv")
    result.assert_outcomes(failed=5)
    result.stdout.fnmatch_lines(
        [
            f"FAILED *::{name} - Failed: "
            "RESPX: <Request('GET', 'https://foo.bar/')> not mocked!"
            for name in [
                "test_fixture",
                "test_marked_fixture",
                "test_async_fixture",
                "test_async_marked_fixture",
                "test_swallowed",
            ]
        ]
    )


def test_respx_mock_fixture_keeps_not_mocked_request_handling(pytester):
    pytester.makepyfile(
        CLIENT
        + dedent(
            """
            @pytest.mark.respx(assert_all_mocked=False)
            def test_auto_mocked(respx_mock):
                assert get("https://foo.bar/").status_code == 200


            def test_mocked_by_another_router(respx_mock):
                with httpx2_respx.mock(base_url="https://foo.bar") as router:
                    router.get("/") % 204
                    assert get("https://foo.bar/").status_code == 204


            def test_router_as_transport(respx_mock):
                router = httpx2_respx.Router()
                client = httpx2.Client(transport=httpx2.MockTransport(router.handler))
                with pytest.raises(AllMockedAssertionError, match="not mocked!"):
                    client.get("https://foo.bar/")


            @httpx2_respx.mock
            def test_global_router_after_fixture():
                with pytest.raises(AllMockedAssertionError, match="not mocked!"):
                    httpx2.get("https://foo.bar/")
            """
        )
    )
    pytester.makeini(INI)
    result = pytester.runpytest("-p", "httpx2_respx")
    result.assert_outcomes(passed=4)
