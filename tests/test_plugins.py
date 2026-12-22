from src.http import HTTPRequest, HTTPResponce
from src.plugins import (
    FILTER_PLUGINS,
    MIDDLEWARE_PLUGINS,
    apply_filters,
    apply_middlewares,
    filter_rule,
    middleware_rule,
)


def test_filter_plugin_registration():
    @filter_rule
    def dummy_plugin(req: HTTPRequest):
        return True

    assert dummy_plugin in FILTER_PLUGINS


def test_middleware_plugin_registration():
    @middleware_rule
    def dummy_plugin(req: HTTPRequest):
        return req

    assert dummy_plugin in MIDDLEWARE_PLUGINS


def test_apply_filters_blocking():
    @filter_rule
    def dummy_plugin(req: HTTPRequest):
        return False

    req = HTTPRequest("GET", "/", "HTTP/1.1", {}, b"")
    assert apply_filters(req) is False


def test_apply_middlewares_request():
    @middleware_rule
    def dummy_plugin(req: HTTPRequest):
        req.method = "POST"
        return req

    req = HTTPRequest("GET", "/", "HTTP/1.1", {}, b"")
    result = apply_middlewares(req)
    assert isinstance(result, HTTPRequest)
    assert result.method == "POST"


def test_apply_middlewares_responce():
    @middleware_rule
    def dummy_plugin(req: HTTPRequest):
        return HTTPResponce(403, "Forbidden")

    req = HTTPRequest("GET", "/", "HTTP/1.1", {}, b"")
    result = apply_middlewares(req)
    assert isinstance(result, HTTPResponce)
    assert result.status_code == 403
    assert result.status_text == "Forbidden"
