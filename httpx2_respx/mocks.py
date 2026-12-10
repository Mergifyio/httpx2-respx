import inspect
from abc import ABC
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from types import MappingProxyType
from typing import TYPE_CHECKING, Any, ClassVar, NoReturn
from unittest import mock

import httpcore2
import httpx2

from httpx2_respx.patterns import parse_url
from httpx2_respx.utils import ArgSpec, get_arg_spec

from .models import AllMockedAssertionError, PassThrough
from .transports import TryTransport

if TYPE_CHECKING:
    from .router import Router  # pragma: nocover

__all__ = ["Mocker", "HTTPCoreMocker"]


class Mocker(ABC):
    _patches: ClassVar[list["mock._patch[Any]"]]
    name: ClassVar[str]
    aliases: ClassVar[tuple[str, ...]] = ()
    routers: ClassVar[list["Router"]]
    targets: ClassVar[list[str]]
    target_methods: ClassVar[list[str]]

    # Automatically register all the subclasses in this dict
    __registry: ClassVar[dict[str, type["Mocker"]]] = {}
    registry = MappingProxyType(__registry)

    def __init_subclass__(cls) -> None:
        if not getattr(cls, "name", None) or ABC in cls.__bases__:
            return

        # A subclass is not named by its parent's aliases
        names = (cls.name, *cls.__dict__.get("aliases", ()))
        for name in names:
            if name in cls.__registry:
                raise TypeError(
                    "Subclasses of Mocker must define a unique name. "
                    f"{name!r} is already defined as {cls.__registry[name]!r}"
                )

        cls.routers = []
        cls._patches = []
        for name in names:
            cls.__registry[name] = cls

    @classmethod
    def register(cls, router: "Router") -> None:
        cls.routers.append(router)

    @classmethod
    def unregister(cls, router: "Router") -> bool:
        if router in cls.routers:
            cls.routers.remove(router)
            return True
        return False

    @classmethod
    def add_targets(cls, *targets: str) -> None:
        targets = tuple(filter(lambda t: t not in cls.targets, targets))
        if targets:
            cls.targets.extend(targets)
            try:
                cls.restart()
            except BaseException:
                # Patch the targets it had again, as before the call
                del cls.targets[-len(targets) :]
                cls.start()
                raise

    @classmethod
    def remove_targets(cls, *targets: str) -> None:
        targets = tuple(filter(lambda t: t in cls.targets, targets))
        if targets:
            for target in targets:
                cls.targets.remove(target)
            cls.restart()

    @classmethod
    def start(cls) -> None:
        # Ensure we only patch once!
        if cls._patches:
            return

        # Start patching target transports
        try:
            for target in cls.targets:
                patched = False
                for method in cls.target_methods:
                    spec = f"{target}.{method}"
                    patch = mock.patch(spec, spec=True, new_callable=cls.mock)
                    try:
                        patch.start()
                    except (AttributeError, ImportError):
                        # A transport has the sync method or the async one. Python
                        # 3.10 reports a target that does not exist as an ImportError.
                        continue
                    cls._patches.append(patch)
                    patched = True
                if not patched:
                    raise AttributeError(
                        f"The {cls.name!r} mocker cannot patch {target}: it has none "
                        f"of {', '.join(cls.target_methods)}, or does not exist"
                    )
        except BaseException:
            cls.stop(force=True)
            raise

    @classmethod
    def stop(cls, force: bool = False) -> None:
        # Ensure we don't stop patching when registered transports exists
        if cls.routers and not force:
            return

        # Stop patching HTTPX
        while cls._patches:
            patch = cls._patches.pop()
            patch.stop()

    @classmethod
    def restart(cls) -> None:
        # Only stop and start if started
        if cls._patches:  # pragma: nocover
            cls.stop(force=True)
            cls.start()

    @classmethod
    def handler(cls, httpx_request: httpx2.Request) -> httpx2.Response:
        assertion_error = AllMockedAssertionError("RESPX: no router is mocking")
        for router in cls.routers:
            try:
                return router.handler(httpx_request)
            except AllMockedAssertionError as error:
                assertion_error = error
        cls._not_mocked(assertion_error)

    @classmethod
    async def async_handler(cls, httpx_request: httpx2.Request) -> httpx2.Response:
        assertion_error = AllMockedAssertionError("RESPX: no router is mocking")
        for router in cls.routers:
            try:
                return await router.async_handler(httpx_request)
            except AllMockedAssertionError as error:
                assertion_error = error
        cls._not_mocked(assertion_error)

    @classmethod
    def _not_mocked(cls, assertion_error: AllMockedAssertionError) -> NoReturn:
        # After every router: one that fails a request no route matches must not
        # stop a router registered after it from mocking that request.
        for router in cls.routers:
            if router._fail_not_mocked is not None:
                router._fail_not_mocked(str(assertion_error))
        raise assertion_error

    @classmethod
    def mock(cls, spec: Callable[..., Any]) -> Callable[..., Any]:
        raise NotImplementedError()  # pragma: nocover


