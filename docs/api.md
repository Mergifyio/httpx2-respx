---
title: "API Reference: router settings, routes, responses and request patterns"
description: "httpx2-respx's API: the router's settings, routes and their .mock(), .respond() and .pass_through(), the Response and SetCookie helpers, request patterns, lookups and operators."
---

# API Reference

## Router

### Configuration

Creates a mock `Router` instance, ready to be used as decorator/manager for activation.

> <code>httpx2_respx.<strong>mock</strong>(assert_all_mocked=True, *assert_all_called=True, base_url=None, using="httpcore2"*)</strong></code>
>
> **Parameters:**
>
> * **assert_all_mocked** - *(optional) bool - default: `True`*  
>   Asserts that all sent and captured `httpx2` requests are routed and mocked.  
>   If disabled, all non-routed requests will be auto mocked with status code `200`.  
> * **assert_all_called** - *(optional) bool - default: `True`*  
>   Asserts that all added and mocked routes were called when exiting context.  
> * **base_url** - *(optional) str*  
>   Base URL to match, on top of each route specific pattern *and/or* side effect.
> * **using** - *(optional) str | None - default: `"httpcore2"`*  
>   The mocker patching the requests: `"httpcore2"` patches httpcore2's connections, connection pools and proxies,
>   `"httpx2"` the transport of httpx2's clients; `"httpcore"` and `"httpx"` name them too.
>   `None` patches nothing, and a name no mocker has raises `ValueError`.
>
> **Returns:** `Router`

!!! note "NOTE"
    When using the *default* mock router `httpx2_respx.mock`, *without settings*, `assert_all_called` is **disabled**.

