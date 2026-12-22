import logging
import selectors
import socket
from typing import Optional

from src.http import HTTPResponce, parse_http_req
from src.plugins import apply_filters, apply_middlewares
from src.stats import Metrics

sel = selectors.DefaultSelector()


DNS_CACHE = {}
SOCKET_TO_DOMAIN = {}

metrics = Metrics()


def resolve_host(host: str) -> str | None:
    """
    Get IP from host string with cache
    """

    if host not in DNS_CACHE:
        try:
            DNS_CACHE[host] = socket.gethostbyname(host)
        except socket.gaierror:
            logging.error(f"DNS lookup failed for {host}")
            return None
    return DNS_CACHE[host]


def accept_connection(server_sock: socket.socket) -> None:
    """
    Callback for new client connected
    """

    client_sock, client_addr = server_sock.accept()
    client_sock.setblocking(False)
    logging.debug(f"Success accept connection from {client_addr}")
    sel.register(client_sock, selectors.EVENT_READ, data=handle_first_response)


def handle_first_response(client_sock: socket.socket) -> None:
    """
    Callback for get first data and create remote sock
    """

    data = client_sock.recv(4096)
    if not data:
        close_session(client_sock)
        return

    metrics.add_bytes_out(len(data))

    req = parse_http_req(data)
    if not req:
        close_session(client_sock)
        return

    middleware_result = apply_middlewares(req)
    if isinstance(middleware_result, HTTPResponce):
        try:
            client_sock.sendall(middleware_result.to_bytes())
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        logging.info(
            f"[MIDDLEWARE] Short-Circuiting responce for {req.path.split(':')[0] if req.method == 'CONNECT' else req.headers.get('host', '')}"
        )
        close_session(client_sock)
        return
    req = middleware_result

    if req.method == "CONNECT":
        host, port_str = req.path.split(":")
        port = int(port_str)
        is_https = True
    else:
        host = req.headers["host"]
        port = 80
        if ":" in host:
            host, port_str = host.split(":")
            port = int(port_str)
        is_https = False

    metrics.record_host(host)
    SOCKET_TO_DOMAIN[client_sock] = host
    metrics.record_bandwidth(host, len(data))

    if not apply_filters(req):
        try:
            client_sock.sendall(b"HTTP/1.1 403 Forbidden\r\n\r\n")
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        close_session(client_sock)
        metrics.record_block(host)
        logging.info(f"[BLOCK] {req.method} {host}:{port}")
        return

    remote_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    remote_sock.setblocking(False)

    ip = resolve_host(host)
    if not ip:
        close_session(client_sock, remote_sock)
        return

    try:
        remote_sock.connect((ip, port))
    except BlockingIOError:
        pass
    except OSError as e:
        logging.error(f"Cannot route to {ip}:{port}: {e}")
        close_session(client_sock, remote_sock)
        return

    sel.unregister(client_sock)

    def on_connected(sock: socket.socket) -> None:
        err = remote_sock.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR)
        if err != 0:
            logging.error(f"Failed connect to {host}:{port}")
            close_session(client_sock, remote_sock)
            return

        if is_https:
            client_sock.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
            logging.info(f"[TUNNEL] CONNECT {host}:{port}")
        else:
            remote_sock.sendall(req.raw_bytes)
            logging.info(f"[INTERCEPT] {req.method} {req.headers['host']}:{port}")
        sel.register(client_sock, selectors.EVENT_READ, data=(remote_sock, "OUT"))
        sel.modify(remote_sock, selectors.EVENT_READ, data=(client_sock, "IN"))

    sel.register(remote_sock, selectors.EVENT_WRITE, data=on_connected)


def relay_data(
    first_sock: socket.socket, second_sock: socket.socket, direction: str
) -> None:
    """
    Transfet data from first_sock to second_sock
    """

    try:
        data = first_sock.recv(4096)
        if data:
            second_sock.sendall(data)
            if direction == "IN":
                metrics.add_bytes_in(len(data))
            elif direction == "OUT":
                metrics.add_bytes_out(len(data))
            else:
                raise KeyError("Direction argument must be IN or OUT")

            domain = SOCKET_TO_DOMAIN.get(first_sock, "unknown")
            metrics.record_bandwidth(domain, len(data))
        else:
            close_session(first_sock, second_sock)
    except (ConnectionResetError, BrokenPipeError, OSError):
        close_session(first_sock, second_sock)


def close_session(
    first_sock: socket.socket, second_sock: Optional[socket.socket] = None
) -> None:
    """
    Close session with all sockets in session
    """

    for s in (first_sock, second_sock):
        if not s:
            continue
        try:
            sel.unregister(s)
            s.close()
            logging.debug(f"Close {s} socket in close_session function")
        except Exception:
            pass


def run_server(host: str = "127.0.0.1", port: int = 9000) -> None:
    """
    Run proxy server on host and port
    """

    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    server_sock.bind((host, port))
    server_sock.listen(128)

    server_sock.setblocking(False)

    sel.register(server_sock, selectors.EVENT_READ, data=accept_connection)

    logging.info(f"Server started on {host}:{port}. Waiting events...")

    try:
        while True:
            events = sel.select(timeout=1.0)

            metrics.active_conns = len(sel.get_map()) - 1
            print(metrics.render_dashboard())

            for key, mask in events:
                sock = key.fileobj
                if isinstance(sock, socket.socket) and sock.fileno() == -1:
                    continue

                if callable(key.data):
                    callback = key.data
                    callback(sock)
                else:
                    partner, direction = key.data
                    if isinstance(sock, socket.socket) and isinstance(
                        partner, socket.socket
                    ):
                        relay_data(sock, partner, direction)
    except KeyboardInterrupt:
        logging.info("\nServer stoped")
    finally:
        sel.close()
        server_sock.close()


if __name__ == "__main__":
    run_server()
