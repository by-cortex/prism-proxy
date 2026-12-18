import logging
import selectors
import socket
from typing import Optional

from src.http import parse_http_req
from src.plugins import apply_filters

sel = selectors.DefaultSelector()


DNS_CACHE = {}


def resolve_host(host: str) -> str | None:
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
    logging.info(f"Success accept connection from {client_addr}")
    sel.register(client_sock, selectors.EVENT_READ, data=handle_first_response)


def handle_first_response(client_sock: socket.socket) -> None:
    """
    Callback for get first data and create remote sock
    """

    data = client_sock.recv(4096)
    if not data:
        close_session(client_sock)
        return

    req = parse_http_req(data)
    if not req:
        close_session(client_sock)
        return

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

    if not apply_filters(req):
        try:
            client_sock.sendall(b"HTTP/1.1 403 Forbidden\r\n\r\n")
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        close_session(client_sock)
        logging.info(f"[BLOCK] {req.method} {host}:{port} from client 127.0.0.1")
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
            logging.info(f"[TUNNEL] CONNECT {host}:{port} from client 127.0.0.1")
        else:
            remote_sock.sendall(req.raw_bytes)
            logging.info(f"[INTERCEPT] {req.method} {req.headers['host']}:{port} from client 127.0.0.1")
        sel.register(client_sock, selectors.EVENT_READ, data=remote_sock)
        sel.modify(remote_sock, selectors.EVENT_READ, data=client_sock)

    sel.register(remote_sock, selectors.EVENT_WRITE, data=on_connected)


def relay_data(first_sock: socket.socket, second_sock: socket.socket) -> None:
    """
    Transfet data from first_sock to second_sock
    """

    try:
        data = first_sock.recv(4096)
        if data:
            second_sock.sendall(data)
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
    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    server_sock.bind((host, port))
    server_sock.listen(128)

    server_sock.setblocking(False)

    sel.register(server_sock, selectors.EVENT_READ, data=accept_connection)

    logging.info(f"Server started on {host}:{port}. Waiting events...")

    try:
        while True:
            events = sel.select()

            for key, mask in events:
                sock = key.fileobj
                if isinstance(sock, socket.socket) and sock.fileno() == -1:
                    continue

                if callable(key.data):
                    callback = key.data
                    callback(sock)
                else:
                    partner = key.data
                    if isinstance(sock, socket.socket) and isinstance(
                        partner, socket.socket
                    ):
                        relay_data(sock, partner)
    except KeyboardInterrupt:
        logging.info("\nServer stoped")
    finally:
        sel.close()
        server_sock.close()


if __name__ == "__main__":
    run_server()