!!! tip "pytest"
    Use the `@pytest.mark.respx(...)` marker with these parameters to configure the `respx_mock` [pytest fixture](examples.md#built-in-marker).


### .route()

Adds a new, *optionally named*, `Route` with given [patterns](#patterns) *and/or* [lookups](#lookups) combined, using the [AND](#and) operator.

> <code>httpx2_respx.<strong>route</strong>(*\*patterns, name=None, \*\*lookups*)</strong></code>
>
> **Parameters:**
>
> * **patterns** - *(optional) args*  
>   One or more [pattern](#patterns) objects.
> * **lookups** - *(optional) kwargs*  
>   One or more [pattern](#patterns) keyword [lookups](#lookups), given as `<pattern>__<lookup>=value`.
> * **name** - *(optional) str*  
>   Name this route.
>
> **Returns:** `Route`

### .get(), .post(), ...

HTTP method helpers to add routes, mimicking httpx2's helper functions, such as `httpx2.get()`.

> <code>httpx2_respx.<strong>get</strong>(*url, name=None, \*\*lookups*)</strong></code>

> <code>httpx2_respx.<strong>options</strong>(...)</strong></code>

> <code>httpx2_respx.<strong>head</strong>(...)</strong></code>

> <code>httpx2_respx.<strong>post</strong>(...)</strong></code>

> <code>httpx2_respx.<strong>put</strong>(...)</strong></code>

> <code>httpx2_respx.<strong>patch</strong>(...)</strong></code>

> <code>httpx2_respx.<strong>delete</strong>(...)</strong></code>
>
> **Parameters:**
>
> * **url** - *(optional) str | compiled regex | tuple (httpcore2) | httpx2.URL*  
>   Request URL to match, *full or partial*, turned into a [URL](#url) pattern.
> * **name** - *(optional) str*  
>   Name this route.
> * **lookups** - *(optional) kwargs*  
>   One or more [pattern](#patterns) keyword [lookups](#lookups), given as `<pattern>__<lookup>=value`.
>
> **Returns:** `Route`
``` python
httpx2_respx.get("https://example.org/", params={"foo": "bar"}, ...)
```

### .request()

> <code>httpx2_respx.<strong>request</strong>(*method, url, name=None, \*\*lookups*)</strong></code>
>
> **Parameters:**
>
> * **method** - *str*  
>   Request HTTP method to match.
> * **url** - *(optional) str | compiled regex | tuple (httpcore2) | httpx2.URL*  
>   Request URL to match, *full or partial*, turned into a [URL](#url) pattern.
> * **name** - *(optional) str*  
>   Name this route.
> * **lookups** - *(optional) kwargs*  
>   One or more [pattern](#patterns) keyword [lookups](#lookups), given as `<pattern>__<lookup>=value`.
>
> **Returns:** `Route`
``` python
httpx2_respx.request("GET", "https://example.org/", params={"foo": "bar"}, ...)
```

---

## Route

### .mock()

Mock a route's response or side effect.

> <code>route.<strong>mock</strong>(*return_value=None, side_effect=None*)</strong></code>
>
> **Parameters:**
>
> * **return_value** - *(optional) [Response](#response)*  
>   httpx2 Response to mock and return.
> * **side_effect** - *(optional) Callable | Exception | Iterable of httpx2.Response/Exception*  
>   [Side effect](guide.md#mock-with-a-side-effect) to call, exception to raise or stacked responses to respond with in order.
>
> **Returns:** `Route`

### .return_value

Setter for the `httpx2` [Response](#response) to return.

> <code>route.**return_value** = Response(204)</code>

### .side_effect

Setter for the [side effect](guide.md#mock-with-a-side-effect) to trigger.

> <code>route.**side_effect** = ...</code>
>
> See [route.mock()](#mock) for valid side effect types.

### .respond()

Shortcut for creating and mocking an `httpx2` [Response](#response).

> <code>route.<strong>respond</strong>(*status_code=200, headers=None, cookies=None, content=None, text=None, html=None, json=None, stream=None, content_type=None*)</strong></code>
>
> **Parameters:**
>
> * **status_code** - *(optional) int - default: `200`*  
>   Response status code to mock.
> * **headers** - *(optional) dict | Sequence[tuple[str, str]]*  
>   Response headers to mock.
> * **cookies** - *(optional) dict | Sequence[tuple[str, str]] | Sequence[SetCookie]*  
>   Response cookies to mock as `Set-Cookie` headers. See [SetCookie](#setcookie).
> * **content** - *(optional) bytes | str | Iterable[bytes]*  
>   Response raw content to mock.
> * **text** - *(optional) str*  
>   Response *text* content to mock, with automatic content-type header added.
> * **html** - *(optional) str*  
>   Response *HTML* content to mock, with automatic content-type header added.
> * **json** - *(optional) Any*  
>   Response *JSON* content to mock, with automatic content-type header added.
> * **stream** - *(optional) Iterable[bytes]*  
>   Response *stream* to mock.
> * **content_type** - *(optional) str*  
>   Response `Content-Type` header to mock.
>
> **Returns:** `Route`

### .pass_through()

> <code>route.<strong>pass_through</strong>(*value=True*)</strong></code>
>
> **Parameters:**
>
> * **value** - *(optional) bool - default: `True`*  
>   Mark route to pass through, sending matched requests to real server, *e.g. don't mock*.
>
> **Returns:** `Route`

---

## Response

!!! note "NOTE"
    This is a partial reference for how to instantiate the **httpx2** `Response` class, i.e. *not* an httpx2-respx class.

> <code>httpx2.<strong>Response</strong>(*status_code, headers=None, content=None, text=None, html=None, json=None, stream=None*)</strong></code>
>
> **Parameters:**
>
> * **status_code** - *int*  
>   HTTP status code.
> * **headers** - *(optional) dict | httpx2.Headers*  
>   HTTP headers.
> * **content** - *(optional) bytes | str | Iterable[bytes]*  
>   Raw content.
> * **text** - *(optional) str*  
>   Text content, with automatic content-type header added.
> * **html** - *(optional) str*  
>   HTML content, with automatic content-type header added.
> * **json** - *(optional) Any*  
>   JSON content, with automatic content-type header added.
> * **stream** - *(optional) Iterable[bytes]*  
>   Content *stream*.

!!! tip "Cookies"
    Use [httpx2_respx.SetCookie(...)](#setcookie) to produce `Set-Cookie` headers.

---

## SetCookie

A utility to render a `("Set-Cookie", <cookie header value>)` tuple. See route [respond](#respond) shortcut for alternative use.

> <code>httpx2_respx.<strong>SetCookie</strong>(*name, value, path=None, domain=None, expires=None, max_age=None, http_only=False, same_site=None, secure=False, partitioned=False*)</strong></code>

``` python
import httpx2_respx

httpx2_respx.post("https://example.org/").mock(
    return_value=httpx2.Response(200, headers=[SetCookie("foo", "bar")])
)
```

---

## Patterns

### M()

Creates a reusable pattern, combining multiple arguments using the [AND](#and) operator.

> <code><strong>M</strong>(*\*patterns, \*\*lookups*)</strong></code>
>
> **Parameters:**
>
> * **patterns** - *(optional) args*  
>   One or more [pattern](#patterns) objects.
> * **lookups** - *(optional) kwargs*  
>   One or more [pattern](#patterns) keyword [lookups](#lookups), given as `<pattern>__<lookup>=value`.
>
> **Returns:** `Pattern`
``` python
import httpx2_respx
from httpx2_respx.patterns import M

pattern = M(host="example.org")
httpx2_respx.route(pattern)
```
> See [operators](#operators) for advanced usage.



### Method
Matches request *HTTP method*, using <code>[eq](#eq)</code> as default lookup.
> Key: `method`  
> Lookups: [eq](#eq), [in](#in)
``` python
httpx2_respx.route(method="GET")
httpx2_respx.route(method__in=["PUT", "PATCH"])
```

### Scheme
Matches request *URL scheme*, using <code>[eq](#eq)</code> as default lookup.
> Key: `scheme`  
> Lookups: [eq](#eq), [in](#in)
``` python
httpx2_respx.route(scheme="https")
httpx2_respx.route(scheme__in=["http", "https"])
```

### Host
Matches request *URL host*, using <code>[eq](#eq)</code> as default lookup.
> Key: `host`  
> Lookups: [eq](#eq), [regex](#regex), [in](#in)
``` python
httpx2_respx.route(host="example.org")
httpx2_respx.route(host__regex=r"example\.(org|com)")
httpx2_respx.route(host__in=["example.org", "example.com"])
```

### Port
Matches request *URL port*, using <code>[eq](#eq)</code> as default lookup.
> Key: `port`  
> Lookups: [eq](#eq), [in](#in)

``` python
httpx2_respx.route(port=8000)
httpx2_respx.route(port__in=[2375, 2376])
```

### Path
Matches request *URL path*, using <code>[eq](#eq)</code> as default lookup.
> Key: `path`  
> Lookups: [eq](#eq), [regex](#regex), [startswith](#startswith), [in](#in)
``` python
httpx2_respx.route(path="/api/foobar/")
httpx2_respx.route(path__regex=r"^/api/(?P<slug>\w+)/")
httpx2_respx.route(path__startswith="/api/")
httpx2_respx.route(path__in=["/api/v1/foo/", "/api/v2/foo/"])
```

### Params
Matches request *URL query params*, using <code>[contains](#contains)</code> as default lookup.
> Key: `params`  
> Lookups: [contains](#contains), [eq](#eq)
``` python
httpx2_respx.route(params={"foo": "bar", "ham": "spam"})
httpx2_respx.route(params=[("foo", "bar"), ("ham", "spam")])
httpx2_respx.route(params=(("foo", "bar"), ("ham", "spam")))
httpx2_respx.route(params="foo=bar&ham=spam")
```

!!! note "NOTE"
    A request querystring with multiple parameters of the same name is treated as an ordered list when matching.
!!! tip "ANY value"
    Use `mock.ANY` as value to only match on parameter presence, e.g. `httpx2_respx.route(params={"foo": ANY})`.

### URL
Matches request *URL*.

When no *lookup* is given, `url` works as a *shorthand* pattern, combining individual request *URL* parts, using the [AND](#and) operator.
> Key: `url`  
> Lookups: [eq](#eq), [regex](#regex), [startswith](#startswith)
``` python
httpx2_respx.get("//example.org/foo/")  # == M(host="example.org", path="/foo/")
httpx2_respx.get(url__eq="https://example.org:8080/foobar/?ham=spam")
httpx2_respx.get(url__regex=r"https://example.org/(?P<slug>\w+)/")
httpx2_respx.get(url__startswith="https://example.org/api/")
httpx2_respx.get("all://*.example.org/foo/")
```

### Content
Matches request raw *content*, using [eq](#eq) as default lookup.
> Key: `content`  
> Lookups: [eq](#eq), [contains](#contains)
``` python
httpx2_respx.post("https://example.org/", content="foobar")
httpx2_respx.post("https://example.org/", content=b"foobar")
httpx2_respx.post("https://example.org/", content__contains="bar")
```

### Data
Matches request *form data*, excluding files, using [eq](#eq) as default lookup.
> Key: `data`  
> Lookups: [eq](#eq), [contains](#contains)
``` python
httpx2_respx.post("https://example.org/", data={"foo": "bar"})
```
In a multipart body, a part without a filename is form data whatever its content type,
decoded with its charset, so a `data=` pattern under [eq](#eq) has to name it too. One
whose charset is unknown, or whose bytes do not decode with it, is matched by
[files](#files) instead, with `None` as its filename.

### Files
Matches files within request *form data*, using [contains](#contains) as default lookup.
> Key: `files`  
> Lookups: [contains](#contains), [eq](#eq)
``` python
httpx2_respx.post("https://example.org/", files={"some_file": b"..."})
httpx2_respx.post("https://example.org/", files={"some_file": ANY})
httpx2_respx.post("https://example.org/", files={"some_file": ("filename.txt", b"...")})
httpx2_respx.post("https://example.org/", files={"some_file": ("filename.txt", ANY)})
```
A file object is read from its start when the route is created, as httpx2 sends it, and
a seekable one keeps its position. A stream that cannot seek is read from its position,
and consumed. Text read from a text-mode file is encoded to UTF-8, as a `str` value is.

### JSON
Matches request *json* content, using [eq](#eq) as default lookup.
> Key: `json`  
> Lookups: [eq](#eq)
``` python
httpx2_respx.post("https://example.org/", json={"foo": "bar"})
```
The `json` pattern also supports path traversing, *i.e.* `json__<path>=<value>`.
``` python
httpx2_respx.post("https://example.org/", json__foobar__0__ham="spam")
httpx2.post("https://example.org/", json={"foobar": [{"ham": "spam"}]})
```
Object keys keep their exact spelling, numeric keys included: a numeric path segment is a
key when traversing an object, and an index otherwise.
``` python
httpx2_respx.post("https://example.org/", json__foobar__0__01="spam")
httpx2.post("https://example.org/", json={"foobar": [{"01": "spam"}]})
```

### Headers
Matches request *headers*, using [contains](#contains) as default lookup.
> Key: `headers`  
> Lookups: [contains](#contains), [eq](#eq)
``` python
httpx2_respx.route(headers={"foo": "bar", "ham": "spam"})
httpx2_respx.route(headers=[("foo", "bar"), ("ham", "spam")])
```

### Cookies
Matches request *cookie header*, using [contains](#contains) as default lookup.
> Key: `cookies`  
> Lookups: [contains](#contains), [eq](#eq)
``` python
httpx2_respx.route(cookies={"foo": "bar", "ham": "spam"})
httpx2_respx.route(cookies=[("foo", "bar"), ("ham", "spam")])
```
With [contains](#contains), the request carries every cookie the pattern names, with its
value, and may carry others.

## Lookups

### eq

``` python
M(path="/foo/bar/")
M(path__eq="/foo/bar/")
```

### contains
Case-sensitive containment test.
``` python
M(params__contains={"id": "123"})
```

### in
Case-sensitive within test.
``` python
M(method__in=["PUT", "PATCH"])
```

### regex
``` python
M(path__regex=r"^/api/(?P<slug>\w+)/")
```

### startswith
Case-sensitive starts-with.
``` python
M(path__startswith="/api/")
```

## Operators

Patterns can be combined using bitwise operators, creating new patterns.

### AND (&)
Combines two `Pattern`s using `and` operator.
``` python
M(scheme="http") & M(host="example.org")
```

### OR (&)
Combines two `Pattern`s using `or` operator.
``` python
M(method="PUT") | M(method="PATCH")
```

### INVERT (~)
Inverts a `Pattern` match.
``` python
~M(params={"foo": "bar"})
```
