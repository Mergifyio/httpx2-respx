import sys
from typing import TYPE_CHECKING

import httpx2
import pytest

import httpx2_respx as respx

if TYPE_CHECKING:
    from httpx2_respx.models import Route  # pragma: nocover
    from httpx2_respx.router import MockRouter  # pragma: nocover

pytestmark = pytest.mark.skipif(
    sys.version_info < (3, 14),
    reason="Annotations are evaluated lazily from Python 3.14 on (PEP 649)",
)


def test_decorated_function_annotated_with_type_checking_only_name() -> (
    None
):  # pragma: nocover
    @respx.mock
    def fetch(respx_mock: MockRouter) -> httpx2.Response:
        respx_mock.get("https://foo.bar/") % 204
        return httpx2.get("https://foo.bar/")

    assert fetch().status_code == 204


def test_side_effect_annotated_with_type_checking_only_name() -> (
    None
):  # pragma: nocover
    def side_effect(request: httpx2.Request, route: Route) -> httpx2.Response:
        return httpx2.Response(200, json={"route": route.name})

    with respx.mock:
        respx.get("https://foo.bar/", name="foobar").mock(side_effect=side_effect)
        response = httpx2.get("https://foo.bar/")

    assert response.json() == {"route": "foobar"}
