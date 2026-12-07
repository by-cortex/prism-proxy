import selectors
import socket

sel = selectors.DefaultSelector()


def accept_connection(server_sock: socket.socket) -> None:
    """
    Callback for new client connected
    """

    client_sock, client_addr = server_sock.accept()
    print(f"New connect from {client_addr[0]}:{client_addr[1]}")
    client_sock.setblocking(False)
    sel.register(client_sock, selectors.EVENT_READ, data=handle_client)


def handle_client(client_sock: socket.socket) -> None:
    """
    Callback for recv clients bytes
    """

    data = client_sock.recv(1024)

    if data:
        print(f"Received {len(data)} bytes: {data!r}")
        client_sock.send(data)
    else:
        print("Client quit")
        sel.unregister(client_sock)
        client_sock.close()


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
                callback = key.data
                sock = key.fileobj
                callback(sock)
    except KeyboardInterrupt:
        print("\nServer stoped")
    finally:
        sel.close()
        server_sock.close()


if __name__ == "__main__":
    run_server()
