import sys
from typing import TYPE_CHECKING

import httpx
import pytest

import respx

if TYPE_CHECKING:
    from respx.models import Route  # pragma: nocover
    from respx.router import MockRouter  # pragma: nocover

pytestmark = pytest.mark.skipif(
    sys.version_info < (3, 14),
    reason="Annotations are evaluated lazily from Python 3.14 on (PEP 649)",
)


def test_decorated_function_annotated_with_type_checking_only_name() -> (
    None
):  # pragma: nocover
    @respx.mock
    def fetch(respx_mock: MockRouter) -> httpx.Response:
        respx_mock.get("https://foo.bar/") % 204
        return httpx.get("https://foo.bar/")

    assert fetch().status_code == 204


def test_side_effect_annotated_with_type_checking_only_name() -> (
    None
):  # pragma: nocover
    def side_effect(request: httpx.Request, route: Route) -> httpx.Response:
        return httpx.Response(200, json={"route": route.name})

    with respx.mock:
        respx.get("https://foo.bar/", name="foobar").mock(side_effect=side_effect)
        response = httpx.get("https://foo.bar/")

    assert response.json() == {"route": "foobar"}
