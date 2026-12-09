import selectors
import socket

TARGET_HOST = "httpbin.org"
TARGET_PORT = 80

sel = selectors.DefaultSelector()


def accept_connection(server_sock: socket.socket) -> None:
    """
    Callback for new client connected
    """

    client_sock, client_addr = server_sock.accept()
    print(f"New connect from {client_addr[0]}:{client_addr[1]}")
    client_sock.setblocking(False)

    remote_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    remote_sock.connect((TARGET_HOST, TARGET_PORT))
    remote_sock.setblocking(False)

    sel.register(client_sock, selectors.EVENT_READ, data=remote_sock)
    sel.register(remote_sock, selectors.EVENT_READ, data=client_sock)


def relay_data(first_sock: socket.socket, second_sock: socket.socket) -> None:
    """
    Transfet data from first_sock to second_sock
    """

    try:
        data = first_sock.recv(4096)
        if data:
            print(f"Received {len(data)} bytes: {data!r}")
            second_sock.sendall(data)
        else:
            close_session(first_sock, second_sock)
    except (ConnectionResetError, BrokenPipeError):
        close_session(first_sock, second_sock)


def close_session(first_sock: socket.socket, second_sock: socket.socket) -> None:
    """
    Close session with all sockets in session
    """

    print("Close all sockets")
    for s in (first_sock, second_sock):
        try:
            sel.unregister(s)
            s.close()
        except Exception:
            pass


def run_server(host: str = "127.0.0.1", port: int = 9000) -> None:
    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    server_sock.bind((host, port))
    server_sock.listen(128)

    server_sock.setblocking(False)

    sel.register(server_sock, selectors.EVENT_READ, data=accept_connection)

    print(f"Server started on {host}:{port}. Waiting events...")

    try:
        while True:
            events = sel.select()

            for key, mask in events:
                sock = key.fileobj
                if callable(key.data):
                    callback = key.data
                    callback(sock)
                else:
                    sock = key.fileobj
                    partner = key.data
                    if isinstance(sock, socket.socket) and isinstance(partner, socket.socket):
                        relay_data(sock, partner)
    except KeyboardInterrupt:
        print("\nServer stoped")
    finally:
        sel.close()
        server_sock.close()


if __name__ == "__main__":
    run_server()
