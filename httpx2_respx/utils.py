import email
import inspect
import sys
from collections import defaultdict
from collections.abc import Callable, Iterable
from datetime import MAXYEAR, datetime, timezone
from email.message import Message
from email.utils import format_datetime
from typing import (
    Any,
    Literal,
    NamedTuple,
    TypeVar,
    cast,
)
from urllib.parse import parse_qsl

import httpx2

if sys.version_info >= (3, 14):  # pragma: nocover
    import annotationlib

    # Annotations are evaluated lazily (PEP 649): leave a name imported only
    # for type checking unresolved instead of raising NameError.
    _SIGNATURE_OPTIONS: dict[str, Any] = {
        "annotation_format": annotationlib.Format.FORWARDREF
    }
else:  # pragma: nocover
    _SIGNATURE_OPTIONS: dict[str, Any] = {}


class MultiItems(defaultdict[str, tuple[Any, ...]]):
    def __init__(self, values: Iterable[tuple[str, Any]] | None = None) -> None:
        super().__init__(tuple)
        if values is not None:
            for key, value in values:
                if isinstance(value, (tuple, list)):
                    self[key] += tuple(value)  # Convert list to tuple and extend
                else:
                    self[key] += (value,)  # Extend with value

    def get_list(self, key: str) -> list[Any]:
        return list(self[key])

    def multi_items(self) -> list[tuple[str, str]]:
        return [(key, value) for key, values in self.items() for value in values]

    def append(self, key: str, value: Any) -> None:
        self[key] += (value,)


def _parse_multipart_form_data(
    content: bytes, *, content_type: str, encoding: str
) -> tuple[MultiItems, MultiItems]:
    form_data = b"\r\n".join(
        (
            b"MIME-Version: 1.0",
            b"Content-Type: " + content_type.encode(encoding),
            b"\r\n" + content,
        )
    )
    data = MultiItems()
    files = MultiItems()
    for payload in email.message_from_bytes(form_data).get_payload():
        payload = cast(Message, payload)
        name = payload.get_param("name", header="Content-Disposition")
        assert isinstance(name, str)
        filename = payload.get_filename()
        value = payload.get_payload(decode=True)
        assert isinstance(value, bytes)
        # Servers read a part without a filename as a field
        text = _decode_field(payload, value) if filename is None else None
        if text is None:
            files.append(name, (filename, value))
        else:
            data.append(name, text)

    return data, files


def _decode_field(payload: Message, value: bytes) -> str | None:
    try:
        return value.decode(payload.get_content_charset() or "utf-8")
    except (LookupError, UnicodeError):  # an unknown charset, or bytes outside it
        return None


def _parse_urlencoded_data(content: bytes, *, encoding: str) -> MultiItems:
    return MultiItems(
        (key, value)
        for key, value in parse_qsl(content.decode(encoding), keep_blank_values=True)
    )


def decode_data(request: httpx2.Request) -> tuple[MultiItems, MultiItems]:
    content = request.read()
    content_type = request.headers.get("Content-Type", "")

    if content_type.startswith("multipart/form-data"):
        data, files = _parse_multipart_form_data(
            content,
            content_type=content_type,
            encoding=request.headers.encoding,
        )
    else:
        data = _parse_urlencoded_data(
            content,
            encoding=request.headers.encoding,
        )
        files = MultiItems()

    return data, files


Self = TypeVar("Self", bound="SetCookie")


class SetCookie(
    NamedTuple(
        "SetCookie",
        [
            ("header_name", Literal["Set-Cookie"]),
            ("header_value", str),
        ],
    )
):
    def __new__(
        cls: type[Self],
        name: str,
        value: str,
        *,
        path: str | None = None,
        domain: str | None = None,
        expires: str | datetime | None = None,
        max_age: int | None = None,
        http_only: bool = False,
        same_site: Literal["Strict", "Lax", "None"] | None = None,
        secure: bool = False,
        partitioned: bool = False,
    ) -> Self:
        """
        https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Set-Cookie#syntax
        """
        attrs: dict[str, str | bool] = {name: value}
        if path is not None:
            attrs["Path"] = path
        if domain is not None:
            attrs["Domain"] = domain
        if expires is not None:
            if isinstance(expires, datetime):  # pragma: no branch
                if expires.utcoffset() is None:
                    expires = expires.replace(tzinfo=timezone.utc)
                try:
                    expires = expires.astimezone(timezone.utc)
                except OverflowError:
                    expires = (
                        datetime.max.replace(tzinfo=timezone.utc)
                        if expires.year == MAXYEAR
                        else datetime.min.replace(tzinfo=timezone.utc)
                    )
                expires = format_datetime(expires, usegmt=True)
            attrs["Expires"] = expires
        if max_age is not None:
            attrs["Max-Age"] = str(max_age)
        if http_only:
            attrs["HttpOnly"] = True
        if same_site is not None:
            attrs["SameSite"] = same_site
            if same_site == "None":  # pragma: no branch
                secure = True
        if secure:
            attrs["Secure"] = True
        if partitioned:
            attrs["Partitioned"] = True

        string = "; ".join(
            _name if _value is True else f"{_name}={_value}"
            for _name, _value in attrs.items()
        )
        self = super().__new__(cls, "Set-Cookie", string)
        return self


class ArgSpec(NamedTuple):
    args: list[str]
    defaults: tuple[Any, ...] | None


def get_arg_spec(func: Callable[..., Any]) -> ArgSpec:
    """
    Return the positional parameters and defaults of a callable without
    evaluating its annotations. Like inspect.getfullargspec(), it does not
    follow __wrapped__, and keeps a bound method's first parameter.
    """
    try:
        signature = inspect.signature(
            func.__func__ if inspect.ismethod(func) else func,
            follow_wrapped=False,
            **_SIGNATURE_OPTIONS,
        )
    except Exception as error:
        raise TypeError("unsupported callable") from error

    positional = [
        parameter
        for parameter in signature.parameters.values()
        if parameter.kind
        in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
    ]
    defaults = tuple(
        parameter.default
        for parameter in positional
        if parameter.default is not inspect.Parameter.empty
    )
    return ArgSpec([parameter.name for parameter in positional], defaults or None)
