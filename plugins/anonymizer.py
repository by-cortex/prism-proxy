from src.http import HTTPRequest
from src.plugins import middleware_rule


@middleware_rule
def strip_tracking_headers(req: HTTPRequest) -> HTTPRequest:
    """
    Plugin for remove referer and user-agent header fields. Work only with HTTP
    """

    req.headers.pop("referer", None)
    req.headers["user-agent"] = "curl/7.88.1"
    return req
