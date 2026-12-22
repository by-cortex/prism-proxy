from src.http import HTTPRequest, parse_http_req


def test_simple_request():
    raw_req = b"GET / HTTP/1.1\r\nHost: example.com\r\n\r\n"
    req = parse_http_req(raw_req)

    assert isinstance(req, HTTPRequest)
    assert req.method == "GET"
    assert req.path == "/"
    assert req.version == "HTTP/1.1"
    assert req.headers == {"host": "example.com"}
    assert req.raw_bytes == b"GET / HTTP/1.1\r\nHost: example.com\r\n\r\n"


def test_unfull_request():
    raw_req = b"GET / HTTP/1.1\r\nHost: example.com"
    req = parse_http_req(raw_req)

    assert req is None


def test_bad_request():
    raw_req = b"BAD STRING\r\nHost: example.com"
    req = parse_http_req(raw_req)

    assert req is None


def test_more_doubledots_request():
    raw_req = (
        b"GET / HTTP/1.1\r\nHost: example.com\r\nUser-Agent: Mozilla/5.0:custom\r\n\r\n"
    )
    req = parse_http_req(raw_req)

    assert isinstance(req, HTTPRequest)
    assert req.method == "GET"
    assert req.path == "/"
    assert req.version == "HTTP/1.1"
    assert req.headers == {"host": "example.com", "user-agent": "Mozilla/5.0:custom"}
    assert (
        req.raw_bytes
        == b"GET / HTTP/1.1\r\nHost: example.com\r\nUser-Agent: Mozilla/5.0:custom\r\n\r\n"
    )


def test_method_request():
    raw_req = b"CONNECT example.com:443 HTTP/1.1\r\nHost: example.com:443\r\n\r\n"
    req = parse_http_req(raw_req)

    assert isinstance(req, HTTPRequest)
    assert req.method == "CONNECT"
    assert req.path == "example.com:443"
    assert req.version == "HTTP/1.1"
    assert req.headers == {"host": "example.com:443"}
    assert (
        req.raw_bytes
        == b"CONNECT example.com:443 HTTP/1.1\r\nHost: example.com:443\r\n\r\n"
    )
