from collections.abc import Iterator
from typing import cast

import pytest

import httpx2_respx

from .router import MockRouter


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers",
        "respx(assert_all_called=False, assert_all_mocked=False, base_url=...): "
        "configure the respx_mock fixture. "
        "See https://lundberg.github.io/respx/api.html#configuration",
    )


@pytest.fixture
def respx_mock(request: pytest.FixtureRequest) -> Iterator[MockRouter]:
    respx_marker = request.node.get_closest_marker("respx")

    mock_router: MockRouter = (
        httpx2_respx.mock
        if respx_marker is None
        else cast(MockRouter, httpx2_respx.mock(**respx_marker.kwargs))
    )

    # pytest.fail raises an outcome that a client's `except Exception` cannot
    # turn into an error the test expects.
    mock_router._fail_not_mocked = pytest.fail
    try:
        with mock_router:
            yield mock_router
    finally:
        mock_router._fail_not_mocked = None
