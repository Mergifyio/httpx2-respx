#!/usr/bin/env python
from pathlib import Path

from setuptools import setup

exec(Path("httpx2_respx", "__version__.py").read_text())  # Load __version__ into locals

setup(
    name="httpx2-respx",
    version=locals()["__version__"],
    license="BSD-3-Clause",
    author="Jonas Lundberg",
    author_email="jonas@5monkeys.se",
    maintainer="Mergify",
    url="https://github.com/Mergifyio/httpx2-respx",
    keywords=[
        "httpx2",
        "httpcore2",
        "respx",
        "mock",
        "responses",
        "requests",
        "async",
        "http",
    ],
    description="A fork of RESPX that mocks the Python httpx2 and httpcore2 libraries.",
    long_description=Path("README.md").read_text("utf-8"),
    long_description_content_type="text/markdown",
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: BSD License",
        "Operating System :: OS Independent",
        "Programming Language :: Python",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Programming Language :: Python :: 3.14",
        "Programming Language :: Python :: 3.15",
    ],
    project_urls={
        "GitHub": "https://github.com/Mergifyio/httpx2-respx",
        "Changelog": "https://github.com/Mergifyio/httpx2-respx/blob/main/CHANGELOG.md",
    },
    packages=["httpx2_respx"],
    package_data={"httpx2_respx": ["py.typed"]},
    entry_points={"pytest11": ["httpx2_respx = httpx2_respx.plugin"]},
    include_package_data=True,
    zip_safe=False,
    python_requires=">=3.11",
    install_requires=["httpx2>=2.16.2"],
)
