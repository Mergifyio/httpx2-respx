import functools
from datetime import datetime, timedelta, timezone

import httpx2
import pytest

from httpx2_respx.utils import SetCookie, decode_data, get_arg_spec


@pytest.mark.parametrize(
    ("content_type", "value", "encoding"),
    [
        ("application/json", '{"language":"한국어"}', "utf-8"),
        ("application/xml", "<language>ko</language>", "utf-8"),
        (
            "application/json; charset=iso-8859-1",
            '{"language":"français"}',
            "iso-8859-1",
        ),
        ("application/json", "", "utf-8"),
        ("text/plain", "한국어", "utf-8"),
        ("application/octet-stream", "placeholder", "utf-8"),
    ],
)
def test_decode_multipart_form_fields(
    content_type: str, value: str, encoding: str
) -> None:
    request = httpx2.Request(
        "POST",
        "https://example.org/upload",
        data={"request_id": "123"},
        files={
            "metadata": (None, value.encode(encoding), content_type),
            "audio": ("speech.wav", b"RIFF", "audio/wav"),
            "transcript": ("transcript.txt", b"hello", "text/plain"),
        },
    )

    data, files = decode_data(request)

    assert data.multi_items() == [("request_id", "123"), ("metadata", value)]
    assert files == {
        "audio": (("speech.wav", b"RIFF"),),
        "transcript": (("transcript.txt", b"hello"),),
    }


@pytest.mark.parametrize(
    "content_type",
    [
        None,
        "application/octet-stream",
        "text/plain",
        "text/plain; charset=x-unknown",
        "text/plain; charset=undefined",
    ],
)
def test_decode_multipart_undecodable_field_is_a_file(content_type: str | None) -> None:
    blob = b"\x89PNG\xff"
    request = httpx2.Request(
        "POST",
        "https://example.org/upload",
        data={"id": "1"},
        files={"blob": (None, blob, content_type)},
    )

    data, files = decode_data(request)

    assert data.multi_items() == [("id", "1")]
    assert files == {"blob": ((None, blob),)}


class TestSetCookie:
    @pytest.mark.parametrize(
        "expires",
        [
            datetime(2099, 12, 31, 19, tzinfo=timezone(timedelta(hours=-5))),
            datetime(
                2100, 1, 1, 5, 30, tzinfo=timezone(timedelta(hours=5, minutes=30))
            ),
            datetime(2100, 1, 1, tzinfo=timezone.utc).replace(tzinfo=None),
            "Fri, 01 Jan 2100 00:00:00 GMT",
        ],
    )
    def test_expires_keeps_its_instant(self, expires: str | datetime) -> None:
        assert SetCookie("foo", "bar", expires=expires) == (
            "Set-Cookie",
            "foo=bar; Expires=Fri, 01 Jan 2100 00:00:00 GMT",
        )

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

    @pytest.mark.parametrize(
        ("expires", "expected"),
        [
            (
                datetime.max.replace(tzinfo=timezone(timedelta(hours=-5))),
                "Fri, 31 Dec 9999 23:59:59 GMT",
            ),
            (
                datetime.min.replace(tzinfo=timezone(timedelta(hours=5))),
                "Mon, 01 Jan 0001 00:00:00 GMT",
            ),
        ],
    )
    def test_expires_past_the_datetime_range(
        self, expires: datetime, expected: str
    ) -> None:
        assert SetCookie("foo", "bar", expires=expires).header_value == (
            f"foo=bar; Expires={expected}"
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
