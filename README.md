<p align="center">
  <img src="images/logo.jpg" alt="Prism Proxy Logo" width="180" height="180">
</p>

# prism-proxy

![Python](https://img.shields.io/badge/python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)
[![Tests](https://github.com/by-cortex/prism-proxy/actions/workflows/tests.yml/badge.svg)](https://github.com/by-cortex/prism-proxy/actions/workflows/tests.yml)
![Dependencies](https://img.shields.io/badge/runtime%20deps-0-lightgrey?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-blue?style=flat-square)

A lightweight, non-blocking asynchronous HTTP/HTTPS forward proxy and live TUI traffic monitor implemented from scratch in pure Python. Built as a systems programming showcase for I/O multiplexing and network protocol handling.

![Dashboard Preview](images/dashboard.jpg)

## Architecture

- **Event Loop Engine (`src/engine.py`):** Built directly on top of the POSIX `epoll` mechanism via Python's `selectors` module. Manages thousands of concurrent TCP streams on a single OS thread using non-blocking sockets.
- **HTTP/HTTPS Parser (`src/http.py`):** Zero-copy stream parser handling fragmented TCP packets, case-insensitive headers, and `CONNECT` tunneling methods.
- **Middleware & Plugin System (`src/plugins.py`):** Registration-based decorator engine supporting short-circuiting (returning early responses like 302 Redirects or 403 Blocks).
- **TUI Monitor (`src/stats.py`):** Real-time terminal dashboard tracking active TCP sockets, bandwidth (IN/OUT), and top target domains.

## Key Technical Details

- **Zero Runtime Dependencies:** Uses only Python's standard library (`socket`, `selectors`, `struct`, etc.).
- **Asynchronous Connect:** Non-blocking `connect()` via `EVENT_WRITE` tracking to eliminate DNS and 3-way handshake starvation.
- **In-Memory DNS Cache:** Caches `gethostbyname` lookups to prevent event loop blocking.

## Usage

### 1. Run the Proxy Server

```bash
python3 main.py
```

### 2. Configure Browser / Client

Point your HTTP/HTTPS proxy settings to `127.0.0.1:9000`.

## Plugin System

`prism-proxy` features a minimalist, registration-based plugin architecture. Developers can extend proxy behavior by dropping scripts into the `plugins/` directory without touching the core event loop.

### Architecture & Discovery

1. **Auto-Discovery:** On startup, the engine scans the `plugins/` package using `pkgutil.iter_modules` and dynamically imports modules via `importlib`.
2. **Registration Decorators:** Plugins hook into the request lifecycle using two dedicated decorators:
   - **`@filter_rule`**: Simple boolean filters (returns `bool`). If any filter returns `False`, the connection is immediately dropped with a `403 Forbidden`.
   - **`@middleware_rule`**: Advanced middleware (returns `HTTPRequest | HTTPResponse`). Allows mutating the request on the fly or triggering a **Short-Circuit** (returning custom responses like 302 Redirects or mocked APIs directly to the client, bypassing the remote server).

### Example Plugins

#### 1. Simple Domain Blocking (`@filter_rule`)

Create `plugins/adblock.py`:

```python
from src.http import HTTPRequest
from src.plugins import filter_rule

@filter_rule
def block_ads(req: HTTPRequest) -> bool:
    target = req.path if req.method == "CONNECT" else req.headers.get("host", "")
    
    # Return False to instantly drop the request
    blocked = ["doubleclick.net", "adsafeprotected.com", "google-analytics.com"]
    return not any(domain in target for domain in blocked)
```

#### 2. Request Modification (`@middleware_rule`)

Create `plugins/security_headers.py`:

```python
from src.http import HTTPRequest, HTTPResponse
from src.plugins import middleware_rule

@middleware_rule
def inject_security_headers(req: HTTPRequest) -> HTTPRequest | HTTPResponse:
    # Mutate headers on the fly for plain HTTP traffic
    if req.method != "CONNECT":
        # Force strict caching and prevent MIME-sniffing
        req.headers["x-content-type-options"] = "nosniff"
        req.headers["x-frame-options"] = "DENY"
        
        # Strip tracking headers to protect privacy
        req.headers.pop("referer", None)
        req.headers.pop("x-forwarded-for", None)
        
    return req
```

## Testing

The project includes unit and integration tests covering parser edge cases, metrics formatting, and plugin registration.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirement.txt
python -m pytest -v
```

## License

[MIT](LICENSE)
