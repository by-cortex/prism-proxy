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
    d = data.split(b"\r\n\r\n")[0]
    if not d:
        return None
    lines = list(map(methodcaller("decode", "utf-8"), d.split(b"\r\n")))
    method, path, version = lines[0].split(" ")

    headers = {}
    for i in range(1, len(lines)):
        if len(lines[i]):
            key, val = lines[i].split(": ")
            headers[key] = val
    return HTTPRequest(method, path, version, headers, data) 
