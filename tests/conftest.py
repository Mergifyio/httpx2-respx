import httpx2
import pytest

import httpx2_respx as respx

pytest_plugins = ["pytester"]


@pytest.fixture
async def client():
    async with httpx2.AsyncClient() as client:
        yield client


@pytest.fixture
async def my_mock():
    async with respx.mock(
        base_url="https://httpx.mock", using="httpcore2"
    ) as respx_mock:
        respx_mock.get("/", name="index").respond(404)
        yield respx_mock


@pytest.fixture(scope="session")
async def mocked_foo():
    async with respx.mock(
        base_url="https://foo.api/api/", using="httpcore2"
    ) as respx_mock:
        respx_mock.get("/", name="index").respond(202)
        respx_mock.get("/bar/", name="bar")
        yield respx_mock


@pytest.fixture(scope="session")
async def mocked_ham():
    async with respx.mock(base_url="https://ham.api", using="httpcore2") as respx_mock:
        respx_mock.get("/", name="index").respond(200)
        yield respx_mock
