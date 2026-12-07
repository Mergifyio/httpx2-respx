import sys
from textwrap import dedent

import pytest

import respx

pytestmark = pytest.mark.skipif(
    sys.version_info < (3, 11), reason="httpx2 requires Python 3.11 or later"
)


def test_context_manager() -> None:  # pragma: nocover
    import httpx2

    with respx.mock:
        route = respx.get("https://foo.bar/") % 204
        response = httpx2.get("https://foo.bar/")

    assert response.status_code == 204
    assert route.called


async def test_async_context_manager() -> None:  # pragma: nocover
    import httpx2

    async with respx.mock:
        route = respx.get("https://foo.bar/") % 204
        async with httpx2.AsyncClient() as client:
            response = await client.get("https://foo.bar/")

    assert response.status_code == 204
    assert route.called


def test_decorator() -> None:  # pragma: nocover
    import httpx2

    @respx.mock
    def fetch(respx_mock):
        respx_mock.get("https://foo.bar/") % 204
        return httpx2.get("https://foo.bar/")

    assert fetch().status_code == 204


async def test_async_decorator() -> None:  # pragma: nocover
    import httpx2

    @respx.mock
    async def fetch(respx_mock):
        respx_mock.get("https://foo.bar/") % 204
        async with httpx2.AsyncClient() as client:
            return await client.get("https://foo.bar/")

    assert (await fetch()).status_code == 204


def test_fixture(pytester: pytest.Pytester) -> None:  # pragma: nocover
    pytester.makepyfile(
        """
        import httpx2

        def test_sync(respx_mock):
            respx_mock.get("https://foo.bar/") % 204
            assert httpx2.get("https://foo.bar/").status_code == 204

        async def test_async(respx_mock):
            respx_mock.get("https://foo.bar/") % 204
            async with httpx2.AsyncClient() as client:
                response = await client.get("https://foo.bar/")
            assert response.status_code == 204
        """
    )
    pytester.makeini(
        dedent(
            """
            [pytest]
            asyncio_mode = auto
            asyncio_default_fixture_loop_scope = session
            """
        )
    )
    result = pytester.runpytest("-p", "respx")
    result.assert_outcomes(passed=2)