class HTTPXMocker(Mocker):
    name = "httpx2"
    aliases = ("httpx",)
    targets = [
        "httpx2.Client",
        "httpx2.AsyncClient",
    ]
    target_methods = ["_transport_for_url"]

    @classmethod
    def mock(cls, spec: Callable[..., Any]) -> Callable[..., Any]:
        def _transport_for_url(
            self: httpx2.Client | httpx2.AsyncClient, *args: Any, **kwargs: Any
        ) -> TryTransport:
            handler: Callable[[httpx2.Request], Any] = (
                cls.async_handler
                if inspect.iscoroutinefunction(self.request)
                else cls.handler
            )
            mock_transport = httpx2.MockTransport(handler)
            pass_through_transport = spec(self, *args, **kwargs)
            transport = TryTransport([mock_transport, pass_through_transport])
            return transport

        return _transport_for_url


# The transport requests being passed through, while their original call runs.
# A patched transport that call reaches with one of them, the connection under a
# pool, sends it on unresolved, so that the routers see a request once. A
# request the call makes of its own, a proxy's CONNECT, still reaches them.
_passing_through: ContextVar[tuple[Any, ...]] = ContextVar(
    "httpx2_respx_passing_through", default=()
)


class AbstractRequestMocker(Mocker):
    @classmethod
    def mock(cls, spec: Callable[..., Any]) -> Callable[..., Any]:
        if spec.__name__ not in cls.target_methods:
            # Prevent mocking mock
            return spec

        argspec = get_arg_spec(spec)

        def mock(self: Any, *args: Any, **kwargs: Any) -> Any:
            kwargs = cls._merge_args_and_kwargs(argspec, args, kwargs)
            if cls._is_passing_through(kwargs):
                return spec(self, **kwargs)
            request = cls.to_httpx_request(**kwargs)
            request, kwargs = cls.prepare_sync_request(request, **kwargs)
            response = cls._send_sync_request(
                request, target_spec=spec, instance=self, **kwargs
            )
            return response

        async def amock(self: Any, *args: Any, **kwargs: Any) -> Any:
            kwargs = cls._merge_args_and_kwargs(argspec, args, kwargs)
            if cls._is_passing_through(kwargs):
                return await spec(self, **kwargs)
            request = cls.to_httpx_request(**kwargs)
            request, kwargs = await cls.prepare_async_request(request, **kwargs)
            response = await cls._send_async_request(
                request, target_spec=spec, instance=self, **kwargs
            )
            return response

        return amock if inspect.iscoroutinefunction(spec) else mock

    @classmethod
    def _merge_args_and_kwargs(
        cls, argspec: ArgSpec, args: tuple[Any, ...], kwargs: dict[str, Any]
    ) -> dict[str, Any]:
        arg_names = argspec.args[1:]  # Omit self
        new_kwargs = (
            dict(
                zip(arg_names[-len(argspec.defaults) :], argspec.defaults, strict=False)
            )
            if argspec.defaults
            else dict()
        )
        new_kwargs.update(zip(arg_names, args, strict=False))
        new_kwargs.update(kwargs)
        return new_kwargs

    @classmethod
    def _send_sync_request(
        cls,
        httpx_request: httpx2.Request,
        *,
        target_spec: Callable[..., Any],
        instance: Any,
        **kwargs: Any,
    ) -> Any:
        try:
            httpx_response = cls.handler(httpx_request)
        except PassThrough:
            with cls._passing(kwargs):
                response = target_spec(instance, **kwargs)
        else:
            response = cls.from_sync_httpx_response(httpx_response, instance, **kwargs)
        return response

    @classmethod
    async def _send_async_request(
        cls,
        httpx_request: httpx2.Request,
        *,
        target_spec: Callable[..., Any],
        instance: Any,
        **kwargs: Any,
    ) -> Any:
        try:
            httpx_response = await cls.async_handler(httpx_request)
        except PassThrough:
            with cls._passing(kwargs):
                response = await target_spec(instance, **kwargs)
        else:
            response = await cls.from_async_httpx_response(
                httpx_response, instance, **kwargs
            )
        return response

    @staticmethod
    def _is_passing_through(kwargs: dict[str, Any]) -> bool:
        request = kwargs["request"]
        return any(passing is request for passing in _passing_through.get())

    @staticmethod
    @contextmanager
    def _passing(kwargs: dict[str, Any]) -> Iterator[None]:
        token = _passing_through.set((*_passing_through.get(), kwargs["request"]))
        try:
            yield
        finally:
            _passing_through.reset(token)

    @classmethod
    def prepare_sync_request(
        cls, httpx_request: httpx2.Request, **kwargs: Any
    ) -> tuple[httpx2.Request, dict[str, Any]]:
        """
        Sync pre-read request body
        """
        httpx_request.read()
        return httpx_request, kwargs

    @classmethod
    async def prepare_async_request(
        cls, httpx_request: httpx2.Request, **kwargs: Any
    ) -> tuple[httpx2.Request, dict[str, Any]]:
        """
        Async pre-read request body
        """
        await httpx_request.aread()
        return httpx_request, kwargs

    @classmethod
    def to_httpx_request(cls, **kwargs: Any) -> httpx2.Request:
        raise NotImplementedError()  # pragma: nocover

    @classmethod
    def from_sync_httpx_response(
        cls, httpx_response: httpx2.Response, target: Any, **kwargs: Any
    ) -> Any:
        raise NotImplementedError()  # pragma: nocover

    @classmethod
    async def from_async_httpx_response(
        cls, httpx_response: httpx2.Response, target: Any, **kwargs: Any
    ) -> Any:
        raise NotImplementedError()  # pragma: nocover


