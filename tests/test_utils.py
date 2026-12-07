import functools
from datetime import datetime, timezone

import pytest

from httpx2_respx.utils import SetCookie, get_arg_spec


class TestSetCookie:
    def test_can_render_all_attributes(self) -> None:
        expires = datetime.fromtimestamp(0, tz=timezone.utc)
        cookie = SetCookie(
            "foo",
            value="bar",
            path="/",
            domain=".example.com",
            expires=expires,
            max_age=44,
            http_only=True,
            same_site="None",
            partitioned=True,
        )
        assert cookie == (
            "Set-Cookie",
            (
                "foo=bar; "
                "Path=/; "
                "Domain=.example.com; "
                "Expires=Thu, 01 Jan 1970 00:00:00 GMT; "
                "Max-Age=44; "
                "HttpOnly; "
                "SameSite=None; "
                "Secure; "
                "Partitioned"
            ),
        )


class TestGetArgSpec:
    def test_returns_positional_args_and_defaults(self) -> None:
        def func(a, /, b, c=3, *args, d, e=5, **kwargs):  # pragma: nocover
            ...

        arg_spec = get_arg_spec(func)
        assert arg_spec.args == ["a", "b", "c"]
        assert arg_spec.defaults == (3,)

    def test_returns_none_defaults_without_defaults(self) -> None:
        def func(a, b):  # pragma: nocover
            ...

        assert get_arg_spec(func).defaults is None

    def test_does_not_follow_wrapped(self) -> None:
        def inner(a, respx_mock=None):  # pragma: nocover
            ...

        @functools.wraps(inner)
        def wrapper(*args, **kwargs):  # pragma: nocover
            ...

        assert get_arg_spec(wrapper).args == []

    def test_keeps_the_first_parameter_of_a_bound_method(self) -> None:
        class Transport:
            def handle_request(self, request):  # pragma: nocover
                ...

        assert get_arg_spec(Transport().handle_request).args == ["self", "request"]

    def test_raises_type_error_on_unsupported_callable(self) -> None:
        with pytest.raises(TypeError, match="unsupported callable"):
            get_arg_spec(object())  # type: ignore[arg-type]
