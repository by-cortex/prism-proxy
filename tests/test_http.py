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