class HTTPCoreMocker(AbstractRequestMocker):
    name = "httpcore2"
    aliases = ("httpcore",)
    targets = [
        "httpcore2.HTTPConnection",
        "httpcore2.ConnectionPool",
        "httpcore2.HTTPProxy",
        "httpcore2.AsyncHTTPConnection",
        "httpcore2.AsyncConnectionPool",
        "httpcore2.AsyncHTTPProxy",
    ]
    target_methods = ["handle_request", "handle_async_request"]

    @classmethod
    def prepare_sync_request(
        cls, httpx_request: httpx2.Request, **kwargs: Any
    ) -> tuple[httpx2.Request, dict[str, Any]]:
        """
        Sync pre-read request body, and update transport request arg.
        """
        httpx_request, kwargs = super().prepare_sync_request(httpx_request, **kwargs)
        kwargs["request"].stream = httpx_request.stream
        return httpx_request, kwargs

    @classmethod
    async def prepare_async_request(
        cls, httpx_request: httpx2.Request, **kwargs: Any
    ) -> tuple[httpx2.Request, dict[str, Any]]:
        """
        Async pre-read request body, and update transport request arg.
        """
        httpx_request, kwargs = await super().prepare_async_request(
            httpx_request, **kwargs
        )
        kwargs["request"].stream = httpx_request.stream
        return httpx_request, kwargs

    @classmethod
    def to_httpx_request(cls, **kwargs: Any) -> httpx2.Request:
        """
        Create a `HTTPX` request from transport request arg.
        """
        request = kwargs["request"]
        method = (
            request.method.decode("ascii")
            if isinstance(request.method, bytes)
            else request.method
        )
        raw_url = (
            request.url.scheme,
            request.url.host,
            request.url.port,
            request.url.target if method != "CONNECT" else b"/",
        )
        return httpx2.Request(
            method,
            parse_url(raw_url),
            headers=request.headers,
            stream=request.stream,
            extensions=request.extensions,
        )

    @classmethod
    def from_sync_httpx_response(
        cls, httpx_response: httpx2.Response, target: Any, **kwargs: Any
    ) -> httpcore2.Response:
        """
        Create an `httpcore2` response from an `httpx2` response.
        """
        return httpcore2.Response(
            status=httpx_response.status_code,
            headers=httpx_response.headers.raw,
            content=httpx_response.stream,
            extensions=httpx_response.extensions,
        )

    @classmethod
    async def from_async_httpx_response(
        cls, httpx_response: httpx2.Response, target: Any, **kwargs: Any
    ) -> httpcore2.Response:
        """
        Create an `httpcore2` response from an `httpx2` response.
        """
        return cls.from_sync_httpx_response(httpx_response, target, **kwargs)


DEFAULT_MOCKER: str = HTTPCoreMocker.name
