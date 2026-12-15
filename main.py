import logging

from src.engine import run_server

logging.basicConfig(
    level=logging.INFO,
    # filename="proxy.log",
    # filemode="w",
    format="%(asctime)s %(levelname)s %(message)s",
)


def main() -> None:
    run_server()


if __name__ == "__main__":
    main()
