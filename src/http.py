from dataclasses import dataclass, field
from operator import methodcaller


@dataclass
class HTTPRequest:
    method: str
    path: str
    version: str
    headers: dict[str, str]
    raw_bytes: bytes


@dataclass
class HTTPResponce:
    status_code: int
    status_text: str = "OK"
    headers: dict[str, str] = field(default_factory=dict)
    body: bytes = b""

    def to_bytes(self) -> bytes:
        """
        Convert HTTPResponce to bytes method
        """

        lines = [f"HTTP/1.1 {self.status_code} {self.status_text}"]
        for k, v in self.headers.items():
            lines.append(f"{k}: {v}")
        header_bytes = "\r\n".join(lines).encode("utf-8") + b"\r\n\r\n"
        return header_bytes + self.body


def parse_http_req(data: bytes) -> HTTPRequest | None:
    """
    Parsing bytes data to HTTPRequest dataclass
    """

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
