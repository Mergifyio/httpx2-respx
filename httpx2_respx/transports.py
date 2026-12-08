from typing import cast

import httpx2
from httpx2 import AsyncBaseTransport, BaseTransport

from .models import PassThrough


class TryTransport(BaseTransport, AsyncBaseTransport):
    def __init__(self, transports: list[BaseTransport | AsyncBaseTransport]) -> None:
        self.transports = transports

    def handle_request(self, request: httpx2.Request) -> httpx2.Response:
        for transport in self.transports:
            try:
                transport = cast(BaseTransport, transport)
                return transport.handle_request(request)
            except PassThrough:
                continue

        raise RuntimeError()  # pragma: nocover

    async def handle_async_request(self, request: httpx2.Request) -> httpx2.Response:
        for transport in self.transports:
            try:
                transport = cast(AsyncBaseTransport, transport)
                return await transport.handle_async_request(request)
            except PassThrough:
                continue

        raise RuntimeError()  # pragma: nocover
