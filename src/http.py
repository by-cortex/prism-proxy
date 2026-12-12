from dataclasses import dataclass
from operator import methodcaller


@dataclass
class HTTPRequest:
    method: str
    path: str
    version: str
    headers: dict[str, str]
    raw_bytes: bytes


def parse_http_req(data: bytes) -> HTTPRequest | None:
    if b"\r\n\r\n" not in data:
        return None

    d = data.split(b"\r\n\r\n")[0]
    lines = list(map(methodcaller("decode", "utf-8"), d.split(b"\r\n")))

    lines_iter = iter(lines)
    request_line = next(lines_iter)
    parts = request_line.split(" ")
    if len(parts) != 3:
        return None
    method, path, version = parts

    headers = {}
    for line in lines_iter:
        key, sep, val = line.partition(":")
        if sep == ":":
            headers[key.strip().lower()] = val.strip()
    return HTTPRequest(method, path, version, headers, data) 
