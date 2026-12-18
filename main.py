import logging

from src.engine import run_server
from src.plugins import load_plugins

logging.basicConfig(
    level=logging.INFO,
    # filename="proxy.log",
    # filemode="w",
    format="%(asctime)s %(levelname)s %(message)s",
)


def main() -> None:
    load_plugins()
    run_server()


if __name__ == "__main__":
    main()
